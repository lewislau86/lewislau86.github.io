# X04 · Agent 间协议：A2A 与 ACP（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/agent-protocols

- **A2A**：本程序以 `--a2a-server` 模式另起一个进程，用 adk-server 在 127.0.0.1 的随机端口上发布一个
  “审查者”Agent（Agent Card + JSON-RPC）；协调者用 `RemoteA2aAgent` 找到它，包成 `AgentTool` 调用。
- **ACP**（adk-acp，Beta）：本程序以 `--acp-server` 模式在 stdio 上用 `AcpServer` 发布一个“编辑器里的
  Agent”，它写笔记前要确认；协调者用 `AcpAgentTool` 起它，按权限策略回答它的确认请求。

两边的模型都是按规则回复的替身；全程只用回环地址与子进程，不需要模型密钥或网络。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 11 个场景的摘要
cargo run --locked -- context-private     # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```
