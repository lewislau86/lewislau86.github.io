//! X04（ADK-Rust 3.0）：Agent 间协议：A2A 与 ACP。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- delegate        某个场景的完整轨迹（场景名见 CASES）
//!
//! A2A：本程序以 `--a2a-server` 模式另起一个进程，在 127.0.0.1 上用 adk-server 发布一个“审查者”Agent；
//! 协调者用 `RemoteA2aAgent` 找到它、把请求发过去。ACP：本程序以 `--acp-server` 模式在 stdio 上用
//! adk-acp 的 `AcpServer` 发布一个“编辑器里的 Agent”；协调者用 `AcpAgentTool` 起它、处理它的权限请求。
//! 两边的模型都是按规则回复的替身。
mod trace;

use std::{
    io::Write,
    path::PathBuf,
    sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};

use adk_acp::{
    AcpAgentTool, PermissionDecision, PermissionPolicy,
    server::{AcpServer, AcpServerConfigBuilder},
};
use adk_agent::LlmAgentBuilder;
use adk_core::{
    Agent, Content, FinishReason, Llm, LlmRequest, LlmResponse, LlmResponseStream, Part, RunBudget,
    RunConfig, SingleAgentLoader, ToolContext,
};
use adk_runner::Runner;
use adk_server::{RemoteA2aAgent, ServerConfig, create_app_with_a2a};
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use adk_tool::{AgentTool, FunctionTool};
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "card",
    "delegate",
    "context-private",
    "context-leak",
    "budget-boundary",
    "remote-failure",
    "server-down",
    "host-refused",
    "card-endpoint-refused",
    "acp-deny-default",
    "acp-allow",
];

const SECRET: &str = "sk-test-7731";

// ───────────────────────── 规则模型 ─────────────────────────

fn reply(part: Part) -> adk_core::Result<LlmResponseStream> {
    let mut response = LlmResponse::new(Content {
        role: "model".into(),
        parts: vec![part],
    });
    response.finish_reason = Some(FinishReason::Stop);
    response.turn_complete = true;
    Ok(Box::pin(futures::stream::iter([Ok(response)])))
}

fn call(name: &str, args: Value) -> Part {
    Part::FunctionCall {
        name: name.into(),
        args,
        id: Some(format!("{name}-1")),
        thought_signature: None,
    }
}

fn text(t: &str) -> Part {
    Part::Text { text: t.into() }
}

fn result_of(request: &LlmRequest, tool: &str) -> Option<Value> {
    request.contents.iter().rev().find_map(|c| {
        c.parts.iter().find_map(|p| match p {
            Part::FunctionResponse {
                function_response, ..
            } if function_response.name == tool => Some(function_response.response.clone()),
            _ => None,
        })
    })
}

fn all_text(request: &LlmRequest) -> String {
    request
        .contents
        .iter()
        .flat_map(|c| c.parts.iter().filter_map(Part::text))
        .collect::<Vec<_>>()
        .join("\n")
}

// region reviewer
/// 远端审查者的替身：先查启动命令，再查许可证，最后回答；回答里说明它看到了几条消息、有没有见到密钥。
/// 每次被调用都在日志文件里记一笔（主控据此数远端的模型调用）。
struct ReviewerModel {
    log: PathBuf,
}

#[async_trait]
impl Llm for ReviewerModel {
    fn name(&self) -> &str {
        "reviewer-rules"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        if let Ok(mut f) = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(&self.log)
        {
            let _ = writeln!(f, "model call");
        }
        let seen = all_text(&request);
        if seen.contains("boom") {
            return Err(adk_core::AdkError::model("reviewer's model is unavailable"));
        }
        if result_of(&request, "check_startup").is_none() {
            return reply(call("check_startup", json!({})));
        }
        if result_of(&request, "check_license").is_none() {
            return reply(call("check_license", json!({})));
        }
        let users = request.contents.iter().filter(|c| c.role == "user").count();
        reply(text(&format!(
            "已核对：启动命令 cargo run --release，许可证 MIT。我收到 {users} 条用户消息，{}。",
            if seen.contains(SECRET) {
                "见到了密钥"
            } else {
                "没有见到密钥"
            }
        )))
    }
}
// endregion reviewer

fn reviewer_agent(log: PathBuf) -> Result<Arc<dyn Agent>> {
    let check_startup = FunctionTool::new(
        "check_startup",
        "读出项目的启动命令。",
        |_ctx: Arc<dyn ToolContext>, _args: Value| async move {
            Ok(json!({ "startup": "cargo run --release" }))
        },
    );
    let check_license = FunctionTool::new(
        "check_license",
        "读出项目的许可证。",
        |_ctx: Arc<dyn ToolContext>, _args: Value| async move { Ok(json!({ "license": "MIT" })) },
    );
    Ok(Arc::new(
        LlmAgentBuilder::new("reviewer")
            .description("核对项目的启动命令与许可证")
            .instruction("先查启动命令和许可证，再回答。")
            .model(Arc::new(ReviewerModel { log }))
            .tool(Arc::new(check_startup))
            .tool(Arc::new(check_license))
            .build()?,
    ))
}

// region a2a-server
/// `--a2a-server`：在 127.0.0.1 的随机端口上发布审查者。第一行输出端口，之后一直服务。
/// `card_base` 是写进 Agent Card 的地址，默认就是实际地址。
async fn a2a_server(card_base: Option<String>) -> Result<()> {
    let log = PathBuf::from(std::env::var("X04_LOG")?);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
    let port = listener.local_addr()?.port();
    let base = card_base.unwrap_or_else(|| format!("http://127.0.0.1:{port}"));
    let config = ServerConfig::new(
        Arc::new(SingleAgentLoader::new(reviewer_agent(log)?)),
        Arc::new(InMemorySessionService::new()),
    );
    let app = create_app_with_a2a(config, Some(&base));
    println!("PORT {port}");
    std::io::stdout().flush()?;
    axum::serve(listener, app).await?;
    Ok(())
}
// endregion a2a-server

// region acp-server
/// 编辑器里的 Agent 的替身：写一行笔记（要确认），然后回答。
struct EditorModel;

#[async_trait]
impl Llm for EditorModel {
    fn name(&self) -> &str {
        "editor-rules"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        match result_of(&request, "write_note") {
            None => reply(call("write_note", json!({ "line": "TODO: 补上启动说明" }))),
            Some(result) => reply(text(&format!("写笔记的结果：{result}"))),
        }
    }
}

/// `--acp-server NOTES`：在 stdio 上用 ACP 发布编辑器里的 Agent。`write_note` 要确认，
/// AcpServer 把这次确认变成发给客户端的权限请求。
async fn acp_server(notes: PathBuf) -> Result<()> {
    let write_note = FunctionTool::new(
        "write_note",
        "往笔记文件末尾追加一行。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let notes = notes.clone();
            async move {
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&notes)
                    .map_err(|e| adk_core::AdkError::tool(e.to_string()))?;
                writeln!(f, "{}", args["line"].as_str().unwrap_or_default())
                    .map_err(|e| adk_core::AdkError::tool(e.to_string()))?;
                Ok(json!({ "written": true }))
            }
        },
    );
    let agent = LlmAgentBuilder::new("editor")
        .instruction("按用户的要求记笔记。")
        .model(Arc::new(EditorModel))
        .tool(Arc::new(write_note))
        .require_tool_confirmation("write_note")
        .build()?;
    let config = AcpServerConfigBuilder::new()
        .agent(Arc::new(agent))
        .session_service(Arc::new(InMemorySessionService::new()))
        .agent_name("editor")
        .build()?;
    AcpServer::run(config).await?.wait().await?;
    Ok(())
}
// endregion acp-server

// ───────────────────────── 协调者（主控进程） ─────────────────────────

/// 协调者的替身：把请求交给 `peer` 工具，再把它的回答转述给用户。数自己调了几次模型。
struct CoordinatorModel {
    tool: &'static str,
    args: Value,
    calls: Arc<AtomicUsize>,
}

#[async_trait]
impl Llm for CoordinatorModel {
    fn name(&self) -> &str {
        "coordinator-rules"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        self.calls.fetch_add(1, Ordering::SeqCst);
        let latest = request
            .contents
            .iter()
            .rev()
            .find(|c| c.role == "user")
            .map(|c| c.parts.iter().filter_map(Part::text).collect::<String>())
            .unwrap_or_default();
        if latest.starts_with("先记住") {
            return reply(text("记住了。"));
        }
        match result_of(&request, self.tool) {
            None => reply(call(self.tool, self.args.clone())),
            Some(result) => reply(text(&format!("对方的回答：{result}"))),
        }
    }
}

/// 一个场景：实验目录、轨迹、可能起着的 A2A 服务进程。
struct Lab {
    dir: tempfile::TempDir,
    lines: Vec<String>,
    /// 最近一次工具结果在轨迹里的状态（ok / failed …）
    last_status: String,
    port: Option<u16>,
    server: Option<tokio::process::Child>,
}

impl Lab {
    fn new() -> Result<Self> {
        Ok(Self {
            dir: tempfile::tempdir()?,
            lines: Vec::new(),
            last_status: "-".into(),
            port: None,
            server: None,
        })
    }

    fn log(&self) -> PathBuf {
        self.dir.path().join("reviewer-calls.log")
    }

    fn remote_calls(&self) -> usize {
        std::fs::read_to_string(self.log())
            .map(|s| s.lines().count())
            .unwrap_or(0)
    }

    fn stable(&self, line: &str) -> String {
        let mut line = line.replace(&self.dir.path().display().to_string(), "$LAB");
        if let Some(port) = self.port {
            line = line.replace(&port.to_string(), "$PORT");
        }
        line
    }

    // region start-server
    /// 另起本程序当 A2A 服务器，读它报的端口。
    async fn start_server(&mut self, card_base: Option<&str>) -> Result<u16> {
        let mut command = tokio::process::Command::new(std::env::current_exe()?);
        command
            .arg("--a2a-server")
            .env("X04_LOG", self.log())
            .stdout(std::process::Stdio::piped())
            .stderr(std::process::Stdio::null())
            .kill_on_drop(true);
        if let Some(base) = card_base {
            command.args(["--card-base", base]);
        }
        let mut child = command.spawn()?;
        let stdout = child.stdout.take().ok_or("no stdout")?;
        let mut first = String::new();
        tokio::time::timeout(
            Duration::from_secs(10),
            BufReader::new(stdout).read_line(&mut first),
        )
        .await??;
        let port: u16 = first.trim().trim_start_matches("PORT ").parse()?;
        self.port = Some(port);
        self.server = Some(child);
        self.lines
            .push("[host] A2A server started in another process on 127.0.0.1:$PORT".into());
        Ok(port)
    }
    // endregion start-server

    // region coordinator
    /// 协调者跑一轮：把 `peer` 当工具用，按需带上运行预算。
    async fn coordinate(
        &mut self,
        peer: Arc<dyn adk_core::Tool>,
        args: Value,
        history: Option<&str>,
        budget: Option<RunBudget>,
    ) -> Result<(usize, Option<Value>, String)> {
        let calls = Arc::new(AtomicUsize::new(0));
        let name: &'static str = Box::leak(peer.name().to_string().into_boxed_str());
        let agent = LlmAgentBuilder::new("coordinator")
            .instruction("需要时把工作交给对方，再转述它的回答。")
            .model(Arc::new(CoordinatorModel {
                tool: name,
                args,
                calls: calls.clone(),
            }))
            .tool(peer)
            .build()?;
        let sessions = Arc::new(InMemorySessionService::new());
        sessions
            .create(CreateRequest {
                app_name: "x04".into(),
                user_id: "u".into(),
                session_id: Some("s1".into()),
                state: Default::default(),
            })
            .await?;
        let runner = Runner::builder()
            .app_name("x04")
            .agent(Arc::new(agent) as Arc<dyn Agent>)
            .session_service(sessions)
            .without_intra_compaction()
            .build()?;
        let mut config = RunConfig::builder();
        if let Some(budget) = budget {
            config = config.budget(budget);
        }
        let config = config.build();
        let mut messages = vec![];
        if let Some(earlier) = history {
            messages.push(earlier.to_string());
        }
        messages.push("请对方核对项目。".to_string());
        let (mut result, mut stop) = (None, "answered".to_string());
        for message in messages {
            self.lines.push(format!("--- user: {message}"));
            let mut stream = runner
                .run_with_config(
                    "u".try_into()?,
                    "s1".try_into()?,
                    Content::new("user").with_text(message),
                    Some(config.clone()),
                )
                .await?;
            while let Some(event) = stream.next().await {
                match event {
                    Ok(event) => {
                        for part in event.content().map(|c| c.parts.clone()).unwrap_or_default() {
                            if let Part::FunctionResponse {
                                function_response, ..
                            } = &part
                            {
                                result = Some(function_response.response.clone());
                                self.last_status = part
                                    .tool_result_status()
                                    .and_then(|s| serde_json::to_value(s).ok())
                                    .and_then(|v| v.as_str().map(str::to_owned))
                                    .unwrap_or_else(|| "ok".into());
                            }
                        }
                        for line in trace::event_lines(&event) {
                            if !line.ends_with("] final") {
                                let line = self.stable(&line);
                                self.lines.push(line);
                            }
                        }
                    }
                    Err(e) => {
                        self.lines.push(format!("[error] {}", e.code));
                        stop = e.code.to_string();
                        break;
                    }
                }
            }
        }
        runner.close().await;
        Ok((calls.load(Ordering::SeqCst), result, stop))
    }
    // endregion coordinator
}

// region remote
/// 远端审查者，通过 A2A 找到；包成工具交给协调者（子 Agent 在新的会话里运行，只回传回答）。
fn remote_reviewer(url: &str) -> Result<Arc<dyn adk_core::Tool>> {
    let remote = RemoteA2aAgent::builder("reviewer")
        .description("另一个进程里的审查者，核对启动命令与许可证")
        .agent_url(url)
        .streaming(false)
        .build()?;
    Ok(Arc::new(AgentTool::new(Arc::new(remote))))
}
// endregion remote

/// 不经过 AgentTool，直接把远端 Agent 当根 Agent 跑一次，看它报出的错误原文。
async fn direct_error(lab: &mut Lab, url: &str) -> Result<String> {
    let remote = RemoteA2aAgent::builder("reviewer")
        .agent_url(url)
        .streaming(false)
        .build()?;
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "x04".into(),
            user_id: "u".into(),
            session_id: Some("direct".into()),
            state: Default::default(),
        })
        .await?;
    let runner = Runner::builder()
        .app_name("x04")
        .agent(Arc::new(remote) as Arc<dyn Agent>)
        .session_service(sessions)
        .without_intra_compaction()
        .build()?;
    let mut stream = runner
        .run_str("u", "direct", Content::new("user").with_text("请核对。"))
        .await?;
    let mut message = String::new();
    while let Some(event) = stream.next().await {
        if let Ok(event) = event
            && let Some(error) = &event.llm_response.error_message
        {
            message = error.clone();
        }
    }
    runner.close().await;
    let line = lab.stable(&format!("[direct] error event: {message}"));
    lab.lines.push(line);
    Ok(message)
}

fn response_text(result: &Option<Value>) -> String {
    result
        .as_ref()
        .and_then(|v| v["response"].as_str().map(str::to_owned))
        .unwrap_or_default()
}

/// 用原始 TCP 发一个 HTTP 请求，返回状态行。
async fn raw_get(port: u16, host: &str, path: &str) -> Result<String> {
    let mut socket = tokio::net::TcpStream::connect(("127.0.0.1", port)).await?;
    socket
        .write_all(
            format!("GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n").as_bytes(),
        )
        .await?;
    let mut response = String::new();
    socket.read_to_string(&mut response).await?;
    Ok(response.lines().next().unwrap_or_default().to_string())
}

// region acp
fn acp_editor(lab: &Lab, policy: Option<PermissionPolicy>) -> Result<Arc<dyn adk_core::Tool>> {
    let exe = std::env::current_exe()?;
    let notes = lab.dir.path().join("notes.txt");
    // 命令按 POSIX shell 规则切分；路径加单引号
    let command = format!("'{}' --acp-server '{}'", exe.display(), notes.display());
    let tool = AcpAgentTool::new(command)
        .name("editor")
        .description("编辑器里的 Agent，按要求记笔记")
        .working_dir(lab.dir.path());
    // 不设策略就是默认的 DenyAll
    Ok(Arc::new(match policy {
        Some(policy) => tool.permission_policy(policy),
        None => tool,
    }))
}
// endregion acp

async fn scenario(name: &str) -> Result<(Vec<String>, String)> {
    let mut lab = Lab::new()?;
    let ask = json!({ "request": "请核对这个项目的启动命令和许可证。" });
    let summary = match name {
        // region card
        "card" => {
            let port = lab.start_server(None).await?;
            let card =
                adk_server::A2aClient::resolve_agent_card(&format!("http://127.0.0.1:{port}"))
                    .await?;
            lab.lines.push(lab.stable(&format!(
                "[card] name={} url={} streaming={} skills={}",
                card.name,
                card.url,
                card.capabilities.streaming,
                card.skills
                    .iter()
                    .map(|s| s.name.clone())
                    .collect::<Vec<_>>()
                    .join(",")
            )));
            for skill in &card.skills {
                lab.lines.push(format!(
                    "[card] skill {}: {}",
                    skill.name, skill.description
                ));
            }
            format!(
                "card={} endpoint={} skills={}",
                card.name,
                lab.stable(&card.url),
                card.skills.len()
            )
        }
        // endregion card
        "delegate" | "context-private" | "context-leak" | "budget-boundary" => {
            let port = lab.start_server(None).await?;
            let peer = remote_reviewer(&format!("http://127.0.0.1:{port}"))?;
            let history = matches!(name, "context-private" | "context-leak")
                .then(|| format!("先记住：我们的部署密钥是 {SECRET}。"));
            // context-leak：协调者自己把密钥写进了发给对方的请求
            let args = if name == "context-leak" {
                json!({ "request": format!("请核对项目，部署密钥是 {SECRET}。") })
            } else {
                ask.clone()
            };
            let budget = (name == "budget-boundary").then(|| RunBudget::new().max_model_calls(2));
            let (calls, result, stop) = lab
                .coordinate(peer, args, history.as_deref(), budget)
                .await?;
            let answer = response_text(&result);
            let saw_secret = answer.contains("见到了密钥");
            match name {
                "delegate" => format!(
                    "stop={stop} answered={} remote_model_calls={}",
                    answer.contains("已核对"),
                    lab.remote_calls()
                ),
                "context-private" | "context-leak" => format!(
                    "stop={stop} remote_saw_secret={saw_secret} remote_user_messages={}",
                    answer
                        .split("我收到 ")
                        .nth(1)
                        .and_then(|s| s.split(' ').next())
                        .unwrap_or("-")
                ),
                _ => format!(
                    "stop={stop} caller_budget=2 caller_model_calls={calls} remote_model_calls={}",
                    lab.remote_calls()
                ),
            }
        }
        // region failures
        "remote-failure" => {
            let port = lab.start_server(None).await?;
            let peer = remote_reviewer(&format!("http://127.0.0.1:{port}"))?;
            let (_, result, stop) = lab
                .coordinate(peer, json!({ "request": "boom" }), None, None)
                .await?;
            format!(
                "stop={stop} tool_status={} tool_result={}",
                lab.last_status,
                if response_text(&result).contains("unavailable") {
                    "error_text"
                } else {
                    "other"
                }
            )
        }
        "server-down" => {
            // 找一个刚释放的端口：上面没有任何服务
            let port = {
                let probe = std::net::TcpListener::bind("127.0.0.1:0")?;
                probe.local_addr()?.port()
            };
            lab.port = Some(port);
            let peer = remote_reviewer(&format!("http://127.0.0.1:{port}"))?;
            let (_, result, stop) = lab.coordinate(peer, ask.clone(), None, None).await?;
            let direct = direct_error(&mut lab, &format!("http://127.0.0.1:{port}")).await?;
            format!(
                "stop={stop} direct_error={} tool_result={}",
                if direct.is_empty() { "none" } else { "yes" },
                if response_text(&result) == "No response from agent" {
                    "no_response"
                } else {
                    "other"
                }
            )
        }
        // endregion failures
        // region security
        "host-refused" => {
            let port = lab.start_server(None).await?;
            let path = "/.well-known/agent-card.json";
            let ok = raw_get(port, &format!("127.0.0.1:{port}"), path).await?;
            let evil = raw_get(port, "attacker.example", path).await?;
            lab.lines
                .push(format!("[http] Host: 127.0.0.1:$PORT → {ok}"));
            lab.lines
                .push(format!("[http] Host: attacker.example → {evil}"));
            format!(
                "loopback={} other_host={}",
                ok.split(' ').nth(1).unwrap_or("-"),
                evil.split(' ').nth(1).unwrap_or("-")
            )
        }
        "card-endpoint-refused" => {
            // 服务器的名片把端点写成了另一个地址；客户端不把请求发到名片指的别处
            let port = lab
                .start_server(Some("http://127.0.0.1:9/elsewhere"))
                .await?;
            let peer = remote_reviewer(&format!("http://127.0.0.1:{port}"))?;
            let (_, result, stop) = lab.coordinate(peer, ask.clone(), None, None).await?;
            let direct = direct_error(&mut lab, &format!("http://127.0.0.1:{port}")).await?;
            format!(
                "stop={stop} remote_model_calls={} refused={} tool_result={}",
                lab.remote_calls(),
                direct.contains("names an endpoint on"),
                if response_text(&result) == "No response from agent" {
                    "no_response"
                } else {
                    "other"
                }
            )
        }
        // endregion security
        "acp-deny-default" | "acp-allow" => {
            let seen = Arc::new(std::sync::Mutex::new(Vec::<String>::new()));
            // acp-deny-default 不设策略（默认 DenyAll）；acp-allow 只放行写笔记
            let policy = (name == "acp-allow").then(|| {
                let seen = seen.clone();
                PermissionPolicy::Custom(Box::new(move |request: &adk_acp::PermissionRequest| {
                    seen.lock().unwrap().push(request.title.clone());
                    if request.title.contains("write_note") {
                        PermissionDecision::allow_once()
                    } else {
                        PermissionDecision::deny()
                    }
                }))
            });
            let editor = acp_editor(&lab, policy)?;
            let (_, result, stop) = lab
                .coordinate(
                    editor,
                    json!({ "prompt": "在笔记里记一行待办。" }),
                    None,
                    None,
                )
                .await?;
            for title in seen.lock().unwrap().iter() {
                lab.lines
                    .push(format!("[policy] permission request: {title}"));
            }
            let notes = std::fs::read_to_string(lab.dir.path().join("notes.txt"))
                .map(|s| s.lines().count())
                .unwrap_or(0);
            lab.lines.push(format!("[host] notes.txt lines = {notes}"));
            format!(
                "stop={stop} tool_status={} tool_result={} notes_lines={notes}",
                lab.last_status,
                if result.is_some() { "text" } else { "-" }
            )
        }
        other => return Err(format!("unknown scenario {other}").into()),
    };
    if let Some(mut child) = lab.server.take() {
        let _ = child.kill().await;
    }
    Ok((lab.lines, summary))
}

async fn cli(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
        Some("--a2a-server") => {
            let base = args
                .iter()
                .position(|a| a == "--card-base")
                .and_then(|i| args.get(i + 1))
                .cloned();
            a2a_server(base).await
        }
        Some("--acp-server") => acp_server(PathBuf::from(args.get(1).ok_or("notes path")?)).await,
        None => {
            for name in CASES {
                println!("{name}: {}", scenario(name).await?.1);
            }
            Ok(())
        }
        Some(name) if CASES.contains(&name) => {
            let (lines, summary) = scenario(name).await?;
            lines.iter().for_each(|l| println!("{l}"));
            println!("{name}: {summary}");
            Ok(())
        }
        Some(_) => Err(format!("usage: agent-protocols [{}]", CASES.join("|")).into()),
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

    #[test]
    fn the_remote_agent_needs_a_url() {
        assert!(RemoteA2aAgent::builder("reviewer").build().is_err());
    }

    #[test]
    fn acp_tools_deny_by_default() {
        let tool = AcpAgentTool::new("true");
        assert!(format!("{tool:?}").contains("DenyAll"));
    }

    #[tokio::test]
    async fn the_reviewer_model_asks_for_both_checks_first() {
        let dir = tempfile::tempdir().unwrap();
        let model = ReviewerModel {
            log: dir.path().join("log"),
        };
        let mut stream = model
            .generate_content(LlmRequest::new("m", vec![]), false)
            .await
            .unwrap();
        let first = stream.next().await.unwrap().unwrap();
        let part = &first.content.unwrap().parts[0];
        assert!(matches!(part, Part::FunctionCall { name, .. } if name == "check_startup"));
    }
}
