//! R11（ADK-Rust 3.0）：错误分类与恢复。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- transient       某个场景的完整轨迹（场景名见 CASES）
//!
//! 工作区助手要读 README.md，再往 events.log 追加一条记录。工具按场景注入故障：
//! 暂时不可用、限流、文件不存在、卡住超时……看 ADK-Rust 的 `LlmAgent` 怎样按错误分类和
//! 工具的副作用决定重试、怎样在超时后报告“结果未知”，熔断和运行预算怎样让重试停下，
//! 以及模型本身失败（不可用、拒答、空回答）时运行怎样结束。
//! 模型是按规则回复的替身；程序使用暂停的 Tokio 时钟，退避和超时不消耗真实时间。
mod trace;

use std::{
    fs,
    path::PathBuf,
    sync::{Arc, Mutex},
    time::Duration,
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    AdkError, Content, DeclarativePolicy, ErrorCategory, ErrorComponent, FinishReason, Llm,
    LlmRequest, LlmResponse, LlmResponseStream, Part, RetryBudget, RetryHint, RunBudget, RunConfig,
    StreamingMode, ToolContext, ToolEffect,
};
use adk_model::FallbackLlm;
use adk_runner::Runner;
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "normal",
    "transient",
    "attempt-limit",
    "missing-file",
    "retry-after",
    "timeout-retry",
    "non-idempotent",
    "timeout-unknown",
    "circuit-breaker",
    "budget",
    "model-unavailable",
    "model-fallback",
    "refusal",
    "empty-answer",
];

// region faults
/// 一次工具执行的结果：成功，或者某一类失败，或者卡住（超过工具超时）。
#[derive(Clone, Copy, Debug)]
enum Fault {
    Ok,
    Unavailable,
    RateLimited { retry_after_ms: u64 },
    NotFound,
    Hang,
}

fn fault_error(fault: Fault, tool: &str) -> AdkError {
    match fault {
        Fault::Unavailable => AdkError::new(
            ErrorComponent::Tool,
            ErrorCategory::Unavailable,
            "tool.unavailable",
            format!("{tool}: 存储暂时不可用"),
        ),
        Fault::RateLimited { retry_after_ms } => AdkError::new(
            ErrorComponent::Tool,
            ErrorCategory::RateLimited,
            "tool.rate_limited",
            format!("{tool}: 请求太频繁"),
        )
        .with_retry(
            RetryHint {
                should_retry: true,
                ..Default::default()
            }
            .with_retry_after(Duration::from_millis(retry_after_ms)),
        ),
        _ => AdkError::new(
            ErrorComponent::Tool,
            ErrorCategory::NotFound,
            "tool.file_not_found",
            format!("{tool}: 没有这个文件"),
        ),
    }
}

/// 按场景给出第 n 次（从 0 起）执行 read_file / append_log 的结果。
fn plan(scenario: &str, tool: &str, n: usize) -> Fault {
    use Fault::*;
    match (scenario, tool) {
        ("transient", "read_file") if n < 2 => Unavailable,
        ("attempt-limit", "read_file") => Unavailable,
        ("missing-file" | "circuit-breaker", "read_file") => NotFound,
        ("retry-after", "read_file") if n == 0 => RateLimited {
            retry_after_ms: 5_000,
        },
        ("timeout-retry", "read_file") if n == 0 => Hang,
        ("budget", "read_file") if n == 0 => Unavailable,
        ("non-idempotent", "append_log") => Unavailable,
        ("timeout-unknown", "append_log") => Hang,
        _ => Ok,
    }
}
// endregion faults

// region tools
/// 每次真正执行工具时记一笔：哪个工具、第几次、在暂停时钟上的第几毫秒开始。
#[derive(Default)]
struct Log {
    executions: Vec<(String, u128)>,
}

struct Lab {
    scenario: String,
    root: PathBuf,
    log: Mutex<Log>,
    clock: tokio::time::Instant,
}

impl Lab {
    /// 记下这次执行，返回它是这个工具的第几次执行。
    fn begin(&self, tool: &str) -> usize {
        let mut log = self.log.lock().unwrap();
        let n = log.executions.iter().filter(|(t, _)| t == tool).count();
        log.executions
            .push((tool.to_owned(), self.clock.elapsed().as_millis()));
        n
    }
}

/// read_file：只读，可以安全地重试。
fn read_file(lab: Arc<Lab>) -> FunctionTool {
    FunctionTool::new(
        "read_file",
        "读取工作区里的一个文件：path 是相对路径。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let lab = lab.clone();
            async move {
                let n = lab.begin("read_file");
                match plan(&lab.scenario, "read_file", n) {
                    Fault::Ok => {
                        let path = args["path"].as_str().unwrap_or("");
                        let text = fs::read_to_string(lab.root.join(path)).map_err(|e| {
                            AdkError::new(
                                ErrorComponent::Tool,
                                ErrorCategory::NotFound,
                                "tool.file_not_found",
                                e.to_string(),
                            )
                        })?;
                        Ok(json!({ "path": path, "content": text }))
                    }
                    Fault::Hang => {
                        // 卡住：远远超过工具超时
                        tokio::time::sleep(Duration::from_secs(60)).await;
                        Ok(json!({ "late": true }))
                    }
                    fault => Err(fault_error(fault, "read_file")),
                }
            }
        },
    )
    .with_effect(ToolEffect::ReadOnly)
}

/// append_log：追加一行，再做一次会重复写入，所以声明为非幂等。
/// Hang 的情形先真的写进文件，再卡住——效果已经发生，调用方却拿不到结果。
fn append_log(lab: Arc<Lab>) -> FunctionTool {
    FunctionTool::new(
        "append_log",
        "往 events.log 追加一行：line 是内容。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let lab = lab.clone();
            async move {
                let n = lab.begin("append_log");
                let fault = plan(&lab.scenario, "append_log", n);
                if matches!(fault, Fault::Ok | Fault::Hang) {
                    let mut text =
                        fs::read_to_string(lab.root.join("events.log")).unwrap_or_default();
                    text.push_str(args["line"].as_str().unwrap_or(""));
                    text.push('\n');
                    fs::write(lab.root.join("events.log"), text).map_err(|e| {
                        AdkError::new(
                            ErrorComponent::Tool,
                            ErrorCategory::Unavailable,
                            "tool.write_failed",
                            e.to_string(),
                        )
                    })?;
                }
                match fault {
                    Fault::Ok => Ok(json!({ "appended": true })),
                    Fault::Hang => {
                        tokio::time::sleep(Duration::from_secs(60)).await;
                        Ok(json!({ "appended": true }))
                    }
                    fault => Err(fault_error(fault, "append_log")),
                }
            }
        },
    )
    .with_effect(ToolEffect::NonIdempotent)
}
// endregion tools

// region model
/// 替身模型：先读 README.md；读到了，需要记日志的场景再追加一行；最后用一句话回答。
/// 熔断场景里，读失败就再试一次（最多三次）；模型类场景按场景失败、拒答或空回答。
struct HelperLlm {
    name: String,
    scenario: String,
    calls: Mutex<usize>,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

fn reply(part: Option<Part>, finish: FinishReason) -> adk_core::Result<LlmResponseStream> {
    let mut response = LlmResponse::new(Content {
        role: "model".into(),
        parts: part.into_iter().collect(),
    });
    response.finish_reason = Some(finish);
    response.turn_complete = true;
    Ok(Box::pin(futures::stream::iter([Ok(response)])))
}

fn call(name: &str, args: Value, id: String) -> Part {
    Part::FunctionCall {
        name: name.into(),
        args,
        id: Some(id),
        thought_signature: None,
    }
}

#[async_trait]
impl Llm for HelperLlm {
    fn name(&self) -> &str {
        &self.name
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        *self.calls.lock().unwrap() += 1;
        let primary = self.name == "primary-llm";
        match self.scenario.as_str() {
            "model-unavailable" | "model-fallback" if primary => {
                return Err(AdkError::new(
                    ErrorComponent::Model,
                    ErrorCategory::Unavailable,
                    "model.unavailable",
                    "primary-llm: 服务暂时不可用",
                ));
            }
            "refusal" => {
                return reply(
                    Some(Part::Text {
                        text: "这个请求我不能处理。".into(),
                    }),
                    FinishReason::Refusal,
                );
            }
            "empty-answer" => return reply(None, FinishReason::Stop),
            _ => {}
        }
        // 只看这一轮用户消息之后的工具结果（上一轮的结果属于上一次运行）
        let turn_start = request
            .contents
            .iter()
            .rposition(|c| c.role == "user" && !texts(c).is_empty())
            .unwrap_or(0);
        let results: Vec<(String, Value)> = request.contents[turn_start..]
            .iter()
            .flat_map(|c| c.parts.iter())
            .filter_map(|p| match p {
                Part::FunctionResponse {
                    function_response, ..
                } => Some((
                    function_response.name.clone(),
                    function_response.response.clone(),
                )),
                _ => None,
            })
            .collect();
        let reads = results.iter().filter(|(n, _)| n == "read_file").count();
        let read_ok = results
            .iter()
            .any(|(n, r)| n == "read_file" && r.get("content").is_some());
        let wants_log = matches!(self.scenario.as_str(), "non-idempotent" | "timeout-unknown");
        let logged = results.iter().any(|(n, _)| n == "append_log");
        let part = if reads == 0 || (self.scenario == "circuit-breaker" && !read_ok && reads < 3) {
            call(
                "read_file",
                json!({ "path": "README.md" }),
                format!("read-{}", reads + 1),
            )
        } else if read_ok && wants_log && !logged {
            call(
                "append_log",
                json!({ "line": "startup=cargo run" }),
                "append-1".into(),
            )
        } else {
            let last = &results
                .last()
                .map(|(_, r)| r.clone())
                .unwrap_or(Value::Null);
            Part::Text {
                text: if last["status"] == "outcome_unknown" {
                    "日志写没写进去不确定：先核对 events.log，不再追加一次。".into()
                } else if last.get("error").is_some() {
                    "没能完成，原因已记录。".into()
                } else {
                    "启动命令是 cargo run。".into()
                },
            }
        };
        reply(Some(part), FinishReason::Stop)
    }
}
// endregion model

// region agent
/// 读工具和写工具共用一个重试预算：最多再试 2 次，首次退避 100 毫秒（带随机抖动）。
/// 只有只读或幂等的工具、遇到可重试的错误或超时才会重试。工具超时 1 秒。
fn build_agent(lab: Arc<Lab>, model: Arc<dyn Llm>, breaker: bool) -> Result<adk_agent::LlmAgent> {
    let mut builder = LlmAgentBuilder::new("helper")
        .instruction("读 README.md，告诉用户启动命令；需要时往 events.log 记一行。")
        .model(model)
        .tool(Arc::new(read_file(lab.clone())))
        .tool(Arc::new(append_log(lab)))
        .default_retry_budget(RetryBudget::new(2, Duration::from_millis(100)))
        .tool_timeout(Duration::from_secs(1));
    if breaker {
        // 同一次运行里，同一个工具连续失败 2 次就短路，不再执行
        builder = builder.circuit_breaker_threshold(2);
    }
    Ok(builder.build()?)
}
// endregion agent

struct Outcome {
    lines: Vec<String>,
    results: Vec<String>,
    stop: String,
}

async fn run_once(runner: &Runner, config: RunConfig) -> Result<Outcome> {
    let task = "README 里写的启动命令是什么？";
    let mut out = Outcome {
        lines: vec![format!("--- run: {task}")],
        results: Vec::new(),
        stop: "completed".into(),
    };
    let mut stream = runner
        .run_with_config(
            "user".try_into()?,
            "s1".try_into()?,
            Content::new("user").with_text(task),
            Some(config),
        )
        .await?;
    while let Some(event) = stream.next().await {
        let event = match event {
            Ok(event) => event,
            Err(error) => {
                out.lines.push(format!("[error] {error}"));
                out.stop = format!("error:{}", error.code);
                break;
            }
        };
        out.lines.extend(trace::event_lines(&event));
        for part in event.content().iter().flat_map(|c| c.parts.iter()) {
            if let Part::FunctionResponse {
                function_response, ..
            } = part
            {
                let status = part
                    .tool_result_status()
                    .and_then(|s| serde_json::to_value(s).ok())
                    .and_then(|v| v.as_str().map(str::to_owned))
                    .unwrap_or_else(|| "ok".into());
                let code = part
                    .tool_result_error_code()
                    .map(|c| format!("({c})"))
                    .unwrap_or_default();
                out.results
                    .push(format!("{}:{status}{code}", function_response.name));
            }
        }
    }
    Ok(out)
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    fs::write(dir.path().join("README.md"), "启动命令：cargo run\n")?;
    let lab = Arc::new(Lab {
        scenario: scenario.into(),
        root: dir.path().to_path_buf(),
        log: Mutex::new(Log::default()),
        clock: tokio::time::Instant::now(),
    });
    let helper = |name: &str| {
        Arc::new(HelperLlm {
            name: name.into(),
            scenario: scenario.into(),
            calls: Mutex::new(0),
        })
    };
    let primary = helper("primary-llm");
    let backup = helper("backup-llm");
    let model: Arc<dyn Llm> = if scenario == "model-fallback" {
        Arc::new(
            FallbackLlm::builder(primary.clone())
                .fallback(backup.clone())
                .build(),
        )
    } else {
        primary.clone()
    };
    let agent = build_agent(lab.clone(), model, scenario == "circuit-breaker")?;
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "r11".into(),
            user_id: "user".into(),
            session_id: Some("s1".into()),
            state: Default::default(),
        })
        .await?;
    let runner = Runner::builder()
        .app_name("r11")
        .agent(Arc::new(agent))
        .session_service(sessions)
        .tool_policy(Arc::new(
            DeclarativePolicy::builder()
                .allow("read_file")
                .allow("append_log")
                .build(),
        ))
        .without_intra_compaction()
        .build()?;
    let mut config = RunConfig {
        streaming_mode: StreamingMode::None,
        ..RunConfig::default()
    };
    if scenario == "budget" {
        // 整次运行只许 1 次工具调用
        config.budget = Some(RunBudget::new().max_tool_calls(1));
    }
    let mut outcome = run_once(&runner, config.clone()).await?;
    let mut lines = std::mem::take(&mut outcome.lines);
    if scenario == "circuit-breaker" {
        // 熔断只在一次运行内有效：下一次运行重新计数，工具又会被执行
        let second = run_once(&runner, config).await?;
        lines.extend(second.lines);
        outcome.results.push("next_run".into());
        outcome.results.extend(second.results);
    }
    let executions = lab.log.lock().unwrap().executions.clone();
    lines.push(format!(
        "[tools] 实际执行：{}",
        executions
            .iter()
            .map(|(t, _)| t.as_str())
            .collect::<Vec<_>>()
            .join(" ")
    ));
    let mut extra = String::new();
    if scenario == "retry-after" {
        // 第二次执行离第一次多久：是否等够了服务给的 5 秒
        let gap = executions[1].1 - executions[0].1;
        extra.push_str(if gap >= 5_000 {
            " waited_retry_after=yes"
        } else {
            " waited_retry_after=no"
        });
    }
    if matches!(scenario, "non-idempotent" | "timeout-unknown") {
        let log = fs::read_to_string(dir.path().join("events.log")).unwrap_or_default();
        extra.push_str(&format!(" log_lines={}", log.lines().count()));
    }
    if scenario.starts_with("model") {
        extra.push_str(&format!(
            " primary_calls={} backup_calls={}",
            primary.calls.lock().unwrap(),
            backup.calls.lock().unwrap()
        ));
    }
    let summary = format!(
        "{scenario}: executions={} results=[{}] stop={}{extra}",
        executions.len(),
        outcome.results.join(","),
        outcome.stop
    );
    lines.push(summary.clone());
    Ok((lines, summary))
}

async fn cli(args: &[String]) -> Result<()> {
    match args {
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
        _ => Err(format!("usage: error-recovery [{}]", CASES.join("|")).into()),
    }
}

// 暂停的时钟：退避与超时按到期先后推进，不消耗真实时间
#[tokio::main(flavor = "current_thread", start_paused = true)]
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

    async fn summary(name: &str) -> String {
        run(name).await.unwrap().1
    }

    #[tokio::test(start_paused = true)]
    async fn only_retryable_errors_on_safe_tools_are_retried() {
        assert!(
            summary("transient")
                .await
                .contains("executions=3 results=[read_file:ok]")
        );
        assert!(
            summary("attempt-limit")
                .await
                .contains("executions=3 results=[read_file:failed(tool.unavailable)]")
        );
        assert!(summary("missing-file").await.contains("executions=1"));
        assert!(
            summary("non-idempotent")
                .await
                .contains("append_log:failed(tool.unavailable)] stop=completed log_lines=0")
        );
    }

    #[tokio::test(start_paused = true)]
    async fn a_timed_out_write_is_reported_as_outcome_unknown() {
        assert!(
            summary("timeout-retry")
                .await
                .contains("executions=2 results=[read_file:ok]")
        );
        assert!(
            summary("timeout-unknown")
                .await
                .contains("append_log:outcome_unknown(tool.timeout)] stop=completed log_lines=1")
        );
    }

    #[tokio::test(start_paused = true)]
    async fn breakers_budgets_and_hints_have_limited_scope() {
        let breaker = summary("circuit-breaker").await;
        assert!(breaker.contains("executions=4"), "{breaker}");
        assert!(breaker.contains("read_file:not_run,next_run,"), "{breaker}");
        assert!(
            summary("budget")
                .await
                .contains("executions=2 results=[read_file:ok]")
        );
        assert!(
            summary("retry-after")
                .await
                .ends_with("waited_retry_after=no")
        );
    }

    #[tokio::test(start_paused = true)]
    async fn model_failures_end_the_run_unless_a_fallback_answers() {
        assert!(
            summary("model-unavailable")
                .await
                .contains("stop=error:model.unavailable")
        );
        assert!(
            summary("model-fallback")
                .await
                .contains("stop=completed primary_calls=2 backup_calls=2")
        );
        assert!(
            summary("refusal")
                .await
                .ends_with("stop=error:model.refusal")
        );
        assert!(
            summary("empty-answer")
                .await
                .ends_with("stop=error:model.empty_response")
        );
    }
}
