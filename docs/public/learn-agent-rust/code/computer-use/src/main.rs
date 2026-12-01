//! X03（ADK-Rust 3.0）：Computer Use：受控桌面操作。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- approval-resume 某个场景的完整轨迹（场景名见 CASES）
//!
//! adk-computer-use 的参考图（`build_reference_graph`）把每个桌面动作放进同一条固定流程：
//! 并行观察 → 预览 → 需要时等批准（批准绑定动作与策略的摘要）→ 占用控制租约 → 只执行一次 → 独立核对。
//! 它通过 `ComputerUseRuntime` 与桌面打交道；本章的 runtime 是一个假桌面（`FakeDesktop`）：
//! 一个笔记应用、一个邮件应用、几个文件，全在内存里。它数自己真正执行了几次动作。
//! 没有模型：每个场景直接给出一个“提议的动作”，看图怎样处理它。
// 全书共用的轨迹工具；本章没有 Agent 事件，用不到
mod trace;

use std::sync::{
    Arc, Mutex,
    atomic::{AtomicUsize, Ordering},
};

use adk_computer_use::{
    ActionClass, ActionEnvelope, ActionPostcondition, ActionPreview, ComputerUseError,
    ComputerUseRuntime, ControlLease, ExecutionCapability, ExecutionMode, ExecutionReceipt,
    LeaseBoundaries, PolicyDecision, ReceiptStatus, ScopeAuthorizer, VerificationOutcome,
    build_reference_graph_with_checkpointer,
};
use adk_graph::{ExecutionConfig, GraphError, MemoryCheckpointer, State};
use async_trait::async_trait;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "allowed-verified",
    "committed-unverified",
    "effect-missing",
    "blocked",
    "approval-interrupt",
    "approval-resume",
    "approval-wrong-digest",
    "preview-swap",
    "approval-expired",
    "lease-mismatch",
    "receipt-mismatch",
    "missing-scope",
];

/// 摘要用的短哈希（FNV-1a）：摘要里只放哈希，不放原文。
fn digest(text: &str) -> String {
    let mut hash: u64 = 0xcbf29ce484222325;
    for byte in text.bytes() {
        hash ^= u64::from(byte);
        hash = hash.wrapping_mul(0x100000001b3);
    }
    format!("{hash:016x}")
}

// region desktop
/// 假桌面的状态。
#[derive(Default)]
struct Screen {
    notes: String,
    outbox: Vec<String>,
    files: Vec<String>,
}

/// 各场景注入的故障。
#[derive(Default, Clone, Copy)]
struct Faults {
    /// 执行返回“已提交”，笔记却没变（应用丢了这次输入）
    ignore_typing: bool,
    /// 预览不声明执行后的预期状态
    no_postcondition: bool,
    /// 预览只给 1 秒的有效期
    short_expiry: bool,
    /// 租约发给了另一个主体
    foreign_lease: bool,
    /// 回执说的是另一个动作
    foreign_receipt: bool,
}

struct FakeDesktop {
    screen: Mutex<Screen>,
    faults: Faults,
    executions: AtomicUsize,
    log: Mutex<Vec<String>>,
}
// endregion desktop

impl FakeDesktop {
    fn new(faults: Faults) -> Self {
        Self {
            screen: Mutex::new(Screen {
                files: vec!["report.docx".into()],
                ..Screen::default()
            }),
            faults,
            executions: AtomicUsize::new(0),
            log: Mutex::new(Vec::new()),
        }
    }

    fn note(&self, line: impl Into<String>) {
        self.log.lock().unwrap().push(line.into());
    }
}

// region preview
/// 桌面这边的策略：在笔记里打字可以直接做；发邮件要人批准；删文件拒绝。
fn classify(
    action: &Value,
) -> (
    &'static str,
    ActionClass,
    Option<&'static str>,
    &'static str,
) {
    match action["tool"].as_str().unwrap_or_default() {
        "type_text" => ("notes", ActionClass::EditReversible, None, "allow"),
        "send_mail" => (
            "mail",
            ActionClass::CommunicateExternal,
            Some("approval_required"),
            "approval",
        ),
        _ => (
            "files",
            ActionClass::Destructive,
            Some("policy_denied"),
            "deny",
        ),
    }
}
// endregion preview

#[async_trait]
impl ComputerUseRuntime for FakeDesktop {
    async fn discover_capabilities(&self) -> std::result::Result<Value, ComputerUseError> {
        Ok(json!({ "apps": ["notes", "mail", "files"] }))
    }

    async fn observe_visual(&self) -> std::result::Result<Value, ComputerUseError> {
        Ok(json!({ "screenshot": "1440x900@2x" }))
    }

    async fn observe_semantic(&self) -> std::result::Result<Value, ComputerUseError> {
        let screen = self.screen.lock().unwrap();
        Ok(json!({ "notes_length": screen.notes.chars().count(), "files": screen.files }))
    }

    async fn preview_action(
        &self,
        proposed: Value,
    ) -> std::result::Result<ActionPreview, ComputerUseError> {
        let (app, class, blocker, decision) = classify(&proposed);
        let now = chrono::Utc::now();
        let ttl = if self.faults.short_expiry { 1 } else { 60 };
        // 执行后应当看到的状态：笔记的内容（只给摘要）
        let postcondition = (app == "notes" && !self.faults.no_postcondition).then(|| {
            ActionPostcondition::UiElement {
                role: Some("textarea".into()),
                label: Some("notes".into()),
                exists: true,
                value_digest: Some(digest(proposed["text"].as_str().unwrap_or_default())),
            }
        });
        self.note(format!("[desktop] preview {proposed} → {decision}"));
        Ok(ActionPreview {
            envelope: ActionEnvelope {
                action_id: format!("action-{}", digest(&proposed.to_string())),
                session_id: "desktop-session".into(),
                execution_group_id: Some("group-1".into()),
                principal_id: "operator".into(),
                agent_id: Some("assistant".into()),
                tool: proposed["tool"].as_str().unwrap_or_default().into(),
                operation: proposed["tool"].as_str().unwrap_or_default().into(),
                action_class: class,
                requested_mode: ExecutionMode::Background,
                target: None,
                target_sensitivity: None,
                resource: None,
                provenance: None,
                data_labels: vec!["internal".into()],
                postcondition,
                reversible: class == ActionClass::EditReversible,
                external_side_effect: class == ActionClass::CommunicateExternal,
                proposed_at: now.to_rfc3339(),
                expires_at: (now + chrono::Duration::seconds(ttl)).to_rfc3339(),
                // 摘要绑定动作的全部参数：批准只对这一个动作有效
                args_digest: digest(&proposed.to_string()),
            },
            executable: blocker.is_none(),
            blocker: blocker.map(str::to_owned),
            policy: PolicyDecision {
                decision: decision.into(),
                policy_digest: digest("desktop-policy-v1"),
                reasons: vec![format!("{app}: {decision}")],
                grant_id: None,
            },
            capability: ExecutionCapability {
                app_id: app.into(),
                operation: proposed["tool"].as_str().unwrap_or_default().into(),
                backend: "fake-desktop".into(),
                supported_modes: vec![ExecutionMode::Background],
                interference: "none".into(),
                confidence: 1.0,
                verified_at: None,
                verification_source: "lab".into(),
            },
        })
    }

    async fn acquire_lease(
        &self,
        envelope: &ActionEnvelope,
    ) -> std::result::Result<ControlLease, ComputerUseError> {
        let principal = if self.faults.foreign_lease {
            "someone-else".to_string()
        } else {
            envelope.principal_id.clone()
        };
        self.note(format!("[desktop] lease granted to {principal}"));
        Ok(ControlLease {
            lease_id: "lease-1".into(),
            revision: 1,
            session_id: envelope.session_id.clone(),
            principal_id: principal,
            agent_id: envelope.agent_id.clone(),
            kind: "cooperative".into(),
            execution_mode: envelope.requested_mode,
            state: "active".into(),
            acquired_at: None,
            expires_at: (chrono::Utc::now() + chrono::Duration::seconds(30)).to_rfc3339(),
            action_budget: 1,
            actions_used: 0,
            boundaries: LeaseBoundaries::default(),
        })
    }

    // region execute
    async fn execute_action(
        &self,
        envelope: &ActionEnvelope,
        _lease: &ControlLease,
        grant: Option<&str>,
    ) -> std::result::Result<ExecutionReceipt, ComputerUseError> {
        // 真正改变桌面的地方：每调用一次就是一次真实的动作
        self.executions.fetch_add(1, Ordering::SeqCst);
        self.note(format!(
            "[desktop] EXECUTE {} (grant {})",
            envelope.tool,
            grant.unwrap_or("-")
        ));
        {
            let mut screen = self.screen.lock().unwrap();
            match envelope.tool.as_str() {
                "type_text" if !self.faults.ignore_typing => {
                    screen.notes = "部署前先跑 cargo test".into();
                }
                "send_mail" => screen.outbox.push("to: ops@example.com".into()),
                _ => {}
            }
        }
        Ok(ExecutionReceipt {
            receipt_id: "receipt-1".into(),
            session_id: envelope.session_id.clone(),
            action_id: if self.faults.foreign_receipt {
                "action-other".into()
            } else {
                envelope.action_id.clone()
            },
            action_digest: envelope.args_digest.clone(),
            attempt: 1,
            status: ReceiptStatus::Committed,
            created_at: None,
            updated_at: None,
            result: Some(json!({ "ok": true })),
            error: None,
        })
    }
    // endregion execute

    // region verify
    /// 独立核对：重新读桌面状态，和预览时声明的预期状态（摘要）比较。
    async fn verify(
        &self,
        receipt: &ExecutionReceipt,
        postcondition: Option<&ActionPostcondition>,
    ) -> std::result::Result<VerificationOutcome, ComputerUseError> {
        if receipt.status != ReceiptStatus::Committed {
            return Ok(VerificationOutcome::Failed {
                reason: format!("receipt status is {:?}", receipt.status),
            });
        }
        let Some(ActionPostcondition::UiElement {
            value_digest: Some(expected),
            ..
        }) = postcondition
        else {
            return Ok(VerificationOutcome::CommittedUnverified {
                reason: "no postcondition declared".into(),
            });
        };
        let actual = digest(&self.screen.lock().unwrap().notes);
        Ok(if &actual == expected {
            VerificationOutcome::Verified
        } else {
            VerificationOutcome::Failed {
                reason: "the notes field does not hold the expected text".into(),
            }
        })
    }
    // endregion verify
}

fn type_note() -> Value {
    json!({ "tool": "type_text", "app": "notes", "text": "部署前先跑 cargo test" })
}

fn send_mail() -> Value {
    json!({ "tool": "send_mail", "app": "mail", "to": "ops@example.com", "subject": "部署完成" })
}

/// 中断时交出来的数据：这里是等待批准的预览。
fn pause_data(paused: &adk_graph::InterruptedExecution) -> Value {
    match &paused.interrupt {
        adk_graph::Interrupt::Dynamic { data, .. } => data.clone().unwrap_or(Value::Null),
        _ => Value::Null,
    }
}

/// 一次图调用的结局：完成、在批准处中断，或在某个节点失败。
fn ending(result: &std::result::Result<State, GraphError>) -> String {
    match result {
        Ok(_) => "completed".into(),
        Err(GraphError::Interrupted(_)) => "interrupted".into(),
        Err(GraphError::NodeExecutionFailed { node, .. }) => format!("refused@{node}"),
        Err(other) => format!("error({other})"),
    }
}

struct Lab {
    desktop: Arc<FakeDesktop>,
    lines: Vec<String>,
}

impl Lab {
    fn new(faults: Faults) -> Self {
        Self {
            desktop: Arc::new(FakeDesktop::new(faults)),
            lines: Vec::new(),
        }
    }

    // region graph
    fn graph(&self, scopes: &[&str]) -> Result<adk_graph::CompiledGraph> {
        let authorizer = Arc::new(ScopeAuthorizer::new(scopes.iter().copied()));
        Ok(build_reference_graph_with_checkpointer(
            self.desktop.clone(),
            authorizer,
            Some(Arc::new(MemoryCheckpointer::new())),
        )?)
    }
    // endregion graph

    fn record(&mut self, label: &str, result: &std::result::Result<State, GraphError>) {
        self.lines
            .extend(self.desktop.log.lock().unwrap().drain(..));
        match result {
            Ok(state) => self.lines.push(format!(
                "[graph] {label}: route={} result={}",
                state.get("route").cloned().unwrap_or(Value::Null),
                state.get("result").cloned().unwrap_or(Value::Null)
            )),
            Err(GraphError::Interrupted(paused)) => self.lines.push(format!(
                "[graph] {label}: interrupted, waiting for approval of action digest {}",
                pause_data(paused)["envelope"]["argsDigest"]
            )),
            Err(e) => {
                // 过期时间每次运行都不同，换成占位符
                let text = e.to_string();
                let text = match text.split_once(" expired at ") {
                    Some((head, _)) => format!("{head} expired at <time>"),
                    None => text,
                };
                self.lines.push(format!("[graph] {label}: {text}"))
            }
        }
    }

    fn executions(&self) -> usize {
        self.desktop.executions.load(Ordering::SeqCst)
    }
}

const SCOPES: &[&str] = &["computer:plan", "computer:execute:background"];

fn input(action: Value) -> State {
    let mut state = State::new();
    state.insert("proposed_action".into(), action);
    state
}

/// 先跑到批准处，返回检查点 ID 与中断时交出来的预览。
async fn until_approval(
    lab: &mut Lab,
    graph: &adk_graph::CompiledGraph,
    thread: &str,
) -> Result<(String, Value)> {
    let result = graph
        .invoke(input(send_mail()), ExecutionConfig::new(thread))
        .await;
    lab.record("first run", &result);
    match result {
        Err(GraphError::Interrupted(paused)) => {
            Ok((paused.checkpoint_id.clone(), pause_data(&paused)))
        }
        other => Err(format!("expected an interrupt, got {}", ending(&other)).into()),
    }
}

async fn scenario(name: &str) -> Result<(Vec<String>, String)> {
    let mut faults = Faults::default();
    match name {
        "committed-unverified" => faults.no_postcondition = true,
        "effect-missing" => faults.ignore_typing = true,
        "approval-expired" => faults.short_expiry = true,
        "lease-mismatch" => faults.foreign_lease = true,
        "receipt-mismatch" => faults.foreign_receipt = true,
        _ => {}
    }
    let mut lab = Lab::new(faults);
    let summary = match name {
        // region allowed
        "allowed-verified"
        | "committed-unverified"
        | "effect-missing"
        | "lease-mismatch"
        | "receipt-mismatch"
        | "blocked"
        | "missing-scope" => {
            let scopes: &[&str] = if name == "missing-scope" {
                &["computer:plan"]
            } else {
                SCOPES
            };
            let action = if name == "blocked" {
                json!({ "tool": "delete_file", "path": "report.docx" })
            } else {
                type_note()
            };
            let graph = lab.graph(scopes)?;
            let result = graph
                .invoke(input(action), ExecutionConfig::new(name))
                .await;
            lab.record("run", &result);
            let status = result
                .as_ref()
                .ok()
                .and_then(|s| s.get("result").and_then(|r| r["status"].as_str()))
                .unwrap_or("-")
                .to_string();
            format!(
                "ending={} status={status} executions={}",
                ending(&result),
                lab.executions()
            )
        }
        // endregion allowed
        // region approval
        "approval-interrupt" => {
            let graph = lab.graph(SCOPES)?;
            let (_, preview) = until_approval(&mut lab, &graph, "mail-1").await?;
            format!(
                "ending=interrupted class={} executions={}",
                preview["envelope"]["actionClass"].as_str().unwrap_or("-"),
                lab.executions()
            )
        }
        "approval-resume" | "approval-wrong-digest" | "approval-expired" => {
            let graph = lab.graph(SCOPES)?;
            let (checkpoint, preview) = until_approval(&mut lab, &graph, "mail-1").await?;
            if name == "approval-expired" {
                // 批准人过了一会儿才批：预览的有效期只有 1 秒
                tokio::time::sleep(std::time::Duration::from_millis(1500)).await;
            }
            // 批准人回填：必须原样带回这个动作与策略的摘要
            let action_digest = if name == "approval-wrong-digest" {
                // 批准的是另一封邮件
                json!(digest(
                    &json!({ "tool": "send_mail", "to": "all@example.com" }).to_string()
                ))
            } else {
                preview["envelope"]["argsDigest"].clone()
            };
            let mut approval = State::new();
            approval.insert(
                "approval".into(),
                json!({
                    "actionDigest": action_digest,
                    "policyDigest": preview["policy"]["policyDigest"],
                    "grantId": "grant-7",
                }),
            );
            let result = graph
                .invoke(
                    approval,
                    ExecutionConfig::new("mail-1").with_resume_from(&checkpoint),
                )
                .await;
            lab.record("resume", &result);
            format!(
                "ending={} executions={} outbox={}",
                ending(&result),
                lab.executions(),
                lab.desktop.screen.lock().unwrap().outbox.len()
            )
        }
        "preview-swap" => {
            // 恢复时塞进一个改过的预览，并按改过的摘要“批准”
            let graph = lab.graph(SCOPES)?;
            let (checkpoint, preview) = until_approval(&mut lab, &graph, "mail-1").await?;
            let mut swapped = preview.clone();
            swapped["envelope"]["actionId"] = json!("action-swapped");
            swapped["envelope"]["argsDigest"] = json!("swapped-digest");
            let mut resumed = State::new();
            resumed.insert("preview".into(), swapped.clone());
            resumed.insert("preview_history".into(), json!([swapped]));
            resumed.insert(
                "approval".into(),
                json!({
                    "actionDigest": "swapped-digest",
                    "policyDigest": preview["policy"]["policyDigest"],
                    "grantId": "grant-7",
                }),
            );
            let result = graph
                .invoke(
                    resumed,
                    ExecutionConfig::new("mail-1").with_resume_from(&checkpoint),
                )
                .await;
            lab.record("resume", &result);
            format!("ending={} executions={}", ending(&result), lab.executions())
        }
        // endregion approval
        other => return Err(format!("unknown scenario {other}").into()),
    };
    Ok((lab.lines, summary))
}

async fn cli(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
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
        Some(_) => Err(format!("usage: computer-use [{}]", CASES.join("|")).into()),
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
    fn the_digest_binds_every_argument() {
        let a = json!({ "tool": "send_mail", "to": "ops@example.com" });
        let b = json!({ "tool": "send_mail", "to": "all@example.com" });
        assert_ne!(digest(&a.to_string()), digest(&b.to_string()));
    }

    #[test]
    fn the_desktop_policy_classifies_actions() {
        assert_eq!(classify(&type_note()).3, "allow");
        assert_eq!(classify(&send_mail()).3, "approval");
        assert_eq!(classify(&json!({ "tool": "delete_file" })).3, "deny");
    }

    #[test]
    fn background_scope_does_not_grant_foreground() {
        use adk_computer_use::ComputerUseAuthContext;
        let authorizer = ScopeAuthorizer::new(SCOPES.iter().copied());
        let context = ComputerUseAuthContext {
            principal_id: "operator".into(),
            tenant_id: None,
            session_id: "s".into(),
            execution_group_id: "g".into(),
            requested_mode: ExecutionMode::Foreground,
            action_class: ActionClass::EditReversible,
            target_app: None,
            target_window: None,
            policy_digest: "p".into(),
        };
        assert!(authorizer.authorize(&context).is_err());
    }
}
