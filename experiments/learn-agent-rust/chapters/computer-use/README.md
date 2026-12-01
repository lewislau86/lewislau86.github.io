# X03 · Computer Use：受控桌面操作（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/computer-use

adk-computer-use（Beta）的参考图 `build_reference_graph` 把每个桌面动作放进同一条固定流程：
并行观察 → 预览 → 需要时等批准（批准绑定动作与策略的摘要）→ 占用控制租约 → 只执行一次 → 独立核对。

本章的 `ComputerUseRuntime` 是一个假桌面（`FakeDesktop`）：一个笔记应用、一个邮件应用、几个文件，
全在内存里；它数自己真正执行了几次动作。没有模型：每个场景直接给出一个“提议的动作”。
不需要 `computer-use-mcp`、桌面权限、模型密钥或网络。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 12 个场景的摘要
cargo run --locked -- approval-resume     # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```

## 换成真实桌面

真实桌面要另装 [computer-use-mcp](https://github.com/zavora-ai/computer-use-mcp)。写作时它还没有发布参考图需要的受控工具
（`preview_action`、`execute_action`、控制租约等），所以参考图只能对着自己写的 runtime 跑；要操作真实桌面，
用 `ComputerUseToolset` 配 `McpComputerActuator`，见正文。
