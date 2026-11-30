# R17 · 自主任务领取（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/autonomous-workers

几个工作者进程从同一个 SQLite 运行队列里领取“扫描并写报告”的运行，各自用 adk-server 的 `DurableWorker`
交给 Agent 执行。运行队列（`SqliteRunStore`）、会话（`SqliteSessionService`）和动作账本（`SqliteActionLedger`）
放在同一个 SQLite 文件里，所有进程共用。工作者场景里，程序另起子进程（`worker DIR NAME MODE`）当工作者，
用真实时钟和 2 秒的租约：四个进程抢一个运行、心跳续租、进程被 SIGKILL、进程卡住以后醒来。

租约场景用 adk-core 的 `LeaseStore`（`SqliteLeaseStore`，时间由 `--at` 注入）给应用自己的资源（一份报告）加租约，
写报告的一端记下见过的最大纪元，拒绝比它小的写入。

模型是按规则回复的替身；扫描工具写真实文件。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。SQLite 随依赖编译，第一次编译需要 C 编译器；adk-server 带 axum 等依赖，第一次编译较慢。

## 运行

```sh
cargo run --locked                         # 全部 8 个场景的摘要（工作者场景要等租约过期，约 10 秒）
cargo run --locked -- stall-fenced         # 某个场景的完整轨迹
cargo run --locked -- lease demo a acquire --at 0      # 租约的一步，每条命令一个进程
cargo run --locked -- lease demo b acquire --at 31
cargo run --locked -- lease demo a renew --at 33
cargo test --locked                        # 含一个集成测试：真的起子进程
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 几个进程在同一台机器上共用一个 SQLite 文件；多台机器、网络分区、共享存储没有演示。
- 工作者场景用真实时钟：租约 2 秒，等待都留了余量。机器特别慢时有两处可能不稳：`renewal` 的心跳赶不上（续租每 2/3 秒一次），`kill-takeover` 里杀掉 worker-a 以后马上起的 worker-b 要在租约过期前（约 2 秒内）完成启动和第一次认领。
- “卡住”是工具里同步等待一个文件，整个进程（包括心跳）都停住；“杀掉”是 SIGKILL。
- 报告写入端的纪元检查是本章应用自己写的（`write_report`），框架不替外部资源做这件事。
