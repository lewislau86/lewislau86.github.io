//! P02（ADK-Rust 3.0）：外部操作的可靠性。
//!
//!   cargo run --locked                         全部场景的摘要
//!   cargo run --locked -- reconcile            某个场景的完整轨迹（场景名见 CASES）
//!
//! 助手替用户创建一张工单：模型请求 `create_ticket`，由 ADK-Rust 的 `Runner` 执行。
//! 每个场景的每一步都是本程序的一个独立子进程（`step …`），状态只在练习目录的两个 SQLite 文件里：
//! - agent.sqlite：会话事件（`SqliteSessionService`）、动作账本（`SqliteActionLedger`）、应用的 Outbox
//! - provider.sqlite：外部工单服务（src/provider.rs），按操作身份去重
//!
//! 框架管“同一次调用”：非幂等工具只执行一次，退出后用账本回答没有结果的调用。
//! 应用管“同一件事”：操作身份、发送前的 unknown、回执核对、对账、发送次数与期限。
//! 模型是按脚本回复的替身；逻辑时刻由 `P02_TICK` 给出。
mod outbox;
mod provider;
mod stores;
mod trace;

use std::{
    path::PathBuf,
    process::{Command, Stdio},
    sync::Arc,
};

use adk_agent::LlmAgentBuilder;
use adk_core::{Content, Part, ToolContext, ToolEffect};
use adk_model::{ScriptedLlm, ScriptedResponse};
use adk_runner::Runner;
use adk_session::{CreateRequest, GetRequest, SessionService};
use adk_tool::FunctionTool;
use futures::StreamExt;
use outbox::Outbox;
use provider::Provider;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use stores::{Result, Stores};

const APP: &str = "p02";
const USER: &str = "reader";
const SESSION: &str = "s1";
const TITLE: &str = "审查 Rust 超时处理";
const OPERATION: &str = "review-42";

const CASES: &[&str] = &[
    "normal",
    "call-key-retry",
    "business-key-retry",
    "reconcile",
    "before-send",
    "after-tool",
    "memory-ledger",
    "intent-conflict",
    "provider-conflict",
    "concurrent-provider",
    "retry-budget",
    "expired-key-unsafe",
    "expired-client-stop",
    "no-key-empty",
    "ambiguous",
];

/// 子进程的选项（命令行 `--key call`、`--fault after-commit` 之类）。
struct Options {
    dir: PathBuf,
    now: i64,
    business_key: bool,
    fault: Option<String>,
    durable_ledger: bool,
    keyed_provider: bool,
}

/// 没有执行成功的结果：用“拒绝”类别，模型看得到原因，账本记成失败而不是成功。
fn refused(code: &'static str, reason: impl Into<String>) -> adk_core::AdkError {
    adk_core::AdkError::new(
        adk_core::ErrorComponent::Tool,
        adk_core::ErrorCategory::Conflict,
        code,
        reason,
    )
}

// region tool
/// 创建工单的工具，显式声明为非幂等：框架不重试它，配置了账本时执行前后各记一笔。
fn create_ticket(o: &Options, outbox: Arc<Outbox>, provider: Arc<Provider>) -> FunctionTool {
    let (business, fault, keyed, now) = (o.business_key, o.fault.clone(), o.keyed_provider, o.now);
    let handler = move |ctx: Arc<dyn ToolContext>, args: Value| {
        let (outbox, provider, fault) = (outbox.clone(), provider.clone(), fault.clone());
        async move {
            let fail = |e: Box<dyn std::error::Error + Send + Sync>| {
                adk_core::AdkError::tool(e.to_string())
            };
            let title = args["title"].as_str().unwrap_or_default().to_string();
            let operation = if business {
                // 业务身份：意图准备时定下的操作 ID，每次重试都用它
                // 没发出去要返回工具错误：返回 Ok 会被账本记成“已成功”
                let Some(intent) = outbox.open_intent(&title).await.map_err(fail)? else {
                    return Err(refused("app.outbox.not_sent", "no_prepared_intent"));
                };
                if let Err(reason) = outbox
                    .before_send(&intent.operation_id, now)
                    .await
                    .map_err(fail)?
                {
                    return Err(refused("app.outbox.not_sent", reason));
                }
                intent.operation_id
            } else {
                // 框架给的幂等键：应用 / 用户 / 会话 / 本次运行 / 调用 ID，换一轮运行就变
                let key = Sha256::digest(ctx.idempotency_key());
                format!(
                    "call-{}",
                    key.iter()
                        .take(4)
                        .map(|b| format!("{b:02x}"))
                        .collect::<String>()
                )
            };
            if fault.as_deref() == Some("before-send") {
                // unknown 已经提交，请求还没发出：进程在这里消失
                std::process::exit(81);
            }
            let exit_after_commit = fault.as_deref() == Some("after-commit");
            match provider
                .apply(&operation, &title, keyed, now, exit_after_commit)
                .await
                .map_err(fail)?
            {
                Ok(receipt) => {
                    if business && let Err(reason) = outbox.ack(&receipt).await.map_err(fail)? {
                        // 已经发出、回执却对不上：同样不能当成功记账
                        return Err(refused("app.outbox.sent_unverified", reason));
                    }
                    Ok(serde_json::to_value(receipt).unwrap_or_default())
                }
                Err(refusal) => Err(refused("provider.refused", refusal)),
            }
        }
    };
    FunctionTool::new("create_ticket", "在外部工单系统创建一张工单。", handler)
        .with_effect(ToolEffect::NonIdempotent)
}
// endregion tool

// region runner
async fn runner(o: &Options, stores: &Stores, script: Vec<ScriptedResponse>) -> Result<Runner> {
    let outbox = Arc::new(Outbox::open(stores.pool.clone()).await?);
    let provider = Arc::new(Provider::open(&o.dir).await?);
    let mut agent = LlmAgentBuilder::new("assistant")
        .instruction("需要时调用 create_ticket 创建工单。")
        .model(Arc::new(ScriptedLlm::new("scripted", script)))
        .tool(Arc::new(create_ticket(o, outbox, provider)));
    if o.fault.as_deref() == Some("after-tool") {
        // 工具已返回、账本已记下结果，这条结果还没写进会话：进程在这里消失
        agent =
            agent.after_tool_callback(Box::new(|_ctx| Box::pin(async { std::process::exit(76) })));
    }
    Ok(Runner::builder()
        .app_name(APP)
        .agent(Arc::new(agent.build()?))
        .session_service(stores.sessions.clone())
        .action_ledger(stores.ledger.clone())
        .without_intra_compaction()
        .build()?)
}
// endregion runner

fn get_request() -> GetRequest {
    GetRequest {
        app_name: APP.into(),
        user_id: USER.into(),
        session_id: SESSION.into(),
        num_recent_events: None,
        after: None,
    }
}

// region steps
async fn step(args: &[String]) -> Result<()> {
    let flag = |name: &str| {
        args.iter()
            .position(|a| a == name)
            .and_then(|i| args.get(i + 1))
            .cloned()
    };
    let o = Options {
        dir: PathBuf::from(std::env::var("P02_DIR")?),
        now: std::env::var("P02_TICK")
            .ok()
            .and_then(|t| t.parse().ok())
            .unwrap_or(0),
        business_key: flag("--key").as_deref() != Some("call"),
        fault: flag("--fault"),
        durable_ledger: flag("--ledger").as_deref() != Some("memory"),
        keyed_provider: flag("--provider").as_deref() != Some("none"),
    };
    let stores = Stores::open(&o.dir.join("agent.sqlite"), o.durable_ledger).await?;
    let outbox = Outbox::open(stores.pool.clone()).await?;
    let provider = Provider::open(&o.dir).await?;
    match args.first().map(String::as_str) {
        Some("prepare") => {
            let title = args.get(1).map(String::as_str).unwrap_or(TITLE);
            match outbox.prepare(OPERATION, title, o.now).await? {
                Ok(()) => println!("[app] intent {OPERATION} saved: {title}"),
                Err(reason) => println!("[app] intent refused: {reason}"),
            }
        }
        Some("run") => {
            if stores.sessions.get(get_request()).await.is_err() {
                stores
                    .sessions
                    .create(CreateRequest {
                        app_name: APP.into(),
                        user_id: USER.into(),
                        session_id: Some(SESSION.into()),
                        state: Default::default(),
                    })
                    .await?;
            }
            let script = vec![
                ScriptedResponse::function_call("create_ticket", json!({ "title": TITLE })),
                ScriptedResponse::text("工单已提交。"),
            ];
            let runner = runner(&o, &stores, script).await?;
            let mut events = runner
                .run_str(
                    USER,
                    SESSION,
                    Content::new("user").with_text(format!("请创建工单：{TITLE}")),
                )
                .await?;
            while let Some(event) = events.next().await {
                trace::event_lines(&event?)
                    .iter()
                    .for_each(|l| println!("{}", stable(l)));
            }
            // 这一轮结束：回执已经核对过的事，写下本地检查点
            let done = outbox.complete_acked().await?;
            println!("[app] checkpoint: {done} completed");
        }
        Some("recover") => {
            let runner = runner(&o, &stores, Vec::new()).await?;
            let answered = runner.recover_unanswered_calls(USER, SESSION).await?;
            let session = stores.sessions.get(get_request()).await?;
            if answered > 0
                && let Some(last) = session.events().all().last()
            {
                for part in last.content().map(|c| c.parts.clone()).unwrap_or_default() {
                    if let Part::FunctionResponse {
                        function_response, ..
                    } = part
                    {
                        println!(
                            "[recover] {} -> {}",
                            function_response.name,
                            function_response.response["status"].as_str().unwrap_or("-")
                        );
                    }
                }
            }
            println!("recovered={answered}");
        }
        Some("reconcile") => {
            for note in outbox.reconcile(&provider).await? {
                println!("[reconcile] {note}");
            }
        }
        Some("apply") => {
            // 绕过 Agent，直接向服务发一次（另一个客户端，或期满后的手工重发）
            let title = args.get(1).map(String::as_str).unwrap_or(TITLE);
            match provider
                .apply(OPERATION, title, o.keyed_provider, o.now, false)
                .await?
            {
                Ok(receipt) => {
                    println!("[provider] {} for {}", receipt.ticket, receipt.operation_id)
                }
                Err(refusal) => println!("[provider] refused: {refusal}"),
            }
        }
        Some("expire") => println!("[provider] keys removed: {}", provider.expire(o.now).await?),
        Some("inspect") => {
            let (tickets, applies, queries) = provider.counts().await?;
            let rows: Vec<String> = outbox
                .rows()
                .await?
                .iter()
                .map(|r| {
                    format!(
                        "{}:{}:{}",
                        r.state,
                        r.attempts,
                        r.receipt.as_ref().map_or("-", |x| x.ticket.as_str())
                    )
                })
                .collect();
            println!(
                "tickets={tickets} applies={applies} queries={queries} outbox=[{}]",
                rows.join(",")
            );
        }
        _ => return Err(format!("unknown step {args:?}").into()),
    }
    Ok(())
}
// endregion steps

/// 框架的幂等键含本次运行的随机 ID，每次实验都不同；轨迹里把由它算出的操作 ID 和摘要遮住。
fn stable(line: &str) -> String {
    let mut out = line.to_string();
    for (prefix, len) in [("\"call-", 8), ("\"digest\":\"", 16)] {
        if out.contains("call-")
            && let Some(start) = out.find(prefix).map(|i| i + prefix.len())
            && out.len() >= start + len
        {
            out.replace_range(start..start + len, &"x".repeat(len));
        }
    }
    out
}

// ───────────────────────── 主控：每个场景 ─────────────────────────

struct Lab {
    dir: PathBuf,
    lines: Vec<String>,
    exits: Vec<i32>,
    /// 到目前为止用过的最大逻辑时刻；最后的检查在它上面进行
    tick: i64,
}

impl Lab {
    fn command(&self, tick: i64, args: &[&str]) -> Result<Command> {
        let mut cmd = Command::new(std::env::current_exe()?);
        cmd.arg("step")
            .args(args)
            .env("P02_DIR", &self.dir)
            .env("P02_TICK", tick.to_string())
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        Ok(cmd)
    }

    /// 起一个子进程跑一步，等它结束，把输出记进轨迹。
    fn step(&mut self, tick: i64, args: &[&str]) -> Result<String> {
        self.tick = self.tick.max(tick);
        let out = self.command(tick, args)?.output()?;
        let code = out.status.code().unwrap_or(-1);
        let text = String::from_utf8_lossy(&out.stdout).trim_end().to_string();
        self.lines.push(format!(
            "$ [t={tick}] step {}  (exit {code})",
            args.join(" ")
        ));
        self.lines.extend(text.lines().map(|l| format!("  {l}")));
        if code != 0 {
            self.exits.push(code);
        }
        Ok(text)
    }

    /// 几个子进程同时跑同一步；按输出排序记录（谁先谁后由调度决定）。
    fn parallel(&mut self, n: usize, tick: i64, args: &[&str]) -> Result<()> {
        self.tick = self.tick.max(tick);
        let children: Vec<_> = (0..n)
            .map(|_| self.command(tick, args).and_then(|mut c| Ok(c.spawn()?)))
            .collect::<Result<_>>()?;
        let mut texts = Vec::new();
        for child in children {
            let out = child.wait_with_output()?;
            texts.push(format!(
                "(exit {}) {}",
                out.status.code().unwrap_or(-1),
                String::from_utf8_lossy(&out.stdout).trim_end()
            ));
        }
        texts.sort();
        self.lines.push(format!(
            "$ [t={tick}] {n} processes at once: step {}",
            args.join(" ")
        ));
        self.lines.extend(texts.iter().map(|t| format!("  {t}")));
        Ok(())
    }
}

fn recovered(text: &str) -> String {
    text.lines()
        .filter_map(|l| l.split(" -> ").nth(1))
        .collect::<Vec<_>>()
        .join(",")
}

async fn scenario(name: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let mut lab = Lab {
        dir: dir.path().to_path_buf(),
        lines: Vec::new(),
        exits: Vec::new(),
        tick: 0,
    };
    let mut recovery = String::from("-");
    match name {
        "normal" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run"])?;
        }
        // region windows
        "call-key-retry" | "business-key-retry" => {
            // 服务已提交、回执没回来；恢复以后，用户再说一次“请创建工单”
            let key = if name == "call-key-retry" {
                "call"
            } else {
                "business"
            };
            if key == "business" {
                lab.step(0, &["prepare"])?;
            }
            lab.step(0, &["run", "--key", key, "--fault", "after-commit"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            lab.step(1, &["run", "--key", key])?;
        }
        "reconcile" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--fault", "after-commit"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            lab.step(1, &["reconcile"])?;
        }
        "before-send" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--fault", "before-send"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            // 查不到；服务支持按键去重、还在发送期限内，于是用原来的身份再发一次
            lab.step(1, &["reconcile"])?;
            lab.step(2, &["run"])?;
        }
        "after-tool" | "memory-ledger" => {
            let ledger = if name == "after-tool" {
                "sqlite"
            } else {
                "memory"
            };
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--fault", "after-tool", "--ledger", ledger])?;
            recovery = recovered(&lab.step(0, &["recover", "--ledger", ledger])?);
            lab.step(1, &["reconcile"])?;
        }
        // endregion windows
        "intent-conflict" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["prepare", "审查 Go 超时处理"])?;
        }
        "provider-conflict" => {
            lab.step(0, &["apply"])?;
            lab.step(1, &["apply", "审查 Go 超时处理"])?;
        }
        "concurrent-provider" => {
            // 先由一个进程建好两边的表（切换 WAL 要独占文件），再让四个进程同时创建同一张工单
            lab.step(0, &["inspect"])?;
            lab.parallel(4, 0, &["apply"])?;
        }
        "retry-budget" => {
            lab.step(0, &["prepare"])?;
            for tick in 0..3 {
                lab.step(tick, &["run", "--fault", "before-send"])?;
                recovery = recovered(&lab.step(tick, &["recover"])?);
            }
            lab.step(3, &["run"])?;
        }
        // region retention
        "expired-key-unsafe" => {
            lab.step(0, &["apply"])?;
            lab.step(150, &["expire"])?;
            // 键已经过期：同一个身份再发，服务当成新请求
            lab.step(151, &["apply"])?;
        }
        "expired-client-stop" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--fault", "after-commit"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            // 过了发送期限，客户端不再发；对账仍能按业务记录查回原来的工单
            lab.step(150, &["run"])?;
            lab.step(151, &["reconcile"])?;
        }
        // endregion retention
        "no-key-empty" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--provider", "none", "--fault", "before-send"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            // 查不到，但服务不按键去重：不能证明原请求永远不会到达，停下交给人
            lab.step(1, &["reconcile"])?;
        }
        "ambiguous" => {
            lab.step(0, &["prepare"])?;
            lab.step(0, &["run", "--provider", "none", "--fault", "after-commit"])?;
            recovery = recovered(&lab.step(0, &["recover"])?);
            lab.step(1, &["run", "--provider", "none", "--fault", "after-commit"])?;
            lab.step(1, &["recover"])?;
            lab.step(2, &["reconcile"])?;
        }
        other => return Err(format!("unknown scenario {other}").into()),
    }
    let inspect = lab.step(lab.tick, &["inspect"])?;
    let field = |key: &str| {
        inspect
            .split_whitespace()
            .find_map(|w| w.strip_prefix(key))
            .unwrap_or("-")
            .to_string()
    };
    let exits = format!(
        "[{}]",
        lab.exits
            .iter()
            .map(i32::to_string)
            .collect::<Vec<_>>()
            .join(",")
    );
    let summary = format!(
        "exits={exits} recovered={recovery} tickets={} applies={} queries={} outbox={}",
        field("tickets="),
        field("applies="),
        field("queries="),
        field("outbox=")
    );
    Ok((std::mem::take(&mut lab.lines), summary))
}

async fn cli(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
        Some("step") => step(&args[1..]).await,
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
        Some(_) => Err(format!("usage: side-effect-reliability [{}]", CASES.join("|")).into()),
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

    async fn temp() -> (tempfile::TempDir, Outbox, Provider) {
        let dir = tempfile::tempdir().unwrap();
        let pool = stores::sqlite_pool(&dir.path().join("agent.sqlite"))
            .await
            .unwrap();
        let outbox = Outbox::open(pool).await.unwrap();
        let provider = Provider::open(dir.path()).await.unwrap();
        (dir, outbox, provider)
    }

    #[tokio::test]
    async fn the_provider_deduplicates_within_the_key_window_only() {
        let (_dir, _, provider) = temp().await;
        let first = provider
            .apply("op", "a", true, 0, false)
            .await
            .unwrap()
            .unwrap();
        let again = provider
            .apply("op", "a", true, 50, false)
            .await
            .unwrap()
            .unwrap();
        assert_eq!(first, again);
        assert_eq!(
            provider.apply("op", "b", true, 50, false).await.unwrap(),
            Err("idempotency_conflict".into())
        );
        provider.expire(100).await.unwrap();
        let late = provider
            .apply("op", "a", true, 101, false)
            .await
            .unwrap()
            .unwrap();
        assert_ne!(late.ticket, first.ticket);
    }

    #[tokio::test]
    async fn the_outbox_keeps_its_window_and_refuses_a_changed_intent() {
        let (_dir, outbox, _) = temp().await;
        assert_eq!(outbox.prepare("op", "a", 0).await.unwrap(), Ok(()));
        assert_eq!(outbox.prepare("op", "a", 90).await.unwrap(), Ok(()));
        assert_eq!(
            outbox.prepare("op", "b", 0).await.unwrap(),
            Err("intent_conflict".into())
        );
        assert_eq!(outbox.before_send("op", 99).await.unwrap(), Ok(()));
        assert_eq!(
            outbox.before_send("op", 100).await.unwrap(),
            Err("send_window_closed".into())
        );
    }

    #[tokio::test]
    async fn a_receipt_for_another_title_is_not_saved() {
        let (_dir, outbox, _) = temp().await;
        outbox.prepare("op", "a", 0).await.unwrap().unwrap();
        let forged = provider::Receipt {
            ticket: "T-9".into(),
            operation_id: "op".into(),
            title: "b".into(),
            digest: provider::digest("op", "b"),
        };
        assert_eq!(
            outbox.ack(&forged).await.unwrap(),
            Err("receipt_mismatch".into())
        );
        assert_eq!(outbox.rows().await.unwrap()[0].state, "pending");
    }
}
