# R12 · 持久化任务系统（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/task-system

两层状态分开保存：

- **业务任务板**（`tasks.json`，应用自己的）：任务 ID、依赖、业务状态；应用检查依赖与环，先写临时文件再改名。
- **运行队列**（`runs.db`，ADK-Rust 的 `SqliteRunStore`）：每个可以开始的任务入队一个 durable run，
  由它负责幂等入队、同一资源一次一个（并发键 + `OnConflict`）、认领与租约、可重试失败、取消、崩溃后的接管与旧纪元被拒。

时间由命令行注入（`--at 秒`，一个 `ManualClock`）。任务体只是写一个文件；交给 Agent 执行见第 26 章。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。SQLite 随工程编译，需要 C 编译工具。

## 运行

```sh
cargo run --locked                       # 全部 14 个场景的摘要
cargo run --locked -- crash-recovery     # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

每条命令一个进程（状态只在 `/tmp/r12` 里）：

```sh
cargo run --locked -- disk /tmp/r12 init "scan;report:scan"
cargo run --locked -- disk /tmp/r12 advance --crash     # 入队以后、存任务板以前退出（退出码 9）
cargo run --locked -- disk /tmp/r12 show
cargo run --locked -- disk /tmp/r12 work --crash        # 认领以后、结束以前退出
cargo run --locked -- disk /tmp/r12 work --at 31        # 租约过期，接管
cargo run --locked -- disk /tmp/r12 advance --at 31
```

其他命令：`submit 任务`、`cancel 任务`、`work --fail retryable|fatal`、`init 规格 --on-conflict reject|interrupt`。

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 时间是注入的；单机、单个 SQLite 文件。多个工作者进程见第 30 章。
- 任务板文件的损坏处理不在本章范围。
