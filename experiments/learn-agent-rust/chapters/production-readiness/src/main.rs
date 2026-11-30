//! P04（ADK-Rust 3.0）：生产准入与演练。
//!
//!   P04_PG_BIN=… cargo run --locked                 全部场景的摘要（自建两个临时集群）
//!   P04_PG_BIN=… cargo run --locked -- kill-switch  某个场景的完整轨迹（场景名见 CASES）
//!
//! 两个临时 PostgreSQL 集群：**数据面**放会话事件与签名审计日志，**控制面**放急停开关的状态
//! （`PostgresGovernanceStateStore`），也用作恢复演练的目标。每一步是本程序的一个独立子进程。
//!
//! 第一部分是运行时的止损与留痕：跨进程的急停开关（冻结、一轮中途冻结、控制面失联时失败即关闭），
//! 审计写不进去时拒绝动作，签名审计日志的离线验证与篡改检测。
//! 第二部分是数据库演练：旧程序遇到更新的表结构拒绝启动、应用迁移失败回滚、
//! 逻辑备份恢复到另一个集群、损坏的备份。模型是按脚本回复的替身。
mod cluster;
mod trace;

use std::{
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::Arc,
    time::Duration,
};

use adk_agent::LlmAgentBuilder;
use adk_auth::signed_audit::{AuditExport, AuditLog, AuditSigner, Ed25519Signer, NoteVerifier};
use adk_core::{
    Content, GovernanceControl, GovernanceMirrorConfig, RunConfig, ToolContext, ToolEffect,
    audit_log::{AuditFailureMode, AuditLogStore, AuditRecordDraft, AuditRecorder, AuditTrail},
};
use adk_model::{ScriptedLlm, ScriptedResponse};
use adk_runner::Runner;
use adk_session::{
    CreateRequest, GetRequest, PostgresAuditLogStore, PostgresGovernanceStateStore,
    PostgresSessionService, SessionService,
};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use cluster::{Cluster, Result};
use futures::StreamExt;
use serde_json::{Value, json};
use sqlx::postgres::{PgPool, PgPoolOptions};

const APP: &str = "p04";
const USER: &str = "reader";
const LOG_ID: &str = "p04";

const CASES: &[&str] = &[
    "kill-switch",
    "freeze-mid-run",
    "control-plane-lost",
    "audit-block",
    "audit-verify",
    "schema-ahead",
    "app-migration",
    "backup-restore",
    "corrupt-backup",
];

async fn pool(url: &str) -> Result<PgPool> {
    Ok(PgPoolOptions::new()
        .max_connections(4)
        .acquire_timeout(Duration::from_secs(2))
        .connect(url)
        .await?)
}

// region kill-switch
/// 跨进程的急停开关：状态在控制面数据库里，每个进程的控制对象每 100 毫秒读一次；
/// 超过 500 毫秒读不到，就当成已冻结（失败即关闭）。
async fn kill_switch(control_url: &str) -> Result<GovernanceControl> {
    let store = PostgresGovernanceStateStore::from_pool(pool(control_url).await?);
    store.migrate().await?;
    let control = GovernanceControl::mirrored(
        Arc::new(store),
        GovernanceMirrorConfig::default()
            .with_poll_interval(Duration::from_millis(100))
            .with_max_staleness(Duration::from_millis(500)),
    );
    control.refresh().await?;
    control.spawn_mirror();
    Ok(control)
}
// endregion kill-switch

// region audit
/// 签名审计日志：记录存在数据面的 PostgreSQL 里，每次检查点用 Ed25519 签名。
/// 固定的种子只为让实验可以复现；真实部署把私钥放在 KMS / HSM 里。
fn signer() -> Result<Ed25519Signer> {
    Ok(Ed25519Signer::from_seed("p04-audit", [7u8; 32])?)
}

async fn signed_log(url: &str) -> Result<Arc<AuditLog>> {
    let store = PostgresAuditLogStore::from_pool(pool(url).await?);
    store.migrate().await?;
    Ok(Arc::new(
        AuditLog::builder(Arc::new(store), LOG_ID, Arc::new(signer()?))
            .open()
            .await?,
    ))
}

/// 一个写不进去的审计记录器，模拟审计存储不可用。
struct Unavailable;

#[async_trait]
impl AuditRecorder for Unavailable {
    fn digest(&self, value: &Value) -> String {
        format!("len:{}", value.to_string().len())
    }

    async fn record(&self, _draft: AuditRecordDraft) -> adk_core::Result<()> {
        Err(adk_core::AdkError::new(
            adk_core::ErrorComponent::Auth,
            adk_core::ErrorCategory::Unavailable,
            "audit_store.unavailable",
            "the audit store cannot be reached",
        ))
    }
}
// endregion audit

fn read_file(dir: &Path, slow: bool) -> FunctionTool {
    let dir = dir.to_path_buf();
    FunctionTool::new(
        "read_file",
        "读练习目录里的一个文件。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let dir = dir.clone();
            async move {
                let mut reads = std::fs::read_to_string(dir.join("reads")).unwrap_or_default();
                reads.push('x');
                let _ = std::fs::write(dir.join("reads"), reads);
                if slow {
                    // 告诉主控“工具在跑”，等它做完手脚再返回
                    let _ = std::fs::write(dir.join("reached"), "");
                    while !dir.join("go").exists() {
                        tokio::time::sleep(Duration::from_millis(20)).await;
                    }
                }
                let path = args["path"].as_str().unwrap_or_default();
                Ok(json!({ "content": std::fs::read_to_string(dir.join(path)).unwrap_or_default() }))
            }
        },
    )
    .with_effect(ToolEffect::ReadOnly)
}

// region steps
async fn step(args: &[String]) -> Result<()> {
    let data = std::env::var("P04_DATA_URL")?;
    let control_url = std::env::var("P04_CONTROL_URL")?;
    let dir = PathBuf::from(std::env::var("P04_DIR")?);
    let flag = |name: &str| {
        args.iter()
            .position(|a| a == name)
            .and_then(|i| args.get(i + 1))
            .cloned()
    };
    match args.first().map(String::as_str) {
        Some("run") => {
            let session = flag("--session").unwrap_or_else(|| "s1".into());
            let sessions = Arc::new(PostgresSessionService::from_pool(pool(&data).await?));
            sessions.migrate().await?;
            let request = GetRequest {
                app_name: APP.into(),
                user_id: USER.into(),
                session_id: session.clone(),
                num_recent_events: None,
                after: None,
            };
            if sessions.get(request).await.is_err() {
                sessions
                    .create(CreateRequest {
                        app_name: APP.into(),
                        user_id: USER.into(),
                        session_id: Some(session.clone()),
                        state: Default::default(),
                    })
                    .await?;
            }
            let control = kill_switch(&control_url).await?;
            let mut config = RunConfig::builder().governance(control);
            let mut log = None;
            match flag("--audit").as_deref() {
                Some("signed") => {
                    let signed = signed_log(&data).await?;
                    config = config.audit(AuditTrail::new(signed.clone()));
                    log = Some(signed);
                }
                Some("unavailable-block") => {
                    config = config.audit(AuditTrail::new(Arc::new(Unavailable)))
                }
                Some("unavailable-warn") => {
                    config = config.audit(
                        AuditTrail::new(Arc::new(Unavailable))
                            .with_failure_mode(AuditFailureMode::Warn),
                    )
                }
                _ => {}
            }
            let script = vec![
                ScriptedResponse::function_call("read_file", json!({ "path": "README.md" })),
                ScriptedResponse::text("启动命令是 cargo run。"),
            ];
            let agent = LlmAgentBuilder::new("assistant")
                .instruction("读 README.md，回答启动命令。")
                .model(Arc::new(ScriptedLlm::new("scripted", script)))
                .tool(Arc::new(read_file(
                    &dir,
                    args.iter().any(|a| a == "--slow"),
                )))
                .build()?;
            let runner = Runner::builder()
                .app_name(APP)
                .agent(Arc::new(agent))
                .session_service(sessions)
                .without_intra_compaction()
                .build()?;
            let mut events = runner
                .run_with_config(
                    USER.try_into()?,
                    session.as_str().try_into()?,
                    Content::new("user").with_text("启动命令是什么？"),
                    Some(config.build()),
                )
                .await?;
            let mut failed = None;
            while let Some(event) = events.next().await {
                match event {
                    Ok(event) => trace::event_lines(&event)
                        .iter()
                        .filter(|l| !l.ends_with("] final"))
                        .for_each(|l| println!("{l}")),
                    Err(e) => {
                        println!("[error] {}", e.code);
                        failed = Some(e.code.to_string());
                        break;
                    }
                }
            }
            if let Some(log) = log {
                // 每个回合结束后（包括以错误结束的回合）签一个检查点，之前的记录都能离线验证
                log.checkpoint().await?;
            }
            if failed.is_some() {
                std::process::exit(3);
            }
        }
        Some("freeze") => {
            let control = kill_switch(&control_url).await?;
            control
                .freeze_replicated(args.get(1).cloned().unwrap_or_default(), None)
                .await?;
            println!(
                "[operator] frozen: {}",
                args.get(1).map(String::as_str).unwrap_or("")
            );
        }
        Some("unfreeze") => {
            kill_switch(&control_url)
                .await?
                .unfreeze_replicated(None)
                .await?;
            println!("[operator] unfrozen");
        }
        Some("verify-audit") => {
            let store = PostgresAuditLogStore::from_pool(pool(&data).await?);
            let export = AuditExport::from_store(&store as &dyn AuditLogStore, LOG_ID).await?;
            let trusted: NoteVerifier = signer()?.verifier_key().parse()?;
            let report = export.verify(&[trusted]);
            let mut kinds: Vec<String> = report
                .failures
                .iter()
                .map(|f| format!("{:?}", f.kind))
                .collect();
            kinds.sort();
            kinds.dedup();
            println!(
                "[audit] records={} signed={} valid={} failures={kinds:?}",
                report.records,
                report.verified_size,
                report.is_valid()
            );
        }
        Some("migrate") => {
            let sessions = PostgresSessionService::from_pool(pool(&data).await?);
            match sessions.migrate().await {
                Ok(()) => println!(
                    "[startup] session schema version {}",
                    sessions.schema_version().await?
                ),
                Err(e) => {
                    println!("[startup] refused: {}", e.message);
                    std::process::exit(4);
                }
            }
        }
        Some("app-migrate") => {
            let fault = args.iter().any(|a| a == "--fault");
            println!("{}", app_migrate(&pool(&data).await?, fault).await?);
        }
        Some("sessions") => {
            let sessions = PostgresSessionService::from_pool(pool(&data).await?);
            for session in ["s1", "s2"] {
                let found = sessions
                    .get(GetRequest {
                        app_name: APP.into(),
                        user_id: USER.into(),
                        session_id: session.into(),
                        num_recent_events: None,
                        after: None,
                    })
                    .await;
                match found {
                    Ok(s) => println!("[sessions] {session}: {} events", s.events().all().len()),
                    Err(_) => println!("[sessions] {session}: missing"),
                }
            }
        }
        _ => return Err(format!("unknown step {args:?}").into()),
    }
    Ok(())
}
// endregion steps

// region app-migration
/// 应用自己的一张表从格式 1 升到格式 2：加一列、回填、记版本，全部在一个事务里。
/// `fault` 在所有语句执行完、提交之前返回错误，事务随之回滚。
async fn app_migrate(pool: &PgPool, fault: bool) -> Result<String> {
    sqlx::query("CREATE TABLE IF NOT EXISTS app_schema(version INTEGER NOT NULL)")
        .execute(pool)
        .await?;
    sqlx::query("CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, body TEXT NOT NULL)")
        .execute(pool)
        .await?;
    sqlx::query("INSERT INTO app_schema SELECT 1 WHERE NOT EXISTS (SELECT 1 FROM app_schema)")
        .execute(pool)
        .await?;
    sqlx::query(
        "INSERT INTO reports VALUES (1, 'apples=7'), (2, 'pears=11') ON CONFLICT DO NOTHING",
    )
    .execute(pool)
    .await?;
    let mut tx = pool.begin().await?;
    let version: i32 = sqlx::query_scalar("SELECT version FROM app_schema FOR UPDATE")
        .fetch_one(&mut *tx)
        .await?;
    if version == 2 {
        return Ok("[app] already at format 2".into());
    }
    sqlx::query("ALTER TABLE reports ADD COLUMN status TEXT")
        .execute(&mut *tx)
        .await?;
    sqlx::query("UPDATE reports SET status = 'reviewed'")
        .execute(&mut *tx)
        .await?;
    sqlx::query("UPDATE app_schema SET version = 2")
        .execute(&mut *tx)
        .await?;
    if fault {
        // 提交之前出错：tx 被丢弃，PostgreSQL 回滚包括 ALTER TABLE 在内的全部语句
        drop(tx);
        return Ok("[app] migration failed before commit".into());
    }
    tx.commit().await?;
    Ok("[app] migrated to format 2".into())
}

async fn app_state(url: &str) -> Result<String> {
    let pool = pool(url).await?;
    let version: i32 = sqlx::query_scalar("SELECT version FROM app_schema")
        .fetch_one(&pool)
        .await?;
    let rows: i64 = sqlx::query_scalar("SELECT count(*) FROM reports")
        .fetch_one(&pool)
        .await?;
    let status: i64 = sqlx::query_scalar(
        "SELECT count(*) FROM information_schema.columns WHERE table_name = 'reports' AND column_name = 'status'",
    )
    .fetch_one(&pool)
    .await?;
    pool.close().await;
    Ok(format!(
        "format={version} rows={rows} status_column={status}"
    ))
}
// endregion app-migration

// ───────────────────────── 主控 ─────────────────────────

struct Lab<'a> {
    data: &'a Cluster,
    control: &'a Cluster,
    data_url: String,
    control_url: String,
    dir: PathBuf,
    lines: Vec<String>,
}

struct Out {
    code: i32,
    text: String,
}

impl Lab<'_> {
    fn command(&self, args: &[&str]) -> Result<Command> {
        let mut cmd = Command::new(std::env::current_exe()?);
        cmd.arg("step")
            .args(args)
            .env("P04_DATA_URL", &self.data_url)
            .env("P04_CONTROL_URL", &self.control_url)
            .env("P04_DIR", &self.dir)
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        Ok(cmd)
    }

    fn record(&mut self, args: &[&str], out: std::process::Output) -> Out {
        let code = out.status.code().unwrap_or(-1);
        let text = String::from_utf8_lossy(&out.stdout).trim_end().to_string();
        self.lines
            .push(format!("$ step {}  (exit {code})", args.join(" ")));
        self.lines.extend(text.lines().map(|l| format!("  {l}")));
        Out { code, text }
    }

    fn step(&mut self, args: &[&str]) -> Result<Out> {
        let out = self.command(args)?.output()?;
        Ok(self.record(args, out))
    }

    /// 起一个带慢工具的回合，等工具开始以后做 `meanwhile`，再让工具返回。
    fn slow_run(&mut self, meanwhile: impl FnOnce(&mut Self) -> Result<()>) -> Result<Out> {
        let child = self.command(&["run", "--slow"])?.spawn()?;
        while !self.dir.join("reached").exists() {
            std::thread::sleep(Duration::from_millis(20));
        }
        meanwhile(self)?;
        std::fs::write(self.dir.join("go"), "")?;
        let out = child.wait_with_output()?;
        Ok(self.record(&["run", "--slow"], out))
    }

    fn note(&mut self, line: impl Into<String>) {
        self.lines.push(format!("[lab] {}", line.into()));
    }

    fn reads(&self) -> usize {
        std::fs::read_to_string(self.dir.join("reads"))
            .unwrap_or_default()
            .len()
    }
}

/// 一个回合怎样结束：`ok`，或者 `refused(错误码)`。
fn outcome(out: &Out) -> String {
    match out.text.lines().find_map(|l| l.strip_prefix("[error] ")) {
        Some(code) => format!("refused({code})"),
        None if out.code == 0 => "ok".into(),
        None => format!("exit({})", out.code),
    }
}

fn field<'a>(text: &'a str, key: &str) -> &'a str {
    text.split_whitespace()
        .find_map(|w| w.strip_prefix(key))
        .unwrap_or("-")
}

async fn scenario(
    data: &Cluster,
    control: &Cluster,
    name: &str,
    index: usize,
) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    std::fs::write(dir.path().join("README.md"), "# demo\n\n启动：cargo run\n")?;
    let mut lab = Lab {
        data,
        control,
        data_url: data.create_database(&format!("d{index}")).await?,
        control_url: control.create_database(&format!("c{index}")).await?,
        dir: dir.path().to_path_buf(),
        lines: Vec::new(),
    };
    let summary = match name {
        "kill-switch" => {
            let before = lab.step(&["run"])?;
            lab.step(&["freeze", "incident-4012"])?;
            let frozen = lab.step(&["run"])?;
            lab.step(&["unfreeze"])?;
            let after = lab.step(&["run"])?;
            format!(
                "runs=[{},{},{}] reads={}",
                outcome(&before),
                outcome(&frozen),
                outcome(&after),
                lab.reads()
            )
        }
        // region mid-run
        "freeze-mid-run" => {
            // 工具正在跑的时候，另一个进程按下急停
            let run = lab.slow_run(|lab| {
                lab.step(&["freeze", "incident-4013"])?;
                std::thread::sleep(Duration::from_millis(300));
                Ok(())
            })?;
            format!("run={} reads={}", outcome(&run), lab.reads())
        }
        "control-plane-lost" => {
            // 工具正在跑的时候，控制面数据库停了：读不到开关状态超过 500 毫秒
            let run = lab.slow_run(|lab| {
                lab.control.stop_immediate()?;
                lab.note("control-plane database stopped (pg_ctl -m immediate)");
                std::thread::sleep(Duration::from_millis(800));
                Ok(())
            })?;
            lab.control.pg_start()?;
            lab.note("control-plane database started again");
            let again = lab.step(&["run"])?;
            format!(
                "run={} then={} reads={}",
                outcome(&run),
                outcome(&again),
                lab.reads()
            )
        }
        // endregion mid-run
        "audit-block" => {
            let block = lab.step(&["run", "--audit", "unavailable-block"])?;
            let reads_after_block = lab.reads();
            let warn = lab.step(&["run", "--audit", "unavailable-warn"])?;
            format!(
                "block={} reads_after_block={reads_after_block} warn={} reads={}",
                outcome(&block),
                outcome(&warn),
                lab.reads()
            )
        }
        // region tamper
        "audit-verify" => {
            lab.step(&["run", "--audit", "signed"])?;
            lab.step(&["run", "--audit", "signed"])?;
            let clean = lab.step(&["verify-audit"])?;
            // 有人改了一条已经签过名的记录
            let pool = pool(&lab.data_url).await?;
            sqlx::query("UPDATE adk_audit_entries SET record = replace(record, 'read_file', 'send_mail') WHERE seq = 0")
                .execute(&pool)
                .await?;
            pool.close().await;
            lab.note("UPDATE adk_audit_entries … WHERE seq = 0");
            let tampered = lab.step(&["verify-audit"])?;
            format!(
                "records={} clean_valid={} tampered_valid={}",
                field(&clean.text, "records="),
                field(&clean.text, "valid="),
                field(&tampered.text, "valid=")
            )
        }
        // endregion tamper
        // region schema-ahead
        "schema-ahead" => {
            lab.step(&["migrate"])?;
            // 新版程序已经把表结构升到了更高的版本，旧版程序再启动
            let pool = pool(&lab.data_url).await?;
            sqlx::query(
                "INSERT INTO _adk_session_migrations VALUES (99, 'from a newer build', 'now')",
            )
            .execute(&pool)
            .await?;
            pool.close().await;
            lab.note("a newer build recorded schema version 99");
            let old = lab.step(&["migrate"])?;
            format!("old_build_exit={}", old.code)
        }
        // endregion schema-ahead
        "app-migration" => {
            let failed = lab.step(&["app-migrate", "--fault"])?;
            let after_failure = app_state(&lab.data_url).await?;
            lab.note(&after_failure);
            lab.step(&["app-migrate"])?;
            lab.step(&["app-migrate"])?;
            let after = app_state(&lab.data_url).await?;
            lab.note(&after);
            format!(
                "failed_exit={} after_failure=[{}] after=[{}]",
                failed.code,
                after_failure.replace(' ', ","),
                after.replace(' ', ",")
            )
        }
        // region restore
        "backup-restore" => {
            lab.step(&["run", "--audit", "signed"])?;
            let dump = lab.dir.join("backup.dump");
            lab.data.dump(&format!("d{index}"), &dump)?;
            lab.note("pg_dump --format=custom");
            // 备份之后又提交了一轮（另一个会话）
            lab.step(&["run", "--session", "s2"])?;
            lab.data.stop_immediate()?;
            lab.note("source database stopped");
            let target = lab.control.create_database(&format!("r{index}")).await?;
            lab.control.restore(&format!("r{index}"), &dump)?;
            lab.note("pg_restore --single-transaction into another cluster");
            lab.data_url = target;
            let sessions = lab.step(&["sessions"])?;
            let audit = lab.step(&["verify-audit"])?;
            lab.data.pg_start()?;
            format!(
                "s1={} s2={} audit_valid={}",
                sessions
                    .text
                    .lines()
                    .find_map(|l| l.strip_prefix("[sessions] s1: "))
                    .unwrap_or("-")
                    .replace(' ', "_"),
                sessions
                    .text
                    .lines()
                    .find_map(|l| l.strip_prefix("[sessions] s2: "))
                    .unwrap_or("-")
                    .replace(' ', "_"),
                field(&audit.text, "valid=")
            )
        }
        "corrupt-backup" => {
            lab.step(&["run"])?;
            let dump = lab.dir.join("backup.dump");
            lab.data.dump(&format!("d{index}"), &dump)?;
            let bytes = std::fs::read(&dump)?;
            std::fs::write(&dump, &bytes[..bytes.len() / 2])?;
            lab.note("backup truncated to half its size");
            lab.control.create_database(&format!("r{index}")).await?;
            let restored = lab.control.restore(&format!("r{index}"), &dump);
            lab.note(format!(
                "pg_restore {}",
                if restored.is_ok() {
                    "succeeded"
                } else {
                    "failed"
                }
            ));
            let pool = pool(&lab.control.url(&format!("r{index}"))).await?;
            let tables: i64 = sqlx::query_scalar(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'",
            )
            .fetch_one(&pool)
            .await?;
            pool.close().await;
            format!(
                "restore={} tables_in_target={tables}",
                if restored.is_ok() { "ok" } else { "failed" }
            )
        }
        // endregion restore
        other => return Err(format!("unknown scenario {other}").into()),
    };
    Ok((std::mem::take(&mut lab.lines), summary))
}

async fn cli(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
        Some("step") => step(&args[1..]).await,
        None => {
            let (data, control) = (Cluster::start()?, Cluster::start()?);
            eprintln!("{}", data.version()?);
            for (i, name) in CASES.iter().enumerate() {
                println!("{name}: {}", scenario(&data, &control, name, i).await?.1);
            }
            Ok(())
        }
        Some(name) if CASES.contains(&name) => {
            let (data, control) = (Cluster::start()?, Cluster::start()?);
            let (lines, summary) = scenario(&data, &control, name, 0).await?;
            lines.iter().for_each(|l| println!("{l}"));
            println!("{name}: {summary}");
            Ok(())
        }
        Some(_) => Err(format!("usage: production-readiness [{}]", CASES.join("|")).into()),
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

    #[tokio::test]
    async fn an_unavailable_recorder_blocks_or_warns() {
        let blocking = AuditTrail::new(Arc::new(Unavailable));
        let draft =
            || AuditRecordDraft::new(adk_core::audit_log::AuditRecordKind::ToolCall, "read_file");
        assert!(blocking.record(draft()).await.is_err());
        let warning =
            AuditTrail::new(Arc::new(Unavailable)).with_failure_mode(AuditFailureMode::Warn);
        assert!(warning.record(draft()).await.is_ok());
    }

    #[test]
    fn the_fixed_seed_gives_a_stable_verifier() {
        let a = signer().unwrap().verifier_key();
        let b = signer().unwrap().verifier_key();
        assert_eq!(a, b);
        assert!(a.parse::<NoteVerifier>().is_ok());
    }

    #[test]
    fn a_turn_outcome_reads_the_error_code() {
        let out = Out {
            code: 3,
            text: "[error] governance.frozen".into(),
        };
        assert_eq!(outcome(&out), "refused(governance.frozen)");
    }
}
