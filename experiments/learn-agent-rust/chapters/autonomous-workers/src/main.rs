//! R17（ADK-Rust 3.0）：自主任务领取。
//!
//!   cargo run --locked                       全部场景的摘要
//!   cargo run --locked -- kill-takeover      某个场景的完整轨迹（场景名见 CASES）
//!   cargo run --locked -- lease DIR HOLDER acquire|renew|release|write --at 秒   租约的一步，一个进程
//!
//! 几个工作者进程从同一个 SQLite 运行队列里领取“扫描并写报告”的运行，各自用 ADK-Rust 的
//! `DurableWorker` 交给 Agent 执行。工作者场景里的每个工作者都是本程序另起的一个子进程
//! （`worker DIR NAME MODE`），用真实时钟和 2 秒的租约：进程被杀、被卡住以后，谁来接管，
//! 旧的执行者醒来以后还能写什么。租约场景用 `LeaseStore` 给应用自己的资源（一份报告）加租约，
//! 写报告时带上纪元，报告这一端拒绝旧纪元。
mod trace;

use std::{
    fs,
    io::Write,
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    time::{Duration, Instant},
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    AdkError, Content, DeclarativePolicy, ErrorCategory, ErrorComponent, FinishReason, Llm,
    LlmRequest, LlmResponse, LlmResponseStream, ManualClock, Part, ToolContext, ToolEffect,
    lease::{Lease, LeaseStore},
    run_store::{DurableRunStore, NewRun, RetryBackoff, RunCheckpointRef, RunFilter, RunRecord},
};
use adk_runner::Runner;
use adk_server::background::{DurableWorker, DurableWorkerConfig};
use adk_session::{
    GetRequest, SessionService, SqliteActionLedger, SqliteLeaseStore, SqliteRunStore,
    SqliteSessionService,
};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use chrono::{TimeZone, Utc};
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "race",
    "share-queue",
    "renewal",
    "kill-takeover",
    "stall-fenced",
    "lease-takeover",
    "lease-same-owner",
    "lease-expired-renew",
];

/// 运行的租约：2 秒，工作者每 2/3 秒心跳一次。
const TTL: Duration = Duration::from_secs(2);
/// 等租约过期：比租约多半秒。
const PAST_TTL: Duration = Duration::from_millis(2_500);

// region stores
/// 运行队列、会话、动作账本放在同一个 SQLite 文件里，所有工作者进程共用。
struct Stores {
    runs: Arc<SqliteRunStore>,
    sessions: Arc<SqliteSessionService>,
    ledger: Arc<SqliteActionLedger>,
}

async fn open(dir: &Path, migrate: bool) -> Result<Stores> {
    let url = format!("sqlite:{}?mode=rwc", dir.join("runtime.db").display());
    let runs = SqliteRunStore::new(&url).await?;
    let sessions = SqliteSessionService::new(&url).await?;
    let ledger = SqliteActionLedger::new(&url).await?;
    if migrate {
        runs.migrate().await?;
        sessions.migrate().await?;
        ledger.migrate().await?;
    }
    Ok(Stores {
        runs: Arc::new(runs),
        sessions: Arc::new(sessions),
        ledger: Arc::new(ledger),
    })
}
// endregion stores

fn append(path: &Path, line: &str) -> std::io::Result<()> {
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)?;
    writeln!(file, "{line}")
}

/// 这个进程里的扫描工具开始过没有（用来区分“没领到”和“领到了却丢了租约”）。
static SCAN_STARTED: AtomicBool = AtomicBool::new(false);

// region tool
/// scan_repo：扫描并写一份报告文件，声明为非幂等。
/// `slow` 用异步等待 5 秒（期间心跳照常）；`stall` 同步卡住整个进程，直到目录里出现 `go` 文件。
fn scan_repo(dir: PathBuf, me: String, mode: String) -> FunctionTool {
    FunctionTool::new(
        "scan_repo",
        "扫描一个代码库并写报告：repo 是代码库名。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let (dir, me, mode) = (dir.clone(), me.clone(), mode.clone());
            async move {
                let repo = args["repo"].as_str().unwrap_or("api").to_owned();
                let io = |e: std::io::Error| {
                    AdkError::new(
                        ErrorComponent::Tool,
                        ErrorCategory::Unavailable,
                        "tool.write_failed",
                        e.to_string(),
                    )
                };
                SCAN_STARTED.store(true, Ordering::SeqCst);
                append(&dir.join("effects.log"), &format!("{me} started {repo}")).map_err(io)?;
                fs::write(dir.join(format!("started-{me}")), "").map_err(io)?;
                match mode.as_str() {
                    "slow" => tokio::time::sleep(Duration::from_secs(5)).await,
                    "stall" => {
                        // 同步等待：整个进程卡住，心跳也停了（像一次长 GC 停顿或被调试器暂停）
                        while !dir.join("go").exists() {
                            std::thread::sleep(Duration::from_millis(20));
                        }
                    }
                    _ => {}
                }
                fs::create_dir_all(dir.join("reports")).map_err(io)?;
                fs::write(
                    dir.join(format!("reports/{repo}.txt")),
                    format!("{repo}: written by {me}\n"),
                )
                .map_err(io)?;
                append(&dir.join("effects.log"), &format!("{me} wrote {repo}")).map_err(io)?;
                Ok(json!({ "report": format!("reports/{repo}.txt") }))
            }
        },
    )
    .with_effect(ToolEffect::NonIdempotent)
}
// endregion tool

/// 替身模型：用户说“扫描 X”，就调用 scan_repo；拿到结果后按结果回答。
struct ScanLlm;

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
                text: format!("完成：{repo} 的报告已写好"),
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

// region worker
/// 一个工作者进程里的 `DurableWorker`：租约 2 秒，一次执行一个运行。
/// 接管要用到的三样东西（运行队列、会话、动作账本）都在共用的 SQLite 文件里。
fn worker(stores: &Stores, dir: &Path, name: &str, mode: &str) -> Result<DurableWorker> {
    let agent = LlmAgentBuilder::new("reporter")
        .instruction("扫描用户说的代码库，写报告。")
        .model(Arc::new(ScanLlm))
        .tool(Arc::new(scan_repo(dir.into(), name.into(), mode.into())))
        .build()?;
    let runner = Runner::builder()
        .app_name("r17")
        .agent(Arc::new(agent))
        .session_service(stores.sessions.clone())
        .tool_policy(Arc::new(
            DeclarativePolicy::builder().allow("scan_repo").build(),
        ))
        .action_ledger(stores.ledger.clone())
        .without_intra_compaction()
        .build()?;
    let config = DurableWorkerConfig::default()
        .with_worker_id(name)
        .with_max_concurrent_runs(1)
        .with_lease_ttl(TTL)
        .with_retry_backoff(RetryBackoff::none());
    Ok(DurableWorker::new(stores.runs.clone())
        .with_agent("reporter", Arc::new(runner))
        .with_config(config))
}

/// 子进程：领取并执行运行。`once` 领一次就退出，`loop` 一直领到队列空。
async fn worker_process(dir: &Path, name: &str, mode: &str, looping: bool) -> Result<()> {
    let stores = open(dir, false).await?;
    let worker = worker(&stores, dir, name, mode)?;
    let mut done = 0;
    loop {
        match worker.run_next().await? {
            Some(record) => {
                done += 1;
                println!("[{name}] attempt ended → {}", status(&record));
                if !looping {
                    break;
                }
            }
            None if SCAN_STARTED.load(Ordering::SeqCst) && done == 0 => {
                // run_next 在租约丢失时也返回 None：这次尝试被丢下，什么都没再写
                println!("[{name}] lease lost mid-attempt: the attempt was dropped");
                break;
            }
            None => {
                println!("[{name}] nothing claimable (ran {done})");
                break;
            }
        }
    }
    Ok(())
}
// endregion worker

fn status(record: &RunRecord) -> String {
    let answer = record
        .result
        .as_ref()
        .and_then(|r| r["text"].as_str())
        .map(|t| t.split('：').next().unwrap_or(t).to_owned())
        .unwrap_or_else(|| "-".into());
    format!(
        "{}@{}:{answer} epoch={}",
        format!("{:?}", record.state).to_lowercase(),
        record.attempt,
        record.lease_epoch
    )
}

/// 另起一个工作者子进程（就是本程序，换一个子命令）。
fn spawn(dir: &Path, name: &str, mode: &str, looping: bool) -> Result<Child> {
    let mut command = Command::new(std::env::current_exe()?);
    command
        .arg("worker")
        .arg(dir)
        .arg(name)
        .arg(mode)
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    if looping {
        command.arg("loop");
    }
    Ok(command.spawn()?)
}

fn output(child: Child) -> Result<String> {
    let out = child.wait_with_output()?;
    Ok(String::from_utf8_lossy(&out.stdout).trim_end().to_owned())
}

fn wait_for(path: &Path) -> Result<()> {
    let start = Instant::now();
    while !path.exists() {
        if start.elapsed() > Duration::from_secs(60) {
            return Err(format!("timed out waiting for {}", path.display()).into());
        }
        std::thread::sleep(Duration::from_millis(20));
    }
    Ok(())
}

async fn submit(runs: &SqliteRunStore, repo: &str) -> Result<String> {
    let run = NewRun::new(
        "default",
        "r17",
        "user",
        "reporter",
        json!({ "text": format!("扫描 {repo} 并写报告") }),
    );
    Ok(runs
        .enqueue(run)
        .await?
        .record()
        .ok_or("rejected")?
        .run_id
        .clone())
}

async fn runs_of(runs: &SqliteRunStore) -> Result<Vec<RunRecord>> {
    let mut all = runs.list(RunFilter::default().queue("default")).await?;
    all.sort_by(|a, b| a.input["text"].as_str().cmp(&b.input["text"].as_str()));
    Ok(all)
}

/// 会话里的事件：接管的工作者接着同一段会话做。
async fn session_events(stores: &Stores, record: &RunRecord) -> Result<Vec<adk_session::Event>> {
    let Some(RunCheckpointRef::Session { session_id, .. }) = &record.checkpoint else {
        return Ok(Vec::new());
    };
    let session = stores
        .sessions
        .get(GetRequest {
            app_name: "r17".into(),
            user_id: "user".into(),
            session_id: session_id.clone(),
            num_recent_events: None,
            after: None,
        })
        .await?;
    let events = session.events();
    Ok((0..events.len())
        .filter_map(|i| events.at(i).cloned())
        .collect())
}

async fn session_lines(stores: &Stores, record: &RunRecord) -> Result<Vec<String>> {
    Ok(session_events(stores, record)
        .await?
        .iter()
        .flat_map(trace::event_lines)
        .map(|l| format!("[session] {l}"))
        .collect())
}

fn count(path: &Path, needle: &str) -> usize {
    fs::read_to_string(path)
        .unwrap_or_default()
        .lines()
        .filter(|l| l.contains(needle))
        .count()
}

// region scenarios
async fn workers(scenario: &str, dir: &Path) -> Result<(Vec<String>, String)> {
    let stores = open(dir, true).await?;
    let mut lines = Vec::new();
    let mut extra = String::new();
    match scenario {
        // 一个运行，四个进程同时来领
        "race" => {
            submit(&stores.runs, "api").await?;
            let children = (1..=4)
                .map(|i| spawn(dir, &format!("w{i}"), "fast", false))
                .collect::<Result<Vec<_>>>()?;
            let outs = children
                .into_iter()
                .map(output)
                .collect::<Result<Vec<_>>>()?;
            let claimed = outs.iter().filter(|o| o.contains("attempt ended")).count();
            let idle = outs
                .iter()
                .filter(|o| o.contains("nothing claimable"))
                .count();
            lines.push("[host] 4 worker processes started at once, 1 queued run".into());
            lines.push(format!(
                "[host] {claimed} process ran it, {idle} found nothing claimable"
            ));
            extra = format!(" claimed_by={claimed}");
        }
        // 六个运行，三个进程各自一直领到队列空
        "share-queue" => {
            for repo in ["a", "b", "c", "d", "e", "f"] {
                submit(&stores.runs, repo).await?;
            }
            let children = (1..=3)
                .map(|i| spawn(dir, &format!("w{i}"), "fast", true))
                .collect::<Result<Vec<_>>>()?;
            let outs = children
                .into_iter()
                .map(output)
                .collect::<Result<Vec<_>>>()?;
            let ran = outs.iter().map(|o| o.matches("attempt ended").count());
            lines.push("[host] 3 worker processes, 6 queued runs".into());
            lines.push(format!(
                "[host] attempts ended across processes: {}",
                ran.sum::<usize>()
            ));
        }
        // 扫描要 5 秒，租约 2 秒：心跳一直续租，别人领不走
        "renewal" => {
            submit(&stores.runs, "api").await?;
            let a = spawn(dir, "worker-a", "slow", false)?;
            wait_for(&dir.join("started-worker-a"))?;
            std::thread::sleep(PAST_TTL);
            lines.push("[host] 2.5 s into worker-a's 5 s scan (lease 2 s)".into());
            lines.push(output(spawn(dir, "worker-b", "fast", false)?)?);
            lines.push(output(a)?);
        }
        // worker-a 在扫描中途被 SIGKILL
        "kill-takeover" => {
            submit(&stores.runs, "api").await?;
            let mut a = spawn(dir, "worker-a", "stall", false)?;
            wait_for(&dir.join("started-worker-a"))?;
            a.kill()?;
            a.wait()?;
            let record = runs_of(&stores.runs).await?.remove(0);
            lines.push(format!(
                "[host] worker-a killed (SIGKILL) mid-scan → {}",
                status(&record)
            ));
            lines.push(output(spawn(dir, "worker-b", "fast", false)?)?);
            std::thread::sleep(PAST_TTL);
            lines.push("[host] 2.5 s later: the lease has expired".into());
            lines.push(output(spawn(dir, "worker-b", "fast", false)?)?);
        }
        // worker-a 卡住（不是退出），租约过期，worker-b 接管做完；然后 worker-a 醒来
        "stall-fenced" => {
            submit(&stores.runs, "api").await?;
            let a = spawn(dir, "worker-a", "stall", false)?;
            wait_for(&dir.join("started-worker-a"))?;
            std::thread::sleep(PAST_TTL);
            lines.push("[host] worker-a is stuck inside the scan; 2.5 s later".into());
            lines.push(output(spawn(dir, "worker-b", "fast", false)?)?);
            let record = runs_of(&stores.runs).await?.remove(0);
            let before = session_events(&stores, &record).await?.len();
            fs::write(dir.join("go"), "")?;
            lines.push("[host] worker-a wakes up".into());
            lines.push(output(a)?);
            let after = session_events(&stores, &record).await?.len();
            lines.push(format!(
                "[host] session events before/after worker-a woke: {before}/{after}"
            ));
            let report = fs::read_to_string(dir.join("reports/api.txt")).unwrap_or_default();
            lines.push(format!("[host] reports/api.txt: {}", report.trim_end()));
            extra = format!(
                " late_write={}",
                if report.is_empty() { "no" } else { "yes" }
            );
        }
        _ => return Err(format!("unknown scenario {scenario}").into()),
    }
    let all = runs_of(&stores.runs).await?;
    if all.len() == 1 && scenario != "race" {
        lines.extend(session_lines(&stores, &all[0]).await?);
    }
    // 外部效果的记录：几个进程同时写时先后不定，只在单个运行的场景里逐行列出
    let log = dir.join("effects.log");
    if all.len() == 1 && scenario != "race" {
        for line in fs::read_to_string(&log).unwrap_or_default().lines() {
            lines.push(format!("[effects] {line}"));
        }
    }
    // 相同的结局合成一项：completed@1:完成×6
    let mut states: Vec<(String, usize)> = Vec::new();
    for record in &all {
        let state = status(record).split(' ').next().unwrap_or("").to_owned();
        match states.last_mut() {
            Some((last, n)) if *last == state => *n += 1,
            _ => states.push((state, 1)),
        }
    }
    let states: Vec<String> = states
        .into_iter()
        .map(|(s, n)| if n == 1 { s } else { format!("{s}×{n}") })
        .collect();
    let summary = format!(
        "{scenario}: runs=[{}] scans={} reports={}{extra}",
        states.join(","),
        count(&log, " started "),
        count(&log, " wrote "),
    );
    lines.push(summary.clone());
    Ok((lines, summary))
}
// endregion scenarios

// region lease
/// 写报告的一端：记下见过的最大纪元，比它小的写入一律拒绝。
fn write_report(dir: &Path, lease: &Lease) -> Result<String> {
    let path = dir.join("report.json");
    let seen: Value = fs::read_to_string(&path)
        .ok()
        .and_then(|t| serde_json::from_str(&t).ok())
        .unwrap_or(json!({ "epoch": 0 }));
    let highest = seen["epoch"].as_u64().unwrap_or(0);
    if lease.epoch < highest {
        return Ok(format!(
            "rejected: epoch {} < {highest} already written",
            lease.epoch
        ));
    }
    let report = json!({ "epoch": lease.epoch, "owner": lease.owner });
    fs::write(&path, report.to_string())?;
    Ok(format!("accepted: report written at epoch {}", lease.epoch))
}

/// 租约的一步。HOLDER 形如 `a` 或 `a#2`：`#` 前面是租约的所有者，`#2` 表示同一个所有者的另一次启动。
/// 每个持有者手里拿着的租约存在 `held-HOLDER.json`（相当于那个进程的内存）。
async fn lease_step(dir: &Path, holder: &str, op: &str, at: i64) -> Result<String> {
    let clock = Arc::new(ManualClock::new(
        Utc.with_ymd_and_hms(2026, 11, 28, 9, 0, 0).unwrap() + chrono::Duration::seconds(at),
    ));
    let url = format!("sqlite:{}?mode=rwc", dir.join("leases.db").display());
    let store = SqliteLeaseStore::new(&url).await?.with_clock(clock);
    store.migrate().await?;
    let owner = holder.split('#').next().unwrap_or(holder);
    let held_path = dir.join(format!("held-{holder}.json"));
    let held: Option<Lease> = fs::read_to_string(&held_path)
        .ok()
        .and_then(|t| serde_json::from_str(&t).ok());
    let ttl = Duration::from_secs(30);
    let out = match (op, held) {
        ("acquire", _) => match store.acquire("report:api", owner, ttl).await? {
            Some(lease) => {
                fs::write(&held_path, serde_json::to_string(&lease)?)?;
                format!("granted epoch={}", lease.epoch)
            }
            None => {
                let current = store.current("report:api").await?;
                format!(
                    "refused: held by {}",
                    current
                        .map(|l| format!("{} epoch={}", l.owner, l.epoch))
                        .unwrap_or_else(|| "?".into())
                )
            }
        },
        ("renew", Some(lease)) => match store.renew(&lease, ttl).await {
            Ok(lease) => format!("renewed epoch={}", lease.epoch),
            Err(error) => format!("refused: {}", error.code),
        },
        ("release", Some(lease)) => {
            let current = store.current("report:api").await?;
            store.release(&lease).await?;
            if current.is_some_and(|c| c.epoch == lease.epoch) {
                "released".into()
            } else {
                format!("no-op: epoch {} is not current", lease.epoch)
            }
        }
        ("write", Some(lease)) => write_report(dir, &lease)?,
        (_, None) => "holds no lease".into(),
        (other, _) => return Err(format!("unknown lease op {other}").into()),
    };
    Ok(out)
}

fn lease_script(scenario: &str) -> Vec<(&'static str, &'static str, i64)> {
    match scenario {
        // a 持有 30 秒的租约；过期后 b 领到纪元 2；a 的续租、写入都被拒绝
        "lease-takeover" => vec![
            ("a", "acquire", 0),
            ("b", "acquire", 10),
            ("a", "write", 12),
            ("b", "acquire", 31),
            ("b", "write", 32),
            ("a", "renew", 33),
            ("a", "write", 33),
            ("b", "release", 40),
            ("a", "release", 40),
            ("c", "acquire", 41),
        ],
        // 同一个所有者 a 重启后再领：纪元加一，旧的那次启动续租被拒；
        // 写入端只认见过的最大纪元，新的那次还没写之前，旧的写入仍会被接受
        "lease-same-owner" => vec![
            ("a", "acquire", 0),
            ("a#2", "acquire", 5),
            ("a", "renew", 6),
            ("a", "write", 6),
            ("a#2", "write", 7),
            ("a", "write", 8),
        ],
        // 过期了但没人来领：原持有者还能续租；释放以后就不能了
        "lease-expired-renew" => vec![
            ("a", "acquire", 0),
            ("a", "renew", 45),
            ("a", "release", 50),
            ("a", "renew", 51),
            ("b", "acquire", 52),
        ],
        _ => vec![],
    }
}

async fn leases(scenario: &str, dir: &Path) -> Result<(Vec<String>, String)> {
    let mut lines = Vec::new();
    let mut grants = Vec::new();
    let mut refused = 0;
    for (holder, op, at) in lease_script(scenario) {
        let out = lease_step(dir, holder, op, at).await?;
        if let Some(epoch) = out.strip_prefix("granted epoch=") {
            grants.push(format!("{holder}:{epoch}"));
        }
        if out.starts_with("refused") || out.starts_with("rejected") {
            refused += 1;
        }
        lines.push(format!("--- {holder} {op} @{at}s\n{out}"));
    }
    let report: Value = fs::read_to_string(dir.join("report.json"))
        .ok()
        .and_then(|t| serde_json::from_str(&t).ok())
        .unwrap_or(Value::Null);
    let report = match report["owner"].as_str() {
        Some(owner) => format!("{owner}@{}", report["epoch"]),
        None => "-".into(),
    };
    let summary = format!(
        "{scenario}: grants=[{}] refused={refused} report={report}",
        grants.join(",")
    );
    lines.push(summary.clone());
    Ok((lines, summary))
}
// endregion lease

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    if scenario.starts_with("lease-") {
        leases(scenario, dir.path()).await
    } else {
        workers(scenario, dir.path()).await
    }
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
        [cmd, dir, name, mode, rest @ ..] if cmd == "worker" => {
            worker_process(Path::new(dir), name, mode, rest.first().is_some_and(|r| r == "loop"))
                .await
        }
        [cmd, dir, holder, op, flag, at] if cmd == "lease" && flag == "--at" => {
            fs::create_dir_all(dir)?;
            let out = lease_step(Path::new(dir), holder, op, at.parse()?).await?;
            println!("--- {holder} {op} @{at}s\n{out}");
            Ok(())
        }
        _ => Err(format!(
            "usage: autonomous-workers [{}] | lease DIR HOLDER acquire|renew|release|write --at SECONDS",
            CASES.join("|")
        )
        .into()),
    }
}

#[tokio::main(flavor = "current_thread")]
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

    #[tokio::test]
    async fn a_newer_epoch_fences_the_old_holder() {
        let line = summary("lease-takeover").await;
        assert!(
            line.contains("grants=[a:1,b:2,c:3]") && line.ends_with("report=b@2"),
            "{line}"
        );
    }

    #[tokio::test]
    async fn the_same_owner_restarting_gets_a_new_epoch() {
        let (lines, line) = run("lease-same-owner").await.unwrap();
        assert!(line.contains("grants=[a:1,a#2:2]"), "{line}");
        assert!(
            lines
                .iter()
                .any(|l| l.ends_with("refused: lease.stale_epoch"))
        );
    }

    #[tokio::test]
    async fn an_expired_lease_nobody_took_can_still_be_renewed() {
        let (lines, _) = run("lease-expired-renew").await.unwrap();
        assert!(lines[1].ends_with("renewed epoch=1"), "{lines:?}");
        assert!(
            lines[3].ends_with("refused: lease.stale_epoch"),
            "{lines:?}"
        );
    }

    #[test]
    fn the_report_end_rejects_a_lower_epoch() {
        let dir = tempfile::tempdir().unwrap();
        let lease = |epoch| Lease {
            resource: "report:api".into(),
            owner: "x".into(),
            epoch,
            expires_at: Utc::now(),
        };
        assert!(
            write_report(dir.path(), &lease(2))
                .unwrap()
                .starts_with("accepted")
        );
        assert!(
            write_report(dir.path(), &lease(1))
                .unwrap()
                .starts_with("rejected")
        );
        assert!(
            write_report(dir.path(), &lease(2))
                .unwrap()
                .starts_with("accepted")
        );
    }
}
