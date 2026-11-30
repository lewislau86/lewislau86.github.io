---
title: "专题 2：外部操作的可靠性"
description: "助手替用户创建工单：ADK-Rust 3.0 的动作账本管“同一次调用”，应用的操作身份、Outbox、回执核对与对账管“同一件事”。每一步一个独立进程，在发送前、服务提交后、工具返回后退出，验证重发、对账、并发、发送次数与期限、键的保留期。"
pageClass: learn-agent-rust-course
prev:
  text: 专题 1 · PostgreSQL 检查点
  link: /learn-agent-rust/postgres-checkpoints
next:
  text: 专题 3 · 模型协议与质量评估
  link: /learn-agent-rust/model-evaluation
---

# 专题 2：外部操作的可靠性

[课程总览](./index.md) · [学习路径](./learning-path.md#p02) · [课程架构](./architecture.md)

::: tip 本章学习目标
- 沿一次创建工单的过程，指出外部提交、结果接收和本地记录之间的几个退出窗口。
- 分清框架的动作账本能管住什么（同一次调用不重复执行、恢复时如实回答），什么要靠应用自己的稳定业务身份。
- 运行重发、对账、并发、发送次数与期限、键过期的实验，决定什么时候能重发，什么时候必须停下交给人。

**前置：** [第 24 章：错误分类与恢复](./error-recovery.md)、[专题 1：PostgreSQL 检查点](./postgres-checkpoints.md)。

**实践方式：** 下载<a href="/learn-agent-rust/side-effect-reliability.zip" download>完整 side-effect-reliability.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；SQLite 随 sqlx 编译，不需要数据库服务或模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版的第 1–8 节是自己写的客户端控制器（标准库加 rusqlite，29 个场景），第 9 节在 `adk/` 子目录里另做了 ADK-Rust 动作账本的 6 个场景，可从 git 标签 `learn-agent-rust-v1` 取得。新版整章用 ADK-Rust 重写：创建工单是模型请求、`Runner` 执行的工具调用，会话与动作账本交给框架；操作身份、Outbox、回执核对、对账、发送次数与期限仍是应用代码，工单服务的去重与键的保留期仍是服务自己的合同。[对应表](#old-scenarios)列出了场景的变化。
:::

工作区助手发现超时配置有问题，准备替用户创建一张“审查 Rust 超时处理”的工单。工单服务已经把工单写进自己的数据库，回执还没回到助手，进程就没了。重启以后，助手只看到“这次调用没有结果”。

现在应该再创建一次吗？如果上次没提交，重发能补上；如果上次已经提交，重发可能多出第二张工单。只看本地的记录，分不出这两种情况。[专题 1](./postgres-checkpoints.md)已经看到，框架恢复时对这种调用只能回答 `outcome_unknown`。这一章接着往下走：怎样让“再发一次”变得安全，查不清楚时怎样停下。

<LearnAgentRustMap active="side-effect-reliability" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#side-effect-reliability)下载；解压后进入 `chapters/side-effect-reliability/`，或在代码库根目录运行 `python3 run.py run P02`。

<!-- experiment-library:end -->

::: info 本章实验状态
`Runner`、`LlmAgent`、`SqliteSessionService`、`SqliteActionLedger`、`InMemoryActionLedger`、`recover_unanswered_calls` 都是 ADK-Rust 的真实实现；每一步是一个独立进程，进程退出用 `std::process::exit` 真实发生，两个 SQLite 文件（Agent 的、工单服务的）真实读写。模型是按脚本回复的替身，工单服务是同一台机器上的另一个 SQLite 文件，不经过网络；时间是逻辑时刻。结论不覆盖网络分区、跨主机投递或第三方服务的真实合同。
:::

## 1. 先运行：十五个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd side-effect-reliability
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/p02-summary.txt

`exits` 是这个场景里非正常退出的子进程的退出码（81 发送前、82 服务提交后、76 工具返回后），`recovered` 是框架恢复时给没有结果的调用的回答，`tickets` 是服务里实际有几张工单，`applies` 是服务处理了几次创建请求（包括按键去重、直接返回旧回执的那些），`queries` 是对账查询了几次，`outbox` 是应用 Outbox 每一行的状态、发送次数和回执里的工单号。

两个持久化世界：

- **agent.sqlite**：会话事件和动作账本（框架的），加上应用自己的 Outbox 表。
- **provider.sqlite**：工单服务的数据库，工单、去重的键、调用记录。

两边各有各的事务，没有一个事务能同时覆盖它们。后面所有的窗口都来自这一点。

## 2. 两种身份：框架的调用键，应用的业务身份

工具声明为非幂等：框架不会自动重试它；配置了动作账本时，执行前后各记一笔，同一个幂等键最多执行一次。

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/main.rs#tool

工具拿什么当“操作身份”交给工单服务去重，有两种取法：

- **框架的幂等键**（`ctx.idempotency_key()`）：由应用、用户、会话、本次运行的 ID（invocation_id）、调用 ID 组成，标识的是“这一次调用”。
- **业务身份**：应用在用户确认要建工单时生成操作 ID（这里是 `review-42`），和意图一起保存在 Outbox 里；之后不管经历几次模型调用、几次运行、几次进程重启，都用它。

<<< @/public/learn-agent-rust/outputs/p02-call-key-retry.txt

`call-key-retry`：服务提交后进程退出（82），恢复得到 `outcome_unknown`；用户再说一次“请创建工单”，新的一轮运行里模型又请求创建。调用 ID 两次都是 `scripted_tc_0_0`，但运行 ID 变了，框架给出一个新的幂等键（轨迹里遮成了 `call-xxxxxxxx`，它每次实验都不同），服务也看到一个新的操作身份，于是建了第二张工单 T-2。账本没有错：它管的就是“同一次调用”，这是一次新调用。

`business-key-retry` 只改一处：工具用 Outbox 里的 `review-42`。同样的退出、同样的重发，服务按身份认出这是同一件事，返回原来的回执 T-1：`applies=2`（服务处理了两次请求，第二次按键认出、返回旧回执），`tickets=1`（只有一张工单）。

**去重依赖的身份必须跨重试稳定。** 这件事框架替不了你：它不知道“这次调用”和“上次那次”是不是用户的同一个意图。

## 3. 服务端：查键和建工单在一个事务里

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/provider.rs#provider-transaction

`BEGIN IMMEDIATE` 一开始就拿写锁，并发的同键请求排队：第二个进事务时，第一个已经把键、工单和回执一起提交了。`concurrent-provider` 让四个进程同时用同一个身份创建，四个都拿到 T-1，只有一张工单。如果改成“先查一次键不存在、再各自去建”，就会两个都建。（这两个服务端场景用 `step apply` 直接向服务发请求，不经过 Agent，模拟的是另一个客户端。）

同一身份换了内容（`provider-conflict`：标题改成“审查 Go 超时处理”），服务返回 `idempotency_conflict`，不建也不覆盖。摘要覆盖操作身份和标题；身份认证仍属于真实服务的授权层。

## 4. 应用端：意图、发送前的 unknown、回执

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/outbox.rs#prepare

意图在运行之前保存：操作身份、标题、摘要、发送期限。重复准备不刷新期限；同一身份换了标题就拒绝（`intent-conflict`，在本地就挡住，一次都没发）。

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/outbox.rs#before-send

发送之前，先把状态写成 `unknown`、次数加一，并且提交。次数和期限的检查与这次写入是同一条带条件的 `UPDATE`，看 `rows_affected` 是否为 1；两个进程同时发送，也不会一起越过上限。之后不管在哪里退出，重启都看到“结果不明”。它会把“其实还没发出去”的也算成不明（`before-send` 就是这样），这是有意的：把分不开的窗口合并成一个能统一处理的状态。

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/outbox.rs#ack

回执到手要核对：身份、标题、摘要都对得上才保存为 `acked`；这一轮结束后标成 `completed`，这是本地的检查点。对不上的回执不保存（测试 `a_receipt_for_another_title_is_not_saved`）。

## 5. 三个退出窗口，框架怎么答、应用怎么办

| 场景 | 退出的时刻 | 框架恢复时回答 | 应用的 Outbox | 接下来 |
| --- | --- | --- | --- | --- |
| `before-send` | `unknown` 已提交，请求没发（81） | `outcome_unknown` | `unknown` | 对账查不到；服务按键去重、还在期限内，主控决定用原身份重发 |
| `reconcile` | 服务已提交，回执没回来（82） | `outcome_unknown` | `unknown` | 对账查到 T-1，保存回执，不重发 |
| `after-tool` | 回执已核对保存，结果没写进会话（76） | `already_succeeded` | `acked` | 本地已有回执，直接完成，不查询 |

<<< @/public/learn-agent-rust/outputs/p02-reconcile.txt

框架的两个回答都**不执行工具**，而且如实：`outcome_unknown` 说“可能已经生效，再调用之前先核对”；`already_succeeded` 只带结果的摘要，不带工单号。`before-send` 和 `reconcile` 对框架来说是同一个样子，一个没发、一个已经建好，分开它们要去问服务：

<<< @/public/learn-agent-rust/code/side-effect-reliability/src/outbox.rs#reconcile

对账按操作身份查服务的业务记录（不是查键）：唯一且对得上，就保存回执、完成；查不到，或者查到多张，保持 `unknown`。

`memory-ledger` 和 `after-tool` 一样在工具返回后退出，但账本只在内存里，随进程消失，恢复只能回答 `outcome_unknown`。好在应用的 Outbox 是持久的，回执已经在里面，对账时直接完成。框架的账本和应用的 Outbox 记的是两件事：前者记“这次调用执行到哪了”，后者记“这件业务做到哪了”。

## 6. 什么时候能重发，什么时候必须停

| 场景 | 情况 | 结果 |
| --- | --- | --- |
| `before-send` | 查不到；服务按键去重，键还在保留期内 | 用原身份重发，`tickets=1` |
| `retry-budget` | 已经尝试 3 次（每次都在发送前退出，一次也没发出） | 第 4 次工具不发，返回工具错误 `retry_budget`，保持 `unknown` |
| `expired-client-stop` | 超过发送期限（第 150 时刻） | 工具不发，返回工具错误 `send_window_closed`；对账仍按业务记录查回 T-1 |
| `expired-key-unsafe` | 服务已经清掉了键（保留 100 个时刻），同一身份再发 | 服务当成新请求，`tickets=2` |
| `no-key-empty` | 服务不按键去重，查不到 | 保持 `unknown`，不自动重发 |
| `ambiguous` | 服务不按键去重，两次提交都丢了回执 | 查到两张：`ambiguous`，保持 `unknown` |

`expired-key-unsafe` 是反例：服务的键有保留期，过期以后“同一个身份”不再受保护。所以客户端的发送期限要短于服务的键保留期，过了期限就只对账、不重发。两个时钟的起点不同：发送期限从准备意图算起（100 个时刻），键的保留期从服务第一次处理这个键算起（同样 100 个时刻）；服务处理一定晚于准备，所以客户端的期限总是先到。真实服务的保留期要以对方文档为准，并留出时钟误差的余量。

`no-key-empty` 值得先猜：实验作者知道请求根本没发出去，恢复流程却仍然不重发。恢复者只看得到持久化的 `unknown` 和一次空查询；在真实网络里，旧请求可能还在路上，一次空查询不能证明它永远不会到达。没有服务端的去重保证，空查询就不足以授权重发，要交给人。

注意，本章里“查不到之后重发还是停下”是主控（也就是恢复流程）按表格做的决定，代码没有替它强制：`before-send` 里是主控在对账后再跑一次 `run`，`no-key-empty` 里主控不跑。工具里强制的只有次数和期限。真实系统里这个决定要写进恢复流程本身，按服务有没有去重、键是否在保留期内来分支。

`retry-budget` 还有一个细节：没发出去时工具返回的是**错误**，不是 `Ok({"sent": false})`。工具声明为非幂等，返回 `Ok` 会被账本记成“已成功”，以后恢复时框架就会回答 `already_succeeded`；返回错误，账本记的是失败。错误用“拒绝”类别（`Conflict`），所以模型看得到原因。即使这样，脚本模型照样说“工单已提交”。模型的话不是证据，工单有没有建，要看服务和 Outbox。

![左边是两个持久化世界：agent.sqlite 里有框架的会话事件和动作账本、应用的 Outbox，provider.sqlite 里是工单服务的工单、键和调用记录，两边没有一个事务能同时覆盖；右边是重发的判断：框架的幂等键每轮运行都变，重发建了第二张工单，业务身份跨重试稳定，服务认出同一件事；对账查到唯一结果就完成，查不到且服务按键去重、在期限内才重发，键过期、服务不去重、查到多张都要停下。](/learn-agent-rust/figures/p02-two-worlds.svg)

左边是两个持久化世界，右边是重发的判断；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- p02-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `normal` | `exits=[] recovered=- tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]` |
| `call-key-retry` | `exits=[82] recovered=outcome_unknown tickets=2 applies=2 queries=0 outbox=[]` |
| `business-key-retry` | `exits=[82] recovered=outcome_unknown tickets=1 applies=2 queries=0 outbox=[completed:2:T-1]` |
| `reconcile` | `exits=[82] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:1:T-1]` |
| `before-send` | `exits=[81] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:2:T-1]` |
| `after-tool` | `exits=[76] recovered=already_succeeded tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]` |
| `memory-ledger` | `exits=[76] recovered=outcome_unknown tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]` |
| `intent-conflict` | `exits=[] recovered=- tickets=0 applies=0 queries=0 outbox=[pending:0:-]` |
| `provider-conflict` | `exits=[] recovered=- tickets=1 applies=2 queries=0 outbox=[]` |
| `concurrent-provider` | `exits=[] recovered=- tickets=1 applies=4 queries=0 outbox=[]` |
| `retry-budget` | `exits=[81,81,81] recovered=outcome_unknown tickets=0 applies=0 queries=0 outbox=[unknown:3:-]` |
| `expired-key-unsafe` | `exits=[] recovered=- tickets=2 applies=2 queries=0 outbox=[]` |
| `expired-client-stop` | `exits=[82] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:1:T-1]` |
| `no-key-empty` | `exits=[81] recovered=outcome_unknown tickets=0 applies=0 queries=1 outbox=[unknown:1:-]` |
| `ambiguous` | `exits=[82,82] recovered=outcome_unknown tickets=2 applies=2 queries=1 outbox=[unknown:2:-]` |

<!-- p02-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版 | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal` | `normal` | 创建工单是模型请求、`Runner` 执行的工具调用。 |
| `naive-retry`，第 9 节 `retry-call-key` | `call-key-retry` | 框架的幂等键每轮运行都变。 |
| `response-lost-replay`，第 9 节 `retry-business-key` | `business-key-retry` | 业务身份放在 Outbox 里，不再从标题算。 |
| `response-lost-reconcile`、`provider-rollback`、`response-received-local-lost`，第 9 节 `crash-in-tool` | `reconcile` | 先由 `recover_unanswered_calls` 回答，再由应用对账。 |
| `exit-before-send` | `before-send` | — |
| `ack-without-checkpoint`、`checkpoint-rollback`、`checkpoint-committed`，第 9 节 `crash-after-tool` | `after-tool` | 回执已在 Outbox，对账时直接完成。 |
| 第 9 节 `memory-ledger` | `memory-ledger` | — |
| `outbox-rollback`、`prepare-committed`、`corrupt-intent` | （无） | 本地事务的原子性由 SQLite 保证，本章不再从中间切开。 |
| `intent-conflict`、`provider-conflict`、`concurrent-provider` | 同名场景 | — |
| `new-operation-id`、`tenant-scope` | （无） | 新身份就是新意图；租户作用域本章不再演示。 |
| `retry-budget`、`expired-key-unsafe`、`expired-client-stop` | 同名场景 | 发送次数与期限在工具里检查。 |
| `expired-reconcile` | `expired-client-stop` | 合并：期满不发，对账查回。 |
| `no-key-reconcile` | （无） | 服务不去重、对账查到唯一一张，与 `reconcile` 相同。 |
| `no-key-empty`、`ambiguous-reconcile` | `no-key-empty`、`ambiguous` | — |
| `incomplete-query`、`query-unavailable` | （无） | 查询失败时保持 `unknown`，与查不到同样处理；本章不再注入。 |
| `receipt-mismatch` | 单元测试 | 对不上的回执不保存。 |
| `clock-regression` | （无） | 逻辑时刻由主控给出，不再演示时钟回退。 |
| 29 个场景 + 第 9 节 6 个 | 15 个场景、3 项测试 | 整章一个工程。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 15 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-capstone-adk.py --lesson P02
python3 scripts/generate-learn-agent-rust-figures.py --lesson P02
python3 scripts/verify-agent-capstone-adk.py --lesson P02 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 非幂等工具不自动重试；配置账本时同一幂等键最多执行一次。 | 如实声明 `ToolEffect`；选持久的账本，所有进程读同一份。 |
| `recover_unanswered_calls`：按账本如实回答 `already_succeeded` / `already_failed` / `outcome_unknown`，不执行工具。 | 重启后先调用它；看到 `outcome_unknown` 去对账；需要工单号时自己查回。 |
| 每次调用一个幂等键。 | 跨运行、跨重启稳定的业务身份，和意图一起保存。 |
| （无） | Outbox：发送前写 `unknown`、回执核对、本地检查点、发送次数与期限、对账。 |
| （无，这是服务的合同） | 服务在一个事务里查键、建工单、存回执；同键不同内容拒绝；键的保留期。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的动作账本与恢复，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 工具的副作用声明 | [`adk-core/src/tool.rs` · `ToolEffect`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/tool.rs#L668-L677) | 没有声明的工具按 `NonIdempotent` 对待：只执行一次，不自动重试 |
| 每次调用的幂等键 | [`adk-agent/src/llm_agent.rs` · `idempotency_key`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/llm_agent.rs#L2358-L2369) | 普通调用为应用 / 用户 / 会话 / 本次运行 / 调用 ID，换一轮运行就是新键（`call-key-retry` 出现第二张工单的原因）；等待批准后恢复的调用沿用第一次的键 |
| 动作账本的接口 | [`adk-core/src/action_ledger.rs` · `ActionLedger`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/action_ledger.rs#L245-L268) | 调用前记开始、调用后记结果；恢复时按键查询 |
| SQLite 上的账本 | [`adk-session/src/sqlite_action_ledger.rs` · `SqliteActionLedger`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/sqlite_action_ledger.rs#L31-L33) | 本章把它和会话放在同一个 SQLite 文件；`InMemoryActionLedger` 进程退出即丢 |
| 恢复没有结果的调用 | [`adk-runner/src/runner.rs` · `Runner::recover_unanswered_calls`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-runner/src/runner.rs#L2423-L2425) | 按账本回答 `already_succeeded` / `already_failed` / `outcome_unknown`，不执行任何工具 |
| 结果未知时交给模型的答案 | [`adk-core/src/action_ledger.rs` · `outcome_unknown_response`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/action_ledger.rs#L51-L53) | 提醒“可能已经生效，再调用前先核对”；判断用 `is_outcome_unknown` |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为动作账本能拦住重复的工单。** 它只管同一次调用；新一轮运行里的调用是新键。
- **用新的操作身份重试同一个意图。** 这会绕过服务的去重；标题相同也不能替代业务身份。
- **以为 Outbox 加本地事务就够了。** 本地事务管不到服务；服务提交后回执丢了，恢复时仍会再投递，要靠服务去重或对账。
- **键过期以后照常重发。** 保留期之外不再有去重的保证；发送期限要短于它。
- **一次空查询就重发。** 旧请求可能还在路上；没有服务端去重，空查询不能授权重发。
- **相信模型说“已提交”。** 看服务和 Outbox。
:::

<!-- transfer-thinking:start -->

## 迁移思考：业务身份比重试次数稳定

同一业务意图重试时生成新 operation_id，会绕过幂等吗？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

会。服务按身份去重，新身份就是新意图：本章的 `call-key-retry` 用框架每轮都变的幂等键，第二次运行建了第二张工单；`business-key-retry` 用 Outbox 里保存的同一个身份，服务认出同一件事。检查唯一约束针对的身份是否跨重试稳定，且相同身份携带不同内容时明确拒绝。

可靠性依赖双方共享的业务合同；客户端少重试几次无法替代服务端去重。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

放进 ADK-Rust 以后，框架的动作账本接手了“同一次调用”：非幂等工具只执行一次，进程退出后恢复时如实回答，不重复执行。“同一件事”仍归应用和服务：在运行之前保存意图和稳定的操作身份，发送前写下 `unknown`，回执核对后才算完成；结果不明时先对账，只有服务按键去重、还在期限内才用原身份重发，证据不足就保持 `unknown` 交给人。

## 检查理解

1. `call-key-retry` 和 `business-key-retry` 的退出与重发完全一样，为什么一个建了两张工单？

   <details><summary>参考答案</summary>

   前者用框架的幂等键当操作身份，它包含本次运行的 ID，新一轮运行就是新键，服务当成新请求；后者用 Outbox 里保存的 `review-42`，服务认出同一个身份，返回原来的回执。

   </details>

2. `before-send` 和 `reconcile` 恢复时框架都回答 `outcome_unknown`，应用怎样分开它们？

   <details><summary>参考答案</summary>

   按操作身份去服务查业务记录：`reconcile` 查到 T-1，保存回执完成；`before-send` 查不到，服务支持按键去重、还在发送期限内，才用原身份重发。

   </details>

3. `memory-ledger` 里框架回答 `outcome_unknown`，为什么最后没有查询就完成了？

   <details><summary>参考答案</summary>

   工具返回之前已经把核对过的回执保存进了持久的 Outbox；内存账本丢了，Outbox 没丢。对账时发现本地已有回执，直接完成。

   </details>

4. 键过期以后为什么不能用原身份重发？

   <details><summary>参考答案</summary>

   服务只在保留期内记得这个身份。`expired-key-unsafe` 里同一身份在第 151 时刻再发，服务建了第二张工单。客户端的发送期限要短于键的保留期，过期就只对账。

   </details>

5. `no-key-empty` 明明没发出去，为什么不重发？

   <details><summary>参考答案</summary>

   恢复者只看得到 `unknown` 和一次空查询，不知道请求有没有发出；真实网络里旧请求可能还在路上。服务不按键去重时，重发可能造成重复，所以停下交给人。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：`ToolEffect`、`ActionLedger`、`SqliteActionLedger`、`Runner::recover_unanswered_calls`；[持久运行与动作账本](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/docs/official_docs/core/durable-runtime.md)。
- [AWS Builders' Library：Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)：客户请求身份、同意图重试与迟到请求。
- [Transactional Outbox 模式](https://microservices.io/patterns/data/transactional-outbox.html)：本地事务保存消息意图与重复投递问题。
- [Stripe 幂等请求文档](https://docs.stripe.com/api/idempotent_requests)：真实服务的键、参数和保留期示例；具体接口以服务文档为准。
- [SQLite：事务](https://www.sqlite.org/lang_transaction.html)（`BEGIN IMMEDIATE`）与[原子提交](https://www.sqlite.org/atomiccommit.html)。

下一专题是[模型协议与质量评估](./model-evaluation.md)，分别验证协议完成与业务任务完成。
