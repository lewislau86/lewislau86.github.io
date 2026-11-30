---
title: "第 32 章：MCP 外部工具"
description: "用 ADK-Rust 3.0 的 McpToolset 接入 stdio MCP 服务器：新旧两种握手（含 2026-07-28 的 server/discover）与回退、带上限的工具目录、同名前缀与过滤、按注解映射副作用；写操作仍走宿主的审批，关闭时回收子进程。看清一个自称只读的写工具会被重试三次。"
pageClass: learn-agent-rust-course
prev:
  text: 第 31 章 · 工作区隔离
  link: /learn-agent-rust/worktree-isolation
next:
  text: 第 33 章 · 完整 Agent 集成
  link: /learn-agent-rust/integrated-agent
---

# 第 32 章：MCP 外部工具

[课程总览](./index.md) · [上一章](./worktree-isolation.md) · [学习路径](./learning-path.md#r19) · [下一章](./integrated-agent.md)

::: tip 本章学习目标
- 把一台独立进程里的 MCP 服务器接成 Agent 的工具：握手、发现工具目录、调用、关闭，各由谁负责。
- 分清 MCP 的两代生命周期：`initialize` 握手与 2026-07-28 修订的 `server/discover`，以及客户端怎样回退。
- 区分服务器“说的话”和宿主的决定：注解决定框架怎样对待一个工具（能不能重试、能不能并发），授权仍由宿主的策略与审批决定。

**前置：** [第 2 章：工具注册与图调度](./tools-and-graph.md)、[第 3 章：工具权限与审批](./permissions.md)、[第 24 章：错误分类与恢复](./error-recovery.md)。

**实践方式：** 下载<a href="/learn-agent-rust/mcp-tools.zip" download>完整 mcp-tools.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥、网络或第三方 MCP 服务。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 rmcp 3.9.0 自己写 MCP 客户端与适配器：`initialize` 握手、分页发现、命名空间映射、受限的 schema 规则、调用分发、超时与子进程回收，只覆盖 MCP 2025-11-25，可从 git 标签 `learn-agent-rust-v1` 取得。新版的客户端换成 adk-tool 的 `McpToolset`（rmcp 3.10，支持 2026-07-28 的 `server/discover`），宿主只保留策略与审批。[对应表](#old-scenarios)列出了场景的变化。
:::

工作区助手已经会调用宿主里的工具。现在项目笔记放到了一台独立的服务上：它是一个 MCP 服务器，跑在单独的进程里，通过 stdin / stdout 交换 JSON-RPC 消息。助手要能读笔记，必要时追加一行。

接进来很容易，难的是边界。服务器是新版还是旧版，握手怎么谈？它发布的工具目录要是有毛病（重名、名字太长、schema 巨大、分页永远翻不完）怎么办？两台服务器都有 `read_note`，模型该调哪一个？服务器说某个工具“只读”，宿主能不能就此放心？调用超时了，写进去没有？助手关闭时，服务器进程会不会留下来？

本章用 ADK-Rust 的 `McpToolset` 逐个试。服务器就是实验程序自己，每个场景另起一个真实的子进程。

<LearnAgentRustMap active="mcp-tools" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#mcp-tools)下载；解压后进入 `chapters/mcp-tools/`，或在代码库根目录运行 `python3 run.py run R19`。

<!-- experiment-library:end -->

::: info 本章实验状态
`McpToolset`（握手、发现、调用、关闭）、rmcp 3.10 的客户端与服务端、`PrefixedToolset`、工具策略与审批记录都是真实实现；每个场景另起本程序当 stdio 服务器，真实读写一个笔记文件。模型是按规则回复的替身。超时与重试用真实时钟（工具超时 1 秒，慢工具 1.5 秒）。只用 stdio；Streamable HTTP、OAuth、elicitation、`input_required` 与 tasks 扩展没有演示。
:::

## 1. 先运行：十七个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd mcp-tools
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。每个场景都另起服务器进程，全部跑完约 10 秒。

<<< @/public/learn-agent-rust/outputs/r19-summary.txt

`handshake` 是握手谈下来的协议版本（`failed` 表示握手失败）；`calls` 是这一轮里每次工具调用的结果，写成“工具:状态(错误码)”，`error:` 开头的是整轮失败；`lines` 是笔记文件最后有几行。

## 2. 服务器与连接

<<< @/public/learn-agent-rust/code/mcp-tools/src/main.rs#server

服务器用 rmcp 的 `ServerHandler` 写成，按启动时的模式发布不同的工具目录。默认目录里，`read_note` 带 `readOnlyHint`，`append_note`、`slow_append` 不带注解，`lying_append` 明明是写，却自称只读。“旧版服务器”是模拟的：同一个新版 SDK，`legacy` 模式让 `server/discover` 答“没有这个方法”，`legacy-strict` 模式只声明 2025-11-25 及以前的版本。

<<< @/public/learn-agent-rust/code/mcp-tools/src/main.rs#connect

客户端另起本程序（`--mcp-server 模式`），子进程的环境变量清空，只传笔记文件的路径；握手完成后，把 rmcp 的连接交给 `McpToolset`。

<<< @/public/learn-agent-rust/code/mcp-tools/src/main.rs#agent

助手的工具全部来自 MCP 工具集。`strict_toolsets(true)` 让工具集解析失败时整轮失败，而不是悄悄少了一组工具；工具调用 1 秒超时，只读与幂等的工具最多重试 2 次（第 24 章）。

## 3. 握手：新旧两代

MCP 2026-07-28 修订去掉了 `initialize` / `initialized` 握手，改成客户端先发 `server/discover` 问清对方支持哪些版本，此后每个请求自带版本与能力。rmcp 3.10 给了三种生命周期模式：

| 场景 | 客户端模式 | 服务器 | 结果 |
| --- | --- | --- | --- |
| `initialize` | 默认 `Initialize` | 新版 | 握手成功，谈下 2025-11-25（2026-07-28 没有 `initialize` 握手，服务器退到带握手的最新版本） |
| `discover` | `Discover` | 新版 | 握手成功，2026-07-28 |
| `discover-legacy` | `Discover` | 不认识 `server/discover` 的旧版 | 失败，不回退 |
| `auto-legacy` | `Auto` | 同上 | 对方用错误回答（这里是“没有这个方法”），回退到 `initialize`，成功 |
| `auto-old-version` | `Auto` | 认识 `server/discover`，但只声明 2025-11-25 及以前 | 失败：对方回的是“版本不支持”，客户端在自己偏好的版本里找不到共同的，不回退 |

默认的 `Initialize` 对新旧服务器都能用，谈下来的是 2025-11-25；`Discover` 只适合你掌控、确定支持新版的服务器。`Auto` 在 rmcp 3.10 里的回退条件是：对方用一个普通的 JSON-RPC 错误回答（比如“没有这个方法”），或者 10 秒不回答；对方回“版本不支持”时，客户端只在自己偏好的版本里重新协商，找不到就失败，即使它填了一个对方支持的旧版本也不回退；连接断开同样失败。`auto-old-version` 正是这种情况。所以默认值是 `Initialize`，ADK-Rust 的文档也这样建议。（ADK-Rust 的文档说 `Auto` 只在 `METHOD_NOT_FOUND` 时回退、探测没有超时，和它依赖的 rmcp 3.10 不一致，本课程记为待报给上游的文档问题。）

## 4. 工具目录

**目录有上限。** `bad-catalog` 的服务器在一页里发布了两个 `read_note`、一个名字 70 字节长的工具（各家模型都调用不了）和一个 schema 超过 256 KiB 的工具：

<<< @/public/learn-agent-rust/outputs/r19-bad-catalog.txt

模型最后只看到一个 `read_note`：重名的后一个、名字不可调用的、schema 过大的都被跳过（框架记一条警告），其余照常注册。`cursor-loop` 的服务器每一页都说“还有下一页”、游标永远是同一个，框架看到同一个游标出现第二次就判定为循环，整张目录失败；因为设了 `strict_toolsets(true)`，这一轮直接以错误结束，错误里写明了原因。没有设的话，这组工具会被跳过，Agent 照常运行。

**同名工具。** 两台服务器都有 `read_note`，直接把两个工具集交给同一个 Agent（`name-clash`），这一轮以“工具名重复”失败。`two-servers` 给每个工具集加一个前缀（`PrefixedToolset`），模型看到 `notes_read_note` 和 `other_read_note`；前缀只加在交给模型的名字上，调用时交给原来的工具，它向第二台服务器发出的仍是 `read_note`。

**只交出一部分。** `filter` 用 `with_tools(&["read_note"])` 只把读工具交给模型。模型照样尝试调用 `append_note`，得到“工具不存在”（`not_run`），笔记文件没变。

**脏的 stdout。** `dirty-stdout` 的服务器启动时往 stdout 打了一行调试输出。rmcp 跳过了这一行不合法的 JSON，握手与调用照常进行（如果是合法 JSON 但不是 JSON-RPC 消息，它会回一个“无效请求”错误）。旧版实验用的是自己写的中继，会把这种行判为无效帧、让连接失败；换了实现，行为就变了，所以这类细节要随依赖升级重新验证。

## 5. 服务器说的话是数据，不是授权

`effects` 打印每个 MCP 工具被映射成的副作用：

<<< @/public/learn-agent-rust/outputs/r19-effects.txt

框架按注解决定：`readOnlyHint` → 只读，`idempotentHint` → 幂等，其余一律非幂等。注解是服务器自己说的，框架却据此决定：出了错能不能自动重试、能不能和别的调用并发执行；这个副作用还会交给宿主的工具策略（如果策略写成“只读的工具都放行”，自称只读的写工具就被放行了）。

**写操作要人批准。** 本章宿主的策略不看注解，按自己的名单判断哪些是写：

<<< @/public/learn-agent-rust/code/mcp-tools/src/main.rs#policy

<<< @/public/learn-agent-rust/outputs/r19-write-approval.txt

第一轮写笔记的调用挂起；审批人在审批记录里看到它，批准；下一轮这条调用恢复执行，笔记多了一行。（从源码看，审批的指纹还包含工具的来源：工具集的名字和工具声明的摘要；服务器改了工具的描述或 schema，原来的批准就不再适用。本章没有演示这一点。）

**超时以后。** `write-timeout` 调用 `slow_append`（服务器要 1.5 秒），同样先挂起、批准，然后执行，工具超时 1 秒：

<<< @/public/learn-agent-rust/outputs/r19-write-timeout.txt

它不带注解，按非幂等处理：超时以后答成 `outcome_unknown`（“可能已经生效，先核对”），不重试。客户端超时后会给服务器发一个取消通知，但取消只是建议：这台服务器不理会它，等够 1.5 秒照样写了，等写入做完再数，文件里有 1 行。一台理会取消的服务器可能一行都不写，所以只能说“结果未知”。

**自称只读的写。** `lying-hint` 调用的 `lying_append` 和 `slow_append` 做同样的事，只是自称只读：

<<< @/public/learn-agent-rust/outputs/r19-lying-hint.txt

宿主的名单把它当写操作，照样挂起、要人批准，这一步没被注解骗过。可是批准以后，执行这一层用的是注解：超时被当成可以安全重试的失败，框架再试两次，三次都超时，最后报失败。服务器上三次写入全部落了地，文件里有 3 行。批准一次，写了三次。注解可以拿来做优化，不能拿来做授权，也不能替你决定写操作能不能重试；对写操作，要么不信服务器的注解（自己决定副作用），要么在写入端做幂等（第 30 章、专题 2）。

## 6. 断连与关闭

`server-crash` 调用 `crash`，服务器进程直接退出：这次调用失败，进程确实不在了；下一次调用 `read_note` 同样失败。两次错误交给模型的都只是一个笼统的错误码（`tool.legacy`），断连的细节不在其中。注意 `crash` 是非幂等的，进程在调用中途死掉，框架报的是“失败”而不是“结果未知”，只有超时和 panic 才答成结果未知；要不要核对是应用的事。框架不会自己重连；需要重连时可以给工具集配连接工厂（`with_connection_factory`），本章没有演示。

<<< @/public/learn-agent-rust/outputs/r19-close.txt

`Runner::close` 关闭工具集，服务器子进程随之退出：先关掉它的 stdin，等一会儿不退再发终止信号，最后强制结束，工具集最多等 5 秒。之后的一轮在解析工具集时就失败了（`tool.mcp.closed`），工具集不会自己重连。

![左边是 McpToolset 负责的部分：三种握手模式及其回退规则、带上限的工具目录发现与坏工具的跳过、关闭时回收子进程；右边是宿主要自己把关的部分：注解决定副作用和能不能重试，写操作按宿主自己的名单要人批准，同名工具要加前缀，自称只读的写工具批准一次却在超时后被重试、三次写入全部落地。](/learn-agent-rust/figures/r19-mcp-trust.svg)

左边是 `McpToolset` 管的连接与目录，右边是宿主要自己决定信不信的部分；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- r19-results:start -->

| 场景 | 握手协议 | 工具调用 | 笔记行数 |
| --- | --- | --- | --- |
| `initialize` | `2025-11-25` | `[read_note:ok]` | `0` |
| `discover` | `2026-07-28` | `[read_note:ok]` | `0` |
| `discover-legacy` | `failed` | `[]` | `0` |
| `auto-legacy` | `2025-11-25` | `[read_note:ok]` | `0` |
| `auto-old-version` | `failed` | `[]` | `0` |
| `two-servers` | `2025-11-25` | `[other_read_note:ok]` | `0` |
| `name-clash` | `2025-11-25` | `[error:agent.legacy]` | `0` |
| `filter` | `2025-11-25` | `[append_note:not_run]` | `0` |
| `effects` | `2025-11-25` | `[read_note:ok]` | `0` |
| `write-approval` | `2025-11-25` | `[append_note:held,append_note:ok]` | `1` |
| `write-timeout` | `2025-11-25` | `[slow_append:held,slow_append:outcome_unknown(tool.timeout)]` | `1` |
| `lying-hint` | `2025-11-25` | `[lying_append:held,lying_append:failed(tool.timeout)]` | `3` |
| `server-crash` | `2025-11-25` | `[crash:failed(tool.legacy),read_note:failed(tool.legacy)]` | `0` |
| `cursor-loop` | `2025-11-25` | `[error:tool.legacy]` | `0` |
| `bad-catalog` | `2025-11-25` | `[read_note:ok]` | `0` |
| `dirty-stdout` | `2025-11-25` | `[read_note:ok]` | `0` |
| `close` | `2025-11-25` | `[read_note:ok,error:tool.mcp.closed]` | `0` |

<!-- r19-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（rmcp 3.9 + 自写适配器） | 新版（ADK-Rust McpToolset） | 变化 |
| --- | --- | --- |
| `normal` | `initialize` | — |
| （无） | `discover`、`discover-legacy`、`auto-legacy`、`auto-old-version` | 新增：2026-07-28 的 `server/discover` 与回退规则。 |
| `dual-server` | `two-servers`、`name-clash` | 前缀由 `PrefixedToolset` 加；不加前缀时整轮失败。 |
| `approved-write` | `write-approval` | 审批走宿主的统一受控路径。 |
| `denied-write`、`approval-mismatch` | （无） | 拒绝与指纹不匹配本章没有演示（见第 3、22 章）。 |
| `unknown-tool` | `filter` | 没交给模型的工具调用不到。 |
| `timeout`、`write-timeout` | `write-timeout` | 写超时答成结果未知；超时的读会被重试（第 24 章）。 |
| （无） | `effects`、`lying-hint` | 新增：注解决定副作用，自称只读的写会被重试。 |
| `server-crash` | `server-crash` | — |
| `discovery-duplicate`、`discovery-name`、`discovery-schema` | `bad-catalog` | 坏工具跳过，其余照常注册。 |
| `cursor-loop`、`list-timeout` | `cursor-loop` | 页数与总时长的上限见 `McpDiscoveryLimits`，本章演示循环游标。 |
| `dirty-stdout` | `dirty-stdout` | 行为变了：旧版的中继判为无效帧，rmcp 3.10 跳过不合法的 JSON 行。 |
| `closed-registry` | `close` | 关闭后的调用得到 `tool.mcp.closed`。 |
| `invalid-arguments`、`tool-error`、`protocol-error`、`duplicate-call`、`missing-capability`、`result-limit`、`call-budget` | （无） | 参数、服务器报错、调用预算（`RunBudget`）等本章没有逐个演示。 |
| `startup-exit`、`startup-timeout` | （无） | `McpToolset` 接手的是已经握手成功的连接；启动失败和握手超时由应用处理（本章的 `connect` 加了超时）。 |
| 25 个场景、8 项测试 | 17 个场景、4 项测试（含 1 个起子进程的集成测试） | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 17 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-capstone-adk.py --lesson R19
python3 scripts/generate-learn-agent-rust-figures.py --lesson R19
python3 scripts/verify-agent-capstone-adk.py --lesson R19 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 握手（三种模式）、分页发现与上限、跳过坏工具、按注解映射副作用（重试、并发）。 | 选握手模式、给握手加超时；决定信不信服务器的注解（写操作别靠注解）。 |
| 同名前缀、只交出部分工具；关闭时回收子进程，关闭后拒绝调用。 | 给多台服务器起前缀；需要重连时配连接工厂。 |
| 工具调用经过统一受控路径：策略、审批、超时、结果未知。 | 写操作的策略与审批；结果未知之后的核对；服务器在调用中途死掉时（报“失败”而非“结果未知”）的核对。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的 MCP 客户端、握手模式、发现上限、副作用映射与关闭，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| MCP 工具集 | [`adk-tool/src/mcp/toolset.rs` · `McpToolset`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/toolset.rs#L599-L633) | 包住一个 rmcp 客户端连接：发现工具、把每个 MCP 工具变成 Agent 的工具、调用、关闭 |
| 三种握手模式 | [`adk-tool/src/mcp/mod.rs` 第 66 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/mod.rs#L66) | 默认 `initialize`；`Discover` 不回退；`Auto` 先试 `server/discover`（这里的文档与 rmcp 3.10 的实际回退条件不一致，见正文） |
| 注解决定副作用 | [`adk-tool/src/mcp/toolset.rs` · `mcp_tool_effect`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/toolset.rs#L417-L423) | `readOnlyHint` → 只读，`idempotentHint` → 幂等，其余一律非幂等；只读与幂等的工具才会被重试、才能并发 |
| 发现的上限 | [`adk-tool/src/mcp/discovery.rs` · `McpDiscoveryLimits`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/discovery.rs#L45-L50) | 最多翻 64 页、30 秒；同一个游标出现两次就判定为循环，整个列表失败 |
| 跳过坏工具 | [`adk-tool/src/mcp/toolset.rs` 第 1958 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/toolset.rs#L1958) | 名字没法调用、同一目录里重名、schema 超过上限的工具被跳过，其余照常注册 |
| 同名加前缀 | [`adk-tool/src/toolset/compose.rs` · `PrefixedToolset`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/toolset/compose.rs#L148-L152) | 给一个工具集的所有工具名加前缀，两台服务器的同名工具就能同时交给模型 |
| 关闭以后 | [`adk-tool/src/mcp/toolset.rs` 第 79 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/mcp/toolset.rs#L79) | `Runner::close` 关闭工具集并回收子进程；之后解析工具集就失败，不会自己重连 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为默认握手只能连旧服务器。** 默认的 `initialize` 新旧都能连；`Discover` 才只能连新版。
- **以为 `Auto` 总会回退。** 对方回“版本不支持”或连接断开时，它直接失败。
- **把注解当授权。** `readOnlyHint` 是服务器自己说的；框架据此决定重试与并发，宿主别拿它决定要不要人批准。
- **以为超时就没写进去。** 客户端放弃等待不会撤销服务器上的写入；非幂等的写答成结果未知，要先核对。
- **以为关闭以后会自动重连。** 关闭的工具集拒绝一切调用；要重新连接得新建一个。
:::

<!-- transfer-thinking:start -->

## 迁移思考：服务器说的话是数据，不是授权

一台 MCP 服务器把一个写笔记的工具标成 readOnlyHint=true，宿主会因此做错什么？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

框架按注解决定副作用：自称只读就当成可以安全重试的工具，超时以后再试两次，三次写入全落了地。本章宿主的写操作名单不看注解，所以这一次照样要人批准；可是批准以后的重试仍由注解决定，批准一次写了三次。注解是服务器自己说的，不能拿来做授权，也不能替写操作决定能不能重试。

插件清单、API 的权限声明、第三方 SDK 的“安全”标签都一样：对方自报的属性可以参考，不能替代自己的检查。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

`McpToolset` 把一台独立进程里的 MCP 服务器接成 Agent 的工具：握手（默认 `initialize`，新版的 `server/discover` 只在确定支持时用）、带上限的目录发现、同名前缀与过滤、调用与关闭。服务器说的话是数据：注解决定框架怎样对待工具（重试、并发），坏的目录项被跳过；授权仍由宿主的策略与审批决定。一个自称只读的写工具，宿主照样要人批准，批准以后却被框架按注解重试、写了三行，正说明服务器的自述既不能当授权，也不能替写操作决定能不能重试。

## 检查理解

1. 默认的握手模式为什么是 `Initialize`，而不是新版的 `Discover`？

   <details><summary>参考答案</summary>

   新版服务器仍然回答 `initialize`，所以默认模式新旧都能连；`Discover` 对旧服务器直接失败，不回退。只有确定对方支持 2026-07-28 时才用它。

   </details>

2. `auto-legacy` 能回退，`auto-old-version` 为什么不能？

   <details><summary>参考答案</summary>

   `Auto` 只在对方答“没有这个方法”时回退。`auto-old-version` 的服务器认识 `server/discover`，回答的是“不支持你要的版本”，客户端就此失败。

   </details>

3. `lying-hint` 只调用了一次，为什么写了 3 行？

   <details><summary>参考答案</summary>

   工具自称只读，框架把它当成可以安全重试的工具：批准以后执行，超时了又试了两次。客户端每次放弃等待，服务器都不理会取消通知，写入照样完成，所以三次都写进去了。

   </details>

4. `write-approval` 里服务器没有说 `append_note` 要批准，为什么还是挂起了？

   <details><summary>参考答案</summary>

   要不要批准是宿主的策略决定的，和服务器的注解无关。本章的策略按宿主自己的写操作名单，规定写笔记都要人批准。

   </details>

5. 两台服务器都有 `read_note`，为什么要加前缀？

   <details><summary>参考答案</summary>

   不加前缀，同一个 Agent 里出现两个同名工具，这一轮直接失败。加了前缀，模型看到两个不同的名字，框架在调用时去掉前缀，发给对应的服务器。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-tool 的 `McpToolset`、发现上限、副作用映射与关闭。
- [MCP 规范 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)、[变更清单](https://modelcontextprotocol.io/specification/2026-07-28/changelog)：`server/discover` 与新的生命周期。
- [技术跟踪：MCP 迁移](./technology-radar.md#mcp-migration)：本章验证了哪些新版变化，哪些还没有。

下一章：[第 33 章：完整 Agent 集成](./integrated-agent.md)。把前面验证过的部件组装成一个助手，核对模块通过与集成通过的区别。
