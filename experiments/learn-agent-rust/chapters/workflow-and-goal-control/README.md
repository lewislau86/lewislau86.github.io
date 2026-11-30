# P05 · 固定工作流与目标控制（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/workflow-and-goal-control

目标：读 source.txt（苹果 7、梨 11），写出 report.txt，含 apples=7、pears=11、total=18 三行。

- 外层是应用自己的固定步骤：准备（冻结合同）→ 执行循环 → 独立验收 → 完成或交接（`handoff.json`）。
- 中间的执行循环交给 adk-agent 的 `LoopAgent`：执行者（`LlmAgent`）写报告，验收者（`CustomAgent`）每一轮
  重读真实文件，判断满足、可修复、受阻；对的字段没超过此前最好就判定停滞。
- 一次运行的模型调用上限用 `RunBudget`；用户说“继续”时新的运行从零开始，应用另记累计额度。
- 对照：adk-harness（**Beta**）的目标引擎 `UntilCheckAgent`：每轮跑一条真实的 `until` 命令，
  或者让评分模型判断；一个宽松的评分模型会把错的报告判为完成。

模型是按规则回复的替身；不需要模型密钥。对照场景需要 `sh` 与 `grep`。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 12 个场景的摘要
cargo run --locked -- false-final      # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 一个进程；跨进程续跑（把累计额度和交接记录存到持久存储）没有演示。
- 目标引擎的停滞检测要挂上 adk-kernel 才生效，本章没有挂。
