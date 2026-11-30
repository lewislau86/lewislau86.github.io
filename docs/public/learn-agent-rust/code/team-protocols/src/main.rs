//! R16（ADK-Rust 3.0）：团队协作协议。
//!
//!   cargo run --locked                       全部场景的摘要
//!   cargo run --locked -- changed-plan       某个场景的完整轨迹（场景名见 CASES）
//!
//! lead 让队友 core 修复 `src/lib.rs` 里没检查空的 `values[0]`。两层约定：
//! 框架这一层写在委派边上：委派要人批准（`approval: required`）、超时、重试再换备用队友、熔断；
//! 应用这一层是本章自己写的一个小协议：core 先提交计划（带编号的请求），lead 批准（回复必须对上编号、
//! 必须由请求指定的人发出），core 写文件时，写入点检查“有一份批准、批准的正是现在的计划、还没过期”。
//! 收发身份取自框架给工具的调用者名字，模型写不了。
//! 三个成员都是 `LlmAgent`，模型是按规则回复的替身；暂停的 Tokio 时钟，协议的时间由程序注入。
mod trace;

use std::{
    collections::{BTreeMap, VecDeque},
    path::PathBuf,
    sync::{
        Arc, Mutex,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};

use adk_agent::{LlmAgentBuilder, TeamSpec};
use adk_core::{
    AdkError, Agent, ApprovalScope, ApprovalStore, Content, DeclarativePolicy, ErrorCategory,
    ErrorComponent, FinishReason, InMemoryApprovalStore, Llm, LlmRequest, LlmResponse,
    LlmResponseStream, Part, ToolApproval, ToolContext, ToolEffect,
};
use adk_runner::Runner;
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "approval-required",
    "approval-denied",
    "approval-from-lead",
    "retry-fallback",
    "timeout",
    "circuit-breaker",
    "protocol",
    "unapproved",
    "wrong-responder",
    "duplicate-response",
    "changed-plan",
    "expired",
    "replay-write",
    "mailbox-full",
];

const RESUME: &str = "审批已处理，请继续";
const PLAN: &str = "在读 values[0] 之前检查 values 是否为空";
const PLAN2: &str = "顺便把 values 改成 Option";

// region protocol
/// 一条带编号的请求：谁发给谁、什么计划、状态。
#[derive(Clone)]
struct Request {
    from: String,
    to: String,
    plan: String,
    state: &'static str,
    /// 批准以后到这个时刻（秒）为止有效
    deadline: Option<i64>,
}

/// 应用自己的协作协议：请求表、每个成员的有界邮箱、注入的时钟。
struct Protocol {
    requests: BTreeMap<String, Request>,
    mailboxes: BTreeMap<String, VecDeque<String>>,
    capacity: usize,
    next: usize,
    now: i64,
    /// 每个成员最近一次提交的计划
    latest_plan: BTreeMap<String, String>,
}

fn rejected(reason: &str) -> Value {
    json!({ "status": "rejected", "reason": reason })
}

impl Protocol {
    /// 提交计划：编号、记进请求表、投进 lead 的邮箱；邮箱满了就整件事不算数（请求表也不留）。
    fn submit(&mut self, from: &str, plan: &str) -> Value {
        let id = format!("req-{}", self.next + 1);
        let mailbox = self.mailboxes.entry("lead".into()).or_default();
        if mailbox.len() >= self.capacity {
            return rejected("mailbox_full");
        }
        mailbox.push_back(id.clone());
        self.next += 1;
        self.requests.insert(
            id.clone(),
            Request {
                from: from.into(),
                to: "lead".into(),
                plan: plan.into(),
                state: "pending",
                deadline: None,
            },
        );
        self.latest_plan.insert(from.into(), plan.into());
        json!({ "status": "submitted", "request_id": id })
    }

    /// 回复：请求要存在、还在等回复、回复的人必须是请求指定的接收人。
    fn respond(&mut self, responder: &str, id: &str, approve: bool) -> Value {
        let Some(request) = self.requests.get_mut(id) else {
            return rejected("unknown_request");
        };
        if request.to != responder {
            return rejected("wrong_identity");
        }
        if request.state != "pending" {
            return rejected("request_not_pending");
        }
        request.state = if approve { "approved" } else { "rejected" };
        request.deadline = approve.then_some(self.now + 60);
        if let Some(mailbox) = self.mailboxes.get_mut(responder) {
            mailbox.retain(|m| m != id);
        }
        json!({ "status": request.state, "request_id": id })
    }

    /// 写入点的检查：这个成员有一份已批准、还没用过的计划，批准的正是它现在的计划，而且没过期。
    /// 通过以后这份批准就用掉了：一次批准，一次写入。
    fn take_grant(&mut self, writer: &str) -> std::result::Result<String, &'static str> {
        let latest = self.latest_plan.get(writer).ok_or("not_approved")?;
        let (id, approved) = self
            .requests
            .iter_mut()
            .filter(|(_, r)| r.from == writer && r.state == "approved")
            .max_by_key(|(id, _)| id[4..].parse::<usize>().unwrap_or(0))
            .ok_or("not_approved")?;
        if approved.plan != *latest {
            return Err("plan_changed");
        }
        if approved.deadline.is_some_and(|d| self.now > d) {
            return Err("expired");
        }
        approved.state = "used";
        Ok(id.clone())
    }
}
// endregion protocol

// region tools
/// 协议的四个工具。身份一律取 `ctx.agent_name()`：是框架告诉工具“谁在调用”，不是模型填的参数。
fn tools(protocol: Arc<Mutex<Protocol>>, root: PathBuf) -> Vec<Arc<FunctionTool>> {
    let p = protocol.clone();
    let submit = FunctionTool::new(
        "submit_plan",
        "提交一份修改计划，等 lead 批准：plan 是计划内容。",
        move |ctx: Arc<dyn ToolContext>, args: Value| {
            let p = p.clone();
            async move {
                let plan = args["plan"].as_str().unwrap_or("");
                Ok(p.lock().unwrap().submit(ctx.agent_name(), plan))
            }
        },
    );
    let p = protocol.clone();
    let inbox = FunctionTool::new(
        "inbox",
        "查看自己邮箱里等待回复的请求。",
        move |ctx: Arc<dyn ToolContext>, _args: Value| {
            let p = p.clone();
            async move {
                let p = p.lock().unwrap();
                let pending: Vec<Value> = p
                    .mailboxes
                    .get(ctx.agent_name())
                    .into_iter()
                    .flatten()
                    .map(|id| json!({ "request_id": id, "from": p.requests[id].from, "plan": p.requests[id].plan }))
                    .collect();
                Ok(json!({ "pending": pending }))
            }
        },
    )
    .with_effect(ToolEffect::ReadOnly);
    let p = protocol.clone();
    let respond = FunctionTool::new(
        "respond",
        "回复一个请求：request_id 是请求编号，approve 是否批准。",
        move |ctx: Arc<dyn ToolContext>, args: Value| {
            let p = p.clone();
            async move {
                let id = args["request_id"].as_str().unwrap_or("");
                let approve = args["approve"].as_bool().unwrap_or(false);
                Ok(p.lock().unwrap().respond(ctx.agent_name(), id, approve))
            }
        },
    );
    let p = protocol;
    let write = FunctionTool::new(
        "write_file",
        "按批准的计划写文件：path 是路径，content 是内容。",
        move |ctx: Arc<dyn ToolContext>, args: Value| {
            let (p, root) = (p.clone(), root.clone());
            async move {
                let path = args["path"].as_str().unwrap_or("");
                // 只许写临时目录里的相对路径
                if path.is_empty() || path.starts_with('/') || path.contains("..") {
                    return Ok(rejected("bad_path"));
                }
                let granted = p.lock().unwrap().take_grant(ctx.agent_name());
                match granted {
                    Err(reason) => Ok(rejected(reason)),
                    Ok(request) => {
                        let path = root.join(path);
                        std::fs::write(&path, args["content"].as_str().unwrap_or("")).map_err(
                            |e| {
                                AdkError::new(
                                    ErrorComponent::Tool,
                                    ErrorCategory::Unavailable,
                                    "tool.write_failed",
                                    e.to_string(),
                                )
                            },
                        )?;
                        Ok(json!({ "status": "written", "under": request }))
                    }
                }
            }
        },
    );
    vec![
        Arc::new(submit),
        Arc::new(inbox),
        Arc::new(respond),
        Arc::new(write),
    ]
}
// endregion tools

// region spec
/// 框架这一层：每条委派边上的策略。
fn team_spec(scenario: &str) -> Result<TeamSpec> {
    let core_edge = match scenario {
        // 每次委派给 core 都要人批准
        "approval-from-lead" | "approval-required" | "approval-denied" => {
            json!({ "approval": "required" })
        }
        // 失败重试一次，再失败交给 core_backup
        "retry-fallback" => json!({
            "failure": { "strategy": "retryThenFallback", "max_attempts": 2, "target": "core_backup" }
        }),
        // 同样的重试与备用，再加 1 秒的超时（实际由调用方对整次委派计时）
        "timeout" => json!({
            "timeoutMs": 1000,
            "failure": { "strategy": "retryThenFallback", "max_attempts": 2, "target": "core_backup" }
        }),
        // 连续失败 2 次就熔断 60 秒；失败作为结果交回 lead
        "circuit-breaker" => json!({
            "failure": { "strategy": "returnError" },
            "circuitBreaker": { "failureThreshold": 2, "resetAfterMs": 60000 }
        }),
        _ => json!({ "failure": { "strategy": "returnError" } }),
    };
    let spec = json!({
        "name": "fix_team",
        "coordinator": "lead",
        "members": [
            { "name": "lead" },
            { "name": "core", "description": "修改源码" },
            { "name": "core_backup", "description": "core 不可用时的备用" },
            { "name": "config", "description": "审查配置" }
        ],
        "relationships": [
            { "from": "lead", "to": "core", "kind": "delegate", "policy": core_edge },
            { "from": "lead", "to": "core_backup", "kind": "delegate" },
            { "from": "lead", "to": "config", "kind": "delegate", "policy": { "failure": { "strategy": "returnError" } } }
        ],
        "policy": {
            "maxTransferDepth": 2, "maxDelegationDepth": 1, "maxConcurrentDelegations": 1,
            "context": "isolated", "failure": "propagate"
        }
    });
    Ok(serde_json::from_value(spec)?)
}
// endregion spec

// region root
/// 每一轮都从同一个起点开始：Runner 默认把下一轮交给上一轮最后发言的成员（这里是 lead），
/// 而挂起的委派记在这一轮起点的执行身份下（第一轮是团队的根），换了起点恢复会被拒绝。
/// 这个外壳不支持转交，Runner 判断成员都不能直接续上，只能从它开始，它再把整轮交给团队。
/// 它只转发 `run`；真实项目要把团队的其他钩子（输入护栏、关闭、预热）也转发过去。
struct FromTheTop {
    team: Arc<dyn Agent>,
}

#[async_trait]
impl Agent for FromTheTop {
    fn name(&self) -> &str {
        "fix_app"
    }

    fn description(&self) -> &str {
        "每一轮都从团队的根开始"
    }

    fn sub_agents(&self) -> &[Arc<dyn Agent>] {
        std::slice::from_ref(&self.team)
    }

    fn supports_agent_transfer(&self) -> bool {
        false
    }

    async fn run(
        &self,
        ctx: Arc<dyn adk_core::InvocationContext>,
    ) -> adk_core::Result<adk_core::EventStream> {
        self.team.run(ctx).await
    }
}
// endregion root

// region model
/// 替身模型：lead 按场景脚本一步一步调用工具；队友按收到的请求行事。
struct TeamLlm {
    scenario: String,
    core_attempts: AtomicUsize,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

fn role_of(request: &LlmRequest) -> String {
    request
        .contents
        .iter()
        .filter(|c| c.role == "system")
        .map(texts)
        .find_map(|t| t.split("角色：").nth(1).map(str::to_owned))
        .and_then(|t| t.split_whitespace().next().map(str::to_owned))
        .unwrap_or_default()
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

/// 最后一条用户消息之后的工具结果（按出现顺序）。
fn results(request: &LlmRequest) -> Vec<(String, Value)> {
    let start = request
        .contents
        .iter()
        .rposition(|c| c.role == "user" && !texts(c).is_empty())
        .unwrap_or(0);
    request.contents[start..]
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

fn short(value: &Value) -> String {
    if value["status"] == "confirmation_pending" {
        return "held".into();
    }
    if let Some(error) = value.get("error").and_then(Value::as_str)
        && error.contains("was not run")
    {
        return "refused".into();
    }
    if let Some(pending) = value.get("pending").and_then(Value::as_array) {
        return format!("pending:{}", pending.len());
    }
    if let Some(error) = value.get("error") {
        let e = error.as_str().unwrap_or("?");
        return format!("error:{}", e.split(':').next().unwrap_or(e));
    }
    if let Some(reason) = value.get("reason") {
        return format!("rejected:{}", reason.as_str().unwrap_or("?"));
    }
    if let Some(r) = value.get("response") {
        return r.as_str().unwrap_or("?").to_owned();
    }
    value["status"].as_str().unwrap_or("?").to_owned()
}

impl TeamLlm {
    /// lead 的脚本：每一步是一次工具调用，`$req` 换成最近一次查邮箱看到的第一个请求编号。
    fn lead_script(&self) -> Vec<(&'static str, Value)> {
        let fix = ("core", json!({ "request": format!("提交计划：{PLAN}") }));
        let write = ("core", json!({ "request": "写入 src/lib.rs" }));
        let inbox = ("inbox", json!({}));
        let approve = ("respond", json!({ "request_id": "$req", "approve": true }));
        match self.scenario.as_str() {
            "approval-from-lead" | "approval-required" | "approval-denied" | "retry-fallback"
            | "timeout" => {
                vec![("core", json!({ "request": "看一下 src/lib.rs" }))]
            }
            "circuit-breaker" => vec![
                ("core", json!({ "request": "看一下 src/lib.rs（第 1 次）" })),
                ("core", json!({ "request": "看一下 src/lib.rs（第 2 次）" })),
                ("core", json!({ "request": "看一下 src/lib.rs（第 3 次）" })),
            ],
            "protocol" => vec![fix, inbox, approve, write],
            "unapproved" => vec![fix, write],
            "wrong-responder" => vec![
                fix,
                inbox,
                ("config", json!({ "request": "批准 $req" })),
                write,
            ],
            "duplicate-response" => vec![fix, inbox, approve.clone(), approve, write],
            "changed-plan" => vec![
                fix,
                inbox,
                approve,
                ("core", json!({ "request": format!("提交计划：{PLAN2}") })),
                write,
            ],
            // expired 分两轮：第一轮批准，第二轮写入（中间时钟拨快 61 秒）
            "expired" => vec![fix, inbox, approve],
            // 一次批准写了一次以后，再写一次
            "replay-write" => vec![fix, inbox, approve, write.clone(), write],
            "mailbox-full" => vec![
                fix,
                ("core", json!({ "request": format!("提交计划：{PLAN2}") })),
                inbox,
            ],
            _ => vec![],
        }
    }

    fn lead(&self, request: &LlmRequest) -> Vec<Part> {
        let last_user = request
            .contents
            .iter()
            .rev()
            .find(|c| c.role == "user" && !texts(c).is_empty())
            .map(texts)
            .unwrap_or_default();
        let done = results(request);
        if last_user == RESUME {
            // 审批处理完的这一轮：汇报 core 最后的结果（整段对话里找）
            let outcome = request
                .contents
                .iter()
                .flat_map(|c| c.parts.iter())
                .filter_map(|p| match p {
                    Part::FunctionResponse {
                        function_response, ..
                    } if function_response.name == "core" => {
                        Some(short(&function_response.response))
                    }
                    _ => None,
                })
                .next_back()
                .unwrap_or_else(|| "-".into());
            return vec![text(format!("lead：core={outcome}"))];
        }
        let script = if last_user.contains("写入") {
            vec![("core", json!({ "request": "写入 src/lib.rs" }))]
        } else {
            self.lead_script()
        };
        if let Some((tool, args)) = script.get(done.len()) {
            let req = done
                .iter()
                .rev()
                .find(|(n, _)| n == "inbox")
                .and_then(|(_, v)| v["pending"][0]["request_id"].as_str().map(str::to_owned))
                .unwrap_or_else(|| "req-?".into());
            let args: Value =
                serde_json::from_str(&args.to_string().replace("$req", &req)).unwrap_or_default();
            // 调用 ID 带上第几轮，和真实模型一样，每次调用的 ID 都不同
            let turn = request
                .contents
                .iter()
                .filter(|c| c.role == "user" && !texts(c).is_empty())
                .count();
            return vec![call(
                tool,
                args,
                &format!("lead-t{turn}-{}", done.len() + 1),
            )];
        }
        let lines: Vec<String> = done
            .iter()
            .map(|(n, v)| format!("{n}={}", short(v)))
            .collect();
        vec![text(format!("lead：{}", lines.join("；")))]
    }

    /// 队友：按请求调用一个工具，拿到结果后回一句。
    async fn member(&self, me: &str, request: &LlmRequest) -> adk_core::Result<Vec<Part>> {
        let asked = request
            .contents
            .iter()
            .rev()
            .find(|c| c.role == "user")
            .map(texts)
            .unwrap_or_default();
        let done = results(request);
        if me == "core" && done.is_empty() {
            let n = self.core_attempts.fetch_add(1, Ordering::SeqCst) + 1;
            match self.scenario.as_str() {
                // core 的模型很慢：每次都要 5 秒（暂停时钟上）
                "timeout" => tokio::time::sleep(Duration::from_secs(5)).await,
                "circuit-breaker" | "retry-fallback" => {
                    return Err(AdkError::new(
                        ErrorComponent::Model,
                        ErrorCategory::Unavailable,
                        "model.unavailable",
                        format!("core 的模型暂时不可用（第 {n} 次）"),
                    ));
                }
                _ => {}
            }
        }
        if let Some(plan) = asked.strip_prefix("提交计划：")
            && done.is_empty()
        {
            return Ok(vec![call("submit_plan", json!({ "plan": plan }), "submit")]);
        }
        if asked.starts_with("写入") && done.is_empty() {
            return Ok(vec![call(
                "write_file",
                json!({ "path": "lib.rs", "content": "if values.is_empty() { return None; }\n" }),
                "write",
            )]);
        }
        if let Some(id) = asked.strip_prefix("批准 ")
            && done.is_empty()
        {
            return Ok(vec![call(
                "respond",
                json!({ "request_id": id, "approve": true }),
                "respond",
            )]);
        }
        let outcome: Vec<String> = done.iter().map(|(_, v)| short(v)).collect();
        Ok(vec![text(if outcome.is_empty() {
            format!("{me}：src/lib.rs 第 3 行 values[0] 没有检查空")
        } else {
            format!("{me}：{}", outcome.join("，"))
        })])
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
            me => self.member(me, &request).await?,
        };
        reply(parts)
    }
}
// endregion model

async fn turn(runner: &Runner, message: &str, lines: &mut Vec<String>) -> Result<()> {
    lines.push(format!("--- turn: {message}"));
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
                break;
            }
        };
        // 等待审批的那一行带着整份请求（含签名摘要），轨迹里只写工具名和调用 ID
        if let Some(held) = &event.actions.tool_confirmation {
            lines.push(format!(
                "[{}] held    {} id={}",
                event.author,
                held.tool_name,
                held.function_call_id.as_deref().unwrap_or("?")
            ));
        }
        lines.extend(trace::event_lines(&event).into_iter().filter(|l| {
            !l.contains("__adk_team_execution_v1")
                && !l.ends_with("] final")
                && !l.contains("] held    ToolConfirmationRequest")
        }));
    }
    Ok(())
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let dir = tempfile::tempdir()?;
    let model = Arc::new(TeamLlm {
        scenario: scenario.into(),
        core_attempts: AtomicUsize::new(0),
    });
    let protocol = Arc::new(Mutex::new(Protocol {
        requests: BTreeMap::new(),
        mailboxes: BTreeMap::new(),
        capacity: if scenario == "mailbox-full" { 1 } else { 4 },
        next: 0,
        now: 0,
        latest_plan: BTreeMap::new(),
    }));
    let [submit, inbox, respond, write] =
        <[Arc<FunctionTool>; 4]>::try_from(tools(protocol.clone(), dir.path().to_path_buf()))
            .map_err(|_| "tools")?;
    let member = |name: &str| -> Result<Arc<dyn Agent>> {
        Ok(Arc::new(
            LlmAgentBuilder::new(name)
                .instruction(format!(
                    "角色：{name} 按 lead 的请求修改源码，先提交计划，批准后再写。"
                ))
                .model(model.clone())
                .tool(submit.clone())
                .tool(write.clone())
                .tool(respond.clone())
                .build()?,
        ))
    };
    let lead = LlmAgentBuilder::new("lead")
        .instruction("角色：lead 协调修复：让 core 提交计划，看邮箱，批准后再让 core 写入。")
        .model(model.clone())
        .tool(inbox.clone())
        .tool(respond.clone())
        .build()?;
    let agents: [Arc<dyn Agent>; 4] = [
        Arc::new(lead),
        member("core")?,
        member("core_backup")?,
        member("config")?,
    ];
    let team = Arc::new(team_spec(scenario)?.compile(agents)?);
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "r16".into(),
            user_id: "user".into(),
            session_id: Some("s1".into()),
            state: Default::default(),
        })
        .await?;
    let approvals = Arc::new(InMemoryApprovalStore::new());
    let root: Arc<dyn Agent> = if matches!(scenario, "approval-required" | "approval-denied") {
        Arc::new(FromTheTop { team: team.clone() })
    } else {
        team.clone()
    };
    let runner = Runner::builder()
        .app_name("r16")
        .agent(root)
        .approval_store(approvals.clone())
        .session_service(sessions)
        .tool_policy(Arc::new(
            DeclarativePolicy::builder()
                .allow("core")
                .allow("core_backup")
                .allow("config")
                .allow("submit_plan")
                .allow("inbox")
                .allow("respond")
                .allow("write_file")
                .build(),
        ))
        .without_intra_compaction()
        .build()?;
    let mut lines = Vec::new();
    turn(&runner, "修复 src/lib.rs 的 values[0]", &mut lines).await?;
    let mut approval = "-".to_string();
    match scenario {
        "approval-from-lead" | "approval-required" | "approval-denied" => {
            // 审批人在审批记录里看到等待中的委派，按指纹（执行身份、工具来源与声明、工具名和参数）做决定
            let scope = ApprovalScope::new("r16", "user", "s1");
            let pending = approvals.pending(&scope).await?;
            let first = pending.first().ok_or("nothing is waiting for approval")?;
            lines.push(format!(
                "[approver] pending: {} {}",
                first.request.tool_name, first.request.args
            ));
            let decision = if scenario != "approval-denied" {
                ToolApproval::approve()
            } else {
                ToolApproval::deny().with_message("先别动 core")
            };
            approval = if scenario != "approval-denied" {
                "approve".into()
            } else {
                "deny".into()
            };
            lines.push(format!("[approver] decide: {approval}"));
            approvals
                .decide(&scope, &first.fingerprint, decision)
                .await?;
            turn(&runner, RESUME, &mut lines).await?;
        }
        "expired" => {
            protocol.lock().unwrap().now += 61;
            lines.push("[host] 61 s later".into());
            turn(&runner, "按批准的计划写入", &mut lines).await?;
        }
        _ => {}
    }
    let p = protocol.lock().unwrap();
    let requests: Vec<String> = p
        .requests
        .iter()
        .map(|(id, r)| format!("{id}:{}", r.state))
        .collect();
    let written = dir.path().join("lib.rs").exists();
    let summary = format!(
        "{scenario}: core_runs={} approval={approval} requests=[{}] written={}",
        model.core_attempts.load(Ordering::SeqCst),
        requests.join(","),
        if written { "yes" } else { "no" }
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
        _ => Err(format!("usage: team-protocols [{}]", CASES.join("|")).into()),
    }
}

// 暂停的时钟：超时和重试的等待按到期先后推进，不消耗真实时间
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
    async fn a_relationship_approval_resumes_only_from_the_same_starting_agent() {
        assert!(
            summary("approval-required")
                .await
                .contains("core_runs=1 approval=approve")
        );
        assert!(
            summary("approval-denied")
                .await
                .contains("core_runs=0 approval=deny")
        );
        let (lines, _) = run("approval-from-lead").await.unwrap();
        assert!(lines.iter().any(|l| l.contains("is resuming it")));
    }

    #[tokio::test(start_paused = true)]
    async fn failures_retry_then_fall_back_but_a_timeout_is_left_unknown() {
        assert!(summary("retry-fallback").await.contains("core_runs=2"));
        let (lines, _) = run("timeout").await.unwrap();
        assert!(
            lines
                .iter()
                .any(|l| l.contains("status=outcome_unknown code=tool.timeout"))
        );
        let (lines, _) = run("circuit-breaker").await.unwrap();
        assert!(
            lines
                .iter()
                .any(|l| l.contains("circuit from 'lead' to 'core' is open"))
        );
    }

    #[tokio::test(start_paused = true)]
    async fn a_write_needs_a_current_unexpired_approval_from_the_right_member() {
        assert!(summary("protocol").await.ends_with("written=yes"));
        for name in ["unapproved", "wrong-responder", "changed-plan", "expired"] {
            assert!(summary(name).await.ends_with("written=no"), "{name}");
        }
        assert!(
            summary("replay-write")
                .await
                .contains("requests=[req-1:used]")
        );
        for name in ["unapproved"] {
            assert!(summary(name).await.ends_with("written=no"), "{name}");
        }
    }

    #[test]
    fn the_protocol_table_rejects_bad_replies_and_a_full_mailbox() {
        let mut p = Protocol {
            requests: BTreeMap::new(),
            mailboxes: BTreeMap::new(),
            capacity: 1,
            next: 0,
            now: 0,
            latest_plan: BTreeMap::new(),
        };
        assert_eq!(p.submit("core", "a")["request_id"], "req-1");
        assert_eq!(p.submit("core", "b")["reason"], "mailbox_full");
        assert_eq!(p.requests.len(), 1);
        assert_eq!(
            p.respond("config", "req-1", true)["reason"],
            "wrong_identity"
        );
        assert_eq!(
            p.respond("lead", "req-9", true)["reason"],
            "unknown_request"
        );
        assert_eq!(p.respond("lead", "req-1", true)["status"], "approved");
        assert_eq!(
            p.respond("lead", "req-1", true)["reason"],
            "request_not_pending"
        );
        assert_eq!(p.take_grant("core"), Ok("req-1".into()));
        // 一次批准只能写一次
        assert_eq!(p.take_grant("core"), Err("not_approved"));
        // lead 拒绝的计划不能写
        p.mailboxes.clear();
        assert_eq!(p.submit("core", "c")["request_id"], "req-2");
        assert_eq!(p.respond("lead", "req-2", false)["status"], "rejected");
        assert_eq!(p.take_grant("core"), Err("not_approved"));
    }
}
