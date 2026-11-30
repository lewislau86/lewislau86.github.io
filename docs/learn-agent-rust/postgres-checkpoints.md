---
title: "专题 1：PostgreSQL 检查点"
description: "把会话事件、动作账本、运行队列和图检查点放进同一个 PostgreSQL：用 ADK-Rust 3.0 自带的存储和独立进程，验证换进程续跑、工具前后与工具中途退出、数据库在一轮中途停掉、并发恢复与并发认领，以及 immediate stop 之后的恢复。"
pageClass: learn-agent-rust-course
prev:
  text: 第 33 章 · 完整 Agent 集成
  link: /learn-agent-rust/integrated-agent
next:
  text: 专题 2 · 外部操作的可靠性
  link: /learn-agent-rust/side-effect-reliability
---

# 专题 1：PostgreSQL 检查点

[课程总览](./index.md) · [学习路径](./learning-path.md#p01) · [课程架构](./architecture.md)

::: tip 本章学习目标
- 说清一次 Agent 运行里，框架在哪几个时刻把什么写进数据库，新进程能从中重建什么。
- 区分“工具没开始”“工具做了一半”“工具做完、结果没保存”三个退出窗口，知道恢复时框架怎样回答、为什么前两个分不开。
- 用版本冲突、`SKIP LOCKED` 和咨询锁理解多个进程同时恢复、同时认领、同时建表时谁赢。

**前置：** [第 6 章：图暂停、检查点与恢复](./graph-pause-resume.md)、[第 25 章：持久化任务系统](./task-system.md)。

**实践方式：** 下载<a href="/learn-agent-rust/postgres-checkpoints.zip" download>完整 postgres-checkpoints.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码，并准备 PostgreSQL 的服务端工具（`initdb`、`pg_ctl`、`postgres`，任意较新的主版本）。实验自己建临时集群，不需要常驻数据库，也不需要模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用同步的 postgres 驱动自己设计快照表：消息、阶段、工具游标、预算和保存身份放在一份 JSON 里，用行锁加修订号防止旧写入，25 个场景由 Python 驱动，可从 git 标签 `learn-agent-rust-v1` 取得。新版不再自己设计快照：会话事件、动作账本、运行队列、租约和图检查点都用 ADK-Rust 自带的 PostgreSQL 实现，共用一个连接池；应用只决定什么时候恢复、恢复以后怎样对账。[对应表](#old-scenarios)列出了场景的变化。
:::

助手已经读完 README，正准备在 `audit.log` 里记一行“已交付”，进程却没了。重新启动以后，它应该再读一遍 README，再记一遍交付，还是先停下来核对？

要回答这个问题，先得知道进程消失之前，数据库里到底留下了什么。这一章把一个小 Agent 的全部运行状态放进 PostgreSQL，然后在各个时刻让进程退出、让数据库停掉，看新进程能读回什么、框架怎样处理没有结果的调用。

<LearnAgentRustMap active="postgres-checkpoints" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#postgres-checkpoints)下载；解压后进入 `chapters/postgres-checkpoints/`，或在代码库根目录运行 `python3 run.py run P01`。

<!-- experiment-library:end -->

::: info 本章实验状态
`PostgresSessionService`、`PostgresActionLedger`、`PostgresRunStore`、`PostgresLeaseStore`、`PostgresCheckpointer`、`Runner::recover_unanswered_calls` 都是 ADK-Rust 的真实实现，跑在真实的 PostgreSQL 上；每一步是一个独立的操作系统进程，进程退出、`pg_ctl stop -m immediate` 与重启都真实发生。模型是按脚本回复的替身。没有做物理断电、磁盘损坏、主从切换或远程网络故障实验。
:::

## 1. 先运行：十一个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码，再指定 PostgreSQL 服务端工具所在的目录：

```sh
cd postgres-checkpoints
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
export P01_PG_BIN=/opt/homebrew/opt/postgresql@18/bin    # macOS Homebrew；Debian / Ubuntu 一般是 /usr/lib/postgresql/<版本>/bin
cargo run --locked
```

程序在临时目录里 `initdb` 一个新集群，只监听 `127.0.0.1` 的一个空闲端口，每个场景建一个新数据库，跑完停掉集群并删除目录。不要以 root 运行（`initdb` 会拒绝）。编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/p01-summary.txt

每个场景里的每一步都是本程序的一个子进程（`step …`），进程之间只共享这个数据库和一个练习目录。下文逐个解释这些字段。

所有存储共用一个连接池，各自的 `migrate()` 建自己的表：

<<< @/public/learn-agent-rust/code/postgres-checkpoints/src/stores.rs#stores

`migrate-race` 让四个进程对一个全新的数据库同时调用它，四个都成功：每个 `migrate()` 都先取 PostgreSQL 的咨询锁，同一时刻只有一个在建表，其余等到锁以后发现表已经是最新的。多个实例同时启动时，不需要另外安排“谁先建表”。

## 2. 一轮对话，数据库里留下了什么

Agent 有两个工具：`read_file` 读练习目录里的文件，声明为只读；`append_audit` 往 `audit.log` 追加一行，没有声明副作用，框架按非幂等对待，执行前后在动作账本里记录。脚本模型先读 README，再记交付，最后回答：

<<< @/public/learn-agent-rust/code/postgres-checkpoints/src/main.rs#agent

<<< @/public/learn-agent-rust/outputs/p01-turn-resume.txt

第一轮之后会话里有 6 个事件：用户消息、读文件的调用、它的结果、记交付的调用、它的结果、最后的回答。每个事件一产生就写进数据库，不等这一轮结束。第二轮由**另一个进程**运行：它从数据库读回这 6 个事件，交给模型的请求里带着上一轮的 2 个工具结果，于是模型不用重读文件就能回答。（这里的模型是脚本：请求里已经有工具结果，它就直接回答。真实模型同样看得到这些结果，但会不会再读一次由它自己决定。）

所以“恢复”在这里不是把旧进程的内存搬回来，而是新进程按事件重建对话。只要事件在，下一轮就能接着说；反过来，没写进数据库的东西（比如工具在内存里算了一半的中间结果），新进程看不到。

## 3. 在工具前、工具里、工具后退出

把 `append_audit` 周围的三个时刻各注入一次进程退出：

<<< @/public/learn-agent-rust/outputs/p01-crash-in-tool.txt

| 场景 | 退出的时刻 | 会话里 | 动作账本 | audit.log | 恢复时框架的回答 |
| --- | --- | --- | --- | --- | --- |
| `crash-before-tool` | 工具开始之前（退出码 74） | 有调用、没有结果 | 没有这一行 | 0 行 | `outcome_unknown` |
| `crash-in-tool` | 工具写完文件、还没返回（75） | 有调用、没有结果 | 已开始、没有结果 | 1 行 | `outcome_unknown` |
| `crash-after-tool` | 工具返回、账本记下结果，结果还没写进会话（76） | 有调用、没有结果 | 已完成（带摘要） | 1 行 | `already_succeeded` |

三种情况会话里都是同一个样子：一个调用，没有结果。新进程不会接着把这一轮跑完；应用先调用 `recover_unanswered_calls`，框架按动作账本给每个没有结果的调用补一个回答，**不执行任何工具**：

- 账本里有完成记录：`already_succeeded`，只带结果的摘要（digest），不带结果本身。
- 账本里记的是失败：`already_failed`（本章没有演示）。
- 账本里只有“开始”，或者什么都没有：`outcome_unknown`，“可能已经生效，再调用之前先核对”。

`crash-before-tool` 在账本里什么也没留下，`crash-in-tool` 留下一条“已开始、没有结果”；两者账本不同，但框架对“没有结果”一律回答 `outcome_unknown`。而且即使有“已开始”，也说明不了工具做到了哪一步：这里一个什么都没做，一个已经把文件写了。要分开它们，只能去问外部效果本身（这里是数一数 `audit.log` 的行数）。这正是[专题 2](./side-effect-reliability.md)的题目：给外部操作一个业务身份，恢复时去对方那里查。

补上回答以后会话里不再有悬空的调用，下一轮可以照常开始；模型看到 `outcome_unknown`，要不要再调用、调用前怎样核对，由应用的提示词和工具设计决定。

### 数据库在一轮中途停掉

<<< @/public/learn-agent-rust/outputs/p01-restart-mid-turn.txt

`restart-mid-turn` 让 `append_audit` 写完文件后停住，这时主控把数据库立即停掉，再让工具返回。框架要把结果写进会话，连不上数据库，这一轮以错误结束（退出码 3）。数据库重启以后，会话停在“有调用、没有结果”，账本里没有完成记录（工具返回后框架记账本完成也连不上数据库，这个错误只写进日志），恢复得到 `outcome_unknown`；文件里已经有那一行。和进程退出是同一个窗口：外部效果和数据库提交不在一个事务里，任何一边都可能先发生。

连接池设了 2 秒的获取超时（`acquire_timeout`）；不设时默认等 30 秒，进程要卡很久才报错。

## 4. 图检查点：恢复、并发恢复与版本

图的部分沿用[第 6 章](./graph-pause-resume.md)的审批流程（draft → approve 暂停等人 → render），检查点换成 `PostgresCheckpointer`：

<<< @/public/learn-agent-rust/code/postgres-checkpoints/src/main.rs#graph

`graph-resume` 由一个进程跑到暂停，另一个进程按暂停 ID 回答，跑完 render；数据库里一共 4 个检查点。

**两个进程同时恢复同一个暂停。** `graph-conflict` 让两个进程都读到同一个检查点、都带着回答进入 approve，再放行：

<<< @/public/learn-agent-rust/outputs/p01-graph-conflict.txt

一个跑完，另一个保存 approve 这一步时被拒（`checkpoint_conflict`），render 只运行了一次。`PostgresCheckpointer` 的保存是一条带条件的 `INSERT`：同一线程已经有相同或更高的版本就不插入，`(thread_id, version)` 上的唯一约束再兜底，所以两个写者在任何隔离级别下都不会交错写入。输掉的一方要重新读最新的检查点，再决定下一步。

注意被拒的那一方在 approve 节点里已经运行过一次。节点在保存之前运行，冲突是在保存时才发现的；如果节点本身有外部效果，冲突并不能撤销它。

**换了一版图。** `graph-version` 用改名后的第二版图恢复第一版留下的检查点。框架不检查“保存检查点的图”和“恢复它的图”是不是同一版（第 6 章演示过不检查时会发生什么），所以宿主在每次保存时把版本写进状态里的 `graph_version` 通道（这是宿主自己的约定，不是框架字段），恢复前先读它，不一致就不运行任何节点。代码里的 `strict_resume` 是另一件事：回答只能按暂停 ID 给出，按节点名或已经回答过的 ID 给出的回答在任何节点运行之前被拒（`ResumeRejected`），它不检查图的版本：


<<< @/public/learn-agent-rust/code/postgres-checkpoints/src/main.rs#steps

## 5. 三个工作者认领一个任务

`claim-race` 往 `PostgresRunStore` 的队列里放一个任务，三个进程同时认领：

<<< @/public/learn-agent-rust/outputs/p01-claim-race.txt

恰好一个拿到。认领用 `FOR UPDATE … SKIP LOCKED`：一个事务锁住这一行，其他事务跳过它，看到的是“没有可认领的任务”，而不是排队等锁。认领以后的心跳、租约过期与接管、纪元检查，见[第 25 章](./task-system.md)与[第 30 章](./autonomous-workers.md)。那里用的是 SQLite 版本，接口相同，并发方式不同：SQLite 没有 `SKIP LOCKED`，认领用 `BEGIN IMMEDIATE` 写事务，几个认领者排队一个一个进去，结果同样是只有一个拿到。

## 6. 数据库进程退出以后

<<< @/public/learn-agent-rust/code/postgres-checkpoints/src/cluster.rs#cluster

`db-restart` 先跑完一轮对话、让图停在暂停，然后对数据库 `pg_ctl stop -m immediate`：服务进程不做检查点就退出，重启时按 WAL（预写日志）恢复。重启前后会话都是 6 个事件，图的暂停照常回答、跑完。已经提交的事务都在。

临时集群保持 fsync、`full_page_writes` 与 `synchronous_commit` 的默认值（开）。要注意 immediate stop 只是让服务进程不做检查点就退出，操作系统还在，已经交给内核的写入不会丢；它验证的是 WAL 恢复，不验证 fsync 是否真的落盘。断电或内核崩溃要在虚拟机或专门的故障注入环境里测。关掉 `synchronous_commit` 时，最近提交的事务在崩溃后可能丢失；持久化的承诺最终取决于数据库与存储的配置，见 [PostgreSQL 的异步提交说明](https://www.postgresql.org/docs/current/wal-async-commit.html)。

## 7. 上游的一致性测试

ADK-Rust 给动作账本、租约、运行队列、图检查点这几类持久化存储写了一套一致性测试（conformance suite），会话服务不在其中。测试每次打开存储都用新的句柄；本章的接法让每个句柄各开一个新连接池，就像重启后的进程或另一个进程，检查记录能否跨重启留下、两个句柄会不会重复认领或重复执行。本章用宏把其中四套接到临时集群上：

<<< @/public/learn-agent-rust/code/postgres-checkpoints/tests/conformance.rs

```sh
P01_PG_BIN=… cargo run --locked -- with-cluster cargo test --locked -- --ignored
```

动作账本、租约、运行队列、图检查点一共 37 项，全部通过。它们证明的是“这台数据库上的这些存储满足 ADK-Rust 的接口合同”；应用自己的恢复流程是否正确，仍然要靠前面那些场景。

![左边是一次 Agent 运行写进 PostgreSQL 的东西：每个事件一产生就写进会话，非幂等工具执行前后写进动作账本，图每一步写一个检查点；右边是几个退出与并发窗口：工具前和工具中退出都只留下没有结果的调用，恢复时回答 outcome_unknown，工具后退出账本已有完成记录，回答 already_succeeded；两个进程同时恢复同一个暂停，保存时一个被拒；三个工作者认领一个任务，只有一个拿到；immediate stop 之后，已提交的事件和检查点都在。](/learn-agent-rust/figures/p01-state-and-windows.svg)

左边是写进数据库的东西，右边是几个退出与并发窗口；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- p01-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `migrate-race` | `processes=4 migrated=4 session_schema=3` |
| `turn-resume` | `events=6->8 second_turn_saw_results=2 audit_lines=1` |
| `crash-in-tool` | `exit=75 unanswered=[append_audit] recovered=outcome_unknown then_unanswered=[] audit_lines=1` |
| `crash-before-tool` | `exit=74 unanswered=[append_audit] recovered=outcome_unknown then_unanswered=[] audit_lines=0` |
| `crash-after-tool` | `exit=76 unanswered=[append_audit] recovered=already_succeeded then_unanswered=[] audit_lines=1` |
| `restart-mid-turn` | `turn_exit=3 unanswered=[append_audit] recovered=outcome_unknown audit_lines=1` |
| `graph-resume` | `status=completed outcome=approved render_runs=1 checkpoints=4` |
| `graph-conflict` | `completed=1 conflict=1 render_runs=1` |
| `graph-version` | `status=refused reason=graph_version render_runs=0` |
| `claim-race` | `workers=3 claimed=1` |
| `db-restart` | `events_before=6 events_after=6 graph=completed` |

<!-- p01-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（自己设计快照） | 新版（ADK-Rust 的存储） | 变化 |
| --- | --- | --- |
| `normal`、`tool-granularity`、`resume-next-tool` | `turn-resume` | 每个事件一产生就写进会话；新进程按事件重建对话。 |
| `batch-granularity`、`batch-first-tool-window` | （无） | 保存粒度由框架决定（每个事件一次），本章不再对比。 |
| `external-effect-window`、`tool-result-window` | `crash-in-tool`、`crash-after-tool` | 旧版进入应用自己的 reconcile 状态；新版由 `recover_unanswered_calls` 按账本回答。 |
| `model-reply-window` | `crash-before-tool` | 工具没开始，账本里没有这一行，也得到 `outcome_unknown`。 |
| `tool-failure` | （无） | 工具返回错误时账本记失败，恢复会回答 `already_failed`；本章没有演示。 |
| `save-failure`、`server-crash-uncommitted` | `restart-mid-turn` | 数据库在一轮中途停掉，结果写不进会话。 |
| `revision-conflict`、`race-three`、`lock-and-reader` | `graph-conflict`、`claim-race` | 并发写由检查点的版本与唯一约束、队列的 `SKIP LOCKED` 处理。 |
| `exit-before-commit`、`exit-after-commit`、`save-identity` | （无） | 保存事务在框架内部，本章不再从外面切开它；提交后丢失确认的重试见专题 2。 |
| `database-restart` | `db-restart` | — |
| `workflow-version` | `graph-version` | 版本仍由宿主检查。 |
| `format-version`、`corrupt-state`、`invalid-budget`、`message-pairing`、`duplicate-session`、`missing-session` | （无） | 快照格式与校验归框架；损坏的检查点见第 6 章。 |
| （无） | `migrate-race`，37 项一致性测试 | 新增：并发建表；上游的存储合同。 |
| 25 个场景，Python 驱动 | 11 个场景、3 项单元测试、37 项一致性测试 | 主控就是本程序自己。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、单元测试和离线构建，再对着临时集群跑 37 项一致性测试；摘要和 11 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。它只记录 PostgreSQL 的版本，不要求某个主版本。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
export P01_PG_BIN=…                                  # PostgreSQL 服务端工具所在目录
python3 scripts/verify-agent-capstone-adk.py --lesson P01
python3 scripts/generate-learn-agent-rust-figures.py --lesson P01
python3 scripts/verify-agent-capstone-adk.py --lesson P01 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 会话事件、动作账本、运行队列、租约、图检查点的 PostgreSQL 实现；并发安全的 `migrate()`。 | 选数据库与持久化配置；连接池的超时。 |
| 每个事件一产生就写进会话；新进程按事件重建对话。 | 什么时候恢复；恢复之前确认原来的进程已经停下。 |
| `recover_unanswered_calls`：按账本给没有结果的调用补回答，不执行工具。 | `outcome_unknown` 之后怎样核对外部效果（专题 2）。 |
| 检查点保存的版本检查；队列认领的 `SKIP LOCKED`。 | 冲突以后重新读、重新决定；检查图版本。 |
| 一致性测试套件。 | 应用自己的恢复流程测试。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的 PostgreSQL 存储与恢复，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 会话事件 | [`adk-session/src/postgres.rs` · `PostgresSessionService`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/postgres.rs#L34-L36) | 会话与事件的表；`migrate()` 先取会话级咨询锁，几个进程同时建表也安全 |
| 动作账本 | [`adk-session/src/postgres_action_ledger.rs` · `PostgresActionLedger`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/postgres_action_ledger.rs#L34-L36) | 非幂等工具调用的开始与结果，按调用的幂等键记录 |
| 补上没有结果的调用 | [`adk-runner/src/runner.rs` · `recovered_call_response`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-runner/src/runner.rs#L192-L214) | 有完成记录回答 already_succeeded（只带摘要），失败回答 already_failed，其余一律 outcome_unknown |
| 检查点的保存 | [`adk-graph/src/checkpointers/postgres.rs` · `PostgresCheckpointer`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-graph/src/checkpointers/postgres.rs#L47-L49) | 一条带条件的 INSERT：同一线程已有相同或更高版本就不插入，唯一约束兜底 |
| 队列认领 | [`adk-session/src/run_store.rs` 第 864 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/run_store.rs#L864) | 锁住被认领的那一行，别的事务跳过它，不排队等锁 |
| 一致性测试 | [`adk-core/src/conformance/mod.rs` 第 437 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/conformance/mod.rs#L437) | 每次打开都是新连接池，检查记录跨重启留下、两个句柄不会重复认领 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为恢复会把这一轮接着跑完。** 新进程只读回事件；没有结果的调用要先由应用调用 `recover_unanswered_calls` 补上回答。
- **以为 `outcome_unknown` 说明工具没跑。** 工具前退出和工具中退出得到同一个回答。
- **以为 `already_succeeded` 带回了结果。** 它只带结果的摘要。
- **以为检查点冲突能撤销已经运行的节点。** 冲突在保存时才发现。
- **以为一致性测试通过就够了。** 它测的是存储的合同，不是应用的恢复流程。
:::

<!-- transfer-thinking:start -->

## 迁移思考：检查点是可重建的承诺

消息保存了但工具游标没保存，下次从哪里执行？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

在本章的框架里，“游标”就是会话事件本身：一个调用有没有结果，决定下一步是补回答还是继续对话。所以要先写重启算法：新进程读回事件，找出没有结果的调用，按账本回答，再继续。只保存聊天文本、不保存调用与结果的配对和账本，就分不清哪一步做过。

为恢复设计状态时，先写重启算法，再判断保存的信息是否充分。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

把运行状态放进 PostgreSQL 以后，框架在每个事件产生时写会话，在非幂等工具前后写账本，在图的每一步写检查点；新进程按这些记录重建对话，按账本回答没有结果的调用，不重复执行工具。退出发生在工具前还是工具中，账本里的痕迹不同，框架的回答却一样，都是 `outcome_unknown`；要知道外部效果有没有发生，只能去查它本身。并发写由检查点的版本、队列的 `SKIP LOCKED` 和建表的咨询锁处理；已提交的事务在 immediate stop 之后仍在。

## 检查理解

1. `turn-resume` 的第二轮在新进程里，模型为什么不用重读 README？

   <details><summary>参考答案</summary>

   第一轮的 6 个事件都在数据库里，新进程读回后交给模型的请求带着上一轮的 2 个工具结果。

   </details>

2. `crash-before-tool` 和 `crash-in-tool` 一个没写文件、一个写了，为什么恢复时得到同一个回答？

   <details><summary>参考答案</summary>

   两者在会话里都是“有调用、没有结果”，账本里都没有完成记录（一个没有这一行，一个只有“已开始”）。框架看不到外部效果，只能回答 `outcome_unknown`；要分开它们，得去查 `audit.log` 或外部服务本身。

   </details>

3. `crash-after-tool` 得到 `already_succeeded`，新进程能拿到工具的原始结果吗？

   <details><summary>参考答案</summary>

   不能。账本只记了结果的摘要；回答里是摘要和“没有再次执行”的说明。需要原始结果，要由工具或外部服务自己保存、可查询。

   </details>

4. `graph-conflict` 里输掉的进程运行过 approve 节点吗？

   <details><summary>参考答案</summary>

   运行过。两个进程都读到同一个检查点、都运行了 approve，保存时才有一个因为版本冲突被拒。节点的外部效果不会因为保存失败而撤销。

   </details>

5. 为什么 immediate stop 之后会话事件一个不少？

   <details><summary>参考答案</summary>

   每个事件在写入时已经提交；PostgreSQL 重启时按 WAL 恢复所有已提交的事务。immediate stop 时操作系统还在，所以这个场景不考验 fsync；断电时“提交了就在”还要求同步提交和 fsync 保持打开、存储如实报告落盘。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-session 的 PostgreSQL 存储、adk-graph 的 `PostgresCheckpointer`、adk-runner 的 `recover_unanswered_calls`、adk-core 的一致性测试。
- [PostgreSQL：显式锁](https://www.postgresql.org/docs/current/explicit-locking.html)（行锁、`SKIP LOCKED`、咨询锁）、[服务器关闭](https://www.postgresql.org/docs/current/server-shutdown.html)、[异步提交](https://www.postgresql.org/docs/current/wal-async-commit.html)。
- [第 6 章：图暂停、检查点与恢复](./graph-pause-resume.md)：同一个审批流程的 SQLite 版本。

接下来阅读[专题 2：外部操作的可靠性](./side-effect-reliability.md)，处理本章留下的问题：`outcome_unknown` 之后，怎样去外部服务那里查清楚。
