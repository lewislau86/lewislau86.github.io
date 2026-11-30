# R14 · 定时调度（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/scheduling

每天早上 9 点（纽约时间）生成一份日报。调度写成 adk-core 的 `Schedule`（cron 表达式加 IANA 时区，或一次性的 `At`），
存在 adk-session 的 `SqliteScheduleStore`；adk-server 的 `DurableScheduler` 每次 tick 找出到期的调度，
按错过触发的策略（`Skip` / `FireOnce` / `CatchUp(n)`）挑出要触发的时刻，每个时刻向 `SqliteRunStore` 入队一个运行
（幂等键 `schedule:{id}:{触发时刻}`），再按修订号推进调度。调度和运行在同一个 SQLite 文件里。

时间由命令行注入（`ManualClock`），不必等到真正的 9 点；场景里每一步都重新打开 SQLite 文件，`disk` 子命令每条命令是一个独立进程。
本章只入队，不执行运行（执行见第 26 章）。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。SQLite 随依赖编译，第一次编译需要 C 编译器。

## 运行

```sh
cargo run --locked                             # 全部 14 个场景的摘要
cargo run --locked -- dst-gap                  # 某个场景的完整轨迹
cargo run --locked -- disk demo register "0 9 * * *" --at 2026-03-02T08:00:00-05:00
cargo run --locked -- disk demo tick-crash --at 2026-03-02T09:00:00-05:00    # 入队后、推进前退出（退出码 9）
cargo run --locked -- disk demo tick --at 2026-03-02T09:00:00-05:00
cargo run --locked -- disk demo show --at 2026-03-02T09:00:00-05:00
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`disk DIR` 的命令：`register EXPR`（`at:RFC3339` 表示一次性；`--missed skip|fire-once|catch-up`；`--overlap reject`
给运行加并发键）、`tick`、`tick-crash`、`pause`、`resume`、`show`，都可以带 `--at RFC3339` 指定“现在”。

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 只入队、不执行；`overlap` 场景里前一天的运行一直排着，是因为没有工作者。
- 宽限 60 秒，和框架默认的 `DEFAULT_MISFIRE_GRACE` 相同，代码里显式写出；没有演示抖动（`with_jitter`）和治理冻结（`with_governance`）。
- 两个副本的竞争用同一进程里的两次读写模拟；SQLite 文件真实存在，崩溃是主动 `exit(9)`，不是断电。
