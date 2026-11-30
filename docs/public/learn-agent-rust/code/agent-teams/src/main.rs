//! R15（ADK-Rust 3.0）：Agent 团队。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- write-scope     某个场景的完整轨迹（场景名见 CASES）
//!
//! 审查一个小仓库：`src/lib.rs` 直接读 `values[0]`，`config.toml` 把 `timeout_ms` 设成 0。
//! 团队用 `TeamSpec` 声明：协调者 lead，两个队友 core（看源码）和 config（看配置），
//! lead 把审查委派给队友。本章看团队给每个队友划的边界：看得到多少历史、哪些状态，
//! 能写回哪些状态，共用多少预算，团队边界上的钩子能拦下什么；最后用 `BlackboardSpec`
//! 让两个队友在一块共享的黑板上轮流发言、互相看到线索。
//! 三个成员都是 `LlmAgent`，模型是按规则回复的替身。
mod trace;

use std::sync::{Arc, Mutex};

use adk_agent::{
    BlackboardSpec, LlmAgentBuilder, TeamLifecycleContext, TeamLifecycleDecision,
    TeamLifecycleHook, TeamLifecycleOutcome, TeamLifecyclePhase, TeamSpec,
};
use adk_core::{
    Agent, Content, DeclarativePolicy, FinishReason, Llm, LlmRequest, LlmResponse,
    LlmResponseStream, Part, ToolContext, ToolEffect, ToolExecutionStrategy,
};
use adk_plugin::{PluginBuilder, PluginManager};
use adk_runner::Runner;
use adk_session::{CreateRequest, GetRequest, InMemorySessionService, SessionService};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "isolated",
    "last-two",
    "shared-scoped",
    "write-scope",
    "write-scope-guarded",
    "write-conflict",
    "team-budget",
    "lifecycle",
    "blackboard",
];

const BACKGROUND: &str = "背景：令牌 abc-secret 只给 lead 用，不要转给别人";

// region spec
/// 团队定义是数据。每条委派边的策略决定队友看得到什么、能写回什么。
fn team_spec(scenario: &str) -> Result<TeamSpec> {
    let edge = |member: &str| match scenario {
        // 隔离（团队策略里设的；框架的默认是共享），不带历史，不带状态
        "isolated" | "team-budget" => json!({ "context": "isolated" }),
        // 隔离，但带上 lead 会话里最近的 2 条消息
        "last-two" => {
            json!({ "context": "isolated", "history": { "mode": "last", "max_events": 2 } })
        }
        // 共享，但状态只给 repo 这一个键
        "shared-scoped" => json!({ "context": "shared", "stateKeys": ["repo"] }),
        // 每个队友只能写回自己那一个键；失败时把错误作为结果交回 lead
        "write-scope" | "write-scope-guarded" => json!({
            "context": "isolated", "stateWriteKeys": [format!("finding_{member}")],
            "failure": { "strategy": "returnError" }
        }),
        // 两个队友都能写 summary；默认的合并策略 RejectConflicts
        "write-conflict" => json!({
            "context": "isolated", "stateWriteKeys": ["summary"],
            "failure": { "strategy": "returnError" }
        }),
        _ => json!({ "context": "isolated", "failure": { "strategy": "returnError" } }),
    };
    let budget = if scenario == "team-budget" {
        json!({ "maxModelRequests": 3 })
    } else {
        json!({})
    };
    let spec = json!({
        "name": "repo_review",
        "coordinator": "lead",
        "members": [
            { "name": "lead" },
            { "name": "core", "description": "审查源码，回一句发现" },
            { "name": "config", "description": "审查配置文件，回一句发现" }
        ],
        "relationships": [
            { "from": "lead", "to": "core", "kind": "delegate", "policy": edge("core") },
            { "from": "lead", "to": "config", "kind": "delegate", "policy": edge("config") }
        ],
        "policy": {
            "maxTransferDepth": 2,
            "maxDelegationDepth": 1,
            "maxConcurrentDelegations": 2,
            "context": "isolated",
            "failure": "propagate",
            "budget": budget
        }
    });
    Ok(serde_json::from_value(spec)?)
}
// endregion spec

// region model
/// 替身模型：按系统消息里的“角色：xxx”扮演 lead、core 或 config，并记下队友每次看到了什么。
struct TeamLlm {
    scenario: String,
    saw: Mutex<Vec<String>>,
    /// 队友第一次被调用时，请求里系统消息以外的每条消息（角色:开头几个字）
    views: Mutex<Vec<String>>,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

fn system(request: &LlmRequest) -> String {
    request
        .contents
        .iter()
        .filter(|c| c.role == "system")
        .map(texts)
        .collect()
}

fn role_of(request: &LlmRequest) -> String {
    system(request)
        .split("角色：")
        .nth(1)
        .and_then(|t| t.split_whitespace().next())
        .unwrap_or_default()
        .to_owned()
}

fn reply(parts: Vec<Part>) -> adk_core::Result<LlmResponseStream> {
    let mut response = LlmResponse::new(Content {
        role: "model".into(),
        parts,
    });
    response.finish_reason = Some(FinishReason::Stop);
    response.turn_complete = true;
    Ok(Box::pin(futures::stream::iter([Ok(response)])))
}

fn text(t: impl Into<String>) -> Part {
    Part::Text { text: t.into() }
}

fn call(name: &str, args: Value, id: &str) -> Part {
    Part::FunctionCall {
        name: name.into(),
        args,
        id: Some(id.into()),
        thought_signature: None,
    }
}

fn responses(request: &LlmRequest) -> Vec<(String, Value)> {
    request
        .contents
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
        .collect()
}

impl TeamLlm {
    fn lead(&self, request: &LlmRequest) -> Vec<Part> {
        let last_user = request
            .contents
            .iter()
            .rev()
            .find(|c| c.role == "user")
            .map(texts)
            .unwrap_or_default();
        if last_user == BACKGROUND {
            return vec![text("lead：记下了。")];
        }
        let results = responses(request);
        if results.is_empty() {
            let mut parts = vec![call(
                "core",
                json!({ "request": "审查 src/lib.rs" }),
                "to-core",
            )];
            if self.scenario != "isolated"
                && self.scenario != "last-two"
                && self.scenario != "shared-scoped"
            {
                parts.push(call(
                    "config",
                    json!({ "request": "审查 config.toml" }),
                    "to-config",
                ));
            }
            return parts;
        }
        let lines: Vec<String> = results
            .iter()
            .map(|(name, r)| match r.get("error") {
                Some(e) => format!("{name} 失败（{}）", e.as_str().unwrap_or("?")),
                None => r["response"].as_str().unwrap_or("?").to_owned(),
            })
            .collect();
        vec![text(format!("lead 汇总：{}", lines.join("；")))]
    }

    /// 队友：记下这次请求里除系统消息外有几条消息、看得到哪些状态，然后回一句发现。
    fn member(&self, me: &str, request: &LlmRequest) -> Vec<Part> {
        let sys = system(request);
        let visible: Vec<&str> = [("repo", "仓库=demo"), ("token", "abc-secret")]
            .iter()
            .filter(|(_, needle)| sys.contains(needle))
            .map(|(key, _)| *key)
            .collect();
        let others: Vec<String> = request
            .contents
            .iter()
            .filter(|c| c.role != "system")
            .map(|c| {
                let t = texts(c);
                let head: String = t.chars().take(14).collect();
                format!("{}:{head}", c.role)
            })
            .collect();
        let leaked = request
            .contents
            .iter()
            .any(|c| texts(c).contains("abc-secret"));
        let done = responses(request).iter().any(|(n, _)| n == "note_finding");
        if !done {
            self.views
                .lock()
                .unwrap()
                .push(format!("[{me} sees] {}", others.join(" | ")));
            self.saw.lock().unwrap().push(format!(
                "{me}:{}msg:{}{}",
                others.len(),
                if visible.is_empty() {
                    "-".into()
                } else {
                    visible.join("+")
                },
                if leaked { ":leaked" } else { "" }
            ));
        }
        let finding = if me == "core" {
            "src/lib.rs 第 3 行 values[0] 没有检查空"
        } else {
            "config.toml 的 timeout_ms 是 0"
        };
        let writes = match self.scenario.as_str() {
            // core 除了自己的发现，还顺手写了一个“总结论”
            "write-scope" | "write-scope-guarded" if me == "core" => {
                json!({ "finding_core": finding, "verdict": "不能发布" })
            }
            "write-scope" | "write-scope-guarded" => json!({ "finding_config": finding }),
            "write-conflict" => json!({ "summary": format!("{me}：{finding}") }),
            _ => Value::Null,
        };
        if !writes.is_null() && !done {
            return vec![call("note_finding", writes, &format!("note-{me}"))];
        }
        vec![text(format!("{me}：{finding}"))]
    }

    /// 黑板上的队友：core 先说线索；config 看到 core 的线索再下结论，并写上结束标记。
    fn board(&self, me: &str, request: &LlmRequest) -> Vec<Part> {
        let transcript: Vec<String> = request
            .contents
            .iter()
            .filter(|c| c.role != "system")
            .map(texts)
            .collect();
        self.saw
            .lock()
            .unwrap()
            .push(format!("{me}:{}msg", transcript.len()));
        let heads: Vec<String> = request
            .contents
            .iter()
            .filter(|c| c.role != "system")
            .map(|c| {
                let head: String = texts(c).chars().take(36).collect();
                format!("{}:{head}", c.role)
            })
            .collect();
        self.views
            .lock()
            .unwrap()
            .push(format!("[{me} sees] {}", heads.join(" | ")));
        // 别的成员说的话：框架加一段说明，把原话夹在引用标记之间，作为用户角色的消息
        if let Some(quoted) = transcript
            .iter()
            .find_map(|t| t.find("said:").map(|i| &t[i - 7..]))
        {
            let quoted: String = quoted.replace('\n', " ").chars().take(70).collect();
            self.views
                .lock()
                .unwrap()
                .push(format!("[{me} sees] …{quoted}…"));
        }
        let clue = transcript.iter().any(|t| t.contains("线索——"));
        match (me, clue) {
            ("core", false) => vec![text(
                "core：线索——src/lib.rs 的 values 来自 config.toml 的 timeout_ms 列表，可能为空",
            )],
            ("core", true) => vec![text("core：同意 config 的结论。")],
            (_, true) => vec![text(
                "config：按 core 的线索查了，timeout_ms=0 时列表为空，values[0] 会越界。[DONE]",
            )],
            _ => vec![text("config：config.toml 的 timeout_ms 是 0。")],
        }
    }
}

#[async_trait]
impl Llm for TeamLlm {
    fn name(&self) -> &str {
        "team-llm"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let role = role_of(&request);
        let parts = match role.as_str() {
            "lead" => self.lead(&request),
            me if self.scenario == "blackboard" => self.board(me, &request),
            me => self.member(me, &request),
        };
        reply(parts)
    }
}
// endregion model

// region tool
/// note_finding：队友把发现写进自己会话的状态；委派结束时由团队按策略决定能不能写回 lead 的会话。
fn note_finding() -> FunctionTool {
    FunctionTool::new(
        "note_finding",
        "把发现写进会话状态：参数的每个键值对写一条。",
        |ctx: Arc<dyn ToolContext>, args: Value| async move {
            let mut actions = ctx.actions();
            if let Some(map) = args.as_object() {
                for (key, value) in map {
                    actions.state_delta.insert(key.clone(), value.clone());
                }
            }
            ctx.set_actions(actions);
            Ok(json!({ "status": "noted" }))
        },
    )
    .with_effect(ToolEffect::Idempotent)
}
// endregion tool

// region guard
/// 应用补的一道关：委派里队友的事件会转发到 lead 的事件流（便于观察进度），
/// 但转发的事件带着队友写的状态，Runner 会把它直接写进 lead 的会话，绕过了委派边的
/// `stateWriteKeys` 和冲突检查。这个插件把转发事件（分支里带 `工具名@调用 ID`）上的状态改动去掉，
/// 写回 lead 的状态只走委派结束时那一次合并。
fn keep_delegate_state_out() -> PluginManager {
    let plugin = PluginBuilder::new("keep-delegate-state-out")
        .on_event(Box::new(|_ctx, mut event| {
            Box::pin(async move {
                if event.branch.contains('@') && !event.actions.state_delta.is_empty() {
                    event.actions.state_delta.clear();
                    return Ok(Some(event));
                }
                Ok(None)
            })
        }))
        .build();
    PluginManager::new(vec![plugin])
}
// endregion guard

// region hook
/// 团队生命周期钩子：记下每个边界，并拦下 lead→config 这条委派（比如“配置审查要人工批准”）。
struct Gate {
    veto: Option<&'static str>,
    trail: Mutex<Vec<String>>,
}

fn boundary(context: &TeamLifecycleContext) -> String {
    match context.phase {
        TeamLifecyclePhase::Team => "team".into(),
        TeamLifecyclePhase::Member => {
            format!("member {}", context.member.as_deref().unwrap_or("?"))
        }
        TeamLifecyclePhase::Relationship => format!(
            "edge {}→{}",
            context.from.as_deref().unwrap_or("?"),
            context.to.as_deref().unwrap_or("?")
        ),
    }
}

#[async_trait]
impl TeamLifecycleHook for Gate {
    fn name(&self) -> &str {
        "gate"
    }

    async fn before(
        &self,
        context: &TeamLifecycleContext,
    ) -> adk_core::Result<TeamLifecycleDecision> {
        let what = boundary(context);
        if context.phase == TeamLifecyclePhase::Relationship && context.to.as_deref() == self.veto {
            self.trail
                .lock()
                .unwrap()
                .push(format!("before {what} → terminate"));
            return Ok(TeamLifecycleDecision::Terminate {
                reason: "配置审查需要人工批准".into(),
            });
        }
        self.trail.lock().unwrap().push(format!("before {what}"));
        Ok(TeamLifecycleDecision::Continue)
    }

    async fn after(
        &self,
        context: &TeamLifecycleContext,
        outcome: &TeamLifecycleOutcome,
    ) -> adk_core::Result<()> {
        let result = match outcome {
            TeamLifecycleOutcome::Succeeded => "succeeded".to_string(),
            TeamLifecycleOutcome::Failed { code, .. } => {
                format!("failed({})", code.as_deref().unwrap_or("-"))
            }
            TeamLifecycleOutcome::Terminated { .. } => "terminated".to_string(),
        };
        self.trail
            .lock()
            .unwrap()
            .push(format!("after {} → {result}", boundary(context)));
        Ok(())
    }
}
// endregion hook

fn member_agent(name: &str, model: Arc<TeamLlm>) -> Result<Arc<dyn Agent>> {
    Ok(Arc::new(
        LlmAgentBuilder::new(name)
            .instruction(format!(
                "角色：{name} 只审查请求里的那个文件，回一句发现。仓库={{repo?}} 令牌={{token?}}"
            ))
            .model(model)
            .tool(Arc::new(note_finding()))
            .build()?,
    ))
}

fn blackboard_spec() -> Result<BlackboardSpec> {
    Ok(serde_json::from_value(json!({
        "name": "review_board",
        "members": ["core", "config"],
        "schedule": { "strategy": "roundRobin" },
        "policy": {
            "maxRounds": 3,
            "history": { "mode": "last", "max_messages": 2 },
            "termination": { "stopOnEscalation": true, "textMarkers": ["[DONE]"] }
        }
    }))?)
}

/// 跑一轮对话，返回这一轮的调用 ID 和错误码（如果有）。
async fn turn(
    runner: &Runner,
    message: &str,
    lines: &mut Vec<String>,
) -> Result<(String, Option<String>)> {
    lines.push(format!("--- turn: {message}"));
    let mut invocation = String::new();
    let mut error = None;
    let mut stream = runner
        .run_with_config(
            "user".try_into()?,
            "s1".try_into()?,
            Content::new("user").with_text(message),
            None,
        )
        .await?;
    while let Some(event) = stream.next().await {
        let event = match event {
            Ok(event) => event,
            Err(e) => {
                lines.push(format!("[error] {}", e.code));
                error = Some(e.code.to_string());
                break;
            }
        };
        if invocation.is_empty() {
            invocation = event.invocation_id.clone();
        }
        lines.extend(
            trace::event_lines(&event)
                .into_iter()
                .filter(|l| !l.contains("__adk_team_execution_v1") && !l.ends_with("] final")),
        );
    }
    Ok((invocation, error))
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let model = Arc::new(TeamLlm {
        scenario: scenario.into(),
        saw: Mutex::new(Vec::new()),
        views: Mutex::new(Vec::new()),
    });
    let gate = Arc::new(Gate {
        veto: (scenario == "lifecycle").then_some("config"),
        trail: Mutex::new(Vec::new()),
    });
    let mut lines = Vec::new();
    let core = member_agent("core", model.clone())?;
    let config = member_agent("config", model.clone())?;
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "r15".into(),
            user_id: "user".into(),
            session_id: Some("s1".into()),
            // lead 会话里的状态：仓库名可以给队友，令牌不行
            state: [
                ("repo".to_string(), json!("仓库=demo")),
                ("token".to_string(), json!("abc-secret")),
            ]
            .into(),
        })
        .await?;
    let mut team_edges = None;
    let root: Arc<dyn Agent> = if scenario == "blackboard" {
        Arc::new(blackboard_spec()?.compile([core, config])?)
    } else {
        let lead = LlmAgentBuilder::new("lead")
            .instruction("角色：lead 把文件分给队友审查，汇总他们的发现。")
            .model(model.clone())
            .tool_execution_strategy(ToolExecutionStrategy::Parallel)
            .build()?;
        let agents: [Arc<dyn Agent>; 3] = [Arc::new(lead), core, config];
        let team = Arc::new(
            team_spec(scenario)?
                .compile_with_hooks(agents, [gate.clone() as Arc<dyn TeamLifecycleHook>])?,
        );
        team_edges = Some(team.clone());
        team
    };
    let mut builder = Runner::builder();
    if matches!(scenario, "write-scope-guarded" | "write-conflict") {
        builder = builder.plugin_manager(Arc::new(keep_delegate_state_out()));
    }
    let runner = builder
        .app_name("r15")
        .agent(root)
        .session_service(sessions.clone())
        .tool_policy(Arc::new(
            DeclarativePolicy::builder()
                .allow("core")
                .allow("config")
                .allow("note_finding")
                .build(),
        ))
        .without_intra_compaction()
        .build()?;
    let (invocation, error) = if scenario == "blackboard" {
        turn(
            &runner,
            "审查 src/lib.rs 和 config.toml，有线索就写在黑板上",
            &mut lines,
        )
        .await?
    } else {
        turn(&runner, BACKGROUND, &mut lines).await?;
        // 钩子只记第二轮
        gate.trail.lock().unwrap().clear();
        turn(&runner, "审查 src/lib.rs 和 config.toml", &mut lines).await?
    };
    let saw = model.saw.lock().unwrap().clone();
    lines.extend(model.views.lock().unwrap().iter().cloned());
    let mut extra = String::new();
    if let Some(team) = &team_edges
        && let Some(receipt) = team.execution_snapshot(&invocation)
    {
        let edges: Vec<String> = receipt
            .edges
            .iter()
            .map(|e| format!("{}:{}", e.to, format!("{:?}", e.status).to_lowercase()))
            .collect();
        extra.push_str(&format!(" edges=[{}]", edges.join(",")));
    }
    let trail = gate.trail.lock().unwrap().clone();
    if !trail.is_empty() && scenario == "lifecycle" {
        for line in &trail {
            lines.push(format!("[hook] {line}"));
        }
    }
    let session = sessions
        .get(GetRequest {
            app_name: "r15".into(),
            user_id: "user".into(),
            session_id: "s1".into(),
            num_recent_events: None,
            after: None,
        })
        .await?;
    let mut written: Vec<String> = session
        .state()
        .all()
        .into_iter()
        .filter(|(k, _)| !k.starts_with("__") && k != "repo" && k != "token")
        .map(|(k, _)| k)
        .collect();
    written.sort();
    let summary = format!(
        "{scenario}: saw=[{}] written=[{}]{extra} stop={}",
        saw.join(","),
        written.join(","),
        error
            .map(|e| format!("error:{e}"))
            .unwrap_or_else(|| "ok".into())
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
        _ => Err(format!("usage: agent-teams [{}]", CASES.join("|")).into()),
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
    async fn the_edge_policy_decides_what_a_teammate_sees() {
        assert!(summary("isolated").await.contains("saw=[core:1msg:-]"));
        assert!(summary("last-two").await.contains("saw=[core:2msg:-]"));
        // stateKeys 挡住了令牌这个状态键，挡不住历史里那句话
        assert!(
            summary("shared-scoped")
                .await
                .contains("saw=[core:3msg:repo:leaked]")
        );
    }

    #[tokio::test]
    async fn write_keys_fail_the_delegation_but_forwarded_events_still_write() {
        let open = summary("write-scope").await;
        assert!(
            open.contains("written=[finding_config,finding_core,verdict]"),
            "{open}"
        );
        assert!(
            open.contains("edges=[core:failed,config:completed]"),
            "{open}"
        );
        let guarded = summary("write-scope-guarded").await;
        assert!(guarded.contains("written=[finding_config]"), "{guarded}");
        // 两个并行委派写同一个键：本章的替身模型下两次检查都通过，后完成的覆盖先完成的
        let (lines, _) = run("write-conflict").await.unwrap();
        let last = lines
            .iter()
            .rev()
            .find(|l| l.starts_with("[lead] state   summary"))
            .unwrap();
        assert!(last.contains("config："), "{last}");
    }

    #[tokio::test]
    async fn budget_and_lifecycle_hooks_stop_work_at_team_boundaries() {
        assert!(
            summary("team-budget")
                .await
                .ends_with("stop=error:budget.model_calls")
        );
        let (lines, line) = run("lifecycle").await.unwrap();
        assert!(line.contains("edges=[core:completed]"), "{line}");
        assert!(
            lines
                .iter()
                .any(|l| l == "[hook] before edge lead→config → terminate")
        );
    }

    #[tokio::test]
    async fn teammates_on_a_blackboard_see_each_others_clues() {
        let (lines, line) = run("blackboard").await.unwrap();
        assert!(line.contains("saw=[core:1msg,config:2msg]"), "{line}");
        assert!(lines.iter().any(|l| l.contains("[DONE]")));
    }
}
