# P03 · 模型协议与质量评估（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/model-evaluation

任务：读项目的 README.md，回答启动命令，答案是 `{"command": …, "source": "README.md"}`。

- 模型客户端是 adk-model 的 `DeepSeekClient`（feature `deepseek`），经过真实的本机 HTTP 连到
  `src/fixture.rs` 的夹具服务；夹具按场景扮演各种模型：照实回答、总说 `npm start`、截断、迟迟不回、
  用量报错、调用不存在的工具……
- 前半是协议：框架重试了什么、哪里超时、哪些回答原样放过；应用在客户端外包一层检查
  （整次调用的期限、截断算失败、对不上的用量记为未知），用 `RunBudget` 限制工具调用与成本。
- 后半是质量：adk-eval 的 `Evaluator` 按 `startup-v1.test.json` 判分（工具轨迹、文本相似度），
  应用自己逐字段比较；重复运行（`evaluate_test_file_runs`）、A/B 比较（`AbComparator`，
  feature `statistics`）、用量汇总（`CostTracker`）。

夹具是按规则写死的，不是模型；它报的 token 数是编出来的。本地实验不需要模型密钥，也不访问外网。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 33 个场景的摘要（约 5 秒）
cargo run --locked -- truncated        # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 真实服务（可能产生费用）

```sh
DEEPSEEK_API_KEY=... P03_MODEL=deepseek-flash cargo run --locked -- live
```

同一个 Agent、评估集和判分，模型换成 DeepSeek 的服务；每次调用 30 秒期限、不重试，整次评估最多
12 次模型调用。会把四项公开任务的内容发给外部服务。课程的自动验证没有运行它。

## 实验边界

- 只用非流式（`StreamingMode::None`）；流式（SSE）的解析没有演示。
- 超时用真实时钟：连接 0.5 秒、空闲 0.4 秒，几个超时场景各要等一两秒。
- 四项公开的合成任务只用来检查管线和判分，不能给模型排名。
