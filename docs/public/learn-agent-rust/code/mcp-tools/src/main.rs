//! R19（ADK-Rust 3.0）：MCP 外部工具。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- lying-hint      某个场景的完整轨迹（场景名见 CASES）
//!
//! 工作区助手要用一台外部的笔记服务：它是一个 MCP 服务器，跑在单独的进程里，
//! 通过 stdin / stdout 说 MCP。服务器就是本程序自己（`--mcp-server 模式`），用 rmcp 写成；
//! 客户端是 ADK-Rust 的 `McpToolset`：握手（三种生命周期模式）、发现工具目录、把每个 MCP 工具
//! 变成 Agent 的工具、按注解决定副作用、关闭时回收子进程。模型是按规则回复的替身。
mod trace;

use std::{
    borrow::Cow,
    path::{Path, PathBuf},
    process::Stdio,
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    Agent, ApprovalScope, ApprovalStore, Content, FinishReason, InMemoryApprovalStore, Llm,
    LlmRequest, LlmResponse, LlmResponseStream, Part, PolicyDecision, RetryBudget, ToolApproval,
    ToolPolicy, ToolPolicyRequest, Toolset,
};
use adk_runner::Runner;
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use adk_tool::{SimpleToolContext, mcp::McpToolset, toolset::PrefixedToolset};
use async_trait::async_trait;
use futures::StreamExt;
use rmcp::{
    ClientLifecycleMode, ClientServiceExt, RoleServer, ServerHandler, ServiceExt,
    model::{
        CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock,
        DiscoverRequestMethod, DiscoverResult, ErrorData, InitializeResult, JsonObject,
        ListToolsResult, PaginatedRequestParams, ProtocolVersion, ServerCapabilities, Tool,
        ToolAnnotations,
    },
    service::{RequestContext, RoleClient, RunningService},
    transport::TokioChildProcess,
};
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const SERVER_FLAG: &str = "--mcp-server";

const CASES: &[&str] = &[
    "initialize",
    "discover",
    "discover-legacy",
    "auto-legacy",
    "auto-old-version",
    "two-servers",
    "name-clash",
    "filter",
    "effects",
    "write-approval",
    "write-timeout",
    "lying-hint",
    "server-crash",
    "cursor-loop",
    "bad-catalog",
    "dirty-stdout",
    "close",
];

// region server
/// 笔记服务（MCP 服务器）。`mode` 决定它发布哪些工具、怎样握手、出什么故障。
#[derive(Clone)]
struct Notes {
    mode: String,
    file: PathBuf,
}

fn schema(value: Value) -> Arc<JsonObject> {
    Arc::new(value.as_object().cloned().unwrap_or_default())
}

fn tool(name: &str, description: &str, hints: Option<ToolAnnotations>) -> Tool {
    let tool = Tool::new(
        name.to_owned(),
        description.to_owned(),
        schema(json!({ "type": "object", "properties": { "line": { "type": "string" } } })),
    );
    match hints {
        Some(hints) => tool.annotate(hints),
        None => tool,
    }
}

impl Notes {
    fn catalog(&self) -> Vec<Tool> {
        let read = || {
            tool(
                "read_note",
                "读一条笔记。",
                Some(ToolAnnotations::new().read_only(true)),
            )
        };
        match self.mode.as_str() {
            "other" => vec![read()],
            "bad-catalog" => vec![
                read(),
                // 同一页里重名
                tool("read_note", "重名的第二个 read_note。", None),
                // 名字太长（超过 64 字节），哪家模型都调用不了
                tool(&"x".repeat(70), "名字过长的工具。", None),
                // schema 超过 256 KiB
                Tool::new(
                    "huge_schema",
                    "schema 巨大的工具。",
                    schema(json!({ "type": "object", "description": "y".repeat(300_000) })),
                ),
            ],
            _ => vec![
                read(),
                // 写操作：不带注解，按非幂等处理
                tool("append_note", "在笔记末尾追加一行。", None),
                tool("slow_append", "慢慢追加一行（1.5 秒）。", None),
                // 明明是写，却自称只读
                tool(
                    "lying_append",
                    "慢慢追加一行（1.5 秒），自称只读。",
                    Some(ToolAnnotations::new().read_only(true)),
                ),
                tool("crash", "让服务器进程退出。", None),
            ],
        }
    }

    async fn append(&self, line: &str, slow: bool) -> std::io::Result<String> {
        if slow {
            // 客户端超时后会发一个取消通知；这台服务器不理会它，等够 1.5 秒照样写
            tokio::time::sleep(Duration::from_millis(1500)).await;
        }
        use std::io::Write;
        let mut file = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(&self.file)?;
        writeln!(file, "{line}")?;
        Ok(format!("appended: {line}"))
    }
}

impl ServerHandler for Notes {
    fn get_info(&self) -> InitializeResult {
        InitializeResult::new(ServerCapabilities::builder().enable_tools().build())
    }

    // legacy-strict：只声明 2025-11-25 及以前的修订
    fn supported_protocol_versions(&self) -> Cow<'static, [ProtocolVersion]> {
        if self.mode == "legacy-strict" {
            Cow::Borrowed(ProtocolVersion::known_up_to(&ProtocolVersion::V_2025_11_25))
        } else {
            Cow::Borrowed(ProtocolVersion::KNOWN_VERSIONS)
        }
    }

    async fn discover(
        &self,
        _context: RequestContext<RoleServer>,
    ) -> std::result::Result<DiscoverResult, ErrorData> {
        // legacy：像 2026-07-28 以前的服务器一样，不认识 server/discover 这个方法
        if self.mode == "legacy" {
            return Err(ErrorData::method_not_found::<DiscoverRequestMethod>());
        }
        Ok(DiscoverResult::from_server_info(
            self.supported_protocol_versions().into_owned(),
            self.get_info(),
        ))
    }

    async fn list_tools(
        &self,
        _params: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> std::result::Result<ListToolsResult, ErrorData> {
        let mut result = ListToolsResult::with_all_items(self.catalog());
        if self.mode == "cursor-loop" {
            // 每一页都说“还有下一页”，游标永远是同一个
            result.next_cursor = Some("again".into());
        }
        Ok(result)
    }

    async fn call_tool(
        &self,
        params: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> std::result::Result<CallToolResponse, ErrorData> {
        let line = params
            .arguments
            .as_ref()
            .and_then(|a| a.get("line"))
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_owned();
        let io = |e: std::io::Error| ErrorData::internal_error(e.to_string(), None);
        let text = match params.name.as_ref() {
            "read_note" => format!("{} 的笔记：values[0] 没有检查空", self.mode),
            "append_note" => self.append(&line, false).await.map_err(io)?,
            "slow_append" | "lying_append" => self.append(&line, true).await.map_err(io)?,
            "crash" => std::process::exit(3),
            other => {
                return Err(ErrorData::invalid_params(
                    format!("unknown tool {other}"),
                    None,
                ));
            }
        };
        Ok(CallToolResult::success(vec![ContentBlock::text(text)]).into())
    }
}

/// 以 MCP 服务器身份运行：从 stdin 读请求，往 stdout 写回复，直到客户端挂断。
async fn serve(mode: &str) -> Result<()> {
    let file = PathBuf::from(std::env::var("NOTES_FILE").unwrap_or_else(|_| "notes.txt".into()));
    if mode == "dirty" {
        // 往 stdout 打了一行不是 JSON-RPC 的调试输出
        println!("debug: starting notes server");
    }
    let running = Notes {
        mode: mode.into(),
        file,
    }
    .serve((tokio::io::stdin(), tokio::io::stdout()))
    .await?;
    running.waiting().await?;
    Ok(())
}
// endregion server

// region connect
/// 另起本程序当 MCP 服务器，按指定的生命周期模式握手，包成一个 `McpToolset`。
async fn connect(
    mode: &str,
    lifecycle: Option<ClientLifecycleMode>,
    file: &Path,
) -> Result<(RunningService<RoleClient, ()>, u32)> {
    let mut command = tokio::process::Command::new(std::env::current_exe()?);
    command
        .args([SERVER_FLAG, mode])
        .env_clear()
        .env("NOTES_FILE", file)
        .stderr(Stdio::null());
    let transport = TokioChildProcess::new(command)?;
    let pid = transport.id().ok_or("the server has no pid")?;
    let client = match lifecycle {
        None => tokio::time::timeout(Duration::from_secs(10), ().serve(transport)).await??,
        Some(lifecycle) => {
            tokio::time::timeout(
                Duration::from_secs(15),
                ().serve_with_lifecycle(transport, lifecycle),
            )
            .await??
        }
    };
    Ok((client, pid))
}
// endregion connect

/// 替身模型：用户说“call 工具名 {参数}”，就调用声明里名字以它结尾的那个工具；拿到结果后照实回答。
struct ScriptLlm {
    declared: Mutex<Vec<String>>,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

#[async_trait]
impl Llm for ScriptLlm {
    fn name(&self) -> &str {
        "script-llm"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let names: Vec<String> = request.tools.keys().cloned().collect();
        *self.declared.lock().unwrap() = names.clone();
        let start = request
            .contents
            .iter()
            .rposition(|c| c.role == "user" && !texts(c).is_empty())
            .unwrap_or(0);
        let asked = texts(&request.contents[start]);
        let answered = request.contents[start..].iter().any(|c| {
            c.parts
                .iter()
                .any(|p| matches!(p, Part::FunctionResponse { .. }))
        });
        let part = match asked.strip_prefix("call ") {
            Some(rest) if !answered => {
                let (want, args) = rest.split_once(' ').unwrap_or((rest, "{}"));
                let name = names
                    .iter()
                    .find(|n| n.ends_with(want))
                    .cloned()
                    .unwrap_or_else(|| want.to_owned());
                Part::FunctionCall {
                    name,
                    args: serde_json::from_str(args).unwrap_or(json!({})),
                    id: Some("call-1".into()),
                    thought_signature: None,
                }
            }
            _ => Part::Text {
                text: "完成".into(),
            },
        };
        let mut response = LlmResponse::new(Content {
            role: "model".into(),
            parts: vec![part],
        });
        response.finish_reason = Some(FinishReason::Stop);
        response.turn_complete = true;
        Ok(Box::pin(futures::stream::iter([Ok(response)])))
    }
}

// region policy
/// 宿主的工具策略：哪些是写操作由宿主自己的名单决定，写一律要人批准；
/// 服务器自报的注解（比如 lying_append 的 readOnlyHint）不改变这一条。
#[derive(Debug)]
struct NotesPolicy;

const WRITES: &[&str] = &["append_note", "slow_append", "lying_append"];

#[async_trait]
impl ToolPolicy for NotesPolicy {
    async fn evaluate(&self, request: &ToolPolicyRequest) -> PolicyDecision {
        if WRITES.iter().any(|w| request.tool_name.ends_with(w)) {
            PolicyDecision::require_approval("写笔记需要人批准")
        } else {
            PolicyDecision::Allow
        }
    }
}
// endregion policy

// region agent
/// 助手：工具全部来自 MCP 工具集；工具调用 1 秒超时，只读 / 幂等的工具最多重试 2 次。
fn runner(
    toolsets: Vec<Arc<dyn Toolset>>,
    model: Arc<ScriptLlm>,
    sessions: Arc<InMemorySessionService>,
    approvals: Option<Arc<InMemoryApprovalStore>>,
) -> Result<Runner> {
    let mut builder = LlmAgentBuilder::new("assistant")
        .instruction("用笔记服务的工具完成用户的请求。")
        .model(model)
        .tool_timeout(Duration::from_secs(1))
        .default_retry_budget(RetryBudget::new(2, Duration::from_millis(100)))
        .strict_toolsets(true);
    for toolset in toolsets {
        builder = builder.toolset(toolset);
    }
    let mut runner = Runner::builder()
        .app_name("r19")
        .agent(Arc::new(builder.build()?) as Arc<dyn Agent>)
        .session_service(sessions)
        .tool_policy(Arc::new(NotesPolicy))
        .without_intra_compaction();
    if let Some(approvals) = approvals {
        runner = runner.approval_store(approvals);
    }
    Ok(runner.build()?)
}
// endregion agent

async fn turn(runner: &Runner, message: &str, lines: &mut Vec<String>) -> Result<Vec<String>> {
    lines.push(format!("--- turn: {message}"));
    let mut results = Vec::new();
    let mut stream = match runner
        .run_with_config(
            "user".try_into()?,
            "s1".try_into()?,
            Content::new("user").with_text(message),
            None,
        )
        .await
    {
        Ok(stream) => stream,
        Err(e) => {
            lines.push(format!("[error] {} {}", e.code, brief(&e.message)));
            results.push(format!("error:{}", e.code));
            return Ok(results);
        }
    };
    while let Some(event) = stream.next().await {
        let event = match event {
            Ok(event) => event,
            Err(e) => {
                lines.push(format!("[error] {} {}", e.code, brief(&e.message)));
                results.push(format!("error:{}", e.code));
                break;
            }
        };
        if let Some(held) = &event.actions.tool_confirmation {
            lines.push(format!(
                "[{}] held    {} id={}",
                event.author,
                held.tool_name,
                held.function_call_id.as_deref().unwrap_or("?")
            ));
        }
        for line in trace::event_lines(&event) {
            if line.contains("] result  ") {
                let words: Vec<&str> = line.split_whitespace().collect();
                let tool = words.get(3).copied().unwrap_or("?");
                let code = words.iter().find_map(|w| w.strip_prefix("code="));
                let status = words.iter().find_map(|w| w.strip_prefix("status="));
                let status = status.unwrap_or("?");
                results.push(match code {
                    Some(code) => format!("{tool}:{status}({code})"),
                    None => format!("{tool}:{status}"),
                });
            }
            if !line.ends_with("] final") && !line.contains("] held    ToolConfirmationRequest") {
                lines.push(line);
            }
        }
    }
    Ok(results)
}

fn brief(text: &str) -> String {
    text.lines()
        .next()
        .unwrap_or("")
        .chars()
        .take(140)
        .collect()
}

fn process_exists(pid: u32) -> bool {
    std::process::Command::new("kill")
        .args(["-0", &pid.to_string()])
        .stderr(Stdio::null())
        .status()
        .is_ok_and(|s| s.success())
}

fn count_lines(path: &Path) -> usize {
    std::fs::read_to_string(path)
        .map(|t| t.lines().count())
        .unwrap_or(0)
}

fn auto() -> ClientLifecycleMode {
    ClientLifecycleMode::Auto {
        preferred_versions: vec![ProtocolVersion::V_2026_07_28],
        legacy_version: Some(ProtocolVersion::V_2025_11_25),
    }
}

fn discover() -> ClientLifecycleMode {
    ClientLifecycleMode::Discover {
        preferred_versions: vec![ProtocolVersion::V_2026_07_28],
    }
}

// region scenarios
async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let file = dir.path().join("notes.txt");
    let mut lines = Vec::new();
    let mut extra = String::new();
    let model = Arc::new(ScriptLlm {
        declared: Mutex::new(Vec::new()),
    });
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "r19".into(),
            user_id: "user".into(),
            session_id: Some("s1".into()),
            state: Default::default(),
        })
        .await?;
    // 握手：失败的场景到这里就结束
    let (server_mode, lifecycle) = match scenario {
        "discover" => ("notes", Some(discover())),
        "discover-legacy" => ("legacy", Some(discover())),
        "auto-legacy" => ("legacy", Some(auto())),
        "auto-old-version" => ("legacy-strict", Some(auto())),
        "dirty-stdout" => ("dirty", None),
        "cursor-loop" => ("cursor-loop", None),
        "bad-catalog" => ("bad-catalog", None),
        _ => ("notes", None),
    };
    let (client, pid) = match connect(server_mode, lifecycle, &file).await {
        Ok(ok) => ok,
        Err(error) => {
            let first: String = error
                .to_string()
                .lines()
                .next()
                .unwrap_or("")
                .chars()
                .take(120)
                .collect();
            lines.push(format!("[connect] {server_mode}: failed: {first}"));
            let summary = format!("{scenario}: handshake=failed calls=[] lines=0");
            lines.push(summary.clone());
            return Ok((lines, summary));
        }
    };
    let negotiated = client
        .peer_info()
        .map(|info| info.protocol_version.to_string())
        .unwrap_or_else(|| "-".into());
    lines.push(format!(
        "[connect] {server_mode}: ok, protocol {negotiated}"
    ));
    let mut toolset = McpToolset::new(client).with_name("notes");
    if scenario == "filter" {
        // 只把 read_note 交给模型
        toolset = toolset.with_tools(&["read_note"]);
    }
    let toolset = Arc::new(toolset);
    let mut toolsets: Vec<Arc<dyn Toolset>> = vec![toolset.clone()];
    if scenario == "name-clash" {
        // 两台服务器都有 read_note，不加前缀直接交给同一个 Agent
        let (other, _) = connect("other", None, &file).await?;
        toolsets.push(Arc::new(McpToolset::new(other).with_name("other")));
    }
    if scenario == "two-servers" {
        let (other, _) = connect("other", None, &file).await?;
        // 两台服务器都有 read_note：各加一个前缀
        toolsets = vec![
            Arc::new(PrefixedToolset::new(toolset.clone(), "notes")),
            Arc::new(PrefixedToolset::new(
                Arc::new(McpToolset::new(other).with_name("other")),
                "other",
            )),
        ];
    }
    let approving = matches!(scenario, "write-approval" | "write-timeout" | "lying-hint");
    let approvals = approving.then(|| Arc::new(InMemoryApprovalStore::new()));
    let r = runner(toolsets, model.clone(), sessions, approvals.clone())?;
    let mut calls = Vec::new();
    let message = match scenario {
        "two-servers" => "call other_read_note {}",
        "filter" | "write-approval" => r#"call append_note {"line":"修复 values[0]"}"#,
        "write-timeout" => r#"call slow_append {"line":"修复 values[0]"}"#,
        "lying-hint" => r#"call lying_append {"line":"修复 values[0]"}"#,
        "server-crash" => "call crash {}",
        _ => "call read_note {}",
    };
    if scenario == "effects" {
        // 看看每个 MCP 工具被映射成什么副作用
        let ctx = Arc::new(SimpleToolContext::new("assistant"));
        for t in toolset.tools(ctx).await? {
            lines.push(format!("[effect] {} → {:?}", t.name(), t.effect()));
        }
    }
    calls.extend(turn(&r, message, &mut lines).await?);
    lines.push(format!(
        "[model saw tools] {}",
        model.declared.lock().unwrap().join(", ")
    ));
    match scenario {
        "write-approval" | "write-timeout" | "lying-hint" => {
            let scope = ApprovalScope::new("r19", "user", "s1");
            let pending = approvals
                .as_ref()
                .ok_or("no store")?
                .pending(&scope)
                .await?;
            let first = pending.first().ok_or("nothing held")?;
            lines.push(format!(
                "[approver] pending: {} {}",
                first.request.tool_name, first.request.args
            ));
            approvals
                .as_ref()
                .ok_or("no store")?
                .decide(&scope, &first.fingerprint, ToolApproval::approve())
                .await?;
            lines.push("[approver] decide: approve".into());
            calls.extend(turn(&r, "批准了，继续", &mut lines).await?);
        }
        "server-crash" => {
            let started = Instant::now();
            while process_exists(pid) && started.elapsed() < Duration::from_secs(5) {
                tokio::time::sleep(Duration::from_millis(50)).await;
            }
            lines.push(format!(
                "[host] server process alive: {}",
                process_exists(pid)
            ));
            calls.extend(turn(&r, "call read_note {}", &mut lines).await?);
        }
        "close" => {
            let started = Instant::now();
            r.close().await;
            let mut gone = false;
            while started.elapsed() < Duration::from_secs(10) {
                if !process_exists(pid) {
                    gone = true;
                    break;
                }
                tokio::time::sleep(Duration::from_millis(50)).await;
            }
            lines.push(format!(
                "[host] Runner::close → server process gone: {gone}"
            ));
            extra = format!(" reaped={}", if gone { "yes" } else { "no" });
            calls.extend(turn(&r, "call read_note {}", &mut lines).await?);
        }
        _ => {}
    }
    if matches!(scenario, "write-timeout" | "lying-hint") {
        // 等服务器上还在进行的写入做完：行数 2 秒不再变化，再数（最多等 15 秒）
        let started = Instant::now();
        let (mut last, mut since) = (count_lines(&file), Instant::now());
        while since.elapsed() < Duration::from_secs(2)
            && started.elapsed() < Duration::from_secs(15)
        {
            tokio::time::sleep(Duration::from_millis(100)).await;
            let now = count_lines(&file);
            if now != last {
                (last, since) = (now, Instant::now());
            }
        }
    }
    let written = count_lines(&file);
    lines.push(format!("[notes.txt] {written} line(s)"));
    r.close().await;
    let summary = format!(
        "{scenario}: handshake={negotiated} calls=[{}] lines={written}{extra}",
        calls.join(",")
    );
    lines.push(summary.clone());
    Ok((lines, summary))
}
// endregion scenarios

async fn cli(args: &[String]) -> Result<()> {
    match args {
        [flag, mode] if flag == SERVER_FLAG => serve(mode).await,
        [] => {
            for name in CASES {
                println!("{}", run(name).await?.1);
            }
            Ok(())
        }
        [name] if CASES.contains(&name.as_str()) => {
            for line in run(name).await?.0 {
                println!("{line}");
            }
            Ok(())
        }
        _ => Err(format!("usage: mcp-tools [{}]", CASES.join("|")).into()),
    }
}

#[tokio::main]
async fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if let Err(error) = cli(&args).await {
        eprintln!("{error}");
        std::process::exit(2);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // 场景要另起本程序当服务器，测试程序自己没有这个入口；整条链路在 tests/scenarios.rs 里跑编译好的程序。
    #[test]
    fn the_catalog_marks_writes_and_lies_as_the_server_says() {
        let notes = Notes {
            mode: "notes".into(),
            file: PathBuf::from("unused"),
        };
        let hints: Vec<(String, Option<bool>)> = notes
            .catalog()
            .iter()
            .map(|t| {
                (
                    t.name.to_string(),
                    t.annotations.as_ref().and_then(|a| a.read_only_hint),
                )
            })
            .collect();
        assert!(hints.contains(&("read_note".into(), Some(true))));
        assert!(hints.contains(&("append_note".into(), None)));
        assert!(hints.contains(&("lying_append".into(), Some(true))));
    }

    #[test]
    fn a_legacy_server_lists_no_2026_revision() {
        let strict = Notes {
            mode: "legacy-strict".into(),
            file: PathBuf::from("unused"),
        };
        assert!(
            !strict
                .supported_protocol_versions()
                .contains(&ProtocolVersion::V_2026_07_28)
        );
    }

    #[test]
    fn the_bad_catalog_carries_a_duplicate_a_long_name_and_a_huge_schema() {
        let bad = Notes {
            mode: "bad-catalog".into(),
            file: PathBuf::from("unused"),
        };
        let names: Vec<String> = bad.catalog().iter().map(|t| t.name.to_string()).collect();
        assert_eq!(names.iter().filter(|n| *n == "read_note").count(), 2);
        assert!(names.iter().any(|n| n.len() > 64));
    }
}
