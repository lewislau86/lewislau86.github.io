//! P01（ADK-Rust 3.0）：把运行状态放进 PostgreSQL。
//!
//!   P01_PG_BIN=… cargo run --locked                  全部场景的摘要（自建临时集群）
//!   P01_PG_BIN=… cargo run --locked -- crash-in-tool 某个场景的完整轨迹（场景名见 CASES）
//!   P01_PG_BIN=… cargo run --locked -- with-cluster CMD…   在临时集群里运行一条命令（DATABASE_URL 指向它）
//!
//! 每个场景用一个新数据库。场景里的每一步都是本程序的一个**独立子进程**（`step …`），
//! 进程之间只共享数据库与练习目录：会话事件、动作账本、运行队列、图检查点都在 PostgreSQL 里。
//! 模型是按脚本回复的替身；文件读写、进程退出、数据库的 immediate stop 与重启都是真实的。
mod cluster;
mod stores;
mod trace;

use std::{
    io::Write,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::Arc,
    time::Duration,
};

use adk_agent::LlmAgentBuilder;
use adk_core::{Content, DurableRunStore, NewRun, Part, ToolContext, ToolEffect};
use adk_graph::{
    edge::{END, START},
    error::GraphError,
    graph::{CompiledGraph, StateGraph},
    node::{ExecutionConfig, NodeContext, NodeOutput},
    state::{State, StateSchema},
};
use adk_model::{ScriptedLlm, ScriptedResponse};
use adk_runner::Runner;
use adk_session::{CreateRequest, GetRequest, SessionService};
use adk_tool::FunctionTool;
use cluster::{Cluster, Result};
use futures::StreamExt;
use serde_json::{Value, json};
use stores::Stores;

const APP: &str = "p01";
const USER: &str = "reader";
const SESSION: &str = "s1";
const THREAD: &str = "review-42";
const GRAPH_VERSION: &str = "release-review-v1";
const QUEUE: &str = "p01";

const CASES: &[&str] = &[
    "migrate-race",
    "turn-resume",
    "crash-in-tool",
    "crash-before-tool",
    "crash-after-tool",
    "restart-mid-turn",
    "graph-resume",
    "graph-conflict",
    "graph-version",
    "claim-race",
    "db-restart",
];

// ───────────────────────── 子进程：一个 Agent 回合 ─────────────────────────

// region agent
/// 练习目录里的两个工具：读文件（只读，可以重做），追加一行交付记录（非幂等，框架在动作账本里记录）。
fn tools(dir: &Path, crash: Option<&str>, pause: bool) -> (FunctionTool, FunctionTool) {
    let d = dir.to_path_buf();
    let read = FunctionTool::new(
        "read_file",
        "读练习目录里的一个文件。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let d = d.clone();
            async move {
                let path = args["path"].as_str().unwrap_or_default();
                Ok(json!({ "content": std::fs::read_to_string(d.join(path)).unwrap_or_default() }))
            }
        },
    )
    .with_effect(ToolEffect::ReadOnly);
    let (d, in_tool) = (dir.to_path_buf(), crash == Some("in-tool"));
    let append = FunctionTool::new(
        "append_audit",
        "在 audit.log 末尾追加一行交付记录。",
        move |_ctx: Arc<dyn ToolContext>, args: Value| {
            let d = d.clone();
            async move {
                let mut file = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(d.join("audit.log"))
                    .map_err(|e| adk_core::AdkError::tool(e.to_string()))?;
                writeln!(file, "{}", args["line"].as_str().unwrap_or_default())
                    .and_then(|_| file.sync_all())
                    .map_err(|e| adk_core::AdkError::tool(e.to_string()))?;
                if in_tool {
                    // 外部效果已经落盘，结果还没交回框架：进程在这里消失
                    std::process::exit(75);
                }
                if pause {
                    // 告诉主控“写完了”，等它把数据库停掉再返回
                    std::fs::write(d.join("reached"), "")
                        .map_err(|e| adk_core::AdkError::tool(e.to_string()))?;
                    while !d.join("go").exists() {
                        tokio::time::sleep(Duration::from_millis(20)).await;
                    }
                }
                Ok(json!({ "written": true }))
            }
        },
    );
    (read, append)
}

fn script(turn: &str) -> Vec<ScriptedResponse> {
    match turn {
        "first" => vec![
            ScriptedResponse::function_call("read_file", json!({ "path": "README.md" })),
            ScriptedResponse::function_call("append_audit", json!({ "line": "report delivered" })),
            ScriptedResponse::text("启动命令是 cargo run，已记录交付。"),
        ],
        _ => vec![ScriptedResponse::text("上一轮已经核对过：cargo run。")],
    }
}

async fn runner(
    stores: &Stores,
    dir: &Path,
    turn: &str,
    crash: Option<&str>,
    pause: bool,
) -> Result<(Runner, Arc<ScriptedLlm>)> {
    let model = Arc::new(ScriptedLlm::new("scripted", script(turn)));
    let (read, append) = tools(dir, crash, pause);
    let mut agent = LlmAgentBuilder::new("assistant")
        .instruction("读 README.md 核对启动命令，再记录交付。")
        .model(model.clone())
        .tool(Arc::new(read))
        .tool(Arc::new(append));
    let exit_at = |code: i32| -> adk_core::BeforeToolCallback {
        Box::new(move |ctx| {
            Box::pin(async move {
                if ctx.tool_name() == Some("append_audit") {
                    std::process::exit(code);
                }
                Ok(None)
            })
        })
    };
    match crash {
        // 工具还没开始：进程在调用之前消失
        Some("before-tool") => agent = agent.before_tool_callback(exit_at(74)),
        // 工具已返回、账本已记下结果，这条结果还没写进会话：进程在这里消失
        Some("after-tool") => agent = agent.after_tool_callback(exit_at(76)),
        _ => {}
    }
    let runner = Runner::builder()
        .app_name(APP)
        .agent(Arc::new(agent.build()?))
        .session_service(stores.sessions.clone())
        .action_ledger(stores.ledger.clone())
        .without_intra_compaction()
        .build()?;
    Ok((runner, model))
}
// endregion agent

fn get_request() -> GetRequest {
    GetRequest {
        app_name: APP.into(),
        user_id: USER.into(),
        session_id: SESSION.into(),
        num_recent_events: None,
        after: None,
    }
}

async fn ensure_session(stores: &Stores) -> Result<()> {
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
    Ok(())
}

/// 会话里还没有结果的工具调用。
fn unanswered(events: &[adk_core::Event]) -> Vec<String> {
    let mut calls = Vec::new();
    let mut answered = Vec::new();
    for event in events {
        for part in event
            .content()
            .map(|c| c.parts.as_slice())
            .unwrap_or_default()
        {
            match part {
                Part::FunctionCall { name, id, .. } => calls.push((name.clone(), id.clone())),
                Part::FunctionResponse { id, .. } => answered.push(id.clone()),
                _ => {}
            }
        }
    }
    calls
        .into_iter()
        .filter(|(_, id)| !answered.contains(id))
        .map(|(name, _)| name)
        .collect()
}

fn audit_lines(dir: &Path) -> usize {
    std::fs::read_to_string(dir.join("audit.log"))
        .unwrap_or_default()
        .lines()
        .count()
}

// ───────────────────────── 子进程：图 ─────────────────────────

// region graph
fn graph(dir: PathBuf, approve_name: &'static str) -> StateGraph {
    let schema = StateSchema::builder()
        .channel("revision")
        .channel("decision")
        .channel("outcome")
        .channel("graph_version")
        .list_channel("trace")
        .build();
    let (d0, d1, d2) = (dir.clone(), dir.clone(), dir);
    StateGraph::new(schema)
        .add_node_fn("draft", |_ctx: NodeContext| async move {
            Ok(NodeOutput::new()
                .with_update("revision", json!(1))
                .with_update("trace", json!("draft")))
        })
        .add_node_fn(approve_name, move |ctx: NodeContext| {
            let dir = d0.clone();
            async move {
                match ctx
                    .resume_value()
                    .and_then(|v| v.get("decision"))
                    .and_then(Value::as_str)
                {
                    Some(decision) => {
                        barrier(&dir).await;
                        Ok(NodeOutput::new()
                            .with_update("decision", json!(decision))
                            .with_update("trace", json!("approve"))
                            .with_goto([if decision == "approve" {
                                "render"
                            } else {
                                "reject"
                            }]))
                    }
                    None => Ok(NodeOutput::interrupt_with_data(
                        "approve this proposal?",
                        json!({ "revision": ctx.get("revision") }),
                    )),
                }
            }
        })
        .add_node_fn("render", move |_ctx: NodeContext| {
            let dir = d1.clone();
            async move {
                record_run(&dir, "render");
                Ok(NodeOutput::new()
                    .with_update("outcome", json!("approved"))
                    .with_update("trace", json!("render")))
            }
        })
        .add_node_fn("reject", move |_ctx: NodeContext| {
            let dir = d2.clone();
            async move {
                record_run(&dir, "reject");
                Ok(NodeOutput::new().with_update("outcome", json!("rejected")))
            }
        })
        .add_edge(START, "draft")
        .add_edge("draft", approve_name)
        .add_edge("render", END)
        .add_edge("reject", END)
}

async fn compiled(
    stores: &Stores,
    dir: &Path,
    approve_name: &'static str,
) -> Result<CompiledGraph> {
    Ok(graph(dir.to_path_buf(), approve_name)
        .compile()?
        .with_checkpointer(stores.checkpointer.clone()))
}
// endregion graph

fn record_run(dir: &Path, node: &str) {
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(dir.join("runs.log"))
    {
        let _ = writeln!(f, "{node}");
    }
}

/// 冲突实验：两个进程都带着回答进入 approve 以后才放行，保证它们读到的是同一个检查点。
async fn barrier(dir: &Path) {
    let Ok(barrier) = std::env::var("P01_BARRIER") else {
        return;
    };
    let barrier = dir.join(barrier);
    let _ = std::fs::create_dir_all(&barrier);
    let _ = std::fs::write(barrier.join(std::process::id().to_string()), "");
    for _ in 0..150 {
        if std::fs::read_dir(&barrier).map(|d| d.count()).unwrap_or(0) >= 2 {
            return;
        }
        tokio::time::sleep(Duration::from_millis(20)).await;
    }
    // 3 秒内另一个进程没到：实验的前提不成立，直接失败，不要悄悄跑成“没有冲突”
    eprintln!("barrier: the other process did not arrive within 3 s");
    std::process::exit(70);
}

fn graph_report(result: &std::result::Result<State, GraphError>) -> String {
    match result {
        Ok(state) => format!(
            "status=completed outcome={}",
            state
                .get("outcome")
                .and_then(Value::as_str)
                .unwrap_or("none")
        ),
        Err(GraphError::Interrupted(paused)) => format!(
            "status=waiting interrupt={}",
            paused.interrupt.id().unwrap_or("none")
        ),
        Err(GraphError::CheckpointConflict { .. }) => {
            "status=refused reason=checkpoint_conflict".into()
        }
        Err(GraphError::ResumeRejected { .. }) => "status=refused reason=resume_rejected".into(),
        Err(_) => "status=error".into(),
    }
}

// ───────────────────────── 子进程入口 ─────────────────────────

// region steps
async fn step(args: &[String]) -> Result<()> {
    let url = std::env::var("P01_DATABASE_URL")?;
    let dir = PathBuf::from(std::env::var("P01_DIR")?);
    let stores = Stores::open(&url).await?;
    let flag = |name: &str| {
        args.iter()
            .position(|a| a == name)
            .and_then(|i| args.get(i + 1))
            .map(String::as_str)
    };
    match args.first().map(String::as_str) {
        Some("migrate") => {
            stores.migrate().await?;
            println!(
                "migrated, session schema version {}",
                stores.sessions.schema_version().await?
            );
        }
        Some("turn") => {
            let turn = args.get(1).map(String::as_str).unwrap_or("first");
            let (runner, model) = runner(
                &stores,
                &dir,
                turn,
                flag("--crash"),
                args.iter().any(|a| a == "--pause"),
            )
            .await?;
            ensure_session(&stores).await?;
            let text = if turn == "first" {
                "核对启动命令并记录交付。"
            } else {
                "再确认一次。"
            };
            let mut events = runner
                .run_str(USER, SESSION, Content::new("user").with_text(text))
                .await?;
            while let Some(event) = events.next().await {
                match event {
                    Ok(event) => trace::event_lines(&event)
                        .iter()
                        .for_each(|l| println!("{l}")),
                    Err(e) => {
                        println!("[error] {}", e.code);
                        std::process::exit(3);
                    }
                }
            }
            if turn == "second" {
                // 新进程的模型请求里，上一轮的工具结果都在：历史是从数据库读回来的
                let request = model.last_request().ok_or("no model request")?;
                let results = request
                    .contents
                    .iter()
                    .flat_map(|c| c.parts.iter())
                    .filter(|p| matches!(p, Part::FunctionResponse { .. }))
                    .count();
                println!("[model] the request carries {results} earlier tool results");
            }
        }
        Some("inspect") => {
            let session = stores.sessions.get(get_request()).await?;
            let events = session.events().all();
            println!(
                "events={} unanswered={:?} audit_lines={}",
                events.len(),
                unanswered(&events),
                audit_lines(&dir)
            );
        }
        Some("recover") => {
            let (runner, _) = runner(&stores, &dir, "none", None, false).await?;
            let answered = runner.recover_unanswered_calls(USER, SESSION).await?;
            let session = stores.sessions.get(get_request()).await?;
            let last = session.events().all().into_iter().last();
            for part in last
                .as_ref()
                .and_then(|e| e.content())
                .map(|c| c.parts.clone())
                .unwrap_or_default()
            {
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
            println!("recovered={answered}");
        }
        Some("graph-init") => {
            let mut input = State::new();
            input.insert("graph_version".into(), json!(GRAPH_VERSION));
            let graph = compiled(&stores, &dir, "approve").await?;
            println!(
                "{}",
                graph_report(&graph.invoke(input, ExecutionConfig::new(THREAD)).await)
            );
        }
        Some("graph-answer") => {
            let id = args.get(1).ok_or("graph-answer ID")?;
            let (name, version) = match flag("--version") {
                Some("v2") => ("approve_v2", "release-review-v2"),
                _ => ("approve", GRAPH_VERSION),
            };
            let graph = compiled(&stores, &dir, name).await?;
            // 宿主先读检查点里的图版本；和正在运行的不一致，就不运行任何节点
            let saved = graph.get_state(THREAD).await?;
            let saved_version = saved
                .as_ref()
                .and_then(|s| s.get("graph_version"))
                .and_then(Value::as_str);
            if saved_version != Some(version) {
                println!(
                    "status=refused reason=graph_version saved={} running={version}",
                    saved_version.unwrap_or("none")
                );
                return Ok(());
            }
            let cfg = ExecutionConfig::new(THREAD)
                .strict_resume()
                .with_resume_value(id.as_str(), json!({ "decision": "approve" }));
            println!("{}", graph_report(&graph.invoke(State::new(), cfg).await));
        }
        Some("claim") => {
            let worker = args.get(1).map(String::as_str).unwrap_or("worker");
            let claimed = stores
                .runs
                .claim(QUEUE, worker, Duration::from_secs(30))
                .await?;
            println!("claimed={}", if claimed.is_some() { "yes" } else { "no" });
        }
        _ => return Err(format!("unknown step {args:?}").into()),
    }
    Ok(())
}
// endregion steps

// ───────────────────────── 主控：每个场景 ─────────────────────────

struct Lab<'a> {
    cluster: &'a Cluster,
    url: String,
    dir: PathBuf,
    lines: Vec<String>,
}

/// 一个子进程：参数，加上额外的环境变量。
type Run<'a> = (Vec<&'a str>, Vec<(&'a str, &'a str)>);

struct Out {
    code: i32,
    text: String,
}

impl Lab<'_> {
    fn command(&self, args: &[&str], extra: &[(&str, &str)]) -> Result<Command> {
        let mut cmd = Command::new(std::env::current_exe()?);
        cmd.arg("step")
            .args(args)
            .env("P01_DATABASE_URL", &self.url)
            .env("P01_DIR", &self.dir)
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        for (k, v) in extra {
            cmd.env(k, v);
        }
        Ok(cmd)
    }

    /// 起一个子进程跑一步，等它结束，把输出记进轨迹。
    fn step(&mut self, args: &[&str]) -> Result<Out> {
        let out = self.command(args, &[])?.output()?;
        Ok(self.record(args, out))
    }

    fn record(&mut self, args: &[&str], out: std::process::Output) -> Out {
        let code = out.status.code().unwrap_or(-1);
        let text = String::from_utf8_lossy(&out.stdout).trim_end().to_string();
        self.lines
            .push(format!("$ step {}  (exit {code})", args.join(" ")));
        self.lines.extend(text.lines().map(|l| format!("  {l}")));
        Out { code, text }
    }

    /// 同时起几个子进程，全部结束后一起记录。谁先谁后由调度决定，所以只按输出排序记录，
    /// 不记哪个进程得到了哪个结果。
    fn parallel(&mut self, runs: &[Run<'_>]) -> Result<Vec<Out>> {
        let children: Vec<_> = runs
            .iter()
            .map(|(args, extra)| self.command(args, extra).and_then(|mut c| Ok(c.spawn()?)))
            .collect::<Result<_>>()?;
        let mut outs = Vec::new();
        for child in children {
            let out = child.wait_with_output()?;
            outs.push(Out {
                code: out.status.code().unwrap_or(-1),
                text: String::from_utf8_lossy(&out.stdout).trim_end().to_string(),
            });
        }
        let mut texts: Vec<String> = outs
            .iter()
            .map(|o| format!("(exit {}) {}", o.code, o.text.replace('\n', " | ")))
            .collect();
        texts.sort();
        self.lines.push(format!(
            "$ {} processes at once: step {}",
            runs.len(),
            runs[0].0.first().copied().unwrap_or("")
        ));
        self.lines.extend(texts.iter().map(|t| format!("  {t}")));
        Ok(outs)
    }

    fn note(&mut self, line: impl Into<String>) {
        self.lines.push(format!("[lab] {}", line.into()));
    }
}

fn field<'a>(text: &'a str, key: &str) -> &'a str {
    text.split_whitespace()
        .find_map(|w| w.strip_prefix(key))
        .unwrap_or("-")
}

fn last_inspect(text: &str) -> (String, String, String) {
    let line = text
        .lines()
        .rfind(|l| l.starts_with("events="))
        .unwrap_or("");
    let unanswered = line
        .split("unanswered=")
        .nth(1)
        .and_then(|r| r.split(" audit").next())
        .unwrap_or("-")
        .replace(['"', ' '], "");
    (
        field(line, "events=").into(),
        unanswered,
        field(line, "audit_lines=").into(),
    )
}

fn recovered_status(text: &str) -> String {
    text.lines()
        .filter_map(|l| l.split(" -> ").nth(1))
        .collect::<Vec<_>>()
        .join(",")
}

async fn scenario(cluster: &Cluster, name: &str, index: usize) -> Result<(Vec<String>, String)> {
    let url = cluster.create_database(&format!("s{index}")).await?;
    let dir = tempfile::tempdir()?;
    std::fs::write(dir.path().join("README.md"), "# demo\n\n启动：cargo run\n")?;
    let mut lab = Lab {
        cluster,
        url,
        dir: dir.path().to_path_buf(),
        lines: Vec::new(),
    };
    let summary = match name {
        // region migrate
        "migrate-race" => {
            // 一个全新的数据库，四个进程同时启动、同时建表
            let outs = lab.parallel(&vec![(vec!["migrate"], vec![]); 4])?;
            let ok = outs.iter().filter(|o| o.code == 0).count();
            let schema = outs[0]
                .text
                .split_whitespace()
                .last()
                .unwrap_or("-")
                .to_string();
            format!("processes=4 migrated={ok} session_schema={schema}")
        }
        // endregion migrate
        _ => {
            lab.step(&["migrate"])?;
            run_scenario(&mut lab, name).await?
        }
    };
    let lines = std::mem::take(&mut lab.lines);
    Ok((lines, summary))
}

async fn run_scenario(lab: &mut Lab<'_>, name: &str) -> Result<String> {
    Ok(match name {
        "turn-resume" => {
            lab.step(&["turn", "first"])?;
            let before = lab.step(&["inspect"])?;
            let second = lab.step(&["turn", "second"])?;
            let after = lab.step(&["inspect"])?;
            let saw = second
                .text
                .lines()
                .find_map(|l| l.strip_prefix("[model] the request carries "))
                .and_then(|r| r.split(' ').next())
                .unwrap_or("-")
                .to_string();
            let ((b, _, _), (a, _, audit)) =
                (last_inspect(&before.text), last_inspect(&after.text));
            format!("events={b}->{a} second_turn_saw_results={saw} audit_lines={audit}")
        }
        // region crash
        "crash-in-tool" | "crash-before-tool" | "crash-after-tool" => {
            let crash = name.trim_start_matches("crash-");
            let first = lab.step(&["turn", "first", "--crash", crash])?;
            let (_, left, _) = last_inspect(&lab.step(&["inspect"])?.text);
            // 新进程：先用账本回答没有结果的调用，不执行任何工具
            let recovered = lab.step(&["recover"])?;
            let (_, after, audit) = last_inspect(&lab.step(&["inspect"])?.text);
            format!(
                "exit={} unanswered={left} recovered={} then_unanswered={after} audit_lines={audit}",
                first.code,
                recovered_status(&recovered.text)
            )
        }
        // endregion crash
        // region restart-mid-turn
        "restart-mid-turn" => {
            // 工具写完交付记录后停住；这时把数据库立即停掉，再让工具返回
            let mut child = lab.command(&["turn", "first", "--pause"], &[])?.spawn()?;
            let deadline = std::time::Instant::now() + Duration::from_secs(30);
            while !lab.dir.join("reached").exists() {
                if let Some(status) = child.try_wait()? {
                    return Err(
                        format!("the turn exited ({status}) before append_audit paused").into(),
                    );
                }
                if std::time::Instant::now() > deadline {
                    let _ = child.kill();
                    return Err("append_audit did not pause within 30 s".into());
                }
                std::thread::sleep(Duration::from_millis(20));
            }
            lab.cluster.stop_immediate()?;
            lab.note("pg_ctl stop -m immediate while append_audit is still running");
            std::fs::write(lab.dir.join("go"), "")?;
            let turn = child.wait_with_output()?;
            let turn = lab.record(&["turn", "first", "--pause"], turn);
            lab.cluster.pg_start()?;
            lab.note("pg_ctl start: the server recovers from its WAL");
            let (_, left, _) = last_inspect(&lab.step(&["inspect"])?.text);
            let recovered = lab.step(&["recover"])?;
            let (_, _, audit) = last_inspect(&lab.step(&["inspect"])?.text);
            format!(
                "turn_exit={} unanswered={left} recovered={} audit_lines={audit}",
                turn.code,
                recovered_status(&recovered.text)
            )
        }
        // endregion restart-mid-turn
        "graph-resume" => {
            let init = lab.step(&["graph-init"])?;
            let id = field(&init.text, "interrupt=").to_string();
            let done = lab.step(&["graph-answer", &id])?;
            format!(
                "{} render_runs={} checkpoints={}",
                done.text.trim(),
                runs(&lab.dir, "render"),
                checkpoints(&lab.url).await?
            )
        }
        // region conflict
        "graph-conflict" => {
            let init = lab.step(&["graph-init"])?;
            let id = field(&init.text, "interrupt=").to_string();
            // 两个进程同时恢复同一个暂停；都进入 approve 以后才放行
            let outs = lab.parallel(&[
                (vec!["graph-answer", &id], vec![("P01_BARRIER", "barrier")]),
                (vec!["graph-answer", &id], vec![("P01_BARRIER", "barrier")]),
            ])?;
            let completed = outs
                .iter()
                .filter(|o| o.text.contains("status=completed"))
                .count();
            let conflict = outs
                .iter()
                .filter(|o| o.text.contains("checkpoint_conflict"))
                .count();
            format!(
                "completed={completed} conflict={conflict} render_runs={}",
                runs(&lab.dir, "render")
            )
        }
        // endregion conflict
        "graph-version" => {
            let init = lab.step(&["graph-init"])?;
            let id = field(&init.text, "interrupt=").to_string();
            let out = lab.step(&["graph-answer", &id, "--version", "v2"])?;
            format!(
                "status={} reason={} render_runs={}",
                field(&out.text, "status="),
                field(&out.text, "reason="),
                runs(&lab.dir, "render")
            )
        }
        // region claim
        "claim-race" => {
            let stores = Stores::open(&lab.url).await?;
            stores
                .runs
                .enqueue(NewRun::new(
                    QUEUE,
                    APP,
                    USER,
                    "assistant",
                    json!({ "text": "核对启动命令" }),
                ))
                .await?;
            stores.pool.close().await;
            lab.note("enqueued one run");
            let outs = lab.parallel(&[
                (vec!["claim", "worker-a"], vec![]),
                (vec!["claim", "worker-b"], vec![]),
                (vec!["claim", "worker-c"], vec![]),
            ])?;
            let claimed = outs
                .iter()
                .filter(|o| o.text.contains("claimed=yes"))
                .count();
            format!("workers=3 claimed={claimed}")
        }
        // endregion claim
        // region db-restart
        "db-restart" => {
            lab.step(&["turn", "first"])?;
            let init = lab.step(&["graph-init"])?;
            let id = field(&init.text, "interrupt=").to_string();
            let (before, _, _) = last_inspect(&lab.step(&["inspect"])?.text);
            lab.cluster.stop_immediate()?;
            lab.cluster.pg_start()?;
            lab.note("pg_ctl stop -m immediate, then start the same data directory");
            let (after, _, _) = last_inspect(&lab.step(&["inspect"])?.text);
            let done = lab.step(&["graph-answer", &id])?;
            format!(
                "events_before={before} events_after={after} graph={}",
                field(&done.text, "status=")
            )
        }
        // endregion db-restart
        other => return Err(format!("unknown scenario {other}").into()),
    })
}

fn runs(dir: &Path, node: &str) -> usize {
    std::fs::read_to_string(dir.join("runs.log"))
        .unwrap_or_default()
        .lines()
        .filter(|l| *l == node)
        .count()
}

async fn checkpoints(url: &str) -> Result<i64> {
    let pool = sqlx::postgres::PgPool::connect(url).await?;
    let n: i64 = sqlx::query_scalar("SELECT count(*) FROM adk_graph_checkpoints")
        .fetch_one(&pool)
        .await?;
    pool.close().await;
    Ok(n)
}

async fn cli(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
        Some("step") => step(&args[1..]).await,
        Some("with-cluster") => {
            let cluster = Cluster::start()?;
            let url = cluster.create_database("scratch").await?;
            let status = Command::new(args.get(1).ok_or("with-cluster CMD …")?)
                .args(&args[2..])
                .env("DATABASE_URL", url)
                .status()?;
            drop(cluster);
            std::process::exit(status.code().unwrap_or(1));
        }
        None => {
            let cluster = Cluster::start()?;
            eprintln!("{}", cluster.version()?);
            for (i, name) in CASES.iter().enumerate() {
                println!("{name}: {}", scenario(&cluster, name, i).await?.1);
            }
            Ok(())
        }
        Some(name) if CASES.contains(&name) => {
            let cluster = Cluster::start()?;
            let (lines, summary) = scenario(&cluster, name, 0).await?;
            lines.iter().for_each(|l| println!("{l}"));
            println!("{name}: {summary}");
            Ok(())
        }
        Some(_) => Err(format!(
            "usage: postgres-checkpoints [{}|with-cluster CMD…]",
            CASES.join("|")
        )
        .into()),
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

    fn call(name: &str, id: &str) -> Part {
        Part::FunctionCall {
            name: name.into(),
            args: json!({}),
            id: Some(id.into()),
            thought_signature: None,
        }
    }

    #[test]
    fn an_unanswered_call_is_one_without_a_matching_response() {
        let mut asked = adk_core::Event::new("inv");
        asked.llm_response.content = Some(Content {
            role: "model".into(),
            parts: vec![call("read_file", "a"), call("append_audit", "b")],
        });
        let mut answered = adk_core::Event::new("inv");
        answered.llm_response.content = Some(Content {
            role: "user".into(),
            parts: vec![Part::FunctionResponse {
                function_response: adk_core::FunctionResponseData::new("read_file", json!({})),
                id: Some("a".into()),
                annotations: Default::default(),
            }],
        });
        assert_eq!(
            unanswered(&[asked, answered]),
            vec!["append_audit".to_string()]
        );
    }

    #[test]
    fn the_first_turn_reads_then_writes_then_answers() {
        let names: Vec<_> = script("first")
            .into_iter()
            .map(|r| format!("{r:?}").contains("append_audit"))
            .collect();
        assert_eq!(names, vec![false, true, false]);
        assert_eq!(script("second").len(), 1);
    }

    #[test]
    fn report_fields_parse_from_step_output() {
        let text = "  events=6 unanswered=[\"append_audit\"] audit_lines=1";
        assert_eq!(
            last_inspect(text.trim()),
            ("6".into(), "[append_audit]".into(), "1".into())
        );
        assert_eq!(field("status=waiting interrupt=abc", "interrupt="), "abc");
    }
}
