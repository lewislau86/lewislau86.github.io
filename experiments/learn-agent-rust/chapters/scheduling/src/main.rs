//! R14（ADK-Rust 3.0）：定时调度。
//!
//!   cargo run --locked                         全部场景的摘要
//!   cargo run --locked -- dst-gap              某个场景的完整轨迹（场景名见 CASES）
//!   cargo run --locked -- disk DIR register|tick|tick-crash|pause|resume|show [--at 时刻] ...   每条命令一个进程
//!
//! 每天早上 9 点（纽约时间）生成一份日报：一个 cron 调度。调度和它触发的运行都存在同一个 SQLite 文件里。
//! ADK-Rust 的 `DurableScheduler` 每次 tick 找出到期的调度，按错过触发的策略挑出要触发的时刻，
//! 每个时刻入队一个运行（幂等键是“调度 + 时刻”），再按修订号推进调度。
//! 时间由命令行注入（`ManualClock`）；本章只入队，不执行（执行见第 26 章）。
use std::{path::Path, sync::Arc, time::Duration};

use adk_core::{
    ManualClock,
    run_store::{DurableRunStore, Enqueued, NewRun, OnConflict, RunFilter},
    schedule::{MissedFirePolicy, Schedule, ScheduleSpec, ScheduleStore, plan_fires},
};
use adk_server::background::DurableScheduler;
use adk_session::{SqliteRunStore, SqliteScheduleStore};
use chrono::{DateTime, Timelike, Utc};
use chrono_tz::America::New_York;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const TZ: &str = "America/New_York";
const ID: &str = "daily_report";

const CASES: &[&str] = &[
    "daily",
    "late-within-grace",
    "missed-skip",
    "missed-fire-once",
    "missed-catch-up",
    "dst-gap",
    "dst-fold",
    "crash-before-advance",
    "lost-race",
    "re-register",
    "paused",
    "overlap",
    "invalid-cron",
    "one-shot",
];

fn parse(at: &str) -> Result<DateTime<Utc>> {
    Ok(DateTime::parse_from_rfc3339(at)?.with_timezone(&Utc))
}

/// 把 UTC 时刻写成纽约本地时间，看起来和 cron 表达式对得上；秒数不为 0 时才写秒。
fn local(at: DateTime<Utc>) -> String {
    let format = if at.second() == 0 {
        "%m-%dT%H:%M%:z"
    } else {
        "%m-%dT%H:%M:%S%:z"
    };
    at.with_timezone(&New_York).format(format).to_string()
}

// region stores
/// 调度和运行放在同一个 SQLite 文件里；每一步都重新打开，和一个新进程看到的一样。
async fn open(dir: &Path) -> Result<(Arc<SqliteScheduleStore>, Arc<SqliteRunStore>)> {
    let url = format!("sqlite:{}?mode=rwc", dir.join("schedule.db").display());
    let schedules = SqliteScheduleStore::new(&url).await?;
    schedules.migrate().await?;
    let runs = SqliteRunStore::new(&url).await?;
    runs.migrate().await?;
    Ok((Arc::new(schedules), Arc::new(runs)))
}
// endregion stores

// region register
/// 注册调度：cron 表达式在纽约时区解释；第一次触发时刻从“现在”往后找。
/// 每个副本启动时都会注册一次：已有同样的调度就沿用存着的下一次触发时刻，
/// 定义完全相同的 upsert 什么都不改（修订号不动），不会打断别的副本正在做的推进。
async fn register(
    dir: &Path,
    expr: &str,
    missed: MissedFirePolicy,
    overlap: bool,
    now: DateTime<Utc>,
) -> Result<String> {
    let (schedules, _) = open(dir).await?;
    let spec = if let Some(at) = expr.strip_prefix("at:") {
        ScheduleSpec::At(parse(at)?)
    } else {
        ScheduleSpec::Cron {
            expr: expr.into(),
            timezone: TZ.into(),
        }
    };
    let mut run = NewRun::new(
        "default",
        "r14",
        "ops",
        "reporter",
        serde_json::json!({ "text": "生成今天的日报" }),
    );
    if overlap {
        // 上一份日报还没结束（排队或执行中），这一次触发就不入队
        run = run.with_concurrency_key(ID, OnConflict::Reject);
    }
    let first = match spec.next_after(now) {
        Ok(first) => first,
        Err(error) => return Ok(format!("rejected: {}", error.code)),
    };
    let existing = schedules.get(ID).await?;
    let next = match &existing {
        Some(old) if old.spec == spec && old.missed == missed => old.next_fire_at,
        _ => first,
    };
    let mut schedule = Schedule::new(ID, spec, run, missed);
    if let Some(next) = next {
        schedule = schedule.with_next_fire_at(next);
    }
    if let Some(old) = &existing {
        schedule = schedule.with_paused(old.paused);
    }
    let stored = schedules.upsert(schedule).await?;
    let mut out = format!(
        "registered, rev={} next={}",
        stored.revision,
        stored
            .next_fire_at
            .map(local)
            .unwrap_or_else(|| "none".into())
    );
    if existing.is_some() && next != first {
        // 如果每次都从“现在”重算，到期还没触发的这一次就被悄悄跳过了
        let recomputed = first.map(local).unwrap_or_else(|| "none".into());
        out.push_str(&format!(" (kept; next_after(now) would be {recomputed})"));
    }
    Ok(out)
}
// endregion register

// region tick
/// 一次 tick：调度器用注入的时钟判断哪些调度到期，入队，推进。
async fn tick(dir: &Path, now: DateTime<Utc>) -> Result<String> {
    let (schedules, runs) = open(dir).await?;
    let scheduler = DurableScheduler::new(schedules.clone(), runs)
        .with_clock(Arc::new(ManualClock::new(now)))
        .with_grace(Duration::from_secs(60));
    let result = scheduler.tick().await?;
    let next = schedules
        .get(ID)
        .await?
        .and_then(|s| s.next_fire_at)
        .map(local)
        .unwrap_or_else(|| "none".into());
    Ok(format!(
        "enqueued={} existing={} rejected={} advanced={} lost_race={} next={next}",
        result.enqueued, result.existing, result.rejected, result.advanced, result.lost_race
    ))
}

/// 手动走一遍 tick 的前两步（规划、入队），在推进调度之前“崩溃”。
/// 这里直接按 ID 读调度，没有像 tick 那样先筛到期、未暂停的调度。
async fn tick_crash(dir: &Path, now: DateTime<Utc>) -> Result<String> {
    let (schedules, runs) = open(dir).await?;
    let schedule = schedules.get(ID).await?.ok_or("no schedule")?;
    let due = schedule.next_fire_at.ok_or("not scheduled")?;
    let plan = plan_fires(
        &schedule.spec,
        schedule.missed,
        due,
        now,
        Duration::from_secs(60),
    )?;
    let mut keys = Vec::new();
    for fire_time in &plan.fire_times {
        let run = schedule.run_for(*fire_time);
        keys.extend(run.idempotency_key.clone());
        runs.enqueue(run).await?;
    }
    Ok(format!(
        "enqueued {} run(s) [{}], process exits before advancing",
        keys.len(),
        keys.join(",")
    ))
}
// endregion tick

/// 运行队列里这个调度入队过的运行：按触发时刻列出（幂等键里带着时刻）。
async fn fired(dir: &Path) -> Result<Vec<String>> {
    let (_, runs) = open(dir).await?;
    let prefix = format!("schedule:{ID}:");
    let mut times: Vec<DateTime<Utc>> = runs
        .list(RunFilter::default().queue("default"))
        .await?
        .into_iter()
        .filter_map(|r| r.idempotency_key)
        .filter_map(|k| k.strip_prefix(&prefix).and_then(|t| parse(t).ok()))
        .collect();
    times.sort();
    Ok(times.into_iter().map(local).collect())
}

fn policy(name: &str) -> MissedFirePolicy {
    match name {
        "fire-once" => MissedFirePolicy::FireOnce,
        "catch-up" => MissedFirePolicy::CatchUp(2),
        _ => MissedFirePolicy::Skip,
    }
}

/// 一条命令。`disk` 子命令里每条命令是一个独立进程；场景里每一步也都重新打开存储。
async fn step(dir: &Path, words: &[&str], lines: &mut Vec<String>) -> Result<()> {
    let flag = |name: &str| {
        words
            .iter()
            .position(|w| *w == name)
            .and_then(|i| words.get(i + 1).copied())
    };
    let now = parse(flag("--at").unwrap_or("2026-03-02T08:00:00-05:00"))?;
    let label = format!("--- {} @ {}", words[0], local(now));
    let out = match words[0] {
        "register" => {
            register(
                dir,
                words.get(1).copied().unwrap_or("0 9 * * *"),
                policy(flag("--missed").unwrap_or("skip")),
                flag("--overlap") == Some("reject"),
                now,
            )
            .await?
        }
        "tick" => tick(dir, now).await?,
        "tick-crash" => tick_crash(dir, now).await?,
        "pause" | "resume" => {
            let (schedules, _) = open(dir).await?;
            let s = schedules.set_paused(ID, words[0] == "pause").await?;
            format!(
                "paused={} next={}",
                s.paused,
                s.next_fire_at.map(local).unwrap_or_else(|| "none".into())
            )
        }
        "show" => {
            let (schedules, _) = open(dir).await?;
            let next = schedules
                .get(ID)
                .await?
                .map(|s| {
                    format!(
                        "rev={} next={}",
                        s.revision,
                        s.next_fire_at.map(local).unwrap_or_else(|| "none".into())
                    )
                })
                .unwrap_or_else(|| "no schedule".into());
            format!("{next} fired=[{}]", fired(dir).await?.join(","))
        }
        other => return Err(format!("unknown command {other}").into()),
    };
    lines.push(format!("{label}\n{out}"));
    Ok(())
}

fn script(scenario: &str) -> Vec<String> {
    let day = |d: u32, hm: &str| format!("--at 2026-03-{d:02}T{hm}:00-05:00");
    let s = |parts: &[&str]| parts.join(" ");
    match scenario {
        // 3 月 2 日 8:00 注册每天 9:00；8:59 还没到；9:00 触发；同一时刻再 tick 一次，不会重复
        "daily" => vec![
            s(&["register", "0 9 * * *", &day(2, "08:00")]),
            s(&["tick", &day(2, "08:59")]),
            s(&["tick", &day(2, "09:00")]),
            s(&["tick", &day(2, "09:00")]),
            s(&["tick", &day(3, "09:00")]),
        ],
        // 调度器晚了 45 秒才 tick：还在 60 秒宽限内，Skip 照样触发
        "late-within-grace" => vec![
            s(&["register", "0 9 * * *", &day(2, "08:00")]),
            s(&["tick", "--at 2026-03-02T09:00:45-05:00"]),
        ],
        // 停机三天，3 月 5 日 9:30 才恢复（晚了 30 分钟，超过 60 秒的宽限）
        "missed-skip" => vec![
            s(&[
                "register",
                "0 9 * * *",
                "--missed",
                "skip",
                &day(2, "08:00"),
            ]),
            s(&["tick", &day(5, "09:30")]),
        ],
        "missed-fire-once" => vec![
            s(&[
                "register",
                "0 9 * * *",
                "--missed",
                "fire-once",
                &day(2, "08:00"),
            ]),
            s(&["tick", &day(5, "09:30")]),
        ],
        "missed-catch-up" => vec![
            s(&[
                "register",
                "0 9 * * *",
                "--missed",
                "catch-up",
                &day(2, "08:00"),
            ]),
            s(&["tick", &day(5, "09:30")]),
        ],
        // 每天 2:30：3 月 8 日夏令时开始，2:00 直接跳到 3:00，那天没有 2:30
        "dst-gap" => vec![
            s(&["register", "30 2 * * *", &day(7, "00:00")]),
            s(&["tick", "--at 2026-03-07T02:30:00-05:00"]),
            s(&["tick", "--at 2026-03-08T04:00:00-04:00"]),
            s(&["tick", "--at 2026-03-09T02:30:00-04:00"]),
        ],
        // 11 月 1 日夏令时结束，1:00–2:00 出现两次：每天 1:30 只触发一次（第一次）
        "dst-fold" => vec![
            s(&["register", "30 1 * * *", "--at 2026-10-31T12:00:00-04:00"]),
            s(&["tick", "--at 2026-11-01T01:30:00-04:00"]),
            s(&["tick", "--at 2026-11-01T01:30:00-05:00"]),
            s(&["tick", "--at 2026-11-02T01:30:00-05:00"]),
        ],
        // 一个进程入队以后、推进以前崩溃；下一个进程接着 tick：同一时刻的运行已存在，不会再入队
        "crash-before-advance" => vec![
            s(&["register", "0 9 * * *", &day(2, "08:00")]),
            s(&["tick-crash", &day(2, "09:00")]),
            s(&["tick", &day(2, "09:00")]),
            s(&["show", &day(2, "09:00")]),
        ],
        "lost-race" => vec![s(&["register", "0 9 * * *", &day(2, "08:00")])],
        // 服务 8:30 停机，9:05 重启：启动时照例再注册一遍，然后 tick
        "re-register" => vec![
            s(&[
                "register",
                "0 9 * * *",
                "--missed",
                "fire-once",
                &day(2, "08:00"),
            ]),
            s(&[
                "register",
                "0 9 * * *",
                "--missed",
                "fire-once",
                &day(2, "09:05"),
            ]),
            s(&["tick", &day(2, "09:05")]),
        ],
        // 暂停期间不触发也不推进；3 月 4 日 9:00 恢复，错过触发的策略（Skip）决定补不补
        "paused" => vec![
            s(&["register", "0 9 * * *", &day(2, "08:00")]),
            s(&["pause", &day(2, "08:00")]),
            s(&["tick", &day(2, "09:00")]),
            s(&["tick", &day(3, "09:00")]),
            s(&["resume", &day(4, "09:00")]),
            s(&["tick", &day(4, "09:00")]),
        ],
        // 没有 worker 在跑：3 月 2 日的运行还在排队，3 月 3 日的触发被并发键拒绝
        "overlap" => vec![
            s(&[
                "register",
                "0 9 * * *",
                "--overlap",
                "reject",
                &day(2, "08:00"),
            ]),
            s(&["tick", &day(2, "09:00")]),
            s(&["tick", &day(3, "09:00")]),
        ],
        "invalid-cron" => vec![s(&["register", "0 25 * * *", &day(2, "08:00")])],
        "one-shot" => vec![
            s(&["register", "at:2026-03-02T09:00:00-05:00", &day(2, "08:00")]),
            s(&["tick", &day(2, "09:00")]),
            s(&["tick", &day(3, "09:00")]),
        ],
        _ => vec![],
    }
}

/// 两个副本：A 读到调度（修订号 r），B 先完成一次 tick（入队并推进到 r+1）；
/// A 接着走 tick 的三步：规划出同一个时刻，入队拿到 B 建好的运行，拿 r 推进时比较修订号失败。
async fn lost_race(dir: &Path, lines: &mut Vec<String>) -> Result<()> {
    let (schedules, runs) = open(dir).await?;
    let now = parse("2026-03-02T09:00:00-05:00")?;
    let seen = schedules.get(ID).await?.ok_or("no schedule")?;
    lines.push(format!(
        "--- replica A reads the schedule\nrev={}",
        seen.revision
    ));
    lines.push(format!("--- replica B ticks\n{}", tick(dir, now).await?));
    let due = seen.next_fire_at.ok_or("not scheduled")?;
    let plan = plan_fires(&seen.spec, seen.missed, due, now, Duration::from_secs(60))?;
    for fire_time in &plan.fire_times {
        let outcome = match runs.enqueue(seen.run_for(*fire_time)).await? {
            Enqueued::Created(_) => "created",
            Enqueued::Existing(_) => "existing",
            Enqueued::Rejected { .. } => "rejected",
        };
        lines.push(format!(
            "--- replica A enqueues {}\n{outcome}",
            local(*fire_time)
        ));
    }
    let ok = schedules
        .advance(ID, seen.revision, plan.next_fire_at)
        .await?;
    lines.push(format!(
        "--- replica A advances with rev={}\nadvanced={ok}",
        seen.revision
    ));
    Ok(())
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let mut lines = Vec::new();
    for line in script(scenario) {
        let mut words: Vec<&str> = Vec::new();
        // cron 表达式含空格：第二个参数到 "--" 之前合成一个
        let parts: Vec<&str> = line.split(' ').collect();
        let cut = parts
            .iter()
            .position(|p| p.starts_with("--"))
            .unwrap_or(parts.len());
        let joined = parts[1..cut].join(" ");
        words.push(parts[0]);
        if !joined.is_empty() {
            words.push(&joined);
        }
        words.extend(&parts[cut..]);
        step(dir.path(), &words, &mut lines).await?;
    }
    if scenario == "lost-race" {
        lost_race(dir.path(), &mut lines).await?;
    }
    let (schedules, _) = open(dir.path()).await?;
    let next = schedules
        .get(ID)
        .await?
        .map(|s| {
            format!(
                "{}{}",
                s.next_fire_at.map(local).unwrap_or_else(|| "none".into()),
                if s.paused { "(paused)" } else { "" }
            )
        })
        .unwrap_or_else(|| "-".into());
    let summary = format!(
        "{scenario}: fired=[{}] next={}",
        fired(dir.path()).await?.join(","),
        next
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
            std::fs::create_dir_all(dir)?;
            let words: Vec<&str> = rest.iter().map(String::as_str).collect();
            let mut lines = Vec::new();
            step(Path::new(dir), &words, &mut lines).await?;
            for line in lines {
                println!("{line}");
            }
            if words[0] == "tick-crash" {
                std::process::exit(9);
            }
            Ok(())
        }
        _ => Err(format!(
            "usage: scheduling [{}] | disk DIR register EXPR|tick|tick-crash|pause|resume|show [--at RFC3339] [--missed skip|fire-once|catch-up] [--overlap reject]",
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
    async fn a_daily_schedule_fires_once_per_occurrence() {
        assert!(
            summary("daily")
                .await
                .contains("fired=[03-02T09:00-05:00,03-03T09:00-05:00] next=03-04T09:00-05:00")
        );
        assert!(
            summary("late-within-grace")
                .await
                .contains("fired=[03-02T09:00-05:00]")
        );
        assert!(summary("one-shot").await.ends_with("next=none"));
        let (lines, _) = run("re-register").await.unwrap();
        assert!(
            lines
                .iter()
                .any(|l| l.contains("rev=1 next=03-02T09:00-05:00 (kept;"))
        );
    }

    #[tokio::test]
    async fn the_missed_fire_policy_decides_what_a_late_tick_fires() {
        assert!(summary("missed-skip").await.contains("fired=[]"));
        assert!(
            summary("missed-fire-once")
                .await
                .contains("fired=[03-05T09:00-05:00]")
        );
        assert!(
            summary("missed-catch-up")
                .await
                .contains("fired=[03-04T09:00-05:00,03-05T09:00-05:00]")
        );
    }

    #[tokio::test]
    async fn daylight_saving_skips_the_missing_time_and_fires_a_repeated_one_once() {
        assert!(
            summary("dst-gap")
                .await
                .contains("fired=[03-07T02:30-05:00,03-09T02:30-04:00]")
        );
        assert!(
            summary("dst-fold")
                .await
                .contains("fired=[11-01T01:30-04:00,11-02T01:30-05:00]")
        );
    }

    #[tokio::test]
    async fn replicas_crashes_and_pauses_never_double_fire() {
        assert!(
            summary("crash-before-advance")
                .await
                .contains("fired=[03-02T09:00-05:00] next=03-03T09:00-05:00")
        );
        let (lines, _) = run("lost-race").await.unwrap();
        assert!(lines.iter().any(|l| l.ends_with("advanced=false")));
        assert!(
            summary("paused")
                .await
                .contains("fired=[03-04T09:00-05:00]")
        );
        assert!(
            summary("overlap")
                .await
                .contains("fired=[03-02T09:00-05:00]")
        );
        assert!(summary("invalid-cron").await.contains("next=-"));
    }
}
