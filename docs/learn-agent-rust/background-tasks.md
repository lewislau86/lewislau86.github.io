---
title: "第 26 章：后台任务"
description: "用 ADK-Rust 3.0 的 DurableWorker 让慢任务在后台执行：提交立即返回、随时查询、请求取消、容量上限、平稳关闭，以及进程崩溃后由另一个工作者接管而不把写操作做两遍。"
pageClass: learn-agent-rust-course
prev:
  text: 第 25 章 · 持久化任务系统
  link: /learn-agent-rust/task-system
next:
  text: 第 27 章 · 定时调度
  link: /learn-agent-rust/scheduling
---

# 第 26 章：后台任务

[课程总览](./index.md) · [上一章](./task-system.md) · [学习路径](./learning-path.md#r13) · [下一章](./scheduling.md)

::: tip 本章学习目标
- 把“提交”和“执行”分开：请求入队立即返回运行 ID，后台工作者认领并交给 Agent 执行，用户随时查询状态。
- 说清取消的三种位置：排队中、执行中、已完成，以及执行中的取消要等心跳才生效。
- 验证工作者的边界：同时执行的上限、平稳关闭，以及进程崩溃后另一个工作者接管时，没有结果的写操作不会被再做一次。

**前置：** [第 24 章：错误分类与恢复](./error-recovery.md)、[第 25 章：持久化任务系统](./task-system.md)。

**实践方式：** 下载<a href="/learn-agent-rust/background-tasks.zip" download>完整 background-tasks.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用标准库线程、条件变量和通道自己写后台任务管理器：作业 ID、容量、取消与完成的竞争、通知、关闭与回收，可从 git 标签 `learn-agent-rust-v1` 取得。新版用 adk-server 的 `DurableWorker`：运行在第 25 章的运行队列里，工作者认领、心跳、交给 Agent 执行，崩溃后由别的工作者接管。[对应表](#old-scenarios)列出了场景的变化。
:::

用户说“扫描 api 并写报告”。扫描要二十秒，不能让用户盯着转圈等，也不能让对话卡在那里。

把慢活放到后台，马上会多出几个问题：用户怎么知道它做完没有？改主意了能不能叫停？同时来了很多请求，会不会把机器压垮？要停机维护时，正在做的怎么办？进程突然崩溃，做了一半的扫描算谁的，会不会被再做一遍？

这一章的做法是：请求作为第 25 章的 durable run 入队，立即返回运行 ID；ADK-Rust 的后台工作者 `DurableWorker` 认领运行，交给 Agent 执行；查询、取消都通过运行队列进行。

<LearnAgentRustMap active="background-tasks" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#background-tasks)下载；解压后进入 `chapters/background-tasks/`，或在代码库根目录运行 `python3 run.py run R13`。

<!-- experiment-library:end -->

::: info 本章实验状态
`DurableWorker`（认领、心跳、取消、容量、关闭、崩溃接管）、运行队列、动作账本都是 ADK-Rust 的真实实现；扫描工具写临时目录里的真实文件。模型是按规则回复的替身。运行队列用内存实现，几个工作者在同一个进程里共用它（SQLite 版和多进程见第 25、30 章）。程序使用暂停的 Tokio 时钟，扫描的二十秒和心跳不消耗真实时间；租约是否过期由注入的时钟决定。
:::

## 1. 先运行：十个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd background-tasks
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。adk-server 会带进 axum 等依赖，第一次编译要多等一会儿。

<<< @/public/learn-agent-rust/outputs/r13-summary.txt

`runs` 是每个运行最后的状态，写成“状态@尝试次数:Agent 回答的开头”（`-` 表示没有回答），`model_calls` 是模型一共被调用几次，`scans_started` / `scans_finished` 是扫描工具开始和做完的次数，`peak` 是同一时刻最多有几个扫描在执行。

## 2. 提交、执行、查询

<<< @/public/learn-agent-rust/code/background-tasks/src/main.rs#client

客户端只做两件事：入队，然后按运行 ID 查询。`submit-and-poll` 的第一行是提交刚返回时查到的状态：`queued`，还没有任何人开始做。

<<< @/public/learn-agent-rust/outputs/r13-submit-and-poll.txt

执行交给后台工作者：

<<< @/public/learn-agent-rust/code/background-tasks/src/main.rs#worker

`DurableWorker` 认领一个运行，按运行的目标（`reporter`）找到对应的 Runner，把运行的输入当作用户这一轮交给 Agent；Agent 调用扫描工具、给出回答，工作者把回答写进运行的结果（`result.text`），运行变成 `completed`。认领期间它每 `租约/3`（这里 10 秒）心跳一次，续上租约。`unknown-run` 查一个不存在的运行 ID，得到 `None`，而不是一个空的“已完成”。

工具失败不等于运行失败：`tool-failure` 的代码库不存在，工具报错，Agent 照常回答“扫描失败”，运行以 `completed` 结束，失败写在回答里。模型调用本身失败才是运行的失败：`model-retry` 的第一次模型调用报“暂时不可用”，这次尝试失败、可重试，运行重新排队（`queued`，尝试 1），工作者再认领一次，第 2 次尝试完成。第 2 次尝试不是从头再来：它接着原来的会话，用户这一轮是空的（轨迹里的 `[user] text ""`），输入不会再发一遍。退避本章设为立即重试；默认第一次失败后等 2.5～5 秒（带抖动），之后每次翻倍，最多 10 分钟，并且至少等够错误里带的 `Retry-After`；运行默认最多 3 次尝试。

## 3. 取消在哪里生效

| 场景 | 请求取消时运行在哪里 | 结果 |
| --- | --- | --- |
| `cancel-queued` | 排队中 | 直接变成 `cancelled`，工作者认领不到，模型一次都没被调用 |
| `cancel-running` | 执行中，扫描刚开始 | 下一次心跳看到取消，工作者中断这次尝试：扫描在等待处被停下，会话里把它答成 `outcome_unknown`，运行 `cancelled@1` |
| `late-cancel` | 已完成 | 什么都不变，运行仍是 `completed` |

<<< @/public/learn-agent-rust/outputs/r13-cancel-running.txt

执行中的取消是一个请求，不是立即生效的命令：运行队列只记下“有人要取消”，工作者要在心跳时才看到，看到以后中断这次尝试。正在执行的扫描在它的等待处被停下，会话里那个调用被答成 `outcome_unknown`（“the run was cancelled while 'scan_repo' was in flight”），运行写成 `cancelled`。本章用 `heartbeat_now` 让工作者立刻心跳一次；不调用的话，最多要等一个心跳间隔。在看到之前已经做完的写操作不会被撤销，停在半路的工具也可能留下写了一半的东西，所以取消以后要等运行真的结束，再核对产物。

## 4. 容量与关闭

**容量。** `capacity` 的工作者设为同时最多执行 2 个运行，一次提交了三个扫描：同一时刻最多两个在执行（`peak=2`），第三个等前面有一个做完才被认领，三个最后都完成。

**平稳关闭。** `shutdown` 的工作者同时只能执行 1 个运行。扫描 api 进行中，又提交了 cli（排在后面），然后调用 `WorkerHandle::shutdown`：工作者等 api 做完、写好结果才退出，但不再认领排在后面的 cli，它停在 `queued`，等下一个工作者来认领。这和崩溃不一样：`abort` 会把正在执行的尝试直接丢掉，什么都不写。

## 5. 崩溃以后，谁接着做

<<< @/public/learn-agent-rust/outputs/r13-crash-resume.txt

`crash-resume` 里扫描刚开始，模拟工作者 a 崩溃：`abort` 丢掉它的任务和正在执行的尝试（同一个进程里，内存运行队列、会话和动作账本都还在）。运行停在 `running`，租约还在。

1. 工作者 b 马上来认领，认领不到：租约没过期，框架不能确定 a 是不是还在做（第 25 章）。
2. 把注入的时钟拨快 31 秒，租约过期，b 接管，第 2 次尝试。它不是从头再来：它按检查点找到这次运行的会话，接着这段对话做。
3. 会话里有一个发出了、却没有结果的扫描调用。b 不会再执行一次扫描，而是查动作账本：账本记着这个非幂等调用开始了、没有结束，于是把它答成 `outcome_unknown`（“可能已经生效，先核对再调用”），再交给模型。
4. 模型据此回答“结果不确定”，运行以 `completed@2` 结束。扫描工具一共只开始过一次。

这就是 Runner 的动作账本（`action_ledger`）的用处：它记下非幂等调用的开始和结果，接管的工作者据此回答，而不是重做。要注意，这次扫描其实没有做完（`scans_finished=0`，没有写出报告），但账本只知道“开始了、没结束”，只能说“结果未知”，真相要靠核对。

接管要用到三样共享的东西：运行队列（认领）、会话存储（接着对话）、动作账本（回答没结果的调用）。本章几个工作者在同一个进程里，三样都是内存实现；跨进程要都换成持久的（第 25 章的 SQLite 运行队列、SQLite 会话、[专题 2](./side-effect-reliability.md) 的持久账本）。租约在注入的时钟上判断，心跳在暂停的 Tokio 时钟上推进，本章没有演示“心跳把租约续上”这一点。

![左边是一次后台运行的生命周期：入队立即返回、工作者认领并交给 Agent、心跳续租、完成或取消；右边是工作者的边界：平稳关闭、崩溃，以及租约过期后由另一个工作者接管，没有结果的写操作答成结果未知。](/learn-agent-rust/figures/r13-worker-lifecycle.svg)

左边是一次运行从提交到结束，右边是工作者的边界；底部是本章场景的实际结果。

### 全部场景的实际结果

<!-- r13-results:start -->

| 场景 | 运行（状态@尝试:回答） | 模型调用 | 扫描开始 | 扫描完成 | 同时执行 |
| --- | --- | --- | --- | --- | --- |
| `submit-and-poll` | `[completed@1:完成]` | `2` | `1` | `1` | — |
| `cancel-queued` | `[cancelled@0:-]` | `0` | `0` | `0` | — |
| `cancel-running` | `[cancelled@1:-]` | `1` | `1` | `0` | — |
| `late-cancel` | `[completed@1:完成]` | `2` | `1` | `1` | — |
| `capacity` | `[completed@1:完成,completed@1:完成,completed@1:完成]` | `6` | `3` | `3` | `2` |
| `tool-failure` | `[completed@1:扫描失败]` | `2` | `0` | `0` | — |
| `model-retry` | `[completed@2:完成]` | `3` | `1` | `1` | — |
| `shutdown` | `[completed@1:完成,queued@0:-]` | `2` | `1` | `1` | — |
| `crash-resume` | `[completed@2:结果不确定]` | `2` | `1` | `0` | — |
| `unknown-run` | `[]` | `0` | `0` | `0` | — |

<!-- r13-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（标准库线程） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal` | `submit-and-poll` | 作业记录换成运行队列里的运行，状态和结果按运行 ID 查询。 |
| `history` | （无） | 已结束的运行按 `retain_finished`（默认 24 小时）清理，本章没有演示。 |
| `cancel-before-work` | `cancel-queued` | — |
| `cancel` | `cancel-running` | 取消经心跳传给工作者。 |
| `late-cancel` | `late-cancel` | 已结束的运行取消不生效。 |
| `repeat-cancel` | （无） | 重复请求取消没有单独演示。 |
| `capacity` | `capacity` | 由 `max_concurrent_runs` 限制。 |
| `failure` | `tool-failure`、`model-retry` | 工具失败交给 Agent 回答；模型失败按可重试失败重排。 |
| `panic` | （无） | 工具 panic 的处理见第 24 章（`tool.panicked`）。 |
| `shutdown`、`drop` | `shutdown` | 平稳关闭等正在执行的尝试做完，不再认领排在后面的运行。 |
| `closed` | `shutdown` | 旧版关闭后拒绝新作业；新版关闭后仍可入队，等下一个工作者。 |
| `unknown` | `unknown-run` | — |
| `notifications` | （无） | 完成通知可以用 `WorkerHooks::on_finish`，本章没有演示。 |
| （无） | `crash-resume` | 新增：崩溃后由另一个工作者接管，没有结果的写操作答成 `outcome_unknown`。 |
| 14 个场景、12 项测试 | 10 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 10 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R13
python3 scripts/generate-learn-agent-rust-figures.py --lesson R13
python3 scripts/verify-agent-longrun-adk.py --lesson R13 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 认领、心跳续租、把运行交给目标 Agent、写回结果。 | 决定哪些请求放到后台；给用户一个查询入口。 |
| 取消请求经心跳传给工作者，中断这次尝试，把进行中的调用答成 `outcome_unknown`。 | 取消以后核对已经做出的产物。 |
| 同时执行上限、平稳关闭、崩溃后租约过期接管。 | 选租约、容量；部署时用 `shutdown` 而不是直接杀进程。 |
| 接管时按动作账本回答没有结果的调用，不重做。 | 让所有工作者共享持久的运行队列、会话存储和动作账本；结果未知之后的核对。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的后台工作者、心跳与取消、关闭与崩溃接管，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 后台工作者 | [`adk-server/src/background/worker.rs` · `DurableWorker`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L570-L593) | 认领运行、按目标找到 Runner 执行、写回结果；文件开头的文档列出一次认领的完整生命周期 |
| 心跳与取消 | [`adk-server/src/background/worker.rs` · `DurableWorker::heartbeat`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L1257-L1296) | 每 `租约/3` 心跳一次；心跳报告有人请求取消，就取消这次尝试；租约丢了就丢下尝试、什么都不写 |
| 平稳关闭 | [`adk-server/src/background/worker.rs` · `WorkerHandle::shutdown`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L1951-L1954) | 不再认领，等正在执行的尝试做完、写好结果 |
| 崩溃一样地停 | [`adk-server/src/background/worker.rs` · `WorkerHandle::abort`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L1958-L1960) | 丢掉正在执行的尝试、不写任何东西；租约过期后别的工作者接管 |
| 接管时接着做 | [`adk-server/src/background/worker.rs` 第 1567 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L1567) | 接管的工作者先按动作账本回答上一个工作者没有结果的调用，再用空的用户这一轮接着原来的会话 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为提交了就是在做。** 提交只是入队，`queued` 表示还没人认领。
- **以为取消会立刻停下。** 执行中的取消要等心跳；在这之前做完的写操作不会被撤销。
- **用 `abort` 停服务。** 它像崩溃一样丢掉正在执行的尝试；维护时用 `shutdown`。
- **以为接管就是从头重跑。** 工作者接着原来的会话做；没有结果的写操作答成 `outcome_unknown`，不会再执行一次。
- **只在一个进程里放会话和账本。** 运行队列、会话、动作账本都要让接管的工作者读得到，跨进程要持久化。
:::

<!-- transfer-thinking:start -->

## 迁移思考：取消是一段生命周期

已经请求取消，为什么报告文件仍可能出现？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

取消只是一个请求：排队中的运行直接取消；执行中的运行要等下一次心跳看到，工作者才中断这次尝试。在这之前已经开始的写操作可能已经做完。所以取消以后要等运行真的结束，再核对产物。

后台下载、发邮件、改配置都一样：取消只能阻止还没发生的事，已经发出的效果要靠核对或补偿。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

后台任务把提交和执行分开：请求作为 durable run 入队立即返回，`DurableWorker` 认领、心跳、交给 Agent 执行，结果写回运行。取消是一个请求，排队中的直接取消，执行中的要等心跳。工作者有同时执行的上限，可以平稳关闭；进程崩溃后，另一个工作者在租约过期后接着原来的会话做，按动作账本把没有结果的写操作答成“结果未知”，而不是再做一遍。

## 检查理解

1. 提交刚返回时，为什么查到的状态是 `queued`？

   <details><summary>参考答案</summary>

   提交只是把运行放进队列，立即返回运行 ID。要等工作者认领以后，运行才变成 `running`，做完才是 `completed`。

   </details>

2. `cancel-running` 里取消是怎样传到工作者的？

   <details><summary>参考答案</summary>

   客户端在运行队列上请求取消，运行记下“有人要取消”。工作者下一次心跳时看到，取消这次尝试，运行以 `cancelled` 结束。本章用 `heartbeat_now` 让它立刻心跳。

   </details>

3. `tool-failure` 的工具报错了，运行为什么还是 `completed`？

   <details><summary>参考答案</summary>

   工具失败作为工具结果交给 Agent，Agent 给出了回答（“扫描失败”），这次运行正常结束。只有模型调用失败这类让 Agent 无法给出回答的错误，才让这次尝试失败。

   </details>

4. `shutdown` 和 `abort` 有什么区别？

   <details><summary>参考答案</summary>

   `shutdown` 不再认领新运行，等正在执行的做完、写好结果再退出；`abort` 像崩溃一样直接丢掉正在执行的尝试，什么都不写，要等租约过期由别的工作者接管。

   </details>

5. `crash-resume` 里接管的工作者为什么没有再扫描一次？

   <details><summary>参考答案</summary>

   它接着原来的会话做，发现扫描调用发出了却没有结果。动作账本记着这个非幂等调用开始了、没有结束，所以它把调用答成 `outcome_unknown`，交给模型，而不是重新执行。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：`DurableWorker`、运行队列与动作账本的实现。
- [AWS：Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)：后台重试的退避与上限。

下一章是[第 27 章：定时调度](./scheduling.md)：让运行在指定的时间自动入队。
