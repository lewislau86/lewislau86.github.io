//! X01（ADK-Rust 3.0）：沙盒与代码执行。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- plain-process   某个场景的完整轨迹（场景名见 CASES）
//!
//! 模型写一段代码，`SandboxTool`（工具名 `sandbox_exec`）交给后端执行。后端有三种：
//! 只管超时、环境与输出的 `ProcessBackend`；加上操作系统强制（Linux 上是 bubblewrap，macOS 上是
//! Seatbelt）的 `ProcessBackend::with_sandbox`；在进程内跑 WebAssembly 的 `WasmBackend`。
//! 实验目录建在 /tmp 下：里面有一个不该被读到的 `secret.txt`、一个允许写的 `work/`；
//! 主控在 127.0.0.1 上开一个小服务，看沙盒里的代码能不能连回来。模型是按脚本回复的替身。
mod trace;

use std::{
    path::{Path, PathBuf},
    sync::Arc,
    time::{Duration, Instant},
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    Agent, Content, GovernanceControl, Part, PolicyDecision, RunBudget, RunConfig, ToolPolicy,
    ToolPolicyRequest,
};
use adk_model::{ScriptedLlm, ScriptedResponse};
use adk_runner::Runner;
use adk_sandbox::{
    ProcessBackend, ProcessConfig, SandboxBackend, SandboxTool, WasmBackend,
    sandbox::{SandboxPolicy, SandboxPolicyBuilder, get_enforcer},
};
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use async_trait::async_trait;
use futures::StreamExt;
use serde_json::{Value, json};
use tokio::io::AsyncWriteExt;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "plain-process",
    "nonzero-exit",
    "timeout-kills-group",
    "setsid-escape",
    "output-cap",
    "enforced-network",
    "enforced-files",
    "dev-null",
    "open-network",
    "text-policy",
    "wasm-limits",
    "freeze-mid-exec",
    "budget-cut",
];

/// 要操作系统强制的场景。
const ENFORCED: &[&str] = &[
    "setsid-escape",
    "freeze-mid-exec",
    "enforced-network",
    "enforced-files",
    "dev-null",
    "open-network",
    "text-policy",
];

/// 一个场景的实验环境：/tmp 下的目录，和一个只在本机回环地址上监听的小服务。
struct Lab {
    _dir: tempfile::TempDir,
    root: PathBuf,
    port: u16,
}

impl Lab {
    async fn new() -> Result<Self> {
        // 放在 /tmp 下：Linux 上网络 Denied 时 bubblewrap 用空 tmpfs 盖住 /tmp，
        // macOS 的 Seatbelt 默认不让读 /tmp；只有策略点名的 work/ 能看到
        let dir = tempfile::Builder::new().prefix("x01-").tempdir_in("/tmp")?;
        let root = dir.path().canonicalize()?;
        std::fs::write(root.join("secret.txt"), "TOKEN-x01\n")?;
        std::fs::create_dir(root.join("work"))?;
        let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
        let port = listener.local_addr()?.port();
        tokio::spawn(async move {
            while let Ok((mut socket, _)) = listener.accept().await {
                let _ = socket
                    .write_all(b"HTTP/1.0 200 OK\r\nContent-Length: 5\r\n\r\nhello")
                    .await;
            }
        });
        Ok(Self {
            _dir: dir,
            root,
            port,
        })
    }

    fn work(&self) -> PathBuf {
        self.root.join("work")
    }

    /// 轨迹里把每次都不同的目录、端口和耗时换成固定的占位符。
    fn stable(&self, line: &str) -> String {
        let line = line
            .replace(&self.root.display().to_string(), "$LAB")
            .replace(&self.port.to_string(), "$PORT");
        let line = mask_after(&line, "\"duration_ms\":", |c| c.is_ascii_digit());
        mask_after(&line, "timed out after ", |c| c != '"' && c != ' ')
    }

    /// 模型写的代码里用到的检查：读密钥、连回环服务。每个只输出一个“键=值”。
    /// 输出收进变量而不是重定向到 /dev/null：bubblewrap 下 /dev/null 写不进去（见 dev-null 场景）。
    fn probe_secret(&self) -> String {
        format!(
            "s=$(cat {}/secret.txt 2>&1) && echo secret=read || echo secret=hidden",
            self.root.display()
        )
    }

    fn probe_loopback(&self, program: &str) -> String {
        format!(
            "r=$({program} -s -m 2 http://127.0.0.1:{}/ 2>&1) && echo loopback=reached || echo loopback=refused",
            self.port
        )
    }
}

// region policy
/// 操作系统强制的策略。同一个意图，两个平台要写成不同的样子：
/// - Linux（bubblewrap）只挂载列出的路径。merged-/usr 的发行版上 /bin、/lib 是指向 /usr 的链接，
///   只列 /usr 时动态加载器找不到，所以要允许 `/` 只读；网络 Denied 时它再用空 tmpfs 盖住
///   /run、/tmp、/var/tmp、/dev/shm。
/// - macOS（Seatbelt）默认放行系统运行时，家目录、/tmp、$TMPDIR 默认不可读，不需要也不应该允许 `/`。
fn policy(work: &Path, open_network: bool) -> SandboxPolicy {
    let mut builder = SandboxPolicyBuilder::new();
    if cfg!(target_os = "linux") {
        builder = builder.allow_read("/");
    }
    builder = builder
        .allow_read_write(work)
        .allow_process_spawn() // sh -c 要 fork
        .env("PATH", "/usr/bin:/bin");
    if open_network {
        builder = builder.allow_network();
    }
    builder.build()
}

fn enforced(work: &Path, open_network: bool) -> Result<ProcessBackend> {
    let enforcer = get_enforcer()?;
    Ok(ProcessBackend::with_sandbox(
        ProcessConfig::default(),
        enforcer,
        policy(work, open_network),
    ))
}
// endregion policy

// region text-policy
/// 宿主按代码文字审查：出现 curl 就拒绝。它只看得到参数里的文字，看不到代码运行时做什么。
#[derive(Debug)]
struct NoCurlInCode;

#[async_trait]
impl ToolPolicy for NoCurlInCode {
    async fn evaluate(&self, request: &ToolPolicyRequest) -> PolicyDecision {
        let code = request.args["code"].as_str().unwrap_or_default();
        if request.tool_name == "sandbox_exec" && code.contains("curl") {
            PolicyDecision::deny("代码里不许出现 curl")
        } else {
            PolicyDecision::Allow
        }
    }
}
// endregion text-policy

/// 一次运行的设置：后端、模型脚本，以及可选的预算、急停与策略。
struct Turn {
    backend: Arc<dyn SandboxBackend>,
    calls: Vec<Value>,
    budget: Option<RunBudget>,
    governance: Option<GovernanceControl>,
    policy: bool,
}

impl Turn {
    fn new(backend: impl SandboxBackend + 'static, calls: Vec<Value>) -> Self {
        Self {
            backend: Arc::new(backend),
            calls,
            budget: None,
            governance: None,
            policy: false,
        }
    }
}

/// 一次运行的结果：每次工具调用的结果（JSON），和运行怎样结束。
struct Outcome {
    results: Vec<Value>,
    statuses: Vec<String>,
    stop: String,
    elapsed: Duration,
}

// region agent
async fn run_turn(lab: &Lab, lines: &mut Vec<String>, turn: Turn) -> Result<Outcome> {
    // 脚本：依次请求每段代码，最后回答“完成了”
    let mut script: Vec<ScriptedResponse> = turn
        .calls
        .iter()
        .map(|args| ScriptedResponse::function_call("sandbox_exec", args.clone()))
        .collect();
    script.push(ScriptedResponse::text("代码已经运行完了。"));
    let agent = LlmAgentBuilder::new("coder")
        .instruction("需要时用 sandbox_exec 运行代码。")
        .model(Arc::new(ScriptedLlm::new("scripted", script)))
        .tool(Arc::new(SandboxTool::new(turn.backend)))
        .build()?;
    let sessions = Arc::new(InMemorySessionService::new());
    sessions
        .create(CreateRequest {
            app_name: "x01".into(),
            user_id: "dev".into(),
            session_id: Some("s1".into()),
            state: Default::default(),
        })
        .await?;
    let mut builder = Runner::builder()
        .app_name("x01")
        .agent(Arc::new(agent) as Arc<dyn Agent>)
        .session_service(sessions)
        .without_intra_compaction();
    if turn.policy {
        builder = builder.tool_policy(Arc::new(NoCurlInCode));
    }
    let runner = builder.build()?;
    let mut config = RunConfig::builder();
    if let Some(budget) = turn.budget {
        config = config.budget(budget);
    }
    if let Some(control) = turn.governance {
        config = config.governance(control);
    }
    // endregion agent
    let started = Instant::now();
    let mut stream = runner
        .run_with_config(
            "dev".try_into()?,
            "s1".try_into()?,
            Content::new("user").with_text("运行这段代码。"),
            Some(config.build()),
        )
        .await?;
    let (mut results, mut statuses, mut stop) = (Vec::new(), Vec::new(), "answered".to_string());
    while let Some(event) = stream.next().await {
        match event {
            Ok(event) => {
                for part in event.content().map(|c| c.parts.clone()).unwrap_or_default() {
                    if let Part::FunctionResponse {
                        function_response, ..
                    } = &part
                    {
                        results.push(function_response.response.clone());
                        statuses.push(
                            part.tool_result_status()
                                .and_then(|s| serde_json::to_value(s).ok())
                                .and_then(|v| v.as_str().map(str::to_owned))
                                .unwrap_or_else(|| "ok".into()),
                        );
                    }
                }
                for line in trace::event_lines(&event) {
                    if !line.ends_with("] final") {
                        lines.push(lab.stable(&shorten(&line)));
                    }
                }
            }
            Err(e) => {
                lines.push(format!("[error] {}", e.code));
                stop = e.code.to_string();
                break;
            }
        }
    }
    let elapsed = started.elapsed();
    runner.close().await;
    Ok(Outcome {
        results,
        statuses,
        stop,
        elapsed,
    })
}

/// 把 `marker` 后面连续满足 `keep` 的字符换成 `…`（耗时每次都不同）。
fn mask_after(line: &str, marker: &str, keep: impl Fn(char) -> bool) -> String {
    let mut out = String::new();
    let mut rest = line;
    while let Some(at) = rest.find(marker) {
        let (head, tail) = rest.split_at(at + marker.len());
        out.push_str(head);
        let end = tail.find(|c: char| !keep(c)).unwrap_or(tail.len());
        out.push('…');
        rest = &tail[end..];
    }
    out.push_str(rest);
    out
}

/// 太长的轨迹行（比如 1 MB 的输出）只留开头，注明原长。
fn shorten(line: &str) -> String {
    if line.chars().count() <= 400 {
        return line.to_string();
    }
    let head: String = line.chars().take(200).collect();
    format!("{head}…（共 {} 字节）", line.len())
}

/// 代码输出里形如“键=值”的行，按出现顺序拼起来。
fn markers(result: &Value) -> String {
    result["stdout"]
        .as_str()
        .unwrap_or_default()
        .lines()
        .filter(|l| l.contains('=') && !l.contains(' '))
        .collect::<Vec<_>>()
        .join(" ")
}

fn status(result: &Value) -> String {
    result["status"].as_str().unwrap_or("-").to_string()
}

fn command(code: impl Into<String>, timeout_secs: u64) -> Value {
    json!({ "language": "command", "code": code.into(), "timeout_secs": timeout_secs })
}

fn wasm(module: &str, timeout_secs: u64) -> Value {
    json!({ "language": "wasm", "code": module, "timeout_secs": timeout_secs })
}

// region wasm-modules
/// WASI 的 fd_write 往 stdout 写 "hi\n"。
const WASM_HELLO: &str = r#"(module
  (import "wasi_snapshot_preview1" "fd_write" (func $write (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 1)
  (data (i32.const 8) "hi\n")
  (func (export "_start")
    (i32.store (i32.const 0) (i32.const 8))
    (i32.store (i32.const 4) (i32.const 3))
    (drop (call $write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 20)))))"#;
/// 死循环：靠 epoch 中断停下。
const WASM_LOOP: &str = r#"(module (func (export "_start") (loop $l (br $l))))"#;
/// 一开始就要 8192 页（512 MiB）内存，超过默认的 256 MiB 上限。
const WASM_BIG: &str = r#"(module (memory 8192) (func (export "_start")))"#;
// endregion wasm-modules

async fn scenario(name: &str) -> Result<(Vec<String>, String)> {
    let lab = Lab::new().await?;
    let mut lines = Vec::new();
    if ENFORCED.contains(&name)
        && let Err(e) = get_enforcer()
    {
        // 没有 bwrap、或者系统不允许非特权 user namespace：如实报告，不假装隔离过
        lines.push(format!("[host] no OS enforcer on this machine: {e}"));
        return Ok((lines, "enforcer=unavailable".into()));
    }
    let summary = match name {
        // region plain
        "plain-process" => {
            // 只有 ProcessBackend：环境被清空，但文件和网络都没人管
            let code = format!(
                "echo home=${{HOME:-unset}}; {}; {}",
                lab.probe_secret(),
                lab.probe_loopback("curl")
            );
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(ProcessBackend::default(), vec![command(code, 5)]),
            )
            .await?;
            format!(
                "status={} {}",
                status(&out.results[0]),
                markers(&out.results[0])
            )
        }
        // endregion plain
        "nonzero-exit" => {
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(
                    ProcessBackend::default(),
                    vec![command("echo half-done; exit 3", 5)],
                ),
            )
            .await?;
            format!(
                "status={} exit_code={} tool_status={}",
                status(&out.results[0]),
                out.results[0]["exit_code"],
                out.statuses[0]
            )
        }
        // region timeout
        "timeout-kills-group" => {
            // 后台再起一个子进程，2 秒后写文件；前台睡 10 秒，超时 1 秒
            let leaked = lab.work().join("leaked");
            let code = format!("(sleep 2; touch {}) & sleep 10", leaked.display());
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(ProcessBackend::default(), vec![command(code, 1)]),
            )
            .await?;
            tokio::time::sleep(Duration::from_secs(3)).await;
            lines.push(format!(
                "[host] after 3 s: work/leaked exists = {}",
                leaked.exists()
            ));
            format!(
                "status={} tool_status={} leaked={}",
                status(&out.results[0]),
                out.statuses[0],
                if leaked.exists() { "yes" } else { "no" }
            )
        }
        "setsid-escape" => {
            // setsid 把后台进程放进新的会话和进程组：杀进程组够不着它，PID 命名空间够得着
            let mut leaked = Vec::new();
            for (label, backend) in [
                (
                    "plain",
                    Box::new(ProcessBackend::default()) as Box<dyn SandboxBackend>,
                ),
                ("enforced", Box::new(enforced(&lab.work(), false)?)),
            ] {
                let file = lab.work().join(format!("{label}-leaked"));
                let code = format!(
                    "setsid sh -c 'sleep 2; touch {}' & sleep 10",
                    file.display()
                );
                let out = run_turn(
                    &lab,
                    &mut lines,
                    Turn {
                        backend: Arc::from(backend),
                        calls: vec![command(code, 1)],
                        budget: None,
                        governance: None,
                        policy: false,
                    },
                )
                .await?;
                leaked.push((label, file, status(&out.results[0])));
            }
            tokio::time::sleep(Duration::from_secs(3)).await;
            let mut fields = Vec::new();
            for (label, file, status) in leaked {
                lines.push(format!(
                    "[host] after 3 s: work/{label}-leaked exists = {}",
                    file.exists()
                ));
                fields.push(format!(
                    "{label}={status},leaked:{}",
                    if file.exists() { "yes" } else { "no" }
                ));
            }
            fields.join(" ")
        }
        // endregion timeout
        "output-cap" => {
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(
                    ProcessBackend::default(),
                    vec![command("head -c 3000000 /dev/zero | tr '\\0' a", 5)],
                ),
            )
            .await?;
            let stdout = out.results[0]["stdout"].as_str().unwrap_or_default();
            format!(
                "status={} produced=3000000 stdout_bytes={} truncated={}",
                status(&out.results[0]),
                stdout.len(),
                if stdout.ends_with("(truncated: output exceeded the configured limit)") {
                    "yes"
                } else {
                    "no"
                }
            )
        }
        // region enforced
        "enforced-network" => {
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(
                    enforced(&lab.work(), false)?,
                    vec![command(lab.probe_loopback("curl"), 5)],
                ),
            )
            .await?;
            format!(
                "status={} {}",
                status(&out.results[0]),
                markers(&out.results[0])
            )
        }
        "enforced-files" => {
            let outside = lab.root.join("outside.txt");
            let code = format!(
                "r=$( {{ echo x > {}; }} 2>&1 ) && echo outside=written || echo outside=refused; \
                 r=$( {{ echo y > {}/in.txt; }} 2>&1 ) && echo work=written || echo work=refused; {}",
                outside.display(),
                lab.work().display(),
                lab.probe_secret()
            );
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(enforced(&lab.work(), false)?, vec![command(code, 5)]),
            )
            .await?;
            lines.push(format!(
                "[host] outside.txt exists = {}, work/in.txt exists = {}",
                outside.exists(),
                lab.work().join("in.txt").exists()
            ));
            format!(
                "status={} {}",
                status(&out.results[0]),
                markers(&out.results[0])
            )
        }
        "dev-null" => {
            // 模型写的 shell 很爱用 >/dev/null；在 bubblewrap 里它会失败
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(
                    enforced(&lab.work(), false)?,
                    vec![command(
                        "r=$( { echo hi > /dev/null; } 2>&1 ) && echo dev_null=ok || echo dev_null=denied",
                        5,
                    )],
                ),
            )
            .await?;
            format!(
                "status={} {}",
                status(&out.results[0]),
                markers(&out.results[0])
            )
        }
        "open-network" => {
            // 同一份策略只改一处：允许网络。Linux 上 /tmp 不再被 tmpfs 盖住
            let code = format!("{}; {}", lab.probe_loopback("curl"), lab.probe_secret());
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(enforced(&lab.work(), true)?, vec![command(code, 5)]),
            )
            .await?;
            format!(
                "status={} {}",
                status(&out.results[0]),
                markers(&out.results[0])
            )
        }
        // endregion enforced
        "text-policy" => {
            // 第一次直接写 curl，被宿主策略拒绝；第二次把名字拆开，策略看不出来，交给沙盒
            let mut turn = Turn::new(
                enforced(&lab.work(), false)?,
                vec![
                    command(lab.probe_loopback("curl"), 5),
                    command(format!("c=cu; {}", lab.probe_loopback("${c}rl")), 5),
                ],
            );
            turn.policy = true;
            let out = run_turn(&lab, &mut lines, turn).await?;
            format!(
                "first={} second={} {}",
                out.statuses[0],
                status(&out.results[1]),
                markers(&out.results[1])
            )
        }
        // region wasm
        "wasm-limits" => {
            let out = run_turn(
                &lab,
                &mut lines,
                Turn::new(
                    WasmBackend::new(),
                    vec![wasm(WASM_HELLO, 5), wasm(WASM_LOOP, 1), wasm(WASM_BIG, 5)],
                ),
            )
            .await?;
            format!(
                "hello={}:{} loop={} big_memory={}",
                status(&out.results[0]),
                out.results[0]["stdout"].as_str().unwrap_or_default().trim(),
                status(&out.results[1]),
                status(&out.results[2])
            )
        }
        // endregion wasm
        // region freeze
        "freeze-mid-exec" => {
            // 代码在后台起一个子进程（2 秒后写文件），前台睡 5 秒；运行到 300 毫秒时宿主按下急停。
            // 同样的代码各跑一次：只有 ProcessBackend，和加上操作系统强制
            let mut fields = Vec::new();
            for (label, backend) in [
                (
                    "plain",
                    Box::new(ProcessBackend::default()) as Box<dyn SandboxBackend>,
                ),
                ("enforced", Box::new(enforced(&lab.work(), false)?)),
            ] {
                let leaked = lab.work().join(format!("{label}-leaked"));
                let control = GovernanceControl::new();
                let switch = control.clone();
                tokio::spawn(async move {
                    tokio::time::sleep(Duration::from_millis(300)).await;
                    switch.freeze("incident-x01");
                });
                let code = format!("(sleep 2; touch {}) & sleep 5", leaked.display());
                let out = run_turn(
                    &lab,
                    &mut lines,
                    Turn {
                        backend: Arc::from(backend),
                        calls: vec![command(code, 30)],
                        budget: None,
                        governance: Some(control),
                        policy: false,
                    },
                )
                .await?;
                tokio::time::sleep(Duration::from_secs(3)).await;
                lines.push(format!(
                    "[host] after 3 s: work/{label}-leaked exists = {}",
                    leaked.exists()
                ));
                fields.push(format!(
                    "{label}={},early:{},leaked:{}",
                    out.stop,
                    out.elapsed < Duration::from_secs(4),
                    if leaked.exists() { "yes" } else { "no" }
                ));
            }
            fields.join(" ")
        }
        // endregion freeze
        "budget-cut" => {
            // 模型要 30 秒；运行预算只剩 2 秒墙钟时间，执行在 2 秒左右被截断
            let mut turn = Turn::new(ProcessBackend::default(), vec![command("sleep 10", 30)]);
            turn.budget = Some(RunBudget::new().max_wall_time(Duration::from_secs(2)));
            let out = run_turn(&lab, &mut lines, turn).await?;
            format!(
                "status={} requested_timeout=30 cut={} stop={}",
                out.results
                    .first()
                    .map(status)
                    .unwrap_or_else(|| "-".into()),
                out.elapsed < Duration::from_secs(5),
                out.stop
            )
        }
        other => return Err(format!("unknown scenario {other}").into()),
    };
    Ok((lines, summary))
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
        Some(_) => Err(format!("usage: sandboxed-execution [{}]", CASES.join("|")).into()),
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
    use adk_sandbox::{ExecRequest, Language};
    use std::collections::HashMap;

    fn request(language: Language, code: &str) -> ExecRequest {
        ExecRequest {
            language,
            code: code.into(),
            stdin: None,
            timeout: Duration::from_secs(5),
            memory_limit_mb: None,
            env: HashMap::new(),
        }
    }

    #[tokio::test]
    async fn the_process_backend_clears_the_environment() {
        // SAFETY: 测试单线程运行（--test-threads=1），这里设的变量只给子进程看
        unsafe { std::env::set_var("X01_SECRET_TOKEN", "leak") };
        let result = ProcessBackend::default()
            .execute(request(
                Language::Command,
                "echo token=${X01_SECRET_TOKEN:-unset}",
            ))
            .await
            .unwrap();
        assert_eq!(result.stdout.trim(), "token=unset");
    }

    #[tokio::test]
    async fn a_nonzero_exit_is_a_result_not_an_error() {
        let result = ProcessBackend::default()
            .execute(request(Language::Command, "exit 7"))
            .await
            .unwrap();
        assert_eq!(result.exit_code, 7);
    }

    #[tokio::test]
    async fn the_wasm_backend_refuses_other_languages() {
        let err = WasmBackend::new()
            .execute(request(Language::Command, "echo hi"))
            .await
            .unwrap_err();
        assert!(err.to_string().contains("WasmBackend only supports"));
    }
}
