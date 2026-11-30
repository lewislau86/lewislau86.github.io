# P02 · 外部操作的可靠性（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/side-effect-reliability

助手替用户创建一张工单：模型请求 `create_ticket`，ADK-Rust 的 `Runner` 执行它。

- `src/stores.rs`：agent.sqlite 里的会话事件（`SqliteSessionService`）与动作账本（`SqliteActionLedger`，
  对照组用 `InMemoryActionLedger`）。专题 1 的同名文件是 PostgreSQL 版本。
- `src/outbox.rs`：应用自己的 Outbox（同一个 SQLite 文件）：意图与稳定的操作身份、发送前写 `unknown`、
  回执核对、本地检查点、最多 3 次、100 个逻辑时刻的发送期限、对账。
- `src/provider.rs`：外部工单服务的替身（provider.sqlite）：一个 `BEGIN IMMEDIATE` 事务里查键、建工单、
  存回执；键保留 100 个时刻；`none` 模式不去重。
- `src/main.rs`：工具、Runner、`step …` 子命令与主控。每个场景的每一步都是一个独立子进程。

模型是按脚本回复的替身；时间是逻辑时刻（`P02_TICK`）。不需要数据库服务或模型密钥。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 15 个场景的摘要
cargo run --locked -- reconcile        # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 工单服务是同一台机器上的另一个 SQLite 文件，不经过网络；没有网络分区、迟到请求或跨主机投递。
- 进程退出用 `std::process::exit`，跳过正常析构；不覆盖物理断电或磁盘故障。
- 框架的幂等键含本次运行的随机 ID，轨迹里把由它算出的操作 ID 和摘要遮成 `x`。
