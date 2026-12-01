# X06 · 编码 Agent Harness（ADK-Rust 3.0，全书收官）

教程：https://lewislau86.github.io/learn-agent-rust/coding-harness

adk-harness（Beta）的 `HarnessAgent` 是一个现成的编码 Agent：读写文件、跑命令，每一次工具调用都经过同一个
检查点，按会话的模式（只读 / 计划 / 询问 / 自动）、人记住的决定（常设规则）、受保护的路径和工作区信任来决定
放行、询问还是拒绝。

本章把它放在一个临时工作区里（`README.md`、`AGENTS.md`、`target/`），模型是按脚本回复的替身，
“人”是按场景回答的批准者（`ApprovalPrompter`）。`bash` 在宿主上运行（要批准），只跑 `echo`、`ls`
这样无害的命令；被拒绝的 `rm -rf target` 不会执行。不需要模型密钥或网络。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 8 个场景的摘要
cargo run --locked -- standing-rule       # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```

## 用真实模型

`adk-rust`（ADK-Rust 的命令行）就是这个 harness 的完整版本：`adk-rust --mode ask` 在当前项目里打开它，
`--sandbox` 让命令在 OS 沙盒里运行。用真实模型时结果不再固定。
