# R20 · 完整 Agent 集成（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/integrated-agent

一个任务走完整条路：读出项目的启动命令，请审查者核对，写进 `report.txt`。

- 入队与认领：`SqliteRunStore`，同一幂等键只入一次，认领带租约与纪元。
- 工作区：应用建 git 仓库和一个 linked worktree，报告只写在那里。
- `Runner` 组装的父 Agent：`McpToolset` 读 README（MCP 服务器就是本程序的 `--mcp-server` 模式，stdio 子进程）；
  审查者是 `AgentTool` 包着的另一个 `LlmAgent`，自己读主检出，和父 Agent 共用 `RunBudget`；
  `write_report` 非幂等，`ToolPolicy` 要求批准，写前用心跳确认仍持有任务；会话与动作账本在 SQLite 里。
- 应用验收：报告字节、审查结论、写入回执；通过才在运行队列里提交完成。

每次运行是本程序的一个独立子进程；父 Agent、审查者和批准人都是按规则工作的替身。需要 git，不需要模型密钥。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 10 个场景的摘要（约 3 秒）
cargo run --locked -- crash-in-write   # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖（rmcp 固定 3.10.0）。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- git 在清空的环境里运行（空的全局配置、不读系统配置、固定提交时间）。
- MCP 服务器子进程的环境变量被清空，只认 worktree 目录。
- 终态提交失败用过期的纪元注入；没有真实的身份认证、多台机器或真实模型。
