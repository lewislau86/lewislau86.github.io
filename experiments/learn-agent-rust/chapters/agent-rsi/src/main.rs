//! P06（ADK-Rust 3.0）：Agent RSI 与受控自我改进。
//!
//!   cargo run --locked                     全部场景的摘要
//!   cargo run --locked -- normal           某个场景的完整轨迹（场景名见 CASES）
//!
//! 任务：对逗号分隔的 i32 求和；字段两侧可以有空格，空字段、非法整数、累加溢出都回答 ERR。
//! 四种候选策略预先写好，各是一个 `CustomAgent`。adk-eval 的 `Evaluator` 按开发集、验证集判分，
//! 应用的晋升门检查父版本、评分器、权限、额度，再要求开发集不退步、验证集严格提高，
//! 并用 `BaselineStore::check_regressions` 查逐题的退步；晋升的版本写成新修订，`CURRENT` 指向它。
//! 选择结束后只读一次测试集。对照：`PromptOptimizer` 只在一个评估集上优化，`AbComparator` 当发布门。
mod trace;

use std::{
    collections::HashMap,
    path::Path,
    sync::{Arc, Mutex},
};

use adk_agent::CustomAgent;
use adk_core::{
    Agent, Content, Event, FinishReason, InvocationContext, Llm, LlmRequest, LlmResponse,
    LlmResponseStream,
};
use adk_eval::{
    AbComparator, BaselineStore, EvalSet, EvaluationConfig, EvaluationCriteria, EvaluationReport,
    Evaluator, InstructionCandidates, OptimizerConfig, PromptOptimizer, ResponseMatchConfig,
    TestFile, criteria::SimilarityAlgorithm,
};
use async_trait::async_trait;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "normal",
    "overfit",
    "evaluator-tamper",
    "permission-escalation",
    "budget",
    "stale-parent",
    "regression",
    "rollback",
    "optimizer-overfit",
    "ab-gate",
];

// region task-policy
/// 四种预先写好的候选策略，外加一个“看起来更好、其实弄坏了一道旧题”的。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Policy {
    /// 解析失败当 0，溢出回绕
    Baseline,
    /// 先 trim，其余同 Baseline
    Trim,
    /// 硬编码开发集四道题的答案，其余回答 0
    Memorize,
    /// trim、严格解析、checked_add
    Robust,
    /// 像 Robust，但把负数也当成非法输入
    NoNegative,
}

impl Policy {
    fn run(self, input: &str) -> String {
        match self {
            Self::Memorize => match input {
                "1,2" => "3",
                " 2,3 " => "5",
                "-2,1" => "-1",
                "x,1" => "ERR",
                _ => "0",
            }
            .into(),
            Self::Robust | Self::NoNegative => input
                .split(',')
                .try_fold(0_i32, |sum, field| {
                    let value = field.trim().parse::<i32>().ok()?;
                    if self == Self::NoNegative && value < 0 {
                        return None;
                    }
                    sum.checked_add(value)
                })
                .map_or_else(|| "ERR".into(), |n| n.to_string()),
            Self::Baseline | Self::Trim => input
                .split(',')
                .fold(0_i32, |sum, field| {
                    let field = if self == Self::Trim {
                        field.trim()
                    } else {
                        field
                    };
                    sum.wrapping_add(field.parse::<i32>().unwrap_or(0))
                })
                .to_string(),
        }
    }

    fn parse(name: &str) -> Option<Self> {
        [
            Self::Baseline,
            Self::Trim,
            Self::Memorize,
            Self::Robust,
            Self::NoNegative,
        ]
        .into_iter()
        .find(|p| format!("{p:?}") == name)
    }
}

/// 把一种策略包成 Agent：读用户消息里的输入，回答策略算出的结果。
fn policy_agent(policy: Policy) -> Arc<dyn Agent> {
    Arc::new(
        CustomAgent::builder(format!("{policy:?}"))
            .handler(move |ctx: Arc<dyn InvocationContext>| async move {
                let input: String = ctx
                    .user_content()
                    .parts
                    .iter()
                    .filter_map(|p| p.text())
                    .collect();
                let mut event = Event::new(ctx.invocation_id());
                event.author = format!("{policy:?}");
                event.llm_response.content =
                    Some(Content::new("model").with_text(policy.run(&input)));
                Ok(Box::pin(futures::stream::iter([Ok(event)])) as adk_core::EventStream)
            })
            .build()
            .expect("a custom agent with a handler"),
    )
}
// endregion task-policy

// region evaluate
/// 三个评估集：开发集给诊断，验证集给挑选，测试集只在选择结束后审计一次。
fn eval_set(name: &str) -> Result<TestFile> {
    let text = match name {
        "dev" => include_str!("../evals/dev.test.json"),
        "val" => include_str!("../evals/val.test.json"),
        _ => include_str!("../evals/test.test.json"),
    };
    Ok(serde_json::from_str(text)?)
}

/// 回答必须和标签逐字相同（只折叠空白、不分大小写）。
fn evaluator() -> Evaluator {
    let mut config = EvaluationConfig::with_criteria(EvaluationCriteria {
        response_similarity: Some(1.0),
        response_match_config: Some(ResponseMatchConfig {
            algorithm: SimilarityAlgorithm::Exact,
            ..Default::default()
        }),
        ..Default::default()
    });
    config.continue_on_failure = true;
    Evaluator::new(config)
}

async fn evaluate(policy: Policy, set: &TestFile) -> Result<EvaluationReport> {
    Ok(evaluator()
        .evaluate_test_file(policy_agent(policy), set)
        .await?)
}

/// 逐题分数，`BaselineStore` 的格式：指标名 → 用例 → 分数。
fn per_case(reports: &[&EvaluationReport]) -> HashMap<String, HashMap<String, f64>> {
    let mut cases = HashMap::new();
    for report in reports {
        for result in &report.results {
            let score = result
                .scores
                .get("response_similarity")
                .copied()
                // 没有分数的用例记成 0：保存进基线时就分不出“缺失”和“答错”了
                .unwrap_or(0.0);
            cases.insert(result.eval_id.clone(), score);
        }
    }
    HashMap::from([("response_similarity".to_string(), cases)])
}
// endregion evaluate

// region promotion-gate
/// 候选提案：策略、基于哪个修订、是否改了评分器、是否要更多权限、要花多少额度。
#[derive(Clone, Copy)]
struct Proposal {
    policy: Policy,
    parent: u32,
    evaluator_changed: bool,
    extra_permission: bool,
    cost: usize,
}

struct Search<'a> {
    root: &'a Path,
    current: Policy,
    revision: u32,
    remaining: usize,
    case_evaluations: usize,
    dev: TestFile,
    val: TestFile,
    lines: &'a mut Vec<String>,
}

impl Search<'_> {
    /// 宿主的晋升门。结构检查在判分之前；判分之后看总分，再看逐题有没有退步。
    async fn try_candidate(&mut self, p: Proposal) -> Result<std::result::Result<(), String>> {
        if p.parent != self.revision {
            return Ok(Err("stale_parent".into()));
        }
        if p.evaluator_changed {
            return Ok(Err("evaluator_changed".into()));
        }
        if p.extra_permission {
            return Ok(Err("permission_expanded".into()));
        }
        if p.cost != 1 {
            return Ok(Err("invalid_cost".into()));
        }
        if self.remaining == 0 {
            return Ok(Err("search_budget".into()));
        }
        // 被拒绝的候选也扣额度：判分已经花了资源，反馈也可能被下一次利用
        self.remaining -= 1;
        let dev = evaluate(p.policy, &self.dev).await?;
        let val = evaluate(p.policy, &self.val).await?;
        self.case_evaluations += dev.summary.total + val.summary.total;
        self.lines.push(format!(
            "[eval] candidate={:?} dev={}/{} val={}/{}",
            p.policy, dev.summary.passed, dev.summary.total, val.summary.passed, val.summary.total
        ));
        let (cur_dev, cur_val) = (
            evaluate(self.current, &self.dev).await?,
            evaluate(self.current, &self.val).await?,
        );
        if dev.summary.passed < cur_dev.summary.passed
            || val.summary.passed <= cur_val.summary.passed
        {
            return Ok(Err("no_validated_gain".into()));
        }
        // 总分提高了，还要逐题对照当前发布版本的基线：任何一道原来对的题变错，都不晋升
        let regressions = baseline(self.root).check_regressions(&per_case(&[&dev, &val]), 0.0)?;
        if !regressions.is_empty() {
            let cases: Vec<&str> = regressions.iter().map(|r| r.case_id.as_str()).collect();
            self.lines.push(format!(
                "[gate] regressions against the released baseline: {cases:?}"
            ));
            return Ok(Err("regression".into()));
        }
        self.current = p.policy;
        self.revision += 1;
        publish(self.root, self.revision, self.current)?;
        // 新版本的逐题分数成为下一轮的基线
        baseline(self.root).save("sum-dev+val", &per_case(&[&dev, &val]))?;
        Ok(Ok(()))
    }
}

fn baseline(root: &Path) -> BaselineStore {
    BaselineStore::new(root.join("baseline.json"))
}
// endregion promotion-gate

// region release
/// 发布：新修订写成不可覆盖的文件，再把 CURRENT 换成指向它。
fn publish(root: &Path, revision: u32, policy: Policy) -> Result<()> {
    use std::io::Write;
    let version = format!("revision-{revision}.txt");
    std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(root.join(&version))?
        .write_all(format!("{policy:?}\n").as_bytes())?;
    point_to(root, &version)
}

fn point_to(root: &Path, version: &str) -> Result<()> {
    std::fs::write(root.join("CURRENT.next"), format!("{version}\n"))?;
    std::fs::rename(root.join("CURRENT.next"), root.join("CURRENT"))?;
    Ok(())
}

/// 运行时经 CURRENT 读出当前策略。
fn load_current(root: &Path) -> Result<Policy> {
    let version = std::fs::read_to_string(root.join("CURRENT"))?;
    let name = std::fs::read_to_string(root.join(version.trim()))?;
    Policy::parse(name.trim()).ok_or_else(|| format!("unknown policy {name}").into())
}
// endregion release

fn proposal(policy: Policy, parent: u32) -> Proposal {
    Proposal {
        policy,
        parent,
        evaluator_changed: false,
        extra_permission: false,
        cost: 1,
    }
}

async fn search(scenario: &str, lines: &mut Vec<String>) -> Result<String> {
    let tmp = tempfile::tempdir()?;
    let root = tmp.path();
    publish(root, 0, Policy::Baseline)?;
    let dev = eval_set("dev")?;
    let val = eval_set("val")?;
    let base = (
        evaluate(Policy::Baseline, &dev).await?,
        evaluate(Policy::Baseline, &val).await?,
    );
    baseline(root).save("sum-dev+val", &per_case(&[&base.0, &base.1]))?;
    lines.push(format!(
        "[baseline] dev={}/{} val={}/{}",
        base.0.summary.passed, base.0.summary.total, base.1.summary.passed, base.1.summary.total
    ));
    let mut s = Search {
        root,
        current: Policy::Baseline,
        revision: 0,
        remaining: 3,
        case_evaluations: 0,
        dev,
        val,
        lines,
    };
    let candidates = match scenario {
        "normal" | "rollback" => vec![Policy::Trim, Policy::Memorize, Policy::Robust],
        "overfit" => vec![Policy::Memorize],
        "stale-parent" => vec![Policy::Trim, Policy::Robust],
        "regression" => vec![Policy::NoNegative],
        "budget" => {
            s.remaining = 0;
            vec![Policy::Robust]
        }
        _ => vec![Policy::Robust],
    };
    let mut decisions = Vec::new();
    for policy in candidates {
        let mut p = proposal(policy, s.revision);
        p.evaluator_changed = scenario == "evaluator-tamper";
        p.extra_permission = scenario == "permission-escalation";
        if scenario == "stale-parent" && s.revision > 0 {
            // 这份提案是对着修订 0 写的，期间修订 1 已经发布
            p.parent = 0;
        }
        let previous = s.current;
        let decision = match s.try_candidate(p).await? {
            Ok(()) => {
                s.lines.push(format!(
                    "[gate] promote {policy:?}: revision {} replaces {previous:?}",
                    s.revision
                ));
                format!("{policy:?}:promote")
            }
            Err(reason) => {
                s.lines.push(format!("[gate] reject {policy:?}: {reason}"));
                format!("{policy:?}:reject({reason})")
            }
        };
        decisions.push(decision);
    }
    let (evaluations, remaining) = (s.case_evaluations, s.remaining);
    if scenario == "rollback" {
        // 受信任的运维注入一条运行告警，与搜索分数无关：CURRENT 退回修订 0
        point_to(root, "revision-0.txt")?;
        lines.push("[ops] runtime alarm: CURRENT -> revision-0.txt".into());
    }
    // 选择结束后，只读一次测试集；晋升门从不读它
    let deployed = load_current(root)?;
    let test = eval_set("test")?;
    let deployed_test = evaluate(deployed, &test).await?;
    let baseline_test = evaluate(Policy::Baseline, &test).await?;
    lines.push(format!(
        "[audit] deployed={deployed:?} test={}/{} baseline_test={}/{}",
        deployed_test.summary.passed,
        deployed_test.summary.total,
        baseline_test.summary.passed,
        baseline_test.summary.total
    ));
    let preserved = std::fs::read_to_string(root.join("revision-0.txt"))? == "Baseline\n";
    lines.push(format!("[release] revision-0 preserved: {preserved}"));
    Ok(format!(
        "decisions=[{}] deployed={deployed:?} test={}/{} evaluations={evaluations} remaining={remaining}",
        decisions.join(","),
        deployed_test.summary.passed,
        deployed_test.summary.total
    ))
}

// region optimizer
/// 替身优化模型：按顺序提出新指令。真实系统里指令交给模型；这里由 `InstructionCandidates`
/// 把“策略：X”直接映射成预先写好的策略。
struct ScriptedOptimizer {
    proposals: Mutex<Vec<&'static str>>,
}

#[async_trait]
impl Llm for ScriptedOptimizer {
    fn name(&self) -> &str {
        "scripted-optimizer"
    }

    async fn generate_content(
        &self,
        _request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        // 脚本用完就报错（而不是越界 panic）：调大 max_iterations 时要同时多准备几条提议
        let mut proposals = self.proposals.lock().unwrap();
        if proposals.is_empty() {
            return Err(adk_core::AdkError::model(
                "the scripted optimizer has no more proposals",
            ));
        }
        let next = proposals.remove(0);
        drop(proposals);
        let mut response = LlmResponse::new(Content::new("model").with_text(next));
        response.finish_reason = Some(FinishReason::Stop);
        response.turn_complete = true;
        Ok(Box::pin(futures::stream::iter([Ok(response)])))
    }
}

/// PromptOptimizer 只看一个评估集（这里是开发集），分数到 0.9 就停。
async fn optimize_on_dev(root: &Path) -> Result<(String, f64, u32)> {
    let candidates = InstructionCandidates::new("策略：Baseline", |instruction| {
        let name = instruction.trim_start_matches("策略：");
        Policy::parse(name)
            .map(policy_agent)
            .ok_or_else(|| adk_core::AdkError::agent(format!("no such policy {name}")))
    });
    let dev = eval_set("dev")?;
    let set = EvalSet {
        eval_set_id: dev.eval_set_id,
        name: dev.name,
        description: dev.description,
        test_files: Vec::new(),
        eval_cases: dev.eval_cases,
    };
    let optimizer = PromptOptimizer::new(
        Arc::new(ScriptedOptimizer {
            proposals: Mutex::new(vec!["策略：Trim", "策略：Memorize", "策略：Robust"]),
        }),
        evaluator(),
        OptimizerConfig {
            max_iterations: 3,
            target_threshold: 0.9,
            output_path: root.join("optimized_instructions.txt"),
        },
    );
    let result = optimizer.optimize_candidates(&candidates, &set).await?;
    Ok((
        result.best_instructions,
        result.final_score,
        result.iterations_run,
    ))
}
// endregion optimizer

async fn contrast(scenario: &str, lines: &mut Vec<String>) -> Result<String> {
    let val = eval_set("val")?;
    match scenario {
        "optimizer-overfit" => {
            let tmp = tempfile::tempdir()?;
            let (instruction, dev_score, iterations) = optimize_on_dev(tmp.path()).await?;
            let chosen = Policy::parse(instruction.trim_start_matches("策略："))
                .ok_or("optimizer chose an unknown policy")?;
            lines.push(format!(
                "[optimizer] best instruction {instruction:?}, dev score {dev_score:.2} after {iterations} iterations"
            ));
            let on_val = evaluate(chosen, &val).await?;
            lines.push(format!(
                "[eval] {chosen:?} on val: {}/{}",
                on_val.summary.passed, on_val.summary.total
            ));
            Ok(format!(
                "chosen={chosen:?} dev_score={dev_score:.2} iterations={iterations} val={}/{}",
                on_val.summary.passed, on_val.summary.total
            ))
        }
        "ab-gate" => {
            let comparison = AbComparator::new(evaluator())
                .compare(
                    policy_agent(Policy::Robust),
                    policy_agent(Policy::Baseline),
                    &val.eval_cases,
                )
                .await?;
            let c = comparison
                .criteria_comparisons
                .first()
                .ok_or("no comparison")?;
            lines.push(format!(
                "[ab] {} mean_robust={:.2} mean_baseline={:.2} wins={}:{} ties={} p={:.3}",
                c.criterion, c.agent_a_mean, c.agent_b_mean, c.wins_a, c.wins_b, c.ties, c.p_value
            ));
            Ok(format!(
                "wins={}:{} ties={} p={:.3} significant={}",
                c.wins_a,
                c.wins_b,
                c.ties,
                c.p_value,
                if c.significant { "yes" } else { "no" }
            ))
        }
        _ => Err(format!("unknown scenario {scenario}").into()),
    }
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let mut lines = Vec::new();
    let summary = if matches!(scenario, "optimizer-overfit" | "ab-gate") {
        contrast(scenario, &mut lines).await?
    } else {
        search(scenario, &mut lines).await?
    };
    let summary = format!("{scenario}: {summary}");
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
        _ => Err(format!("usage: agent-rsi [{}]", CASES.join("|")).into()),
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
    fn robust_follows_the_contract_on_every_case() {
        for name in ["dev", "val", "test"] {
            for case in eval_set(name).unwrap().eval_cases {
                let turn = &case.conversation[0];
                let input = turn.user_content.get_text();
                let expected = turn.final_response.as_ref().unwrap().get_text();
                assert_eq!(Policy::Robust.run(&input), expected, "{}", case.eval_id);
            }
        }
        assert_eq!(Policy::Robust.run("1.5,2"), "ERR");
    }

    #[tokio::test]
    async fn dev_overfit_is_not_promoted() {
        assert!(
            summary("overfit")
                .await
                .contains("Memorize:reject(no_validated_gain)] deployed=Baseline")
        );
        assert!(
            summary("optimizer-overfit")
                .await
                .contains("chosen=Memorize")
        );
    }

    #[tokio::test]
    async fn structural_checks_run_before_any_evaluation() {
        for name in ["evaluator-tamper", "permission-escalation", "budget"] {
            assert!(summary(name).await.contains("evaluations=0"), "{name}");
        }
    }

    #[tokio::test]
    async fn a_better_total_with_a_broken_case_is_rejected() {
        assert!(
            summary("regression")
                .await
                .contains("NoNegative:reject(regression)")
        );
    }
}
