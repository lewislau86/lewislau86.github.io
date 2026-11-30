//! R12（ADK-Rust 3.0）：持久化任务系统。
//!
//!   cargo run --locked                         全部场景的摘要
//!   cargo run --locked -- retry                某个场景的完整轨迹（场景名见 CASES）
//!   cargo run --locked -- disk DIR init "scan;report:scan"     每条命令一个进程
//!   cargo run --locked -- disk DIR advance|work|cancel TASK|show [--at 秒] [--fail retryable|fatal] [--crash]
//!
//! 两层状态分开保存：
//! - 业务任务板（tasks.json，应用自己的）：任务 ID、依赖、业务状态。应用检查依赖与环，原子替换文件。
//! - 运行队列（runs.db，ADK-Rust 的 `SqliteRunStore`）：每个可以开始的任务入队一个 durable run，
//!   由它负责幂等入队、同一资源一次一个、认领与租约、可重试失败、取消、崩溃后的接管。
//!
//! 时间由命令行注入（`--at 秒`，一个 `ManualClock`），所以每一步在任何机器上结果都一样。
//! 本章只演示队列的语义，任务体是写一个文件；交给 Agent 执行见第 26 章。
use std::{
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
    sync::Arc,
    time::Duration,
};

use adk_core::{
    ManualClock,
    run_store::{
        DurableRunStore, Enqueued, NewRun, OnConflict, RunFilter, RunOutcome, RunRecord, RunState,
    },
};
use adk_session::SqliteRunStore;
use chrono::{DateTime, TimeZone, Utc};
use serde::{Deserialize, Serialize};
use serde_json::json;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const QUEUE: &str = "tasks";
const LEASE: Duration = Duration::from_secs(30);

const CASES: &[&str] = &[
    "chain",
    "advance-crash",
    "duplicate-submit",
    "cycle",
    "same-repo-enqueue",
    "same-repo-reject",
    "same-repo-interrupt",
    "retry",
    "attempts-exhausted",
    "fatal",
    "cancel-queued",
    "crash-recovery",
    "recovery-exhausted",
    "redo-after-done",
];

// region board
/// 业务任务板：应用自己的数据。运行队列不知道依赖关系。
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
struct Board {
    revision: u64,
    /// 同一个代码库的任务共用一个并发键；冲突时怎么办由这里决定
    on_conflict: String,
    tasks: Vec<Task>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Task {
    id: String,
    deps: Vec<String>,
    /// pending → queued → done / failed / cancelled
    state: String,
}

impl Board {
    /// "scan;lint;report:scan+lint"：分号隔开任务，冒号后是依赖。
    fn parse(spec: &str, on_conflict: &str) -> std::result::Result<Self, String> {
        let mut tasks: Vec<Task> = Vec::new();
        for item in spec.split(';').filter(|s| !s.is_empty()) {
            let (id, deps) = item.split_once(':').unwrap_or((item, ""));
            if tasks.iter().any(|t| t.id == id) {
                return Err(format!("duplicate_task:{id}"));
            }
            tasks.push(Task {
                id: id.into(),
                deps: deps
                    .split('+')
                    .filter(|d| !d.is_empty())
                    .map(String::from)
                    .collect(),
                state: "pending".into(),
            });
        }
        let board = Board {
            revision: 1,
            on_conflict: on_conflict.into(),
            tasks,
        };
        board.validate()?;
        Ok(board)
    }

    /// 依赖必须存在、不能有环：这是业务规则，队列不检查。
    fn validate(&self) -> std::result::Result<(), String> {
        for task in &self.tasks {
            for dep in &task.deps {
                if !self.tasks.iter().any(|t| &t.id == dep) {
                    return Err(format!("missing_dependency:{}->{dep}", task.id));
                }
            }
        }
        // 反复剥掉“依赖都已剥掉”的任务；剥不动还剩下的，就在环上
        let mut left: Vec<&Task> = self.tasks.iter().collect();
        loop {
            let before = left.len();
            let gone: Vec<String> = self
                .tasks
                .iter()
                .filter(|t| !left.iter().any(|l| l.id == t.id))
                .map(|t| t.id.clone())
                .collect();
            left.retain(|t| !t.deps.iter().all(|d| gone.contains(d)));
            if left.is_empty() {
                return Ok(());
            }
            if left.len() == before {
                let ids: Vec<&str> = left.iter().map(|t| t.id.as_str()).collect();
                return Err(format!("cycle:{}", ids.join("+")));
            }
        }
    }

    fn load(dir: &Path) -> Result<Self> {
        Ok(serde_json::from_slice(&fs::read(dir.join("tasks.json"))?)?)
    }

    /// 先写临时文件再改名：进程在中途退出，旧文件仍然完整。
    fn save(&mut self, dir: &Path) -> Result<()> {
        self.revision += 1;
        let tmp = dir.join("tasks.json.tmp");
        fs::write(&tmp, serde_json::to_vec_pretty(self)?)?;
        fs::rename(tmp, dir.join("tasks.json"))?;
        Ok(())
    }
}
// endregion board

// region store
fn at(seconds: i64) -> DateTime<Utc> {
    Utc.with_ymd_and_hms(2026, 11, 28, 9, 0, 0).unwrap() + chrono::Duration::seconds(seconds)
}

/// 每一步都像一个新进程：从目录里的 SQLite 文件重新打开运行队列，时钟停在注入的时刻。
async fn open_store(dir: &Path, seconds: i64) -> Result<SqliteRunStore> {
    let url = format!("sqlite:{}?mode=rwc", dir.join("runs.db").display());
    let store = SqliteRunStore::new(&url)
        .await?
        .with_clock(Arc::new(ManualClock::new(at(seconds))));
    store.migrate().await?;
    Ok(store)
}

fn task_of(record: &RunRecord) -> String {
    record.input["task"].as_str().unwrap_or("?").to_owned()
}

fn state_name(state: RunState) -> String {
    format!("{state:?}").to_lowercase()
}

/// 一个可以开始的任务对应一个 durable run：幂等键是任务 ID，同一代码库的任务共用并发键。
fn new_run(task: &str, on_conflict: &str) -> NewRun {
    let policy = match on_conflict {
        "reject" => OnConflict::Reject,
        "interrupt" => OnConflict::Interrupt,
        _ => OnConflict::Enqueue,
    };
    NewRun::new(QUEUE, "r12", "user", "task_worker", json!({ "task": task }))
        .with_idempotency_key(format!("task:{task}"))
        .with_concurrency_key("repo:demo", policy)
        .with_max_attempts(2)
}
// endregion store

// region advance
/// 推进任务板：先把运行队列里已经结束的运行同步回任务状态，再给依赖都完成的任务入队。
async fn advance(
    dir: &Path,
    seconds: i64,
    crash_before_save: bool,
    lines: &mut Vec<String>,
) -> Result<()> {
    let store = open_store(dir, seconds).await?;
    let mut board = Board::load(dir)?;
    let runs = store.list(RunFilter::default().queue(QUEUE)).await?;
    for task in board.tasks.iter_mut() {
        // 同一个任务可能有过几次运行（被打断后重新入队），看最新的那次
        if let Some(run) = runs.iter().rev().find(|r| task_of(r) == task.id) {
            task.state = match run.state {
                RunState::Completed => "done",
                RunState::Failed => "failed",
                RunState::Cancelled => "cancelled",
                _ => "queued",
            }
            .into();
        }
    }
    let done: Vec<String> = board
        .tasks
        .iter()
        .filter(|t| t.state == "done")
        .map(|t| t.id.clone())
        .collect();
    let ready: Vec<String> = board
        .tasks
        .iter()
        .filter(|t| t.state == "pending" && t.deps.iter().all(|d| done.contains(d)))
        .map(|t| t.id.clone())
        .collect();
    for id in ready {
        let (verdict, state) = match store.enqueue(new_run(&id, &board.on_conflict)).await? {
            Enqueued::Created(_) => ("created".to_string(), "queued"),
            // 幂等键已经有运行：不再新建，任务状态照那次运行的结果
            Enqueued::Existing(r) => (
                format!("existing({})", state_name(r.state)),
                match r.state {
                    RunState::Completed => "done",
                    RunState::Failed => "failed",
                    RunState::Cancelled => "cancelled",
                    _ => "queued",
                },
            ),
            Enqueued::Rejected { .. } => ("rejected(repo:demo busy)".to_string(), "pending"),
        };
        lines.push(format!("[advance] enqueue {id}: {verdict}"));
        if let Some(task) = board.tasks.iter_mut().find(|t| t.id == id) {
            task.state = state.into();
        }
    }
    if crash_before_save {
        // 入队已经提交，任务板还没保存：进程在这里退出
        lines.push("[advance] process exits before saving the board".into());
        return Ok(());
    }
    board.save(dir)?;
    lines.push(format!("[board] {}", board_line(&board)));
    Ok(())
}

fn board_line(board: &Board) -> String {
    board
        .tasks
        .iter()
        .map(|t| format!("{}:{}", t.id, t.state))
        .collect::<Vec<_>>()
        .join(",")
}
// endregion advance

// region work
/// 工作者：认领一个运行，执行任务体（写一个文件），再按结果结束这次尝试。
/// `fail` 让这次尝试失败（retryable 会在 10 秒后重新入队），`crash` 认领后不结束就退出，
/// `hold` 认领后还在做（场景里稍后由它自己结束）。
async fn work(
    dir: &Path,
    seconds: i64,
    fail: Option<&str>,
    crash: bool,
    hold: bool,
    lines: &mut Vec<String>,
) -> Result<Option<(String, u64)>> {
    let store = open_store(dir, seconds).await?;
    let Some(claimed) = store.claim(QUEUE, "worker-a", LEASE).await? else {
        lines.push("[work] nothing claimable".into());
        return Ok(None);
    };
    let task = task_of(&claimed.record);
    lines.push(format!(
        "[work] claimed {task} attempt={} epoch={}",
        claimed.record.attempt, claimed.epoch
    ));
    if crash {
        lines.push("[work] process exits before finishing".into());
        return Ok(Some((claimed.record.run_id, claimed.epoch)));
    }
    if hold {
        lines.push("[work] still working (has not finished yet)".into());
        return Ok(Some((claimed.record.run_id, claimed.epoch)));
    }
    let outcome = match fail {
        Some("retryable") => RunOutcome::Failed {
            error: "build cache unavailable".into(),
            retryable: true,
            backoff: Some(Duration::from_secs(10)),
        },
        Some(_) => RunOutcome::Failed {
            error: "unsupported repository layout".into(),
            retryable: false,
            backoff: None,
        },
        None => {
            fs::create_dir_all(dir.join("out"))?;
            fs::write(
                dir.join("out").join(format!("{task}.txt")),
                format!("{task} done by attempt {}\n", claimed.record.attempt),
            )?;
            RunOutcome::Completed(json!({ "output": format!("out/{task}.txt") }))
        }
    };
    let finished = store
        .finish(&claimed.record.run_id, claimed.epoch, outcome)
        .await?;
    lines.push(format!(
        "[work] finished {task}: {}",
        state_name(finished.state)
    ));
    Ok(Some((claimed.record.run_id, claimed.epoch)))
}
// endregion work

async fn cancel(dir: &Path, seconds: i64, task: &str, lines: &mut Vec<String>) -> Result<()> {
    let store = open_store(dir, seconds).await?;
    let runs = store.list(RunFilter::default().queue(QUEUE)).await?;
    let run = runs
        .iter()
        .rev()
        .find(|r| task_of(r) == task)
        .ok_or("no run for task")?;
    store.request_cancel(&run.run_id).await?;
    lines.push(format!("[cancel] requested for {task}"));
    Ok(())
}

async fn runs_line(dir: &Path) -> Result<String> {
    let store = open_store(dir, 0).await?;
    let runs = store.list(RunFilter::default().queue(QUEUE)).await?;
    let mut by_task: BTreeMap<String, Vec<String>> = BTreeMap::new();
    for run in runs {
        by_task.entry(task_of(&run)).or_default().push(format!(
            "{}@{}",
            state_name(run.state),
            run.attempt
        ));
    }
    Ok(by_task
        .iter()
        .map(|(task, states)| format!("{task}:{}", states.join("+")))
        .collect::<Vec<_>>()
        .join(","))
}

/// 一条命令。`disk` 子命令里每条命令是一个独立进程；场景里每一步也都重新打开存储。
async fn step(
    dir: &Path,
    words: &[&str],
    lines: &mut Vec<String>,
) -> Result<Option<(String, u64)>> {
    lines.push(format!("--- {}", words.join(" ")));
    let flag = |name: &str| {
        words
            .iter()
            .position(|w| *w == name)
            .and_then(|i| words.get(i + 1).copied())
    };
    let seconds: i64 = flag("--at").map_or(Ok(0), str::parse)?;
    match words.first().copied() {
        Some("init") => {
            let spec = words.get(1).copied().unwrap_or("");
            let on_conflict = flag("--on-conflict").unwrap_or("enqueue");
            match Board::parse(spec, on_conflict) {
                Ok(mut board) => {
                    board.save(dir)?;
                    lines.push(format!("[board] {}", board_line(&board)));
                }
                Err(reason) => lines.push(format!("[init] rejected: {reason}")),
            }
        }
        Some("advance") => advance(dir, seconds, words.contains(&"--crash"), lines).await?,
        Some("work") => {
            return work(
                dir,
                seconds,
                flag("--fail"),
                words.contains(&"--crash"),
                words.contains(&"--hold"),
                lines,
            )
            .await;
        }
        Some("submit") => {
            // 直接提交一个任务（比如同一个 webhook 被投递了两次），不经过任务板
            let id = words.get(1).copied().unwrap_or("");
            let store = open_store(dir, seconds).await?;
            let verdict = match store.enqueue(new_run(id, "enqueue")).await? {
                Enqueued::Created(_) => "created".to_string(),
                Enqueued::Existing(r) => format!("existing({})", state_name(r.state)),
                Enqueued::Rejected { .. } => "rejected".to_string(),
            };
            lines.push(format!("[submit] {id}: {verdict}"));
        }
        Some("cancel") => cancel(dir, seconds, words.get(1).copied().unwrap_or(""), lines).await?,
        Some("show") => {
            if dir.join("tasks.json").exists() {
                lines.push(format!("[board] {}", board_line(&Board::load(dir)?)));
            }
            lines.push(format!("[runs] {}", runs_line(dir).await?));
            let store = open_store(dir, seconds).await?;
            for run in store.list(RunFilter::default().queue(QUEUE)).await? {
                if let Some(error) = &run.error {
                    lines.push(format!("[error] {}: {error}", task_of(&run)));
                }
            }
        }
        _ => return Err(format!("unknown command {words:?}").into()),
    }
    Ok(None)
}

fn script(scenario: &str) -> Vec<&'static str> {
    match scenario {
        "chain" => vec![
            "init scan;report:scan",
            "advance",
            "advance",
            "work",
            "advance",
            "work",
            "advance",
        ],
        "advance-crash" => vec!["init scan", "advance --crash", "advance"],
        "duplicate-submit" => vec!["submit scan", "submit scan", "show"],
        "cycle" => vec!["init a:b;b:a"],
        "same-repo-enqueue" => vec!["init scan;lint", "advance", "work --crash", "work", "show"],
        "same-repo-reject" => vec!["init scan;lint --on-conflict reject", "advance"],
        "same-repo-interrupt" => vec![
            "init scan;lint --on-conflict interrupt",
            "advance",
            "advance",
        ],
        "retry" => vec![
            "init scan",
            "advance",
            "work --fail retryable",
            "work --at 5",
            "work --at 10",
            "advance --at 10",
        ],
        "attempts-exhausted" => vec![
            "init scan",
            "advance",
            "work --fail retryable",
            "work --at 10 --fail retryable",
            "advance --at 10",
        ],
        "fatal" => vec!["init scan", "advance", "work --fail fatal", "advance"],
        "cancel-queued" => vec!["init scan", "advance", "cancel scan", "work", "advance"],
        // 第一个工作者认领后退出；租约过期后第二个工作者接管，正在做的时候第一个醒来写结果
        "crash-recovery" => vec![
            "init scan",
            "advance",
            "work --crash",
            "work --at 10",
            "work --at 31 --hold",
        ],
        // 两次认领都没做完：接管也算一次尝试，第三次认领时 max_attempts 已用完
        "recovery-exhausted" => vec![
            "init scan",
            "advance",
            "work --crash",
            "work --at 31 --crash",
            "work --at 62",
            "advance --at 62",
            "show --at 62",
        ],
        "redo-after-done" => vec!["init scan", "advance", "work", "advance", "submit scan"],
        _ => vec![],
    }
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let mut lines = Vec::new();
    let mut crashed: Vec<(String, u64)> = Vec::new();
    for line in script(scenario) {
        let words: Vec<&str> = line.split(' ').collect();
        let claimed = step(dir.path(), &words, &mut lines).await?;
        if words[0] == "work"
            && (words.contains(&"--crash") || words.contains(&"--hold"))
            && let Some(claim) = claimed
        {
            crashed.push(claim);
        }
    }
    let mut extra = String::new();
    if scenario == "crash-recovery" {
        let store = open_store(dir.path(), 40).await?;
        // 第一个工作者醒过来（纪元 1），第二个工作者还在做（纪元 2）：旧纪元的写入被拒绝
        let (run_id, old) = crashed.first().cloned().ok_or("no first claim")?;
        let late = store
            .finish(
                &run_id,
                old,
                RunOutcome::Completed(json!({ "by": "old worker" })),
            )
            .await;
        let verdict = match late {
            Ok(_) => "accepted".to_string(),
            Err(error) => error.code.to_string(),
        };
        lines.push(format!(
            "[late] old worker (epoch {old}) finishes while epoch 2 runs: {verdict}"
        ));
        // 第二个工作者正常做完：写产物、结束运行，再推进任务板
        let (run_id, current) = crashed.last().cloned().ok_or("no second claim")?;
        fs::create_dir_all(dir.path().join("out"))?;
        fs::write(dir.path().join("out/scan.txt"), "scan done by attempt 2\n")?;
        let done = store
            .finish(
                &run_id,
                current,
                RunOutcome::Completed(json!({ "by": "new worker" })),
            )
            .await?;
        lines.push(format!(
            "[work] epoch {current} finishes scan: {}",
            state_name(done.state)
        ));
        advance(dir.path(), 40, false, &mut lines).await?;
        extra = format!(" late_finish={verdict}");
    }
    let board = if dir.path().join("tasks.json").exists() {
        board_line(&Board::load(dir.path())?)
    } else {
        String::new()
    };
    let outputs = fs::read_dir(dir.path().join("out"))
        .map(|d| d.count())
        .unwrap_or(0);
    let summary = format!(
        "{scenario}: board=[{board}] runs=[{}] outputs={outputs}{extra}",
        runs_line(dir.path()).await?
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
        [disk, dir, rest @ ..] if disk == "disk" && !rest.is_empty() => {
            fs::create_dir_all(dir)?;
            let words: Vec<&str> = rest.iter().map(String::as_str).collect();
            let mut lines = Vec::new();
            let result = step(&PathBuf::from(dir), &words, &mut lines).await;
            for line in lines {
                println!("{line}");
            }
            result?;
            if words.contains(&"--crash") {
                // work：认领以后、结束以前退出，租约留在队列里；advance：入队以后、存任务板以前退出
                std::process::exit(9);
            }
            Ok(())
        }
        _ => Err(format!(
            "usage: task-system [{}] | disk DIR init SPEC|advance|submit TASK|work|cancel TASK|show [--at S] [--fail retryable|fatal] [--crash]",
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
    async fn dependencies_stay_in_the_board_and_runs_follow_them() {
        assert!(
            summary("chain").await.contains(
                "board=[scan:done,report:done] runs=[report:completed@1,scan:completed@1]"
            )
        );
        assert!(summary("cycle").await.contains("board=[] runs=[]"));
    }

    #[tokio::test]
    async fn the_idempotency_key_turns_a_repeat_into_the_same_run() {
        assert!(
            summary("duplicate-submit")
                .await
                .contains("runs=[scan:queued@0]")
        );
        assert!(
            summary("redo-after-done")
                .await
                .contains("board=[scan:done] runs=[scan:completed@1] outputs=1")
        );
        assert!(
            summary("advance-crash")
                .await
                .contains("board=[scan:queued] runs=[scan:queued@0]")
        );
    }

    #[tokio::test]
    async fn one_repository_runs_one_task_at_a_time() {
        assert!(
            summary("same-repo-enqueue")
                .await
                .contains("runs=[lint:queued@0,scan:running@1]")
        );
        assert!(summary("same-repo-reject").await.contains("lint:pending"));
        assert!(
            summary("same-repo-interrupt")
                .await
                .contains("runs=[lint:queued@0,scan:cancelled@0]")
        );
    }

    #[tokio::test]
    async fn failures_retries_cancellation_and_crashes_end_in_known_states() {
        assert!(summary("retry").await.contains("runs=[scan:completed@2]"));
        assert!(
            summary("attempts-exhausted")
                .await
                .contains("runs=[scan:failed@2]")
        );
        assert!(summary("fatal").await.contains("runs=[scan:failed@1]"));
        assert!(
            summary("cancel-queued")
                .await
                .contains("runs=[scan:cancelled@0]")
        );
        assert!(
            summary("crash-recovery")
                .await
                .ends_with("runs=[scan:completed@2] outputs=1 late_finish=run_store.stale_epoch")
        );
    }
}
