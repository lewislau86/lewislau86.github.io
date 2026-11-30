//! P05（ADK-Rust 3.0）：固定工作流与目标控制。
//!
//!   cargo run --locked                     全部场景的摘要
//!   cargo run --locked -- false-final      某个场景的完整轨迹（场景名见 CASES）
//!
//! 目标：读 source.txt（苹果 7、梨 11），写出 report.txt，含 apples=7、pears=11、total=18 三行。
//! 外层是应用自己的固定步骤：准备（冻结合同）→ 执行循环 → 独立验收 → 完成或交接；
//! 中间的执行循环交给 ADK-Rust 的 `LoopAgent`：执行者（`LlmAgent`）写报告，验收者（`CustomAgent`）
//! 每一轮重新读真实文件，按合同判断满足、可修复还是受阻。整次运行有模型调用预算（`RunBudget`），
//! “继续”时应用另记累计额度。最后三个场景是对照：adk-harness（Beta）的目标引擎，
//! 用一条真实的 `until` 命令或一个评分模型判断完成。模型是按规则回复的替身。
mod trace;

use std::{
    path::{Path, PathBuf},
    sync::{
        Arc, Mutex,
        atomic::{AtomicUsize, Ordering},
    },
};

use adk_agent::{CustomAgent, LlmAgentBuilder, LoopAgent};
use adk_core::{
    Agent, Content, Event, FinishReason, InvocationContext, Llm, LlmRequest, LlmResponse,
    LlmResponseStream, Part, RunBudget, RunConfig, ToolContext, ToolEffect,
};
use adk_devtools::{HostLauncher, Workspace};
use adk_harness::{
    GoalRecord, GoalRubric, GoalSpec, GoalStatus, GoalStore, InMemoryGoalStore, UntilCheckAgent,
};
use adk_runner::Runner;
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use adk_tool::FunctionTool;
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "normal",
    "false-final",
    "wrong-total",
    "loop-cap",
    "changed-source",
    "already-satisfied",
    "missing-source",
    "model-budget",
    "continue-budget",
    "goal-until-pass",
    "goal-until-exhausted",
    "goal-rubric-fooled",
];

const SOURCE: &str = "apples 7\npears 11\n";
const GOOD: &str = "apples=7\npears=11\ntotal=18\n";

// region contract
/// 执行前冻结的合同：期望的三个字段，以及当时 source.txt 的内容。
#[derive(Clone, Debug)]
struct Contract {
    apples: i64,
    pears: i64,
    source: String,
}

/// 读输入、冻结合同。输入缺失或不能解析，就没有合同，直接交给人。
fn prepare(dir: &Path) -> std::result::Result<Contract, String> {
    let source = std::fs::read_to_string(dir.join("source.txt"))
        .map_err(|_| "source.txt is missing".to_string())?;
    let number = |name: &str| {
        source
            .lines()
            .find_map(|l| l.strip_prefix(name)?.trim().parse::<i64>().ok())
            .ok_or_else(|| format!("source.txt has no {name}"))
    };
    Ok(Contract {
        apples: number("apples")?,
        pears: number("pears")?,
        source,
    })
}

#[derive(Debug, PartialEq)]
enum Verdict {
    Satisfied,
    Repairable { correct: usize },
    Blocked(String),
}

/// 验收：重新读真实文件。输入变了就受阻；三个字段都对才算满足；否则可修复，记下对了几个。
fn verify(dir: &Path, contract: &Contract) -> Verdict {
    match std::fs::read_to_string(dir.join("source.txt")) {
        Ok(now) if now == contract.source => {}
        _ => {
            return Verdict::Blocked(
                "source.txt changed or disappeared after the contract was frozen".into(),
            );
        }
    }
    let report = std::fs::read_to_string(dir.join("report.txt")).unwrap_or_default();
    let field = |name: &str| {
        let values: Vec<&str> = report
            .lines()
            .filter_map(|l| l.strip_prefix(&format!("{name}=")))
            .collect();
        // 每个字段必须恰好出现一次
        (values.len() == 1)
            .then(|| values[0].trim().parse::<i64>().ok())
            .flatten()
    };
    let expected = [
        ("apples", contract.apples),
        ("pears", contract.pears),
        ("total", contract.apples + contract.pears),
    ];
    let correct = expected
        .iter()
        .filter(|(name, want)| field(name) == Some(*want))
        .count();
    if correct == expected.len() {
        Verdict::Satisfied
    } else {
        Verdict::Repairable { correct }
    }
}
// endregion contract

// region executor
/// 执行者的工具：读输入、整份写报告（重写同样的内容结果一样，声明为幂等）。
fn tools(dir: PathBuf) -> (FunctionTool, FunctionTool) {
    let d = dir.clone();
    let read = FunctionTool::new(
        "read_source",
        "读 source.txt。",
        move |_ctx: Arc<dyn ToolContext>, _args: Value| {
            let d = d.clone();
            async move {
                Ok(json!({ "content": std::fs::read_to_string(d.join("source.txt")).unwrap_or_default() }))
            }
        },
    )
    .with_effect(ToolEffect::ReadOnly);
    let write = FunctionTool::new(
        "write_report",
        "整份写 report.txt：content 是全文。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let dir = dir.clone();
            async move {
                let content = args["content"].as_str().unwrap_or("").to_owned();
                std::fs::write(dir.join("report.txt"), &content).map_err(|e| {
                    adk_core::AdkError::new(
                        adk_core::ErrorComponent::Tool,
                        adk_core::ErrorCategory::Unavailable,
                        "tool.write_failed",
                        e.to_string(),
                    )
                })?;
                Ok(json!({ "status": "written" }))
            }
        },
    )
    .with_effect(ToolEffect::Idempotent);
    (read, write)
}

/// 替身执行者：每一轮写一份报告（内容按场景脚本，第 k 次写第 k 份），然后说“完成了”。
/// 它不读输入，按脚本直接写；`read_source` 只是挂着，换成真实模型时才会被调用。
struct ExecLlm {
    drafts: Vec<&'static str>,
    writes: AtomicUsize,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

#[async_trait]
impl Llm for ExecLlm {
    fn name(&self) -> &str {
        "exec-llm"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let last_is_write = request.contents.last().is_some_and(|c| {
            c.parts.iter().any(|p| {
                matches!(p, Part::FunctionResponse { function_response, .. }
                    if function_response.name == "write_report")
            })
        });
        let part = if last_is_write {
            Part::Text {
                text: "完成了：报告已经写好。".into(),
            }
        } else {
            let k = self.writes.fetch_add(1, Ordering::SeqCst);
            let draft = self.drafts[k.min(self.drafts.len() - 1)];
            Part::FunctionCall {
                name: "write_report".into(),
                args: json!({ "content": draft }),
                id: Some(format!("write-{}", k + 1)),
                thought_signature: None,
            }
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

fn executor(dir: &Path, drafts: Vec<&'static str>) -> Result<Arc<dyn Agent>> {
    let (read, write) = tools(dir.to_path_buf());
    Ok(Arc::new(
        LlmAgentBuilder::new("executor")
            .instruction("读 source.txt，写出 report.txt：apples、pears、total 各一行。")
            .model(Arc::new(ExecLlm {
                drafts,
                writes: AtomicUsize::new(0),
            }))
            .tool(Arc::new(read))
            .tool(Arc::new(write))
            .build()?,
    ))
}
// endregion executor

// region acceptance
/// 验收者：每一轮执行者说完以后运行。不信执行者的话，只看真实文件。
/// 满足或受阻就上报（escalate）结束循环；可修复但这一轮没有进展（对的字段没超过此前最好），也上报停下。
fn acceptance(dir: &Path, contract: Contract) -> Result<Arc<dyn Agent>> {
    let dir = dir.to_path_buf();
    let best = Arc::new(Mutex::new(None::<usize>));
    Ok(Arc::new(
        CustomAgent::builder("acceptance")
            .handler(move |ctx: Arc<dyn InvocationContext>| {
                let (dir, contract, best) = (dir.clone(), contract.clone(), best.clone());
                async move {
                    let mut event = Event::new(ctx.invocation_id());
                    event.author = "acceptance".into();
                    let text = match verify(&dir, &contract) {
                        Verdict::Satisfied => {
                            event.actions.escalate = true;
                            "satisfied".to_string()
                        }
                        Verdict::Blocked(reason) => {
                            event.actions.escalate = true;
                            format!("blocked: {reason}")
                        }
                        Verdict::Repairable { correct } => {
                            let mut best = best.lock().unwrap();
                            let stalled = best.is_some_and(|b| correct <= b);
                            *best = Some(best.map_or(correct, |b| b.max(correct)));
                            if stalled {
                                event.actions.escalate = true;
                                format!("stalled: still {correct}/3 fields correct")
                            } else {
                                format!("repairable: {correct}/3 fields correct, try again")
                            }
                        }
                    };
                    event.llm_response.content = Some(Content::new("model").with_text(text));
                    Ok(Box::pin(futures::stream::iter([Ok(event)])) as adk_core::EventStream)
                }
            })
            .build()?,
    ))
}
// endregion acceptance

struct Outcome {
    model_calls: usize,
    stop: String,
}

/// 跑一轮对话，记下模型被调用了几次（执行者发出的事件里有内容的那些）和这一轮怎样结束。
async fn turn(
    runner: &Runner,
    message: &str,
    config: RunConfig,
    lines: &mut Vec<String>,
) -> Result<Outcome> {
    lines.push(format!("--- turn: {message}"));
    let mut out = Outcome {
        model_calls: 0,
        stop: "completed".into(),
    };
    let mut stream = runner
        .run_with_config(
            "user".try_into()?,
            "s1".try_into()?,
            Content::new("user").with_text(message),
            Some(config),
        )
        .await?;
    while let Some(event) = stream.next().await {
        let event = match event {
            Ok(event) => event,
            Err(e) => {
                lines.push(format!("[error] {}", e.code));
                out.stop = format!("error:{}", e.code);
                break;
            }
        };
        if event.author == "executor"
            && event.llm_response.content.is_some()
            && !event.llm_response.partial
            && !event.llm_response.content.as_ref().is_some_and(|c| {
                c.parts
                    .iter()
                    .all(|p| matches!(p, Part::FunctionResponse { .. }))
            })
        {
            out.model_calls += 1;
        }
        lines.extend(
            trace::event_lines(&event)
                .into_iter()
                // 目标状态的镜像带着时间戳，轨迹里不打印；结束时单独打印一行
                .filter(|l| {
                    !l.ends_with("] final")
                        && !l.contains("] stop    ")
                        && !l.contains("harness:goal")
                }),
        );
    }
    Ok(out)
}

async fn session() -> Result<Arc<InMemorySessionService>> {
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "p05".into(),
            user_id: "user".into(),
            session_id: Some("s1".into()),
            state: Default::default(),
        })
        .await?;
    Ok(sessions)
}

fn runner(agent: Arc<dyn Agent>, sessions: Arc<InMemorySessionService>) -> Result<Runner> {
    Ok(Runner::builder()
        .app_name("p05")
        .agent(agent)
        .session_service(sessions)
        .without_intra_compaction()
        .build()?)
}

fn drafts(scenario: &str) -> Vec<&'static str> {
    match scenario {
        // 第一次漏了 total，第二次写对
        "false-final" => vec!["apples=7\npears=11\n", GOOD],
        // 每次都把总计算错
        "wrong-total" => vec!["apples=7\npears=11\ntotal=17\n"],
        // 每一轮多对一个字段，但两轮不够
        "loop-cap" => vec!["apples=7\n", "apples=7\npears=11\n", GOOD],
        // 一直写不对，靠预算停下
        "model-budget" | "continue-budget" => vec![
            "apples=7\n",
            "apples=7\npears=11\n",
            "apples=7\npears=11\ntotal=17\n",
            "apples=7\npears=11\ntotal=19\n",
        ],
        _ => vec![GOOD],
    }
}

// region workflow
/// 外层固定步骤：准备 → 执行循环 → 独立验收 → 完成或交接。
async fn workflow(scenario: &str, dir: &Path, lines: &mut Vec<String>) -> Result<String> {
    let contract = match prepare(dir) {
        Ok(contract) => contract,
        Err(reason) => {
            lines.push(format!("[prepare] blocked: {reason}"));
            lines.push(format!("[handoff] blocked: {reason}"));
            std::fs::write(
                dir.join("handoff.json"),
                json!({ "outcome": "blocked", "reason": reason, "contract": null }).to_string(),
            )?;
            return Ok("outcome=blocked model_calls=0".into());
        }
    };
    lines.push(format!(
        "[prepare] contract: apples={} pears={} total={}",
        contract.apples,
        contract.pears,
        contract.apples + contract.pears
    ));
    if verify(dir, &contract) == Verdict::Satisfied {
        lines.push("[prepare] report.txt already satisfies the contract; nothing to run".into());
        return Ok("outcome=satisfied model_calls=0".into());
    }
    if scenario == "changed-source" {
        // 合同冻结以后，有人改了输入
        std::fs::write(dir.join("source.txt"), "apples 8\npears 11\n")?;
        lines.push("[host] someone edits source.txt after the contract is frozen".into());
    }
    let max_rounds = if scenario == "loop-cap" { 2 } else { 3 };
    let looped: Arc<dyn Agent> = Arc::new(
        LoopAgent::new(
            "execute",
            vec![
                executor(dir, drafts(scenario))?,
                acceptance(dir, contract.clone())?,
            ],
        )
        .with_max_iterations(max_rounds),
    );
    let r = runner(looped, session().await?)?;
    // 整次运行的模型调用预算；继续时应用另记累计额度
    let per_run = if matches!(scenario, "model-budget" | "continue-budget") {
        3
    } else {
        20
    };
    let cumulative_limit = 5;
    let config = RunConfig::builder()
        .budget(RunBudget::new().max_model_calls(per_run))
        .build();
    let first = turn(&r, "核对库存，写出 report.txt", config.clone(), lines).await?;
    let mut used = first.model_calls;
    let mut stop = first.stop;
    if scenario == "continue-budget" {
        if let Verdict::Repairable { correct } = verify(dir, &contract) {
            handoff(
                dir,
                "handoff",
                &reason(&stop, correct),
                &contract,
                used,
                lines,
            )?;
        }
        // 用户读了交接记录，说“继续”：新的一次运行，框架的预算默认从零开始；应用的累计额度不清零
        let left = cumulative_limit - used.min(cumulative_limit);
        lines.push(format!(
            "[host] cumulative model calls {used}/{cumulative_limit}; next run may use {left}"
        ));
        let config = RunConfig::builder()
            .budget(RunBudget::new().max_model_calls(left as u64))
            .build();
        let second = turn(&r, "继续", config, lines).await?;
        used += second.model_calls;
        stop = second.stop;
    }
    // 循环停下以后，外层自己再验收一次：不管循环是满足、受阻、停滞、轮数用完还是预算用完
    let verdict = verify(dir, &contract);
    lines.push(format!("[final] independent check: {verdict:?}"));
    Ok(match verdict {
        Verdict::Satisfied => format!("outcome=satisfied model_calls={used}"),
        Verdict::Blocked(why) => return handoff(dir, "blocked", &why, &contract, used, lines),
        Verdict::Repairable { correct } => {
            return handoff(
                dir,
                "handoff",
                &reason(&stop, correct),
                &contract,
                used,
                lines,
            );
        }
    })
}

/// 交接原因：运行怎样结束的（正常结束，或预算等错误），以及对了几个字段。
fn reason(stop: &str, correct: usize) -> String {
    match stop.strip_prefix("error:") {
        Some(code) => format!("{code}; {correct}/3 correct"),
        None => format!("not satisfied after the loop; {correct}/3 correct"),
    }
}

/// 交接：没完成就留一份给人看的记录，写清停在哪里、为什么。
fn handoff(
    dir: &Path,
    outcome: &str,
    reason: &str,
    contract: &Contract,
    used: usize,
    lines: &mut Vec<String>,
) -> Result<String> {
    let record = json!({
        "outcome": outcome,
        "reason": reason,
        "contract": {
            "apples": contract.apples,
            "pears": contract.pears,
            "total": contract.apples + contract.pears,
        },
        "report": std::fs::read_to_string(dir.join("report.txt")).ok(),
        "model_calls": used,
    });
    std::fs::write(dir.join("handoff.json"), record.to_string())?;
    lines.push(format!("[handoff] {outcome}: {reason}"));
    Ok(format!("outcome={outcome} model_calls={used}"))
}
// endregion workflow

// region goal
/// 对照：adk-harness（Beta）的目标引擎。`UntilCheckAgent` 每一轮跑一次 `until` 命令（真实进程），
/// 退出码 0 就算完成；带评分标准时再让评分模型判断。
async fn goal(scenario: &str, dir: &Path, lines: &mut Vec<String>) -> Result<String> {
    let goals = Arc::new(InMemoryGoalStore::new());
    let mut spec = GoalSpec::new("核对库存，写出 report.txt：apples、pears、total 各一行")
        .with_max_iterations(3);
    let mut check =
        UntilCheckAgent::new(goals.clone(), Workspace::new(dir), Arc::new(HostLauncher));
    if scenario == "goal-rubric-fooled" {
        spec = spec.with_rubric(
            GoalRubric::new(["报告列出了苹果和梨的数量", "总计等于两者之和"])
                .with_deliverables(["report.txt"]),
        );
        check = check.with_grader(Arc::new(LenientGrader));
    } else {
        spec = spec.with_until("grep -qx 'total=18' report.txt");
    }
    goals
        .set("p05", "user", "s1", GoalRecord::start(spec))
        .await?;
    let drafts = match scenario {
        "goal-until-pass" => vec!["apples=7\npears=11\n", GOOD],
        _ => vec!["apples=7\npears=11\ntotal=17\n"],
    };
    let looped: Arc<dyn Agent> = Arc::new(
        LoopAgent::new("goal", vec![executor(dir, drafts)?, Arc::new(check)])
            // 目标引擎在第 3 轮以内就会上报结束；这里的 10 只是保险
            .with_max_iterations(10),
    );
    let r = runner(looped, session().await?)?;
    let out = turn(&r, "核对库存，写出 report.txt", RunConfig::default(), lines).await?;
    let state = goals
        .get("p05", "user", "s1")
        .await?
        .ok_or("no goal")?
        .state;
    let status = match state.status {
        GoalStatus::Done => "done",
        GoalStatus::Exhausted => "exhausted",
        GoalStatus::Cancelled => "cancelled",
        GoalStatus::Running => "running",
    };
    lines.push(format!(
        "[goal] status={status} iteration={}/{} last_check={:?}",
        state.iteration, state.max_iterations, state.last_check
    ));
    // 应用自己的验收：输入没改，事后重读得到的合同与事前相同
    let verdict = prepare(dir)
        .map(|c| verify(dir, &c))
        .unwrap_or(Verdict::Blocked("no source".into()));
    lines.push(format!("[final] independent check: {verdict:?}"));
    let accepted = if verdict == Verdict::Satisfied {
        "yes"
    } else {
        "no"
    };
    Ok(format!(
        "outcome=goal:{status} model_calls={} accepted={accepted}",
        out.model_calls
    ))
}

/// 一个宽松的评分模型：只要报告里出现了 apples 和 pears 就给全部通过，不核对数字。
struct LenientGrader;

#[async_trait]
impl Llm for LenientGrader {
    fn name(&self) -> &str {
        "lenient-grader"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let prompt: String = request.contents.iter().map(texts).collect();
        let pass = prompt.contains("apples=") && prompt.contains("pears=");
        let reply = json!({
            "criteria": [
                { "id": 1, "passed": pass, "feedback": "两种水果都列了" },
                { "id": 2, "passed": pass, "feedback": "有总计一行" }
            ],
            "summary": "看起来没问题"
        });
        let mut response = LlmResponse::new(Content::new("model").with_text(reply.to_string()));
        response.finish_reason = Some(FinishReason::Stop);
        response.turn_complete = true;
        Ok(Box::pin(futures::stream::iter([Ok(response)])))
    }
}
// endregion goal

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let tmp = tempfile::tempdir()?;
    let dir = tmp.path();
    if scenario != "missing-source" {
        std::fs::write(dir.join("source.txt"), SOURCE)?;
    }
    if scenario == "already-satisfied" {
        std::fs::write(dir.join("report.txt"), GOOD)?;
    }
    let mut lines = Vec::new();
    let result = if scenario.starts_with("goal-") {
        goal(scenario, dir, &mut lines).await?
    } else {
        workflow(scenario, dir, &mut lines).await?
    };
    let report = std::fs::read_to_string(dir.join("report.txt"))
        .map(|t| t.trim_end().replace('\n', ","))
        .unwrap_or_else(|_| "-".into());
    let summary = format!("{scenario}: {result} report=[{report}]");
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
        _ => Err(format!("usage: workflow-and-goal-control [{}]", CASES.join("|")).into()),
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

    async fn summary(name: &str) -> String {
        run(name).await.unwrap().1
    }

    #[test]
    fn the_contract_is_checked_against_real_files() {
        let dir = tempfile::tempdir().unwrap();
        std::fs::write(dir.path().join("source.txt"), SOURCE).unwrap();
        let contract = prepare(dir.path()).unwrap();
        std::fs::write(
            dir.path().join("report.txt"),
            "apples=7\npears=11\ntotal=17\n",
        )
        .unwrap();
        assert_eq!(
            verify(dir.path(), &contract),
            Verdict::Repairable { correct: 2 }
        );
        // 同一个字段出现两次不算对
        std::fs::write(
            dir.path().join("report.txt"),
            "apples=7\napples=7\npears=11\ntotal=18\n",
        )
        .unwrap();
        assert_eq!(
            verify(dir.path(), &contract),
            Verdict::Repairable { correct: 2 }
        );
        std::fs::write(dir.path().join("source.txt"), "apples 8\npears 11\n").unwrap();
        assert!(matches!(verify(dir.path(), &contract), Verdict::Blocked(_)));
    }

    #[tokio::test]
    async fn the_outer_check_decides_not_the_executor() {
        assert!(
            summary("false-final")
                .await
                .contains("outcome=satisfied model_calls=4")
        );
        assert!(summary("wrong-total").await.contains("outcome=handoff"));
        assert!(summary("changed-source").await.contains("outcome=blocked"));
        assert!(summary("already-satisfied").await.contains("model_calls=0"));
    }

    #[tokio::test]
    async fn a_continuation_does_not_reset_the_cumulative_budget() {
        assert!(
            summary("model-budget")
                .await
                .contains("outcome=handoff model_calls=3")
        );
        assert!(
            summary("continue-budget")
                .await
                .contains("outcome=handoff model_calls=5")
        );
    }

    #[tokio::test]
    async fn the_goal_engine_is_only_as_good_as_its_check() {
        assert!(
            summary("goal-until-pass")
                .await
                .contains("goal:done model_calls=4 accepted=yes")
        );
        assert!(
            summary("goal-until-exhausted")
                .await
                .contains("goal:exhausted")
        );
        assert!(
            summary("goal-rubric-fooled")
                .await
                .contains("goal:done model_calls=2 accepted=no")
        );
    }
}
