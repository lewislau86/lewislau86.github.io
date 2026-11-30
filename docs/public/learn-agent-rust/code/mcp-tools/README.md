# R19 · MCP 外部工具（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/mcp-tools

工作区助手要用一台外部的笔记服务：它是一个 MCP 服务器，跑在单独的进程里，通过 stdin / stdout 说 MCP。
服务器就是本程序自己（`--mcp-server 模式`，用 rmcp 3.10 写成）；客户端是 adk-tool 的 `McpToolset`：

- 握手的三种生命周期模式：默认 `initialize`、2026-07-28 修订的 `server/discover`（`Discover`），以及先试新、
  对方用错误回答（比如不认识这个方法）时回退的 `Auto`；
- 带上限的工具目录发现：循环游标、重名、名字不可调用、schema 过大；
- 同名工具加前缀（`PrefixedToolset`）、只交出部分工具（`with_tools`）；
- 按服务器的注解决定副作用（`readOnlyHint` → 只读，可以重试）；写笔记按宿主自己的名单走策略与审批；
- `Runner::close` 关闭工具集并回收子进程。

模型是按规则回复的替身；不需要模型密钥、网络或第三方 MCP 服务。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 17 个场景的摘要（每个场景另起服务器进程，约 10 秒）
cargo run --locked -- lying-hint       # 某个场景的完整轨迹
cargo test --locked                    # 含一个集成测试：真的起服务器进程
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖（rmcp 固定 3.10.0：adk-tool 只要求 3.9 以上，3.10.0 是 ADK-Rust 固定提交的锁文件里的版本）。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 只用 stdio 子进程；Streamable HTTP、OAuth、elicitation、`input_required` 与 tasks 扩展没有演示。
- 工具超时 1 秒、慢工具 1.5 秒，用真实时钟；数写入行数前等到行数 2 秒不再变化。
- 服务器子进程的环境变量被清空，只传笔记文件的路径。
