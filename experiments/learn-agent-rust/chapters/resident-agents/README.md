# X05 · 常驻 Agent：Kernel、唤醒与引导（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/resident-agents

adk-kernel（Beta）把 Agent 的任务当成“进程”管理：睡着等事件、被事件唤醒、被人工唤醒、被杀掉、被急停冻结；
运行中的一轮还可以被人插话引导（`Kernel::steer`）。

本章的内核全在内存里：运行队列是 `InMemoryRunStore`，进程表是内存实现，时间用 `ManualClock`，
事件由主控直接投递到唤醒路由（`WakeRouter::submit`），不起控制面、不监视文件、不接 webhook。
模型是按脚本回复的替身。内核的工作者按真实时间轮询，全部场景跑完约 20 秒。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 9 个场景的摘要
cargo run --locked -- sleep-then-wake     # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```

## 长驻运行

真正常驻要用 `adk-rust up`（ADK-Rust 的命令行），它把内核作为后台服务运行，配 SQLite 存储、控制面、
文件监视与 webhook。本章不演示。
