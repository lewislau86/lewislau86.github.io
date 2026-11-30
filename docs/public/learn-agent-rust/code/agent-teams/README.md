# R15 · Agent 团队（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/agent-teams

审查一个小仓库：协调者 lead 把 `src/lib.rs` 交给队友 core，把 `config.toml` 交给队友 config。团队用 adk-agent 的
`TeamSpec` 声明，每条委派边的策略决定队友看得到什么（上下文、历史、状态键）、能写回什么（`stateWriteKeys`、
`RejectConflicts`）；团队共用预算（`TeamBudget`），生命周期钩子（`TeamLifecycleHook`）可以拦下一条委派。
最后用 `BlackboardSpec` 让两个队友在共享黑板上轮流发言。

`write-scope` 记录了一个上游问题：队友的事件被转发到 lead 的事件流时带着队友写的状态，Runner 直接把它写进
lead 的会话，绕过了委派边的写回限制。`write-scope-guarded` 用一个 adk-plugin 的 `on_event` 插件去掉转发事件上的状态。

三个成员都是 `LlmAgent`，模型是按规则回复的替身；一个进程，无需模型密钥。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 9 个场景的摘要
cargo run --locked -- write-scope      # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 模型是规则替身，只验证团队给队友划的边界，不衡量真实模型的分工质量。
- 队友之间的消息、邮箱与回执（旧版本章的内容）移到第 29 章。
- `write-conflict` 只演示了一种并发：同一次回复里并行的两个委派。
