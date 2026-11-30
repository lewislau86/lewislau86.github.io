# X01 · 沙盒与代码执行（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/sandboxed-execution

模型写一段代码，`SandboxTool`（工具名 `sandbox_exec`）交给 adk-sandbox 的后端执行：

- `ProcessBackend`：子进程，清空环境、超时杀掉整个进程组、输出截到 1 MB；**不**限制文件与网络。
- `ProcessBackend::with_sandbox`：再加操作系统强制。Linux 上是 bubblewrap（需要 `bwrap` 与非特权 user
  namespace），macOS 上是 Seatbelt（`sandbox-exec`）。策略见 `src/main.rs` 的 `policy`，两个平台写法不同。
- `WasmBackend`：进程内的 wasmtime，执行 WAT / Wasm 模块，有内存上限、epoch 超时，没有文件与网络。

实验目录建在 `/tmp` 下（`secret.txt` 和可写的 `work/`），主控在 127.0.0.1 上开一个小服务。
模型是按脚本回复的替身，不需要模型密钥；全程离线。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 13 个场景的摘要
cargo run --locked -- enforced-files      # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```

`wasm` feature 会编译 wasmtime，第一次构建要几分钟。

## 平台说明

正文里的结果表在 Linux（bubblewrap）上生成。macOS 上 `dev-null`（Seatbelt 允许写 `/dev/null`）与
`open-network`（Seatbelt 默认不让读 `/tmp`，和网络无关）两行会不同。Ubuntu 24.04 默认限制非特权 user
namespace，bubblewrap 起不来时先运行：

```sh
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
```
