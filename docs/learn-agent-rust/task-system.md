---
title: "第 25 章：持久化任务系统"
description: "把业务任务板和 ADK-Rust 3.0 的持久化运行队列分开：任务板管依赖，运行队列管幂等入队、同一资源一次一个、重试、取消和崩溃后的接管；每条命令一个进程，验证进程退出以后还能接着做。"
pageClass: learn-agent-rust-course
prev:
  text: 第 24 章 · 错误分类与恢复
  link: /learn-agent-rust/error-recovery
next:
  text: 第 26 章 · 后台任务
  link: /learn-agent-rust/background-tasks
---

# 第 25 章：持久化任务系统

[课程总览](./index.md) · [上一章](./error-recovery.md) · [学习路径](./learning-path.md#r12) · [下一章](./background-tasks.md)

::: tip 本章学习目标
- 分清三样东西：业务任务（要做的事和它们的依赖）、durable run（一次可以被认领执行的运行）、图节点（一次运行内部的步骤）。
- 用 ADK-Rust 的运行队列 `DurableRunStore` 承载运行：幂等入队、同一资源一次一个、可重试的失败、取消、认领与租约。
- 验证进程退出以后的恢复：入队已提交而任务板没保存、认领以后进程退出、旧的工作者醒来再写结果。

**前置：** [第 8 章：可见的任务清单](./todo-planning.md)、[第 24 章：错误分类与恢复](./error-recovery.md)。

**实践方式：** 下载<a href="/learn-agent-rust/task-system.zip" download>完整 task-system.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥，SQLite 随工程编译（需要 C 编译工具）。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 serde 自己写任务板文件：稳定 ID、依赖校验、状态迁移、整板修订号、文件锁、写临时文件再改名、损坏文件的拒绝，并用暂停与杀进程验证保存边界，可从 git 标签 `learn-agent-rust-v1` 取得。新版把“能不能开始、谁在做、做到第几次”交给 ADK-Rust 的 `SqliteRunStore`，任务板只保留依赖这一层业务规则。[对应表](#old-scenarios)列出了场景的变化。
:::

工作区助手要做两件事：先扫描代码库（scan），再根据扫描结果写升级报告（report）。第 8 章的清单能把它们列出来，但终端一关，进度就没了。第二天重新打开，从哪里继续？

把清单存成文件是第一步。接下来的问题更难：同一个任务被提交了两次，会不会做两遍？两个任务都要改同一个代码库，能不能同时做？做到一半进程退出了，这个任务算谁的？过了很久那个进程又醒过来，它写回的结果还算不算数？

这一章把状态分成两层：**业务任务板**记录要做什么、谁依赖谁；**运行队列**记录每一次可以开始的运行、它的状态、尝试次数和租约。依赖是业务规则，归应用；“同一件事不做两遍、同一时刻只有一个执行者”是运行队列的职责，交给 ADK-Rust。

<LearnAgentRustMap active="task-system" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#task-system)下载；解压后进入 `chapters/task-system/`，或在代码库根目录运行 `python3 run.py run R12`。

<!-- experiment-library:end -->

::: info 本章实验状态
`SqliteRunStore` 的入队、认领、租约、结束、取消与纪元检查都是 ADK-Rust 的真实实现，数据在临时目录的 SQLite 文件里。任务板是本章应用自己的 JSON 文件。时间由命令行注入（`--at 秒`，一个 `ManualClock`），所以租约是否过期、退避是否到期在任何机器上都一样。任务体只是写一个文件；把运行交给 Agent 执行是[第 26 章](./background-tasks.md)的内容。
:::

## 1. 先运行：十四个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd task-system
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/r12-summary.txt

`board` 是任务板上每个任务的业务状态（`pending` 未入队、`queued` 已入队、`done` / `failed` / `cancelled` 已结束；`[]` 表示没有任务板：`duplicate-submit` 直接提交、不建任务板，`cycle` 的任务板在初始化时被拒绝），`runs` 是运行队列里每个任务的运行，按任务名排列，写成“状态@尝试次数”，`outputs` 是实际写出的产物文件数，`late_finish` 是崩溃前的工作者醒来后用旧纪元结束运行的结果。

## 2. 两层状态

| | 业务任务板（应用） | 运行队列（`SqliteRunStore`） |
| --- | --- | --- |
| 记录什么 | 任务 ID、依赖、业务状态 | 每次运行的输入、状态、尝试次数、租约、纪元、结果 |
| 谁来检查 | 应用：依赖必须存在、不能有环 | 框架：幂等键、并发键、租约、纪元 |
| 本章存在哪里 | `tasks.json`，写临时文件再改名 | `runs.db`（SQLite） |

还有第三样东西不要混进来：工具调用 ID（第 2 章）标识模型发出的一次工具调用，和任务 ID、运行 ID 都不是一回事。

<<< @/public/learn-agent-rust/code/task-system/src/main.rs#board

任务板只管业务：`cycle` 里 a 依赖 b、b 依赖 a，任务板在初始化时就拒绝（`cycle:a+b`），运行队列一个运行都没有。运行队列不知道任务之间的依赖，它只看到一个个运行。

任务板文件本身的保护在本章很简单：写临时文件再改名，没有文件锁，也没有修订号比对。两个推进同时进行会丢掉一次更新，但任务板的大部分内容都能从运行队列重新同步出来；文件损坏时读取直接报错退出，不会当成一个空任务板。旧版对这一层做了完整的锁、修订号和杀进程验证，需要时可以参考。

每个可以开始的任务对应一个运行：

<<< @/public/learn-agent-rust/code/task-system/src/main.rs#store

幂等键是 `task:{任务 ID}`；同一个代码库的任务共用并发键 `repo:demo`；最多尝试 2 次。`target`（`task_worker`）是执行它的 Agent 的名字，本章由命令自己执行，第 26 章交给后台工作者。

## 3. 推进：先同步，再入队

<<< @/public/learn-agent-rust/code/task-system/src/main.rs#advance

`advance` 每次先读运行队列，把已经结束的运行同步回任务板，再给依赖都完成的任务入队。`chain` 里 report 依赖 scan：第一次推进只入队 scan，scan 完成以后的推进才入队 report。任务板上的 `queued` 只表示“已入队”，`done` 要等运行真的完成。

**入队以后、存任务板以前进程退出（`advance-crash`）。** 运行已经提交进队列，任务板还停在 `pending`。下一次推进先从队列同步，任务板变成 `queued`，不会再入队一次。任务板丢了一次保存，从运行队列恢复了过来。

**同一件事提交两次（`duplicate-submit`）。** 比如同一个 webhook 被投递了两次，两次都直接入队 scan：第一次新建运行，第二次返回已有的运行（`existing(queued)`），队列里只有一个运行。`redo-after-done` 更进一步：scan 已经完成，再提交一次，入队返回 `existing(completed)`，不会重做。

幂等键在运行被清理（`prune`）之前一直有效。要“重新做一次”，得用新的键，这是一个明确的业务决定，而不是重试。

## 4. 同一个代码库，一次一个

scan 和 lint 都要改同一个代码库，用同一个并发键。冲突时怎么办由 `OnConflict` 决定：

| 场景 | 策略 | 结果 |
| --- | --- | --- |
| `same-repo-enqueue` | `Enqueue`（默认） | 两个都入队，按入队顺序一个一个来：scan 在运行时，lint 认领不到 |
| `same-repo-reject` | `Reject` | lint 入队被拒（`rejected`），任务板上仍是 `pending` |
| `same-repo-interrupt` | `Interrupt` | lint 入队时取消排在前面、还没开始的 scan，lint 排上队 |

`Interrupt` 对已经在运行的旧运行只是“请求取消”，要等它的下一次心跳看到。它适合“新请求取代旧请求”的场景，比如用户改了主意、同一个对话里发了新消息；本场景把它用在两个互不相干的任务上，正好看到代价：scan 被永久取消，它的幂等键也指向一个已取消的运行。`Reject` 适合“同一时刻只能有一个，后来的请稍后再试”。

## 5. 认领、失败与取消

<<< @/public/learn-agent-rust/code/task-system/src/main.rs#work

工作者 `claim` 一个运行，得到一个纪元（epoch）和 30 秒的租约，执行任务体，再用这个纪元 `finish`：

- **`retry`**：第一次尝试失败、标为可重试，10 秒后才能再认领。第 5 秒去认领，认领不到；第 10 秒认领到第 2 次尝试，成功。
- **`attempts-exhausted`**：两次都失败，用完 `max_attempts`，运行以 `failed@2` 结束。`max_attempts` 也把接管算在内：`recovery-exhausted` 里两次认领都没做完，第三次去认领时，运行直接以 “attempts exhausted: the lease of attempt 2 of 2 expired” 失败。
- **`fatal`**：失败标为不可重试，第一次就以 `failed@1` 结束。
- **`cancel-queued`**：还在排队时请求取消，运行直接变成 `cancelled`，之后认领不到。

退避的等待时间由结束运行的人给出；ADK-Rust 另有 `RetryBackoff`，按尝试次数算带抖动的指数退避，调用方传入服务端的 `Retry-After` 时至少等够它，但不超过上限（默认 10 分钟）。

## 6. 进程在半路退出

<<< @/public/learn-agent-rust/outputs/r12-crash-recovery.txt

`crash-recovery` 的工作者认领 scan 后没有结束就“退出”了。运行留在 `running`，租约 30 秒：

1. 第 10 秒另一个工作者来认领，认领不到。租约没到期，框架不知道原来的工作者是不是还在做。
2. 租约在第 30 秒到期，第 31 秒新的工作者认领到第 2 次尝试、纪元 2，开始做。
3. 第 40 秒，新的工作者还没做完，原来的工作者醒过来，用纪元 1 结束运行，被拒绝：`run_store.stale_epoch`。之后纪元 2 正常完成。

第 3 步是关键：如果旧工作者的写入还算数，同一个运行就会有两个结果。每次认领纪元加一，所有写入都带纪元，旧纪元一律拒绝，这样“谁有资格写运行记录”就由运行队列说了算。这个机制叫栅栏（fencing），[第 30 章](./autonomous-workers.md)会用多个真实的工作者进程再验证一遍。

栅栏只保护运行记录，不保护任务体已经做出的事。原来的工作者在退出前也许已经写了一半文件、发了一封邮件，接管以后任务体会再做一次。所以任务体本身要能安全地重做（幂等），或者先核对再做，这就是第 24 章“结果未知”和[专题 2](./side-effect-reliability.md) 的问题。

场景里的“退出”发生在同一个进程里。验证脚本另外用独立进程逐条运行 `disk` 子命令，其中两条在指定位置调用 `process::exit(9)` 退出（不是被杀，但同样没有机会收尾）：一条在入队以后、存任务板以前，一条在认领以后、结束以前：

<<< @/public/learn-agent-rust/outputs/r12-disk.txt

每条命令都是新进程，状态只在临时目录的 `tasks.json` 和 `runs.db` 里。两次退出以后，scan 在租约过期后被重新认领（第 2 次尝试），report 随后入队、完成。

![左边是业务任务板：任务、依赖与环检查，推进时先从运行队列同步再入队；右边是运行队列：幂等键、并发键、认领与租约、可重试失败、取消，以及租约过期后的接管与旧纪元被拒。](/learn-agent-rust/figures/r12-two-layers.svg)

左边是应用的任务板，右边是框架的运行队列；底部是本章场景的实际结果。

### 全部场景的实际结果

<!-- r12-results:start -->

| 场景 | 任务板 | 运行（状态@尝试） | 产物文件 | 旧纪元结束 |
| --- | --- | --- | --- | --- |
| `chain` | `[scan:done,report:done]` | `[report:completed@1,scan:completed@1]` | `2` | — |
| `advance-crash` | `[scan:queued]` | `[scan:queued@0]` | `0` | — |
| `duplicate-submit` | `[]` | `[scan:queued@0]` | `0` | — |
| `cycle` | `[]` | `[]` | `0` | — |
| `same-repo-enqueue` | `[scan:queued,lint:queued]` | `[lint:queued@0,scan:running@1]` | `0` | — |
| `same-repo-reject` | `[scan:queued,lint:pending]` | `[scan:queued@0]` | `0` | — |
| `same-repo-interrupt` | `[scan:cancelled,lint:queued]` | `[lint:queued@0,scan:cancelled@0]` | `0` | — |
| `retry` | `[scan:done]` | `[scan:completed@2]` | `1` | — |
| `attempts-exhausted` | `[scan:failed]` | `[scan:failed@2]` | `0` | — |
| `fatal` | `[scan:failed]` | `[scan:failed@1]` | `0` | — |
| `cancel-queued` | `[scan:cancelled]` | `[scan:cancelled@0]` | `0` | — |
| `crash-recovery` | `[scan:done]` | `[scan:completed@2]` | `1` | `run_store.stale_epoch` |
| `recovery-exhausted` | `[scan:failed]` | `[scan:failed@2]` | `0` | — |
| `redo-after-done` | `[scan:done]` | `[scan:completed@1]` | `1` | — |

<!-- r12-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（serde 任务板） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `new-process-chain` | `chain`、`r12-disk.txt` | 依赖仍由任务板检查，运行由运行队列承载。 |
| `dependency-blocked`、`dependency-cycle`、`self-cycle`、`missing-dependency`、`duplicate-id` | `chain`、`cycle` | 依赖与环仍是应用规则，只演示环。 |
| `illegal-transition`、`stale-attempt`、`single-executor` | `same-repo-*`、`crash-recovery` | 状态迁移、尝试次数、一次一个由运行队列负责；旧执行者的写入由纪元拒绝。 |
| `retry-budget` | `retry`、`attempts-exhausted`、`fatal`、`recovery-exhausted` | `max_attempts` 与可重试失败；接管也算一次尝试。 |
| `running-restart` | `crash-recovery`、`r12-disk.txt` | 旧版重启后读到 `running` 要先显式核对；新版租约过期后自动接管，任务体的重复效果仍要自己处理。 |
| `crash-before-rename`、`crash-after-commit` | `advance-crash`（不同的边界） | 旧版验证改名前后的保存边界；新版验证“入队已提交、任务板没保存”，由同步修复。 |
| `stale-revision`、`save-before/after-rename`、`corrupt-json`、`unknown-schema`、`invalid-state`、`corrupt-cycle`、`unknown-field`、`size-limit`、`pending-file`、`invalid-store-file`、`invalid-request`、`missing-store` | （无） | 任务板文件的修订号比对、锁与损坏处理不再演示（第 2 节）；运行队列的存储由 SQLite 与框架负责。 |
| （无） | `duplicate-submit`、`redo-after-done`、`cancel-queued` | 幂等入队与取消。 |
| 26 个场景、14 项测试 | 14 个场景、4 项测试，另有多进程记录 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 12 条详细轨迹各连跑两次必须逐字节相同，`disk` 记录由独立进程生成，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R12
python3 scripts/generate-learn-agent-rust-figures.py --lesson R12
python3 scripts/verify-agent-longrun-adk.py --lesson R12 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 幂等入队：同一个键只有一个运行，直到被清理。 | 选幂等键：什么算“同一件事”；要重做时换新键。 |
| 并发键 + `OnConflict`：同一资源一次一个、拒绝或打断。 | 决定哪些任务共用一个并发键。 |
| 认领、租约、纪元：租约过期才能接管，旧纪元写入被拒。 | 租约时长；执行中按时心跳（第 26 章由工作者自动做）；任务体被重做时的副作用。 |
| 可重试失败、`max_attempts`、取消。 | 判断一次失败是否可重试、退避多久。 |
| 运行记录存在 SQLite，进程退出不丢。 | 业务任务、依赖与环检查；任务板的保存与从队列同步。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的运行队列、幂等入队、并发键、认领与纪元，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 运行的生命周期 | [`adk-core/src/run_store.rs` · `DurableRunStore`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/run_store.rs#L738-L826) | 入队、认领、心跳、等待、唤醒、结束、取消；文件开头的表格列出每一步状态、尝试次数和纪元怎样变化 |
| 要入队的运行 | [`adk-core/src/run_store.rs` · `NewRun`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/run_store.rs#L189-L225) | 幂等键在同一队列里唯一，清理前重复入队返回已有运行；并发键让同一资源一次一个；`max_attempts` 默认 3 |
| 并发键冲突时 | [`adk-core/src/run_store.rs` · `OnConflict`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/run_store.rs#L163-L171) | `Reject` 拒绝、`Enqueue` 排队（默认）、`Interrupt` 取消前面的再排队 |
| 认领与接管 | [`adk-core/src/run_store.rs` 第 750 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/run_store.rs#L750) | 认领最早可认领的运行：排队中且到期、等待已结束、或租约过期的运行中（接管）；每次认领纪元加一 |
| 旧纪元被拒 | [`adk-session/src/run_store.rs` 第 11 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/run_store.rs#L11) | 工作者的写入都带纪元条件，没有行被改动就是 `run_store.stale_epoch`；SQLite 用 `BEGIN IMMEDIATE` 保证只有一个认领者 |
| 重试的退避 | [`adk-core/src/run_store.rs` · `RetryBackoff`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/run_store.rs#L587-L594) | 按尝试次数指数退避并带抖动，至少等够错误里带的 `Retry-After` |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **把业务任务和运行当成一回事。** 依赖关系只在任务板上；一个运行可以有几次尝试（重试、接管），清理后或换了键，一个任务才可能有几个运行。
- **入队就算完成。** `queued` 只表示有了运行，`done` 要等运行真的完成。
- **用“任务板上是 pending”判断要不要入队。** 任务板可能少存了一次，先从运行队列同步。
- **重启后看到 `running` 就再派一个工作者。** 租约没过期就认领不到；过期以后接管，旧工作者的写入会被纪元拒绝，但它做过的事不会被撤销。
- **想重做一个已完成的任务，就再入队一次。** 幂等键会返回原来的运行；重做要用新键。
:::

<!-- transfer-thinking:start -->

## 迁移思考：恢复数据与恢复执行权

重启读到 Running，是否应立刻再启动一个 worker？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不应该。运行队列里的 running 带着租约：租约没过期，说明原来的工作者可能还在做，别人认领不到；过期以后接管，纪元加一，原来的工作者再写结果会被拒（run_store.stale_epoch）。

持久化让状态活得更久，也使过期状态的处理成为协议的一部分。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

持久化任务系统要分两层：业务任务板记录要做什么、谁依赖谁，由应用检查；运行队列记录每一次运行，由 ADK-Rust 的 `DurableRunStore` 负责幂等入队、同一资源一次一个、可重试失败、取消、认领与租约。进程在半路退出时，运行留在队列里，租约过期后由新的认领接管，纪元保证旧执行者的结果不再算数。任务板少存了一次，可以从运行队列同步回来；反过来，运行队列不知道依赖，入队的时机仍由应用决定。

## 检查理解

1. 业务任务、durable run、图节点有什么不同？

   <details><summary>参考答案</summary>

   业务任务是要做的事，带依赖，由应用保存；durable run 是一次可以被认领执行的运行，带状态、尝试次数和租约，一次运行可以有几次尝试；图节点是一次运行内部的步骤（第 5–7 章）。

   </details>

2. `advance-crash` 里任务板没保存，为什么下一次推进没有把 scan 再入队一次？

   <details><summary>参考答案</summary>

   推进先从运行队列同步：scan 已有运行，任务板改成 `queued`，就不在“可以入队”的列表里了。即使再入队，幂等键也会返回已有的运行。

   </details>

3. `same-repo-enqueue` 里 lint 已经入队，为什么认领不到？

   <details><summary>参考答案</summary>

   lint 和 scan 共用并发键 `repo:demo`，按入队顺序一个一个来。scan 还在运行，排在它后面的 lint 不能被认领。

   </details>

4. `crash-recovery` 里第 10 秒为什么认领不到，第 31 秒为什么可以？

   <details><summary>参考答案</summary>

   第一次认领拿到 30 秒的租约，第 30 秒到期。租约没过期时，框架不知道原来的工作者是否还在做，不交给别人；过期以后才能接管，新的认领纪元加一，也算一次尝试。

   </details>

5. 旧工作者醒来写回的结果为什么被拒绝？

   <details><summary>参考答案</summary>

   它带的是纪元 1，运行已经在纪元 2 被别人认领、正在做。所有写入都要带当前纪元，旧纪元一律得到 `run_store.stale_epoch`，同一个运行不会有两个结果。

   </details>

## 参考资料

- [Martin Kleppmann：How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)：租约与栅栏令牌。
- [AWS：Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)：幂等键的作用与保留期。
- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：`DurableRunStore` 与 `SqliteRunStore` 的实现。

下一章是[第 26 章：后台任务](./background-tasks.md)：让后台工作者认领这些运行、交给 Agent 执行，并且可以查询和取消。
