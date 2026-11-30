//! R13（ADK-Rust 3.0）：后台任务。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- cancel-running  某个场景的完整轨迹（场景名见 CASES）
//!
//! 用户让助手“扫描 api 并写报告”。扫描很慢，不能让用户干等：请求作为一个 durable run 入队，
//! 立刻返回运行 ID；ADK-Rust 的后台工作者 `DurableWorker` 认领运行，交给 Agent 执行。
//! 用户随时可以查询状态、请求取消；工作者有容量上限，可以平稳关闭；进程崩溃后，
//! 另一个工作者在租约过期后接管，从会话里接着做，不会把已经开始的写操作再做一遍。
//! 模型是按规则回复的替身；扫描工具写真实文件。程序使用暂停的 Tokio 时钟，运行队列用注入的时钟。
mod trace;

use std::{
    fs,
    path::PathBuf,
    sync::{
        Arc, Mutex,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    AdkError, Content, DeclarativePolicy, ErrorCategory, ErrorComponent, FinishReason,
    InMemoryActionLedger, Llm, LlmRequest, LlmResponse, LlmResponseStream, ManualClock, Part,
    ToolContext, ToolEffect,
    run_store::{
        DurableRunStore, InMemoryRunStore, NewRun, RetryBackoff, RunCheckpointRef, RunRecord,
        RunState,
    },
};
use adk_runner::Runner;
use adk_server::background::{DurableWorker, DurableWorkerConfig};
use adk_session::{GetRequest, InMemorySessionService, SessionService};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use chrono::{TimeZone, Utc};
use serde_json::{Value, json};
use tokio::sync::Notify;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "submit-and-poll",
    "cancel-queued",
    "cancel-running",
    "late-cancel",
    "capacity",
    "tool-failure",
    "model-retry",
    "shutdown",
    "crash-resume",
    "unknown-run",
];

// region lab
/// 实验台：模型和扫描工具共用的计数器。
struct Lab {
    scenario: String,
    root: PathBuf,
    model_calls: AtomicUsize,
    scans_started: AtomicUsize,
    scans_finished: AtomicUsize,
    in_flight: AtomicUsize,
    peak: AtomicUsize,
    started: Notify,
    events: Mutex<Vec<String>>,
}

impl Lab {
    fn note(&self, line: String) {
        self.events.lock().unwrap().push(line);
    }
}
// endregion lab

// region tool
/// scan_repo：扫描要 20 秒（暂停时钟上），然后写一份报告文件。写文件是副作用，声明为非幂等。
fn scan_repo(lab: Arc<Lab>) -> FunctionTool {
    FunctionTool::new(
        "scan_repo",
        "扫描一个代码库并写报告：repo 是代码库名。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let lab = lab.clone();
            async move {
                let repo = args["repo"].as_str().unwrap_or("").to_owned();
                if repo == "missing" {
                    return Err(AdkError::new(
                        ErrorComponent::Tool,
                        ErrorCategory::NotFound,
                        "tool.repo_not_found",
                        format!("没有代码库 {repo}"),
                    ));
                }
                lab.scans_started.fetch_add(1, Ordering::SeqCst);
                let now = lab.in_flight.fetch_add(1, Ordering::SeqCst) + 1;
                lab.peak.fetch_max(now, Ordering::SeqCst);
                lab.note(format!("[tool] scan {repo} started"));
                lab.started.notify_waiters();
                tokio::time::sleep(Duration::from_secs(20)).await;
                let io = |e: std::io::Error| {
                    AdkError::new(
                        ErrorComponent::Tool,
                        ErrorCategory::Unavailable,
                        "tool.write_failed",
                        e.to_string(),
                    )
                };
                fs::create_dir_all(lab.root.join("reports")).map_err(io)?;
                fs::write(
                    lab.root.join(format!("reports/{repo}.txt")),
                    format!("{repo}: ok\n"),
                )
                .map_err(io)?;
                lab.in_flight.fetch_sub(1, Ordering::SeqCst);
                lab.scans_finished.fetch_add(1, Ordering::SeqCst);
                lab.note(format!("[tool] scan {repo} finished"));
                Ok(json!({ "report": format!("reports/{repo}.txt") }))
            }
        },
    )
    .with_effect(ToolEffect::NonIdempotent)
}
// endregion tool

// region model
/// 替身模型：用户说“扫描 X”，就调用 scan_repo；拿到结果后按结果回答。
struct ScanLlm {
    lab: Arc<Lab>,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

#[async_trait]
impl Llm for ScanLlm {
    fn name(&self) -> &str {
        "scan-llm"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let n = self.lab.model_calls.fetch_add(1, Ordering::SeqCst);
        if self.lab.scenario == "model-retry" && n == 0 {
            return Err(AdkError::new(
                ErrorComponent::Model,
                ErrorCategory::Unavailable,
                "model.unavailable",
                "scan-llm: 服务暂时不可用",
            ));
        }
        let user = request
            .contents
            .iter()
            .rev()
            .find(|c| c.role == "user" && texts(c).starts_with("扫描"))
            .map(texts)
            .unwrap_or_default();
        let repo = user.split_whitespace().nth(1).unwrap_or("api").to_owned();
        let result = request
            .contents
            .iter()
            .flat_map(|c| c.parts.iter())
            .find_map(|p| match p {
                Part::FunctionResponse {
                    function_response, ..
                } => Some(function_response.response.clone()),
                _ => None,
            });
        let part = match result {
            None => Part::FunctionCall {
                name: "scan_repo".into(),
                args: json!({ "repo": repo }),
                id: Some(format!("scan-{repo}")),
                thought_signature: None,
            },
            Some(r) if r.get("report").is_some() => Part::Text {
                text: format!(
                    "完成：{repo} 的报告在 {}",
                    r["report"].as_str().unwrap_or("?")
                ),
            },
            Some(r) if r["status"] == "outcome_unknown" => Part::Text {
                text: format!("结果不确定：{repo} 的扫描可能已经写了报告，先核对再决定是否重做"),
            },
            Some(_) => Part::Text {
                text: format!("扫描失败：{repo}"),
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
// endregion model

// region worker
/// 一个后台工作者：从运行队列认领 `reporter` 的运行，交给 Runner 执行。
/// 租约 30 秒（每 10 秒心跳一次），同时最多执行 `capacity` 个运行。
fn worker(
    store: Arc<InMemoryRunStore>,
    clock: Arc<ManualClock>,
    lab: Arc<Lab>,
    sessions: Arc<InMemorySessionService>,
    ledger: Arc<InMemoryActionLedger>,
    name: &str,
    capacity: usize,
) -> Result<DurableWorker> {
    let agent = LlmAgentBuilder::new("reporter")
        .instruction("扫描用户说的代码库，写报告，告诉用户报告在哪里。")
        .model(Arc::new(ScanLlm { lab: lab.clone() }))
        .tool(Arc::new(scan_repo(lab)))
        .build()?;
    let runner = Runner::builder()
        .app_name("r13")
        .agent(Arc::new(agent))
        .session_service(sessions)
        .tool_policy(Arc::new(
            DeclarativePolicy::builder().allow("scan_repo").build(),
        ))
        // 动作账本：记下非幂等调用开始与结束，崩溃后接管的工作者据此回答没有结果的调用
        .action_ledger(ledger)
        .without_intra_compaction()
        .build()?;
    let config = DurableWorkerConfig::default()
        .with_worker_id(name)
        .with_max_concurrent_runs(capacity)
        .with_lease_ttl(Duration::from_secs(30))
        // 模型调用的可重试失败立刻重排，不等退避（真实部署默认约 5、10、20 秒）
        .with_retry_backoff(RetryBackoff::none());
    Ok(DurableWorker::new(store)
        .with_agent("reporter", Arc::new(runner))
        .with_config(config)
        .with_clock(clock))
}
// endregion worker

// region client
/// 客户端提交：入队就返回，不等扫描做完。
async fn submit(store: &InMemoryRunStore, repo: &str) -> Result<String> {
    let run = NewRun::new(
        "default",
        "r13",
        "user",
        "reporter",
        json!({ "text": format!("扫描 {repo} 并写报告") }),
    );
    let enqueued = store.enqueue(run).await?;
    Ok(enqueued.record().ok_or("rejected")?.run_id.clone())
}

fn status(record: &RunRecord) -> String {
    let answer = record
        .result
        .as_ref()
        .and_then(|r| r["text"].as_str())
        .map(|t| t.split('：').next().unwrap_or(t).to_owned())
        .unwrap_or_else(|| "-".into());
    format!(
        "state={} attempt={} answer={answer}",
        format!("{:?}", record.state).to_lowercase(),
        record.attempt
    )
}

/// 客户端轮询：每 100 毫秒查一次，直到运行结束（暂停时钟上，不消耗真实时间）。
async fn wait_finished(store: &InMemoryRunStore, run_id: &str) -> Result<RunRecord> {
    for _ in 0..2_000 {
        let record = store.get(run_id).await?.ok_or("run vanished")?;
        if matches!(
            record.state,
            RunState::Completed | RunState::Failed | RunState::Cancelled
        ) {
            return Ok(record);
        }
        tokio::time::sleep(Duration::from_millis(100)).await;
    }
    Err("run did not finish".into())
}
// endregion client

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let lab = Arc::new(Lab {
        scenario: scenario.into(),
        root: dir.path().to_path_buf(),
        model_calls: AtomicUsize::new(0),
        scans_started: AtomicUsize::new(0),
        scans_finished: AtomicUsize::new(0),
        in_flight: AtomicUsize::new(0),
        peak: AtomicUsize::new(0),
        started: Notify::new(),
        events: Mutex::new(Vec::new()),
    });
    let clock = Arc::new(ManualClock::new(
        Utc.with_ymd_and_hms(2026, 11, 28, 9, 0, 0).unwrap(),
    ));
    // 运行队列用内存实现（同一进程里的几个工作者共用它）；SQLite 版见第 25 章
    let store = Arc::new(InMemoryRunStore::new().with_clock(clock.clone()));
    let sessions = Arc::new(InMemorySessionService::new());
    let ledger = Arc::new(InMemoryActionLedger::new());
    // capacity 场景同时最多 2 个；shutdown 场景只能 1 个，好让第二个运行排在后面
    let capacity = match scenario {
        "capacity" => 2,
        "shutdown" => 1,
        _ => 4,
    };
    let make = |name: &str| {
        worker(
            store.clone(),
            clock.clone(),
            lab.clone(),
            sessions.clone(),
            ledger.clone(),
            name,
            capacity,
        )
    };
    let mut ids = Vec::new();
    let mut extra = String::new();
    match scenario {
        "submit-and-poll" | "tool-failure" | "model-retry" => {
            let repo = if scenario == "tool-failure" {
                "missing"
            } else {
                "api"
            };
            let id = submit(&store, repo).await?;
            lab.note(format!(
                "[client] submitted → {}",
                status(&store.get(&id).await?.ok_or("?")?)
            ));
            let worker = make("worker-a")?;
            while worker.run_next().await?.is_some() {
                lab.note(format!(
                    "[worker] attempt ended → {}",
                    status(&store.get(&id).await?.ok_or("?")?)
                ));
            }
            ids.push(id);
        }
        "cancel-queued" => {
            let id = submit(&store, "api").await?;
            store.request_cancel(&id).await?;
            lab.note("[client] cancel requested while queued".into());
            let claimed = make("worker-a")?.run_next().await?;
            lab.note(format!("[worker] claimed anything: {}", claimed.is_some()));
            ids.push(id);
        }
        "cancel-running" | "shutdown" | "crash-resume" => {
            let handle = make("worker-a")?.spawn();
            let id = submit(&store, "api").await?;
            handle.wake();
            lab.started.notified().await;
            lab.note(format!(
                "[client] scan is running → {}",
                status(&store.get(&id).await?.ok_or("?")?)
            ));
            match scenario {
                "cancel-running" => {
                    store.request_cancel(&id).await?;
                    lab.note("[client] cancel requested while running".into());
                    // 取消由下一次心跳看到；这里让工作者立刻心跳一次
                    handle.heartbeat_now();
                    wait_finished(&store, &id).await?;
                    handle.shutdown().await;
                }
                "shutdown" => {
                    // 第二个运行在关闭之前就已入队，排在正在执行的扫描后面
                    let later = submit(&store, "cli").await?;
                    lab.note(format!(
                        "[client] submitted cli while api is running → {}",
                        status(&store.get(&later).await?.ok_or("?")?)
                    ));
                    lab.note("[host] shutdown: stop claiming, let the running scan finish".into());
                    handle.shutdown().await;
                    ids.push(later);
                }
                _ => {
                    // 模拟崩溃：丢掉工作者任务和正在执行的尝试，什么都不写
                    // （同一进程里，内存运行队列、会话和动作账本都还在）
                    handle.abort();
                    lab.note(format!(
                        "[host] worker-a crashed → {}",
                        status(&store.get(&id).await?.ok_or("?")?)
                    ));
                    let early = make("worker-b")?.run_next().await?;
                    lab.note(format!(
                        "[worker-b] claim before the lease expires: {}",
                        early.is_some()
                    ));
                    // 把注入的时钟拨快 31 秒：租约（30 秒）过期
                    clock.advance(Duration::from_secs(31));
                    let recovered = make("worker-b")?.run_next().await?;
                    lab.note(format!(
                        "[worker-b] after moving the injected clock 31 s ahead: {}",
                        recovered
                            .as_ref()
                            .map(status)
                            .unwrap_or_else(|| "nothing".into())
                    ));
                }
            }
            ids.insert(0, id);
        }
        "late-cancel" => {
            let id = submit(&store, "api").await?;
            make("worker-a")?.run_next().await?;
            store.request_cancel(&id).await?;
            lab.note("[client] cancel requested after it completed".into());
            ids.push(id);
        }
        "capacity" => {
            let handle = make("worker-a")?.spawn();
            for repo in ["api", "cli", "core"] {
                ids.push(submit(&store, repo).await?);
            }
            handle.wake();
            for id in &ids {
                wait_finished(&store, id).await?;
            }
            handle.shutdown().await;
            extra = format!(" peak={}", lab.peak.load(Ordering::SeqCst));
        }
        _ => {
            let found = store.get("run-does-not-exist").await?;
            lab.note(format!("[client] status of an unknown run id: {found:?}"));
        }
    }
    let mut lines = lab.events.lock().unwrap().clone();
    // 每个运行的会话：工作者交给 Runner 的那段对话
    for id in &ids {
        let record = store.get(id).await?.ok_or("run vanished")?;
        // 会话 ID 在结果里（完成的运行）或检查点里（被取消、被中断的运行）
        let session_id = record
            .result
            .as_ref()
            .and_then(|r| r["sessionId"].as_str().map(str::to_owned))
            .or(record.session_id.clone())
            .or(match &record.checkpoint {
                Some(RunCheckpointRef::Session { session_id, .. }) => Some(session_id.clone()),
                _ => None,
            });
        if let Some(session_id) = session_id
            && let Ok(session) = sessions
                .get(GetRequest {
                    app_name: "r13".into(),
                    user_id: "user".into(),
                    session_id,
                    num_recent_events: None,
                    after: None,
                })
                .await
        {
            let events = session.events();
            for event in (0..events.len()).filter_map(|i| events.at(i)) {
                lines.extend(
                    trace::event_lines(event)
                        .into_iter()
                        .map(|l| format!("[session] {l}")),
                );
            }
        }
    }
    let mut states = Vec::new();
    for id in &ids {
        let record = store.get(id).await?.ok_or("run vanished")?;
        lines.push(format!("[run] {}", status(&record)));
        states.push(format!(
            "{}@{}:{}",
            format!("{:?}", record.state).to_lowercase(),
            record.attempt,
            status(&record).rsplit("answer=").next().unwrap_or("-")
        ));
    }
    let summary = format!(
        "{scenario}: runs=[{}] model_calls={} scans_started={} scans_finished={}{extra}",
        states.join(","),
        lab.model_calls.load(Ordering::SeqCst),
        lab.scans_started.load(Ordering::SeqCst),
        lab.scans_finished.load(Ordering::SeqCst),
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
        _ => Err(format!("usage: background-tasks [{}]", CASES.join("|")).into()),
    }
}

// 暂停的时钟：扫描、心跳和轮询按到期先后推进，不消耗真实时间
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
    async fn a_submitted_run_is_answered_later_and_can_be_looked_up() {
        let (lines, line) = run("submit-and-poll").await.unwrap();
        assert!(lines[0].contains("state=queued"), "{lines:?}");
        assert!(line.contains("runs=[completed@1:完成]"), "{line}");
        assert!(summary("unknown-run").await.contains("runs=[]"));
    }

    #[tokio::test(start_paused = true)]
    async fn cancellation_depends_on_where_the_run_is() {
        assert!(
            summary("cancel-queued")
                .await
                .contains("runs=[cancelled@0:-] model_calls=0")
        );
        assert!(
            summary("cancel-running")
                .await
                .contains("runs=[cancelled@1:-] model_calls=1 scans_started=1 scans_finished=0")
        );
        assert!(
            summary("late-cancel")
                .await
                .contains("runs=[completed@1:完成]")
        );
    }

    #[tokio::test(start_paused = true)]
    async fn capacity_and_shutdown_bound_the_worker() {
        assert!(summary("capacity").await.ends_with("peak=2"));
        assert!(
            summary("shutdown")
                .await
                .contains("runs=[completed@1:完成,queued@0:-]")
        );
    }

    #[tokio::test(start_paused = true)]
    async fn failures_and_crashes_end_in_known_states() {
        assert!(
            summary("tool-failure")
                .await
                .contains("runs=[completed@1:扫描失败]")
        );
        assert!(
            summary("model-retry")
                .await
                .contains("runs=[completed@2:完成]")
        );
        assert!(summary("crash-resume").await.contains(
            "runs=[completed@2:结果不确定] model_calls=2 scans_started=1 scans_finished=0"
        ));
    }
}
