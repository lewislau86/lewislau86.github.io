# R13 · 后台任务（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/background-tasks

用户让助手“扫描 api 并写报告”。请求作为 durable run 入队，立即返回运行 ID；adk-server 的后台工作者
`DurableWorker` 认领运行，交给 Agent（`reporter`）执行。用户随时可以查询状态、请求取消；工作者有容量上限，
可以平稳关闭（`shutdown`）；进程崩溃（`abort`）后，另一个工作者在租约过期后接管，按动作账本把没有结果的
写操作答成 `outcome_unknown`，不会再做一遍。

模型是按规则回复的替身；扫描工具写真实文件。运行队列用内存实现（SQLite 版见第 25 章）。
程序使用暂停的 Tokio 时钟（`start_paused`），租约是否过期由注入的 `ManualClock` 决定。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。adk-server 带 axum 等依赖，第一次编译较慢。

## 运行

```sh
cargo run --locked                     # 全部 10 个场景的摘要
cargo run --locked -- crash-resume     # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 几个工作者在同一个进程里共用内存运行队列和内存动作账本；跨进程要用持久化的队列和账本（第 25、30 章，专题 2）。
- 扫描的二十秒、心跳与轮询都在暂停的时钟上推进，不代表真实耗时。
