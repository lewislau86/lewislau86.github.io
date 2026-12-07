---
title: 环境准备
description: 安装 Rust 工具链，取得课程固定的 ADK-Rust 3.0 源码，按章节准备 PostgreSQL、bubblewrap 等可选依赖，并验证基础工具链。
pageClass: learn-agent-rust-course
prev:
  text: 学习路径 · 能力演化
  link: /learn-agent-rust/learning-path
next:
  text: 课程架构与框架分工
  link: /learn-agent-rust/architecture
---

# 环境准备

[课程总览](./index.md) · [学习路径](./learning-path.md) · [下一篇：课程架构](./architecture.md)

::: info 基于 ADK-Rust 3.0
全书实验已经从 `graph-flow + langchain-rust` 迁移到 [ADK-Rust](https://github.com/zavora-ai/adk-rust) 3.0（发布候选版，固定提交）：第 0–33 章与专题 1–6 都基于它，第十一部分（第 34–39 章）是基于它新写的章节。准备步骤见[第 4 节](#install-adk)。迁移前的完整旧版可从 git 标签 `learn-agent-rust-v1` 取得，两库的安装说明见[第 5 节](#install-frameworks)。
:::

::: tip 本章学习目标
- 准备 Rust、Cargo、格式化工具、Clippy 和系统链接器。
- 编译运行一个没有第三方依赖的小程序，确认基础工具链可用。
- 取得课程固定提交的 ADK-Rust 3.0 源码，并用一章实验核对它能编译运行。
- 说明模型服务与数据库分别在什么时候准备。

**前置：** 能打开终端、切换目录；Rust 语法可在后续章节中补齐。

**实践方式：** 下载环境自检脚本运行：macOS、Linux 或 WSL 用 Bash 版 <a href="/learn-agent-rust/code/check-environment.sh" download>check-environment.sh</a>，Windows 原生环境用 PowerShell 版 <a href="/learn-agent-rust/code/check-environment.ps1" download>check-environment.ps1</a>。
:::

先让电脑编译出一个能打印文字的程序。这个过程会经过 Rust 编译器、Cargo 和系统链接器，能够尽早发现安装与路径问题。完成这一步后，再进入模型与工具循环的学习。

## 下载全书实验代码

<a href="/learn-agent-rust/learn-agent-rust-experiments.zip" download>全书实验代码库（zip）</a>收录每章的完整工程、夹具、输出与 README。解压后运行 `python3 run.py list` 查看对应关系；先按本页安装环境，再用 `python3 run.py run R01` 或 `python3 run.py test R01` 运行。统一入口需要 Python 3.9+，只用标准库；各章仍可按自己的 README 独立执行。全部条件与逐章入口见[实验代码库索引](./experiments.md)。

## 1. 现在需要准备哪些东西

![应用策略与图执行器位于 Rust 进程中，模型服务、会话存储和工作区从各自的边界接入。](/learn-agent-rust/figures/runtime-architecture.svg)

本页先准备图左侧 Rust 进程的运行环境。应用实现随章节加入，右侧外部服务在对应实验开始前配置。图表达课程目标结构，具体分工见[课程架构](./architecture.md)。

| 内容 | 何时准备 | 用途 |
| --- | --- | --- |
| Rust、Cargo、rustfmt、Clippy | 现在 | 编译、运行、格式化与静态检查。 |
| 系统 C 编译工具与链接器 | 现在 | 链接可执行程序，支持需要编译本地代码的依赖。 |
| Git、终端和文本编辑器 | 现在 | 阅读源码、记录修改并执行命令。 |
| ADK-Rust 3.0 源码 | 运行任何章节前，按本页[第 4 节](#install-adk)准备一次 | 各章通过 path patch 使用固定提交的源码。 |
| 支持工具调用的模型服务与凭据 | 真实模型实验前 | 在脚本模型实验通过后，验证请求、响应和工具协议。 |
| 操作系统沙盒：Linux 上的 `bwrap`（bubblewrap），macOS 自带 `sandbox-exec` | [第 34 章](./sandboxed-execution.md)前 | 限制模型写的代码能读写的文件与网络；没有时该章相关场景报告 `enforcer=unavailable`。 |
| PostgreSQL 服务端工具（任意较新的主版本） | [专题 1](./postgres-checkpoints.md)、[专题 4](./production-readiness.md)前 | 程序自建专用临时集群，验证保存、恢复与演练。 |

基础学习路线按 CPU 环境设计。本页自检只运行标准库程序，无需 GPU、模型密钥或数据库。首次安装 Rust 和后续首次获取 Cargo 依赖需要网络；运行时不请求模型，与安装阶段是否联网是两个条件。

## 2. 安装系统工具与 Rust

以下代码块是终端安装命令，按自己的操作系统执行。已经安装相应工具的读者可以直接进入自检。

### macOS

先检查命令行开发工具的位置：

```sh
xcode-select -p
git --version
```

若尚未安装，执行下面的命令并完成系统安装窗口：

```sh
xcode-select --install
```

然后按 [Rust 官方安装指引](https://www.rust-lang.org/tools/install)安装 rustup。rustup 管理工具链，`rustc` 编译源码，Cargo 管理工程与依赖：

```sh
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

完成后重新打开终端，让安装器写入的路径设置生效。

### Linux 与 WSL

先按发行版安装 C 编译工具、Git 和 curl。以下命令适用于使用 APT 的 Debian / Ubuntu 环境：

```sh
sudo apt update
sudo apt install build-essential git curl ca-certificates unzip pkg-config libssl-dev
```

`unzip` 用于解压课程工程；ADK-Rust 3.0 各章的依赖都走 rustls，不需要系统 OpenSSL；`pkg-config` 与 `libssl-dev` 只在运行旧版课程（标签 `learn-agent-rust-v1`）或你自己的工程依赖 `openssl-sys` 时才用得到，装上也无妨。然后执行上面的 rustup 安装命令，完成后重新打开终端。其他发行版按其包管理器安装 GCC 或 Clang 与链接器，具体参照 [Rust 安装章节](https://doc.rust-lang.org/book/ch01-01-installation.html)。

### Windows 原生环境

从 [Rust 官方安装页](https://www.rust-lang.org/tools/install)下载适合机器架构的 `rustup-init.exe`，按提示准备 MSVC 的 C++ 构建工具与 Windows SDK。详细步骤见 [MSVC prerequisites](https://rust-lang.github.io/rustup/installation/windows-msvc.html)。

再安装 [Git for Windows](https://git-scm.com/download/win)。装完后重新打开 PowerShell，让新的 PATH 生效。

本页自检在 Windows 原生环境用 PowerShell 版脚本，Windows 10/11 自带的 Windows PowerShell 5.1 和另装的 PowerShell 7 都能运行，见[第 3 节](#self-check)。也可以在 WSL 里按上面的 Linux 步骤准备，再运行 Bash 版。Windows 与 WSL 的 Rust 安装分别管理，在哪边学习就在哪边自检。

### 已有 rustup：准备 stable 工具链

以下命令为自检准备 stable 及其格式化、静态检查组件，不修改其他项目的工具链配置：

```sh
rustup toolchain install stable --profile minimal --component rustfmt --component clippy
```

编辑器使用自己熟悉的即可；需要补全、跳转和诊断时，可以启用其 Rust 支持。

## 3. 用一个临时工程做自检 {#self-check}

::: info 源码与运行范围
自检脚本有两份，检查步骤相同：<a href="/learn-agent-rust/code/check-environment.sh" download>check-environment.sh</a> 用于 macOS、Linux 与 WSL 的 Bash，<a href="/learn-agent-rust/code/check-environment.ps1" download>check-environment.ps1</a> 用于 Windows 原生环境的 PowerShell。下文片段直接从这两份脚本导入。脚本检查已有工具，创建临时工程，退出时清理临时目录；它不安装工具、不读取模型凭据，也不调用模型服务。
:::

将脚本下载到本地后，在保存它的目录运行：

::: code-group

```sh [macOS / Linux / WSL（Bash）]
RUSTUP_TOOLCHAIN=stable bash check-environment.sh
```

```powershell [Windows（PowerShell）]
powershell -NoProfile -ExecutionPolicy Bypass -File .\check-environment.ps1 -Toolchain stable
```

:::

PowerShell 版的 `-Toolchain stable` 对应 Bash 版的 `RUSTUP_TOOLCHAIN=stable`，只在脚本运行期间生效。`-ExecutionPolicy Bypass` 也只对这一次运行有效，不改系统设置：Windows 默认不运行从网上下载、没有签名的脚本，直接双击或输入 `.\check-environment.ps1` 会被拦下。装了 PowerShell 7 的读者把开头的 `powershell` 换成 `pwsh` 即可。

先看脚本打印的工具版本。下面的命令在脚本进程选定的同一工具链下执行；单独排查时，也可以运行 `rustup show active-toolchain` 查看当前选择：

::: code-group

<<< @/public/learn-agent-rust/code/check-environment.sh#versions [Bash]

<<< @/public/learn-agent-rust/code/check-environment.ps1#versions [PowerShell]

:::

PowerShell 版把每条命令包在 `Invoke-Checked { ... }` 里。Bash 的 `set -e` 会在任一命令失败时停下；PowerShell 遇到外部程序返回非零退出码并不会报错，所以由这个小函数检查 `$LASTEXITCODE`，失败时抛出错误并停在该命令处。

接下来创建一个 edition 2024 的 Cargo 程序，检查格式、编译运行并执行 Clippy。程序由 `cargo new` 生成，没有第三方 crate，适合用 `--offline` 检查基础编译链：

::: code-group

<<< @/public/learn-agent-rust/code/check-environment.sh#smoke [Bash]

<<< @/public/learn-agent-rust/code/check-environment.ps1#smoke [PowerShell]

:::

两份脚本的差别只在写法上：临时目录放在系统临时文件夹里，Bash 用 `trap ... EXIT` 在退出时删除，PowerShell 用 `try` / `finally`，中途失败也会清理。

成功时，除各工具版本外，可以看到以下两行：

```text
Hello, world!
Environment check passed: Rust + Cargo + rustfmt + Clippy.
```

这里的通过条件是程序输出符合预期，并且格式检查与 Clippy 均成功退出。失败时脚本会停在具体命令处，可按下节的排查表处理。

## 4. 准备 ADK-Rust 3.0 源码 {#install-adk}

已迁移的章节使用 ADK-Rust 3.0。它还没有发布到 crates.io，所以每个章节工程里带一个 `.cargo/config.toml`，用 path patch 把 `adk-core`、`adk-agent` 等依赖指向**章节目录旁边**的 `adk-rust/` 源码。所有章节用同一个固定提交，登记在网站仓库的 `scripts/learn-agent-rust-adk.json`。

取一次源码即可，之后所有已迁移章节共用：

```sh
# 单章下载包：解压后进入章节目录，脚本随包提供
cd tools-and-graph
python3 fetch-adk-rust.py ../adk-rust              # 用 git 浅取固定提交，需要 GitHub 访问
python3 fetch-adk-rust.py ../adk-rust --check      # 核对提交和文件

# 全书代码库：在代码库根目录运行，源码放到 chapters/adk-rust/
python3 run.py fetch-adk
```

访问不了 GitHub 的 git 服务时，加 `--method cdn` 改为按文件下载（较慢，可以重复运行直到报告 0 个缺失文件）。目录布局是这样的：

```text
某个目录/
├── adk-rust/            ← 固定提交的 ADK-Rust 源码
├── tools-and-graph/     ← 章节工程，.cargo/config.toml 指向 ../adk-rust/...
└── permissions/
```

cargo 只读取当前目录及上级目录里的 `.cargo/config.toml`，所以 `cargo run`、`cargo test` 都要在章节目录里运行。锁文件不记录源码路径，所以只要放在旁边，任何机器上 `--locked` 都能通过。

编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告：上游固定 Rust 1.95.0，课程用 1.99.1。它们不影响运行，也不影响章节代码的 `clippy -D warnings`。3.0.0 正式发布到 crates.io 后，各章会删除 `.cargo/config.toml`，改用正式版本，届时不再需要这一步。

## 5. 旧版两库（迁移前的课程） {#install-frameworks}

迁移前（git 标签 `learn-agent-rust-v1`），各章用 `graph-flow`（图节点、路由、会话）与 `langchain-rust`（模型接口、消息与工具调用）实现，两库按固定 Git revision 写在每章的 `Cargo.toml` 里，由 Cargo 下载并编译：

| 库 | 固定来源 |
| --- | --- |
| `graph-flow` | `a-agmon/rs-graph-llm`，revision `9bbca193f20a8c4ba23289621549ecb3d35fee64` |
| `langchain-rust` | `Abraxas-365/langchain-rust`，revision `5fc3f5aca4380da48829f95d6e2fd0217b1f2013` |

想对照旧版时，取出那个标签（例如 `git worktree add ../lar-v1 learn-agent-rust-v1`），进入对应章节目录按它的 README 运行。现在的课程不需要安装这两个库。

## 6. 模型与数据库按实验阶段配置

首批最小循环计划使用脚本模型：输入固定时返回预设的工具请求或最终消息，帮助观察控制流。真实服务实验会另行确认模型是否支持工具定义、结构化调用、调用 ID 和工具结果回传。

后续工程将明确读取以下配置。这里先说明含义，具体取值和加载方式随真实模型章节提供：

| 配置 | 要解决的问题 |
| --- | --- |
| `LLM_PROVIDER` | 选择经过课程验证的客户端适配路径。 |
| `LLM_MODEL` | 使用哪个具体模型，是否满足该实验的工具协议。 |
| `LLM_BASE_URL` | 请求发往哪个 API 地址，路径如何由客户端组装。 |
| `LLM_API_KEY` | 为该服务提供凭据；运行自检时不需要。 |

`.env` 是否自动加载由应用代码决定。课程工程提供 `.env.example` 后，再复制并填写本地配置；密钥放在本地配置或进程环境中，公开输出只保留脱敏结果。

PostgreSQL 不要求某个主版本：专题 1、4 的程序用 `P01_PG_BIN` / `P04_PG_BIN` 指向的服务端工具自建临时集群，不使用现有数据库。内存运行、脚本模型通过、真实模型通过和数据库恢复通过分别记录。

## 7. 常见安装问题

| 现象 | 先检查什么 |
| --- | --- |
| 找不到 `rustc` / `cargo` / `rustup` | 重新打开终端，确认 Unix 的 `~/.cargo/bin` 或 Windows 的 `%USERPROFILE%\.cargo\bin` 在 PATH 中。 |
| PowerShell 提示无法加载 `check-environment.ps1`，因为在此系统上禁止运行脚本 | 按第 3 节的命令用 `-ExecutionPolicy Bypass -File` 运行，它只对这一次运行生效；不要为此长期放宽系统的执行策略。 |
| `linker cc not found` 或缺少 `link.exe` | 回到操作系统安装步骤，完成 C 工具链与链接器安装。 |
| 找不到 `fmt` 或 `clippy` 子命令 | 为实际使用的工具链安装 `rustfmt` 与 `clippy`，核对 `rustup show active-toolchain`。 |
| edition 2024 不受支持 | 核对是否选中了旧工具链，按本页命令准备 stable 后重跑自检。 |
| 工具链或依赖下载失败 | 检查网络、代理与证书；`--offline` 只使用本地已具备的工具和依赖。 |
| 提示找不到 `Cargo.toml` | 先 `cd tools-and-graph`，确认当前目录包含解压得到的 `Cargo.toml`。 |
| `failed to run custom build command for openssl-sys` | Debian / Ubuntu 安装 `pkg-config libssl-dev`，并核对系统链接器；其他平台按该平台原生 TLS 依赖的首条错误排查。 |
| `--locked` 提示锁文件缺失或需要更新 | 使用课程包原始 `Cargo.toml` 和 `Cargo.lock`；不要通过删锁文件来跳过复现要求。 |
| `--offline` 报缺少 crate 或 Git revision | 联网执行 `cargo fetch --locked`，再构建并离线重跑；同时确认工程固定工具链已安装。 |
| Git 依赖获取失败，但 `git` 命令可以正常访问上游 | 可尝试 `cargo --config net.git-fetch-with-cli=true fetch --locked`，让 Cargo 使用系统 Git 获取源码，再检查代理与证书配置。 |
| 第 34 章报告 `enforcer=unavailable`，或 bubblewrap 报 user namespace 不可用 | 安装 `bubblewrap`；Ubuntu 24.04 默认限制非特权 user namespace，可执行 `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`（重启后恢复）。 |
| 自检成功，但课程工程构建失败 | 单独检查课程固定工具链、依赖与 feature，保留第一条错误；两项验证分别处理。 |

::: warning 常见误区
基础自检只证明 Rust 小程序可以在当前机器上编译运行。Agent 的工具协议、ADK-Rust 各 crate 的集成、真实服务和数据库恢复需要在对应章节另行验证。进入正式工程后，以工程工具链为准，避免用全局 stable 覆盖课程固定版本。
:::

## 本章结论

现在应能完成两层验收：基础工具链可运行标准库程序；取好 ADK-Rust 源码后，章节工程可按锁文件离线编译并运行。之后再按章节引入真实模型和存储，每增加一层都保留自己的验证结果。

## 检查理解

1. 为什么已经装好 `rustc`，仍可能编译失败？

   <details><summary>参考答案</summary>

   编译可执行程序还需要系统链接器；部分第三方依赖也需要 C 编译工具。此外，工程可能指定其他工具链或依赖。先看失败命令和第一条错误，区分安装、版本与依赖问题。

   </details>

2. 自检使用 `--offline`，是否意味着第一次学习全程都不需要网络？

   <details><summary>参考答案</summary>

   自检程序没有第三方依赖，已安装的工具链可以完成它。首次安装 Rust、获取正式工程依赖，以及后续请求外部模型服务，都可能需要网络。课程的脚本模型实验强调运行时无需外部模型。

   </details>

3. 为什么章节工程旁边要放一份 ADK-Rust 源码，而不是从 crates.io 下载？

   <details><summary>参考答案</summary>

   ADK-Rust 3.0 还没有发布到 crates.io，各章用 `.cargo/config.toml` 的 path patch 指向固定提交的源码；锁文件不记录源码路径，所以放在旁边就能 `--locked` 编译。正式发布以后改用 crates.io 版本。

   </details>

4. 自检通过后，能否认为 Agent 循环已经验证通过？

   <details><summary>参考答案</summary>

   自检只执行 Cargo 生成的小程序。还要按第 4 节取 ADK-Rust 源码，编译并运行已迁移的章节工程（例如第 1 章），核对模型与工具的事件轨迹、请求记录和停止条件。

   </details>

## 参考资料

- [Rust 官方安装指引](https://www.rust-lang.org/tools/install)
- [The Rust Programming Language：Installation](https://doc.rust-lang.org/book/ch01-01-installation.html)
- [rustup：Components](https://rust-lang.github.io/rustup/concepts/components.html)
- [rustup：Toolchain overrides](https://rust-lang.github.io/rustup/overrides.html)
- [Cargo：cargo new](https://doc.rust-lang.org/cargo/commands/cargo-new.html) 与 [cargo run](https://doc.rust-lang.org/cargo/commands/cargo-run.html)
- [Cargo：声明 Git 依赖](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html#specifying-dependencies-from-git-repositories)、[cargo add](https://doc.rust-lang.org/cargo/commands/cargo-add.html) 与 [cargo fetch](https://doc.rust-lang.org/cargo/commands/cargo-fetch.html)
- [Cargo：cargo install](https://doc.rust-lang.org/cargo/commands/cargo-install.html)：用于安装可执行程序。
- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)

下一篇：[课程架构与框架分工](./architecture.md)，把运行环境放回模型、工具与状态的数据流中。
