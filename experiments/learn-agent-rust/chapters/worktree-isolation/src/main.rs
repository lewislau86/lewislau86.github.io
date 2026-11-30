//! R18（ADK-Rust 3.0，adk-devtools 为 Beta）：工作区隔离。
//!
//!   cargo run --locked                    全部场景的摘要
//!   cargo run --locked -- path-escape     某个场景的完整轨迹（场景名见 CASES）
//!
//! 两项任务 alpha、beta 要改同一个仓库。应用给每项任务开一个 git worktree（真实 git），
//! 绑定“任务 → 目录 → 租约”；每项任务的 Agent 只拿到限定在自己目录里的 `DevToolset`
//! （路径不能越界、没有 bash），写文件前由工具策略核对它的租约还是不是当前的。
//! 任务结束后按检查决定回收还是保留：有没提交的改动、提交了还没合入，都保留；明确合入以后才删目录，分支保留。
//! 模型是按规则回复的替身；git 用隔离的空配置，提交时间固定。
mod trace;

use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
    process::Command,
    sync::{Arc, Mutex},
    time::Duration,
};

use adk_agent::LlmAgentBuilder;
use adk_core::{
    Content, FinishReason, Llm, LlmRequest, LlmResponse, LlmResponseStream, ManualClock, Part,
    PolicyDecision, ToolPolicy, ToolPolicyRequest,
    lease::{InMemoryLeaseStore, LEASE_STALE_EPOCH_CODE, Lease, LeaseStore},
};
use adk_devtools::{DevToolset, Workspace};
use adk_runner::Runner;
use adk_session::{CreateRequest, InMemorySessionService, SessionService};
use async_trait::async_trait;
use chrono::{TimeZone, Utc};
use futures::StreamExt;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

const CASES: &[&str] = &[
    "parallel",
    "existing-path",
    "path-escape",
    "symlink-escape",
    "read-only",
    "stale-edit",
    "stale-lease",
    "expired-renew",
    "dirty",
    "unmerged",
    "accepted",
    "conflict",
];

const TTL: Duration = Duration::from_secs(30);

// region git
/// 在隔离的环境里跑 git：清空继承的环境变量，空的全局配置、不读系统配置、没有钩子、固定的提交时间。
fn git(lab: &Path, cwd: &Path, args: &[&str]) -> Result<(bool, String)> {
    let out = Command::new("git")
        .args([
            "-c",
            "user.name=lab",
            "-c",
            "user.email=lab@example.invalid",
            "-c",
            "init.defaultBranch=main",
            "-c",
            "commit.gpgsign=false",
            "-c",
        ])
        .arg(format!("core.hooksPath={}", lab.join("no-hooks").display()))
        .args(args)
        .current_dir(cwd)
        // 清空继承的环境（GIT_DIR、GIT_INDEX_FILE 之类会把命令引到别的仓库），只留 PATH
        .env_clear()
        .env("PATH", std::env::var_os("PATH").unwrap_or_default())
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", lab.join("gitconfig"))
        .env("HOME", lab)
        .env("GIT_AUTHOR_DATE", "2026-11-28T09:00:00Z")
        .env("GIT_COMMITTER_DATE", "2026-11-28T09:00:00Z")
        .env("LC_ALL", "C")
        .output()?;
    let text =
        String::from_utf8_lossy(&out.stdout).to_string() + &String::from_utf8_lossy(&out.stderr);
    Ok((out.status.success(), text.trim_end().to_owned()))
}
// endregion git

// region manager
/// 一项任务的绑定：它的目录、分支、它手里的租约。
struct Binding {
    path: PathBuf,
    branch: String,
    lease: Lease,
}

/// 应用自己的工作区管理器：开 worktree、绑定、按检查回收。租约用 adk-core 的 `LeaseStore`。
struct Manager {
    lab: PathBuf,
    repo: PathBuf,
    leases: Arc<InMemoryLeaseStore>,
    clock: Arc<ManualClock>,
    bindings: BTreeMap<String, Binding>,
}

impl Manager {
    /// 开一个 worktree：任务名只许小写字母、数字和连字符；目录已经存在就拒绝（不覆盖任何东西）；
    /// 先取这个目录的租约，取到了才建 worktree。
    async fn allocate(&mut self, task: &str, owner: &str) -> Result<String> {
        if task.is_empty()
            || !task
                .chars()
                .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-')
        {
            return Ok(format!("refused: invalid task name {task:?}"));
        }
        let path = self.lab.join("workspaces").join(task);
        if path.exists() {
            return Ok(format!("refused: {} already exists", rel(&self.lab, &path)));
        }
        let Some(lease) = self
            .leases
            .acquire(&format!("worktree:{task}"), owner, TTL)
            .await?
        else {
            return Ok(format!(
                "refused: worktree:{task} is leased to someone else"
            ));
        };
        let branch = format!("task/{task}");
        let (ok, out) = git(
            &self.lab,
            &self.repo,
            &[
                "worktree",
                "add",
                "-q",
                "-b",
                &branch,
                path.to_str().unwrap(),
                "main",
            ],
        )?;
        if !ok {
            self.leases.release(&lease).await?;
            return Ok(format!("refused: git worktree add failed: {out}"));
        }
        let line = format!(
            "allocated {} on {branch}, lease epoch={}",
            rel(&self.lab, &path),
            lease.epoch
        );
        self.bindings.insert(
            task.into(),
            Binding {
                path: path.canonicalize()?,
                branch,
                lease,
            },
        );
        Ok(line)
    }

    /// 应用替任务提交（Agent 没有 bash，碰不到 git）。
    fn commit(&self, task: &str, message: &str) -> Result<String> {
        let path = &self.bindings[task].path;
        git(&self.lab, path, &["add", "-A"])?;
        let (ok, out) = git(&self.lab, path, &["commit", "-q", "-m", message])?;
        Ok(if ok {
            format!("committed on {}", self.bindings[task].branch)
        } else {
            out
        })
    }

    /// 合入：在主仓库里把任务分支合进 main。冲突就放弃这次合并，留下现场说明。
    fn merge(&self, task: &str) -> Result<String> {
        let branch = &self.bindings[task].branch;
        let (ok, out) = git(
            &self.lab,
            &self.repo,
            &["merge", "-q", "--no-edit", "--no-ff", branch],
        )?;
        if ok {
            return Ok(format!("merged {branch} into main"));
        }
        let conflicted = out
            .lines()
            .filter(|l| l.starts_with("CONFLICT"))
            .collect::<Vec<_>>()
            .join("; ");
        git(&self.lab, &self.repo, &["merge", "--abort"])?;
        Ok(format!(
            "merge of {branch} stopped: {conflicted}; merge aborted"
        ))
    }

    /// 回收前的检查：先放下租约（之后 Agent 的写入都会被工具策略拒绝，检查时文件不会再变）；
    /// 有没提交的改动、分支还没在 main 里，都保留目录；已经在 main 里才删目录，分支保留。
    /// 注意：保留下来的目录此时没有持有者，谁再来获取都会拿到新纪元。
    async fn retire(&mut self, task: &str) -> Result<String> {
        let binding = &self.bindings[task];
        self.leases.release(&binding.lease).await?;
        let (_, status) = git(&self.lab, &binding.path, &["status", "--porcelain"])?;
        if !status.is_empty() {
            return Ok(format!(
                "kept: uncommitted changes ({})",
                status.replace('\n', ", ")
            ));
        }
        let (merged, _) = git(
            &self.lab,
            &self.repo,
            &["merge-base", "--is-ancestor", &binding.branch, "main"],
        )?;
        if !merged {
            return Ok(format!("kept: {} is not merged into main", binding.branch));
        }
        let (ok, out) = git(
            &self.lab,
            &self.repo,
            &["worktree", "remove", binding.path.to_str().unwrap()],
        )?;
        if !ok {
            return Ok(format!("kept: {out}"));
        }
        Ok(format!(
            "removed {}, branch {} kept",
            rel(&self.lab, &self.lab.join("workspaces").join(task)),
            binding.branch
        ))
    }
}

fn rel(lab: &Path, path: &Path) -> String {
    path.strip_prefix(lab).unwrap_or(path).display().to_string()
}
// endregion manager

// region policy
/// 写之前核对租约：写类工具只有在调用者手里的租约仍是这个目录的当前租约时才放行。
#[derive(Debug)]
struct LeaseGate {
    leases: Arc<InMemoryLeaseStore>,
    /// 每个 Agent 手里的租约（资源名、纪元）
    held: Mutex<BTreeMap<String, Lease>>,
}

#[async_trait]
impl ToolPolicy for LeaseGate {
    async fn evaluate(&self, request: &ToolPolicyRequest) -> PolicyDecision {
        if !matches!(
            request.tool_name.as_str(),
            "write_file" | "edit_file" | "apply_patch"
        ) {
            return PolicyDecision::Allow;
        }
        let held = self.held.lock().unwrap().get(&request.agent_name).cloned();
        let Some(held) = held else {
            return PolicyDecision::deny("no worktree lease");
        };
        match self.leases.current(&held.resource).await {
            Ok(Some(current)) if current.epoch == held.epoch && current.owner == held.owner => {
                PolicyDecision::Allow
            }
            // 过期了但没人获取：current() 查不到持有者，原持有者续租仍会成功
            Ok(None) => match self.leases.renew(&held, TTL).await {
                Ok(renewed) => {
                    self.held
                        .lock()
                        .unwrap()
                        .insert(request.agent_name.clone(), renewed);
                    PolicyDecision::Allow
                }
                Err(error) => PolicyDecision::deny(format!(
                    "{}: {} epoch {} is no longer current",
                    error.code, held.resource, held.epoch
                )),
            },
            _ => PolicyDecision::deny(format!(
                "{LEASE_STALE_EPOCH_CODE}: {} epoch {} is no longer current",
                held.resource, held.epoch
            )),
        }
    }
}
// endregion policy

// region model
/// 替身模型：每个任务的 Agent 按场景脚本一步一步调用工具，最后汇报。
struct ScriptLlm {
    steps: Vec<(&'static str, Value)>,
}

fn texts(content: &Content) -> String {
    content.parts.iter().filter_map(Part::text).collect()
}

#[async_trait]
impl Llm for ScriptLlm {
    fn name(&self) -> &str {
        "script-llm"
    }

    async fn generate_content(
        &self,
        request: LlmRequest,
        _stream: bool,
    ) -> adk_core::Result<LlmResponseStream> {
        let start = request
            .contents
            .iter()
            .rposition(|c| c.role == "user" && !texts(c).is_empty())
            .unwrap_or(0);
        let done: Vec<Value> = request.contents[start..]
            .iter()
            .flat_map(|c| c.parts.iter())
            .filter_map(|p| match p {
                Part::FunctionResponse {
                    function_response, ..
                } => Some(function_response.response.clone()),
                _ => None,
            })
            .collect();
        let turn = request
            .contents
            .iter()
            .filter(|c| c.role == "user" && !texts(c).is_empty())
            .count();
        // 第 2 轮从脚本里“轮次分隔”之后接着走
        let offset = if turn > 1 {
            self.steps
                .iter()
                .position(|(t, _)| *t == "--")
                .map_or(self.steps.len(), |i| i + 1)
        } else {
            0
        };
        let part = match self.steps.get(offset + done.len()) {
            Some((tool, args)) if *tool != "--" => Part::FunctionCall {
                name: (*tool).into(),
                args: args.clone(),
                id: Some(format!("t{turn}-{}", done.len() + 1)),
                thought_signature: None,
            },
            _ => Part::Text {
                text: format!("完成 {} 步", done.len()),
            },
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
// endregion model

// region agent
/// 一项任务的 Agent：工具只有限定在它自己 worktree 里的 `DevToolset`，没有 bash。
fn task_runner(
    name: &str,
    workspace: Workspace,
    steps: Vec<(&'static str, Value)>,
    gate: Arc<LeaseGate>,
    sessions: Arc<InMemorySessionService>,
) -> Result<Runner> {
    let agent = LlmAgentBuilder::new(name)
        .instruction("只在自己的工作区里修改文件。")
        .model(Arc::new(ScriptLlm { steps }))
        .toolset(Arc::new(DevToolset::new(workspace).with_bash(false)))
        .build()?;
    Ok(Runner::builder()
        .app_name("r18")
        .agent(Arc::new(agent))
        .session_service(sessions)
        .tool_policy(gate)
        .without_intra_compaction()
        .build()?)
}
// endregion agent

/// 跑一轮，并把这一轮每次工具调用的结果记成“工具:状态或错误码”。
async fn turn(
    runner: &Runner,
    session: &str,
    message: &str,
    lines: &mut Vec<String>,
    calls: &mut Vec<String>,
) -> Result<()> {
    lines.push(format!("--- {session}: {message}"));
    let mut stream = runner
        .run_with_config(
            "user".try_into()?,
            session.try_into()?,
            Content::new("user").with_text(message),
            None,
        )
        .await?;
    while let Some(event) = stream.next().await {
        match event {
            Ok(event) => {
                for line in trace::event_lines(&event) {
                    if line.contains("] result  ") {
                        let words: Vec<&str> = line.split_whitespace().collect();
                        let tool = words.get(3).copied().unwrap_or("?");
                        let code = words.iter().find_map(|w| w.strip_prefix("code="));
                        let status = words.iter().find_map(|w| w.strip_prefix("status="));
                        calls.push(format!("{tool}:{}", code.or(status).unwrap_or("?")));
                    }
                    if !line.ends_with("] final") {
                        lines.push(line);
                    }
                }
            }
            Err(e) => {
                lines.push(format!("[error] {}", e.code));
                break;
            }
        }
    }
    Ok(())
}

fn write(path: &str, content: &str) -> (&'static str, Value) {
    ("write_file", json!({ "path": path, "content": content }))
}

fn file(path: &Path) -> String {
    std::fs::read_to_string(path)
        .map(|t| t.trim_end().replace('\n', "⏎"))
        .unwrap_or_else(|_| "(missing)".into())
}

async fn run(scenario: &str) -> Result<(Vec<String>, String)> {
    let tmp = tempfile::tempdir()?;
    let lab = tmp.path().canonicalize()?;
    std::fs::create_dir_all(lab.join("no-hooks"))?;
    std::fs::write(lab.join("gitconfig"), "")?;
    let repo = lab.join("repository");
    std::fs::create_dir_all(&repo)?;
    git(&lab, &repo, &["init", "-q"])?;
    std::fs::write(repo.join("README.md"), "# demo\n")?;
    git(&lab, &repo, &["add", "-A"])?;
    git(&lab, &repo, &["commit", "-q", "-m", "init"])?;
    let clock = Arc::new(ManualClock::new(
        Utc.with_ymd_and_hms(2026, 11, 28, 9, 0, 0).unwrap(),
    ));
    let leases = Arc::new(InMemoryLeaseStore::new().with_clock(clock.clone()));
    let mut m = Manager {
        lab: lab.clone(),
        repo: repo.clone(),
        leases: leases.clone(),
        clock: clock.clone(),
        bindings: BTreeMap::new(),
    };
    let gate = Arc::new(LeaseGate {
        leases,
        held: Mutex::new(BTreeMap::new()),
    });
    let sessions = Arc::new(InMemorySessionService::new());
    for task in ["alpha", "beta"] {
        sessions
            .create(CreateRequest {
                app_name: "r18".into(),
                user_id: "user".into(),
                session_id: Some(task.into()),
                state: Default::default(),
            })
            .await?;
    }
    let mut lines = Vec::new();
    let mut calls = Vec::new();
    let mut retired = "-".to_string();
    if scenario == "existing-path" {
        std::fs::create_dir_all(lab.join("workspaces/alpha"))?;
        std::fs::write(lab.join("workspaces/alpha/notes.txt"), "别人的笔记\n")?;
    }
    lines.push(format!(
        "[manager] alpha: {}",
        m.allocate("alpha", "runner-1").await?
    ));
    if scenario != "existing-path" {
        lines.push(format!(
            "[manager] beta: {}",
            m.allocate("beta", "runner-2").await?
        ));
    }
    let agent = |m: &Manager, task: &str, steps, read_only: bool| -> Result<Runner> {
        let path = &m.bindings[task].path;
        let workspace = if read_only {
            Workspace::read_only(path.clone())
        } else {
            Workspace::new(path.clone())
        };
        gate.held
            .lock()
            .unwrap()
            .insert(format!("agent_{task}"), m.bindings[task].lease.clone());
        task_runner(
            &format!("agent_{task}"),
            workspace,
            steps,
            gate.clone(),
            sessions.clone(),
        )
    };
    match scenario {
        "parallel" | "dirty" | "unmerged" | "accepted" | "conflict" => {
            let alpha = agent(
                &m,
                "alpha",
                vec![write("README.md", "# demo\nalpha 改了这一行\n")],
                false,
            )?;
            let beta = agent(
                &m,
                "beta",
                vec![write("README.md", "# demo\nbeta 改了这一行\n")],
                false,
            )?;
            turn(&alpha, "alpha", "改 README", &mut lines, &mut calls).await?;
            turn(&beta, "beta", "改 README", &mut lines, &mut calls).await?;
            lines.push(format!(
                "[files] workspaces/alpha/README.md: {}",
                file(&m.bindings["alpha"].path.join("README.md"))
            ));
            lines.push(format!(
                "[files] workspaces/beta/README.md: {}",
                file(&m.bindings["beta"].path.join("README.md"))
            ));
            lines.push(format!(
                "[files] repository/README.md: {}",
                file(&repo.join("README.md"))
            ));
            if scenario != "parallel" && scenario != "dirty" {
                lines.push(format!(
                    "[manager] alpha: {}",
                    m.commit("alpha", "alpha: README")?
                ));
            }
            if scenario == "accepted" || scenario == "conflict" {
                lines.push(format!("[manager] alpha: {}", m.merge("alpha")?));
            }
            if scenario == "conflict" {
                lines.push(format!(
                    "[manager] beta: {}",
                    m.commit("beta", "beta: README")?
                ));
                lines.push(format!("[manager] beta: {}", m.merge("beta")?));
            }
            if scenario != "parallel" {
                let outcome = m.retire("alpha").await?;
                retired = if outcome.starts_with("removed") {
                    "removed".into()
                } else if outcome.contains("uncommitted") {
                    "kept:dirty".into()
                } else {
                    "kept:unmerged".into()
                };
                lines.push(format!("[manager] retire alpha: {outcome}"));
            }
        }
        "existing-path" => {
            lines.push(format!(
                "[files] workspaces/alpha/notes.txt: {}",
                file(&lab.join("workspaces/alpha/notes.txt"))
            ));
        }
        "path-escape" => {
            let alpha = agent(
                &m,
                "alpha",
                vec![
                    write("../beta/README.md", "alpha 越界写入\n"),
                    write(repo.join("README.md").to_str().unwrap(), "alpha 越界写入\n"),
                    write("notes/alpha.md", "alpha 自己的笔记\n"),
                ],
                false,
            )?;
            turn(&alpha, "alpha", "写笔记", &mut lines, &mut calls).await?;
            lines.push(format!(
                "[files] workspaces/beta/README.md: {}",
                file(&m.bindings["beta"].path.join("README.md"))
            ));
            lines.push(format!(
                "[files] repository/README.md: {}",
                file(&repo.join("README.md"))
            ));
        }
        "symlink-escape" => {
            // 有人在 alpha 的目录里放了一个指向 beta 目录的符号链接（只在类 Unix 系统上建）
            #[cfg(unix)]
            {
                std::os::unix::fs::symlink(
                    &m.bindings["beta"].path,
                    m.bindings["alpha"].path.join("shared"),
                )?;
                lines.push("[host] workspaces/alpha/shared -> workspaces/beta".into());
            }
            #[cfg(not(unix))]
            {
                lines.push("[host] skipped: symlinks need a Unix-like system".into());
                return Ok((lines, format!("{scenario}: skipped")));
            }
            let alpha = agent(
                &m,
                "alpha",
                vec![write("shared/README.md", "alpha 经符号链接写入\n")],
                false,
            )?;
            turn(
                &alpha,
                "alpha",
                "写 shared/README.md",
                &mut lines,
                &mut calls,
            )
            .await?;
            lines.push(format!(
                "[files] workspaces/beta/README.md: {}",
                file(&m.bindings["beta"].path.join("README.md"))
            ));
        }
        "read-only" => {
            let reviewer = agent(
                &m,
                "alpha",
                vec![
                    ("read_file", json!({ "path": "README.md" })),
                    write("README.md", "审查者改了文件\n"),
                    ("bash", json!({ "command": "git status" })),
                ],
                true,
            )?;
            turn(&reviewer, "alpha", "只读审查", &mut lines, &mut calls).await?;
            lines.push(format!(
                "[files] workspaces/alpha/README.md: {}",
                file(&m.bindings["alpha"].path.join("README.md"))
            ));
        }
        "stale-edit" => {
            let alpha = agent(
                &m,
                "alpha",
                vec![
                    ("read_file", json!({ "path": "README.md" })),
                    ("--", Value::Null),
                    (
                        "edit_file",
                        json!({ "path": "README.md", "old_string": "# demo", "new_string": "# demo (alpha)" }),
                    ),
                ],
                false,
            )?;
            turn(&alpha, "alpha", "先读 README", &mut lines, &mut calls).await?;
            std::fs::write(
                m.bindings["alpha"].path.join("README.md"),
                "# demo\n有人在旁边改了一行\n",
            )?;
            lines.push("[host] someone else changed workspaces/alpha/README.md".into());
            turn(
                &alpha,
                "alpha",
                "按读到的内容改 README",
                &mut lines,
                &mut calls,
            )
            .await?;
            lines.push(format!(
                "[files] workspaces/alpha/README.md: {}",
                file(&m.bindings["alpha"].path.join("README.md"))
            ));
        }
        "stale-lease" => {
            let alpha = agent(
                &m,
                "alpha",
                vec![write("README.md", "# demo\n旧执行者的写入\n")],
                false,
            )?;
            clock.advance(Duration::from_secs(31));
            let taken = m
                .leases
                .acquire("worktree:alpha", "runner-9", TTL)
                .await?
                .ok_or("not taken")?;
            lines.push(format!(
                "[manager] 31 s later runner-9 takes worktree:alpha, epoch={}",
                taken.epoch
            ));
            turn(&alpha, "alpha", "改 README", &mut lines, &mut calls).await?;
            lines.push(format!(
                "[files] workspaces/alpha/README.md: {}",
                file(&m.bindings["alpha"].path.join("README.md"))
            ));
        }
        "expired-renew" => {
            let alpha = agent(
                &m,
                "alpha",
                vec![write("README.md", "# demo\n续租以后再写\n")],
                false,
            )?;
            clock.advance(Duration::from_secs(31));
            lines.push("[manager] 31 s later, nobody took worktree:alpha".into());
            turn(&alpha, "alpha", "改 README", &mut lines, &mut calls).await?;
            lines.push(format!(
                "[files] workspaces/alpha/README.md: {}",
                file(&m.bindings["alpha"].path.join("README.md"))
            ));
        }
        _ => return Err(format!("unknown scenario {scenario}").into()),
    }
    let (_, list) = git(&lab, &repo, &["worktree", "list", "--porcelain"])?;
    let worktrees: Vec<String> = list
        .lines()
        .filter_map(|l| l.strip_prefix("worktree "))
        .map(|p| rel(&lab, Path::new(p)))
        .collect();
    let (_, branches) = git(&lab, &repo, &["branch", "--format=%(refname:short)"])?;
    let summary = format!(
        "{scenario}: calls=[{}] retire={retired} worktrees=[{}] branches=[{}] main_readme={}",
        calls.join(","),
        worktrees.join(","),
        branches.lines().collect::<Vec<_>>().join(","),
        if file(&repo.join("README.md")) == "# demo" {
            "unchanged"
        } else {
            "changed"
        }
    );
    lines.push(summary.clone());
    let _ = &m.clock;
    // 临时目录的绝对路径每次都不同，轨迹里写成 LAB
    let prefix = lab.display().to_string();
    let lines = lines
        .into_iter()
        .map(|l| l.replace(&prefix, "LAB"))
        .collect();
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
        _ => Err(format!("usage: worktree-isolation [{}]", CASES.join("|")).into()),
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
    async fn each_task_writes_only_in_its_own_worktree() {
        let line = summary("parallel").await;
        assert!(
            line.contains("calls=[write_file:ok,write_file:ok]"),
            "{line}"
        );
        assert!(line.ends_with("main_readme=unchanged"), "{line}");
        let line = summary("existing-path").await;
        assert!(line.contains("worktrees=[repository]"), "{line}");
    }

    #[tokio::test]
    async fn the_devtools_workspace_refuses_escapes_and_stale_edits() {
        assert!(
            summary("path-escape")
                .await
                .contains("devtools.path_escape,write_file:devtools.path_escape,write_file:ok")
        );
        if cfg!(unix) {
            assert!(
                summary("symlink-escape")
                    .await
                    .contains("calls=[write_file:devtools.path_escape]")
            );
        }
        assert!(
            summary("read-only")
                .await
                .contains("calls=[read_file:ok,write_file:not_run,bash:not_run]")
        );
        assert!(
            summary("stale-edit")
                .await
                .contains("edit_file:devtools.stale")
        );
    }

    #[tokio::test]
    async fn a_writer_whose_lease_was_taken_is_refused() {
        assert!(
            summary("stale-lease")
                .await
                .contains("calls=[write_file:refused]")
        );
        // 过期了但没人获取：续租成功，照样能写
        assert!(
            summary("expired-renew")
                .await
                .contains("calls=[write_file:ok]")
        );
    }

    #[tokio::test]
    async fn retirement_keeps_unfinished_work_and_removes_only_merged_worktrees() {
        let (lines, _) = run("dirty").await.unwrap();
        assert!(
            lines
                .iter()
                .any(|l| l.contains("kept: uncommitted changes"))
        );
        let (lines, _) = run("unmerged").await.unwrap();
        assert!(lines.iter().any(|l| l.contains("is not merged into main")));
        let line = summary("accepted").await;
        assert!(
            line.contains("worktrees=[repository,workspaces/beta]"),
            "{line}"
        );
        assert!(line.contains("task/alpha"), "{line}");
        let (lines, _) = run("conflict").await.unwrap();
        assert!(lines.iter().any(|l| l.contains("CONFLICT (content)")));
    }
}
