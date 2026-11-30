# P06 · Agent RSI 与受控自我改进（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/agent-rsi

任务：对逗号分隔的 i32 求和；字段两侧可以有空格，空字段、非法整数、累加溢出都回答 ERR。

- 五种预先写好的候选策略（Baseline、Trim、Memorize、Robust、NoNegative），各是一个 `CustomAgent`。
- adk-eval 的 `Evaluator` 按 `evals/` 下的开发集、验证集判分；测试集只在选择结束后审计一次。
- 应用的晋升门：父修订、评分器、权限、额度先查；判分后要求开发集不退步、验证集严格提高，
  再用 `BaselineStore::check_regressions` 逐题对照发布基线。
- 发布：不可覆盖的 `revision-N.txt` 加 `CURRENT` 指针；回滚就是把指针指回修订 0。
- 对照：`PromptOptimizer` 只在开发集上优化（优化模型是替身）；`AbComparator` 当发布门。

没有 LLM、任意代码生成、权重训练或元改进；题目全部公开在 `evals/` 里。不需要模型密钥或数据库。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 10 个场景的摘要
cargo run --locked -- regression       # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 单进程；修订文件与指针写在临时目录，没有验证断电耐久性、并发发布或真实流量切换。
- 提案里的标志位用于验证拒绝路径，不是恶意代码检测器。
