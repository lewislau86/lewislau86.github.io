---
title: "第 29 章：团队协作协议"
description: "队友之间的请求、批准与写入分两层：委派要人批准、重试再换备用、超时、熔断写在 ADK-Rust 3.0 的委派边上；带编号的计划请求、对上编号与收件人的回复、绑定计划且有期限的批准，是应用自己的协议，在写入点检查。顺带发现：委派审批只能由同一个起点恢复。"
pageClass: learn-agent-rust-course
prev:
  text: 第 28 章 · Agent 团队
  link: /learn-agent-rust/agent-teams
next:
  text: 第 30 章 · 自主任务领取
  link: /learn-agent-rust/autonomous-workers
---

# 第 29 章：团队协作协议

[课程总览](./index.md) · [上一章](./agent-teams.md) · [学习路径](./learning-path.md#r16) · [下一章](./autonomous-workers.md)

::: tip 本章学习目标
- 分清两层约定：哪些写在框架的委派边上（审批、重试与备用、超时、熔断），哪些要应用自己定（请求编号、回复人、计划与期限）。
- 验证一句“同意”什么时候算数：要对上请求编号、由请求指定的人发出、批准的正是现在的计划、还没过期，并且在写入的那一刻再核对一次。
- 看清框架边界上的两处意外：挂起的委派审批只能由同一个起点的那一轮恢复；超时的委派结果未知，不会重试也不会换人。

**前置：** [第 28 章：Agent 团队](./agent-teams.md)、[第 22 章：人工介入与审批恢复](./human-in-the-loop.md)（工具确认与审批记录）。

**实践方式：** 下载<a href="/learn-agent-rust/team-protocols.zip" download>完整 team-protocols.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 Tokio 自己写一个协议内核：类型化消息、请求表、有界邮箱与投递回滚、批准绑定计划摘要、期限、关闭握手与任务回收，可从 git 标签 `learn-agent-rust-v1` 取得。新版把框架已有的部分交给 adk-agent 的 `TeamSpec` 委派边策略，协议里框架没有的部分（请求编号、回复人、计划绑定、期限、邮箱）留作应用代码，写成四个工具。旧版的关闭握手针对常驻的队友任务，ADK-Rust 的队友每次被委派时才运行，本章不再演示。[对应表](#old-scenarios)列出了场景的变化。
:::

lead 让队友 core 修复 `src/lib.rs` 里没检查空的 `values[0]`。改代码比审查危险，lead 想先看 core 打算怎么改，同意了再让它写。

只传一句“同意”会留下几个问题：同意的是哪次请求？是谁说的同意？core 后来又改了主意，旧的同意还算不算？同意了一个小时以后才写，还算不算？再往外一层：派活本身要不要人批准？core 的模型挂了怎么办？一直不回又怎么办？

这一章分两层回答。派活这一层，ADK-Rust 的委派边上已经有现成的策略；“同意的是什么”这一层，框架没有，要应用自己约定，而且要在真正写文件的那一刻检查。

<LearnAgentRustMap active="team-protocols" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#team-protocols)下载；解压后进入 `chapters/team-protocols/`，或在代码库根目录运行 `python3 run.py run R16`。

<!-- experiment-library:end -->

::: info 本章实验状态
委派边的审批、重试与备用、超时、熔断，以及审批记录（`InMemoryApprovalStore`）都是 ADK-Rust 的真实实现；计划请求、邮箱、回复与写入点检查是本章应用自己写的协议，写文件写进临时目录。模型是按规则回复的替身，一个进程，暂停的 Tokio 时钟；协议的时间由程序注入。身份只来自框架给工具的调用者名字，没有外部认证。
:::

## 1. 先运行：十四个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd team-protocols
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/r16-summary.txt

`core_runs` 是 core 被委派后真正运行了几次；`approval` 是审批人的决定（`-` 表示这个场景不需要审批）；`requests` 是协议请求表里每个请求的最后状态；`written` 是文件最后有没有写出来。前六个场景是框架这一层，后八个是应用这一层。请求状态里的 `used` 表示这份批准已经用来写过一次。

## 2. 框架这一层：写在委派边上

<<< @/public/learn-agent-rust/code/team-protocols/src/main.rs#spec

lead→core 这条边的策略按场景变化；lead→core_backup 是备用，lead→config 用来演示“不该回复的人回复了”。

### 委派要人批准

`approval: required` 让每次委派给 core 都先挂起，等审批人决定。审批人在审批记录里看到挂起的调用（工具名 `core` 和参数），按指纹记下决定，下一轮再继续。指纹由执行身份、工具来源与声明、工具名和参数一起算出，换了其中任何一样都是另一个调用：

<<< @/public/learn-agent-rust/outputs/r16-approval-required.txt

第一轮 lead 委派 core，调用挂起（`status=held`）；审批人批准；第二轮这条调用被恢复执行，core 运行了 1 次。`approval-denied` 同样的流程，审批人拒绝，恢复时这条调用得到“审批人拒绝了”的结果，core 一次都没运行。

这两个场景都用了一个外壳 Agent，原因在 `approval-from-lead`：

<<< @/public/learn-agent-rust/outputs/r16-approval-from-lead.txt

去掉外壳，审批人同样批准了，第二轮恢复却被拒绝：“它是为 `fix_team` 挂起的，现在由 `lead` 来恢复”。团队里每个成员都以“这一轮从哪个 Agent 开始”的执行身份行事：第一轮 Runner 从团队的根 `fix_team` 开始，挂起的委派就记在这个身份下；上一章已经看到，第二轮 Runner 会把用户的话直接交给上一轮最后发言的 lead，执行身份变成了 `lead`。框架核对恢复时的执行身份（以及工具来源与声明）和挂起时是否相同，对不上就不执行，这份决定也随之作废，要求重新调用、重新审批；而新调用的指纹里执行身份是 `lead`，又要再批一次。本课程把这一点记为待报给上游的问题。

<<< @/public/learn-agent-rust/code/team-protocols/src/main.rs#root

外壳不支持转交，Runner 判断它下面的成员都不能直接续上，每一轮只能从外壳开始，它再把整轮交给团队的根，执行身份每一轮都一样（这里是 `fix_app`）。这个外壳只转发了 `run`；真实项目还要把团队的其他钩子（输入护栏、关闭与预热等）一并转发，否则它们会被悄悄跳过。

### 失败：重试，再换备用

`retry-fallback` 的 core 每次调用模型都失败，边上的策略是 `retryThenFallback`（最多 2 次，再交给 core_backup）：core 运行了 2 次，都失败，core_backup 回答。lead 收到的结果仍然挂在工具 `core` 名下，框架不标注换了人；只有转发出来的 `[core_backup]` 事件看得出是谁答的（结果正文里的“core_backup：”是替身模型自己写的）。

### 超时：结果未知

`timeout` 在同样的策略上加了 `timeoutMs: 1000`，core 的模型每次要 5 秒：

<<< @/public/learn-agent-rust/outputs/r16-timeout.txt

没有重试，也没有交给备用：lead 收到 `outcome_unknown`（“调用可能已经生效，先核对再调用”）。委派边的超时会交给调用方（lead 这个 LlmAgent），由它对整次委派计时，重试和备用都包在里面；委派工具默认是非幂等的，截断的委派可能已经做了一半，框架把它当成“结果未知”，不替你重做，也不替你换人。框架源码里的注释写明了这一点；但 `timeoutMs` 的文档写的是“Per-attempt timeout”（每次尝试的超时），容易让人以为超时后会接着重试。

### 熔断

`circuit-breaker` 的 core 一直失败，边上设了连续失败 2 次就熔断 60 秒（按真实时钟计）。lead 连续委派 3 次：前两次都是模型失败，第三次 core 根本没运行，结果是“委派熔断中”。失败按 `returnError` 作为结果交回 lead，lead 照常汇总。熔断按整次委派计数，不按尝试；状态随委派工具每一轮重建，下一轮从零开始。

## 3. 应用这一层：同意的是什么

框架管得了“派不派、怎么重试”，管不了 core 和 lead 之间关于“改什么”的约定。本章用一张请求表和四个工具实现：

<<< @/public/learn-agent-rust/code/team-protocols/src/main.rs#protocol

<<< @/public/learn-agent-rust/code/team-protocols/src/main.rs#tools

- core 用 `submit_plan` 提交计划，得到一个编号（`req-1`），请求投进 lead 的邮箱；邮箱满了，整件事不算数，请求表里也不留。
- lead 用 `inbox` 看邮箱，用 `respond` 回复：编号要存在、还在等回复，回复人必须是请求指定的接收人。
- core 用 `write_file` 写文件：写入点检查“有一份没用过的批准、批准的正是自己现在的计划、还没过期”，不满足就拒绝，不写；通过以后这份批准就用掉了，一次批准只能写一次。它不检查写的内容是否符合计划，路径只许是临时目录里的相对路径。

四个工具里的“谁”一律取 `ctx.agent_name()`，是框架告诉工具“谁在调用”，不是模型填的参数。模型可以在参数里自称 lead，改变不了这个值。

完整走一遍：

<<< @/public/learn-agent-rust/outputs/r16-protocol.txt

协议拒绝是正常的回复，工具返回 `status=rejected` 和原因，而不是工具失败；模型据此决定下一步。下面每个场景只改一步：

| 场景 | 哪一步不对 | 结果 |
| --- | --- | --- |
| `unapproved` | 提交计划后没等批准就写 | `not_approved`，没写 |
| `wrong-responder` | lead 让 config 去批准（请求指定的是 lead） | `wrong_identity`，请求仍在等回复，写入 `not_approved` |
| `duplicate-response` | lead 批准了两次 | 第二次 `request_not_pending`；第一次的批准有效，写入成功 |
| `changed-plan` | 批准以后 core 又提交了一份新计划，然后写 | `plan_changed`，没写 |
| `expired` | 批准后 61 秒才写（批准有效 60 秒） | `expired`，没写 |
| `replay-write` | 用一份批准写了两次 | 第二次 `not_approved`；请求状态 `used` |
| `mailbox-full` | lead 的邮箱容量 1，core 连交两份计划 | 第二份 `mailbox_full`，请求表里只有 `req-1` |

<<< @/public/learn-agent-rust/outputs/r16-changed-plan.txt

`changed-plan` 最值得看：lead 批准的是“在读 `values[0]` 之前检查是否为空”，core 后来又提交了“顺便把 values 改成 Option”。如果写入点只看“core 有没有被批准过”，旧批准就会被用在新计划上。所以批准绑定的是一份具体计划，写入点核对的是“批准的那份”和“现在这份”是否相同。

![左边是框架这一层，写在委派边上：委派要人批准（要由同一个起点的那一轮恢复）、失败时重试再换备用成员并在连续失败后熔断、超时的委派答成结果未知而不重试；右边是本章自己写的协作协议：core 提交带编号的计划请求进入有界邮箱，回复要对上编号和请求指定的人，写入时再核对一次批准、计划、期限，并用掉这份批准。](/learn-agent-rust/figures/r16-two-layers.svg)

左边是框架这一层，右边是应用这一层；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- r16-results:start -->

| 场景 | core 执行次数 | 审批 | 协议请求 | 写入文件 |
| --- | --- | --- | --- | --- |
| `approval-required` | `1` | `approve` | `[]` | `no` |
| `approval-denied` | `0` | `deny` | `[]` | `no` |
| `approval-from-lead` | `0` | `approve` | `[]` | `no` |
| `retry-fallback` | `2` | `-` | `[]` | `no` |
| `timeout` | `1` | `-` | `[]` | `no` |
| `circuit-breaker` | `2` | `-` | `[]` | `no` |
| `protocol` | `2` | `-` | `[req-1:used]` | `yes` |
| `unapproved` | `2` | `-` | `[req-1:pending]` | `no` |
| `wrong-responder` | `2` | `-` | `[req-1:pending]` | `no` |
| `duplicate-response` | `2` | `-` | `[req-1:used]` | `yes` |
| `changed-plan` | `3` | `-` | `[req-1:approved,req-2:pending]` | `no` |
| `expired` | `2` | `-` | `[req-1:approved]` | `no` |
| `replay-write` | `3` | `-` | `[req-1:used]` | `yes` |
| `mailbox-full` | `2` | `-` | `[req-1:pending]` | `no` |

<!-- r16-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（Tokio 协议内核） | 新版（ADK-Rust + 应用协议） | 变化 |
| --- | --- | --- |
| `normal` | `protocol` | — |
| `unapproved`、`rejected` | `unapproved`、`approval-denied` | 委派层面的拒绝交给框架审批；lead 拒绝计划（`approve=false`）由单元测试覆盖。 |
| `wrong-sender`、`wrong-recipient` | `wrong-responder` | 身份取自框架给工具的调用者名字。 |
| `duplicate-response`、`late-response` | `duplicate-response` | — |
| `expired-grant` | `expired` | — |
| `changed-plan`、`resubmit` | `changed-plan` | 批准绑定计划内容；重提就是新请求。 |
| `replay-write` | `replay-write` | 一次批准只能写一次。 |
| `mailbox-full` | `mailbox-full` | 邮箱满了，这次提交整件事不算数，请求表不留。 |
| `unknown-request` | （测试） | 由单元测试覆盖。 |
| `request-limit`、`wrong-kind`、`duplicate-request`、`schema-errors`、`progress-injection`、`forbidden-path`、`write-failed`、`clock-regression`、`cancel-request` | （无） | 消息类型与参数由工具的参数决定；工具权限见第 3 章；别的成员的话以引用形式出现，见第 28 章。 |
| `shutdown-*`、`ack-without-exit`、`abort-fallback` | （无） | ADK-Rust 的队友不常驻，没有要关闭的任务。 |
| （无） | `approval-required`、`approval-from-lead`、`retry-fallback`、`timeout`、`circuit-breaker` | 新增：框架委派边上的策略。 |
| 28 个场景、19 项测试 | 14 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 14 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R16
python3 scripts/generate-learn-agent-rust-figures.py --lesson R16
python3 scripts/verify-agent-longrun-adk.py --lesson R16 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 委派要人批准：挂起、审批记录、按指纹决定、恢复时核对执行身份。 | 让每一轮从同一个起点开始（本章的外壳，并转发团队的其他钩子），否则恢复会被拒绝。 |
| 失败重试、交给备用成员、连续失败熔断。 | 超时的委派结果未知，要自己核对再决定是否重做。 |
| 告诉工具“谁在调用”（`agent_name`）。 | 请求编号、回复人、计划绑定、一次性、期限、邮箱容量；在写入点检查。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的委派审批、重试与备用、超时、熔断，以及工具拿到的调用者身份，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 委派边的审批 | [`adk-agent/src/team.rs` 第 2352 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/team.rs#L2352) | `approval: required` 的委派边把目标成员的工具名加进“需要确认”的名单，走和普通工具一样的确认流程 |
| 恢复时核对是谁 | [`adk-core/src/governance.rs` 第 2913 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/governance.rs#L2913) | 等待审批的调用记在挂起那一轮的执行身份下；恢复时执行身份、工具来源或声明对不上，就拒绝执行，要重新调用、重新审批 |
| 下一轮从谁开始 | [`adk-runner/src/runner.rs` · `Runner::find_agent_to_run`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-runner/src/runner.rs#L2783-L2814) | 下一轮交给上一轮最后发言、且一路都允许转交的 Agent；团队的成员会被直接选中，跳过团队的根 |
| 重试、备用与熔断 | [`adk-agent/src/team.rs` 第 2589 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/team.rs#L2589) | 失败的尝试按策略重试，再交给备用成员；连续失败到阈值就熔断，熔断期间直接按失败处理 |
| 委派的超时 | [`adk-tool/src/agent_tool.rs` 第 1210 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-tool/src/agent_tool.rs#L1210) | 调用方（LlmAgent）先按 `timeoutMs` 截断整次委派并答成结果未知，所以重试与备用不会接手超时 |
| 调用者身份 | [`adk-core/src/context.rs` 第 84 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/context.rs#L84) | 工具从上下文拿到“谁在调用”，本章的协议用它判断回复人对不对，模型改不了 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **把“收到 approve”当成批准。** 要对上编号、对上回复人、对上计划、还在期限内。
- **在派活时检查一次就放心写。** 计划可能改、批准可能过期；要在写入的那一刻再核对。
- **相信模型在参数里写的身份。** 身份要取框架给工具的调用者名字。
- **以为超时了框架会重试。** 超时的委派结果未知，不重试也不换人。
- **以为委派审批随便哪一轮都能恢复。** 它记在挂起那一轮起点的执行身份下；Runner 下一轮直接从成员开始时会被拒绝。
:::

<!-- transfer-thinking:start -->

## 迁移思考：消息的含义来自状态

lead 已经批准了 core 的计划，core 又提交了一份新计划，然后写文件。这次写入该不该放行？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不该。批准是对一份具体计划的回复，不是对 core 这个人的授权。写入点要同时核对：有一份批准、批准来自请求指定的人、批准的正是现在这份计划、还没过期。只看“收到过 approve”，旧批准就会被用在新计划上。

审批流、支付确认、UI 回调都一样：回复要对上请求编号，回复人要对上请求指定的人，放行要在真正产生效果的那一刻再核对一次。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

队友之间的约定分两层。派活这一层写在框架的委派边上：委派要人批准，失败重试再换备用，连续失败熔断；超时的委派结果未知，框架不替你重做。挂起的委派审批记在那一轮起点的执行身份下，要让每一轮从同一个起点开始才能恢复。“同意的是什么”这一层框架没有，本章用带编号的请求、有界邮箱和四个工具实现：回复要对上编号和回复人，批准绑定一份具体计划、带期限、只能用一次，写入的那一刻再核对一次。身份一律取框架告诉工具的调用者名字。

## 检查理解

1. `wrong-responder` 里 config 的回复为什么被拒绝？它能不能在参数里自称 lead？

   <details><summary>参考答案</summary>

   请求指定的接收人是 lead，回复人是 config，对不上。回复人取自框架给工具的 `agent_name`，不是参数，模型在参数里写什么都改变不了它。

   </details>

2. `changed-plan` 里 core 明明被批准过，写入为什么被拒绝？

   <details><summary>参考答案</summary>

   批准的是第一份计划，core 后来又提交了第二份。写入点核对“批准的那份”和“现在这份”不一样，返回 `plan_changed`。

   </details>

3. `duplicate-response` 里第二次批准被拒绝了，为什么文件还是写成了？

   <details><summary>参考答案</summary>

   第一次批准已经生效，请求不再等待回复，所以第二次回复是 `request_not_pending`。写入点看到的是第一次的有效批准，计划没变、也没过期，于是放行。

   </details>

4. `timeout` 里为什么没有交给 core_backup？

   <details><summary>参考答案</summary>

   委派边的超时由调用方对整次委派执行，截断的委派可能已经做了一半，框架答成 `outcome_unknown`，不重试也不换人。重试与备用只处理明确失败的尝试。

   </details>

5. `approval-from-lead` 里审批人已经批准了，第二轮为什么还是没执行？

   <details><summary>参考答案</summary>

   挂起的委派记在第一轮起点（团队的根）的执行身份下，第二轮 Runner 直接从 lead 开始，执行身份对不上，框架拒绝执行，要求重新调用、重新审批。让每一轮从同一个起点开始就能恢复。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：委派边的审批、重试、超时与熔断，审批记录，Runner 选择起点的规则。
- [第 22 章：人工介入与审批恢复](./human-in-the-loop.md)：工具确认、审批记录与“改了参数要重新批准”。

下一章：[自主任务领取](./autonomous-workers.md)。队友不再等 lead 派活，而是自己从队列里领。
