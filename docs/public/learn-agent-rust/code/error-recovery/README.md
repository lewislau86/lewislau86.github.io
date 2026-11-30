# R11 · 错误分类与恢复（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/error-recovery

工作区助手读 `README.md`、往 `events.log` 追加一行。工具按场景注入故障（暂时不可用、限流、文件不存在、卡住），
看 ADK-Rust 的 `LlmAgent` 怎样按错误类别和工具副作用决定重试（`default_retry_budget`）、
怎样在超时后报告 `outcome_unknown`，熔断与运行预算怎样让重试停下，以及模型不可用、拒答、空回答时运行怎样结束（`FallbackLlm`）。

模型是按规则回复的替身；文件是临时目录里的真实文件。程序使用暂停的 Tokio 时钟（`start_paused`），退避和超时不消耗真实时间。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                       # 全部 14 个场景的摘要
cargo run --locked -- timeout-unknown    # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 故障由工具按场景注入；退避里的随机抖动不打印，时间是暂停时钟上的时间。
- 模型按规则回复；模型服务客户端自己的重试（adk-model 的 `RetryConfig`）没有演示。
