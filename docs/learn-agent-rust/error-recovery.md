---
title: "第 24 章：错误分类与恢复"
description: "用 ADK-Rust 3.0 的错误分类、工具重试预算、超时与“结果未知”、熔断、运行预算和模型回退，看清哪些失败值得重试、框架在哪里停下，以及哪些恢复仍要应用自己负责。"
pageClass: learn-agent-rust-course
prev:
  text: 第 23 章 · 模式组合与选型实战
  link: /learn-agent-rust/pattern-composition
next:
  text: 第 25 章 · 持久化任务系统
  link: /learn-agent-rust/task-system
---

# 第 24 章：错误分类与恢复

[课程总览](./index.md) · [上一章](./pattern-composition.md) · [学习路径](./learning-path.md#r11) · [下一章](./task-system.md)

::: tip 本章学习目标
- 按错误的类别和操作的副作用判断能不能重试：只有“错误可能自己消失”且“再做一次不会多出效果”时才重试。
- 读懂 ADK-Rust 工具重试的范围：一次调用内重试几次、怎样退避、超时后什么时候报告“结果未知”、熔断与运行预算怎样让它停下。
- 分清模型本身失败（不可用、拒答、空回答）时运行怎样结束，以及哪些恢复仍归应用：截止时间、跨运行的账本、工具调用的 `Retry-After`、结果未知后的对账。

**前置：** [第 2 章：工具与图](./tools-and-graph.md)、[第 3 章：工具权限与审批](./permissions.md)。

**实践方式：** 下载<a href="/learn-agent-rust/error-recovery.zip" download>完整 error-recovery.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版是一个只用标准库的单文件程序，自己写错误分类、退避、调用与等待账本、暂停续跑，可从 git 标签 `learn-agent-rust-v1` 取得。新版把这些交给 ADK-Rust 的 `LlmAgent`：重试预算、工具超时、熔断、运行预算、模型回退，并单独说明框架没有接管的部分。[对应表](#old-scenarios)列出了场景的变化。
:::

工作区助手要读 `README.md`，告诉用户启动命令，有时还要往 `events.log` 记一行。第一次读取失败了。再读一次，也许就成功了。

“出错就再来一次”马上会遇到三个问题：文件根本不存在时，再读有什么用？已经失败三次，还要不要继续？追加日志时写进去了、回复却丢了，再做一次会不会多写一行？

所以恢复要回答两件事：**这个错误会不会自己消失**（错误的类别），**这个操作能不能安全地再做一次**（工具的副作用）。两者都成立才重试；重试还得有次数、时间和总量的上限。

<LearnAgentRustMap active="error-recovery" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#error-recovery)下载；解压后进入 `chapters/error-recovery/`，或在代码库根目录运行 `python3 run.py run R11`。

<!-- experiment-library:end -->

::: info 本章实验状态
重试预算、工具超时、`outcome_unknown`、熔断、运行预算、`FallbackLlm`、拒答与空回答的处理，都是 ADK-Rust 的真实实现；读写的是临时目录里的真实文件。故障由工具按场景注入：暂时不可用、限流、文件不存在、卡住。模型是按规则回复的替身。程序使用暂停的 Tokio 时钟，退避和超时不消耗真实时间，退避里的随机抖动也不打印。
:::

## 1. 先运行：十四个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd error-recovery
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/r11-summary.txt

`executions` 是工具实际执行了几次（包括框架内部的重试），`results` 是模型收到的工具结果（每个逻辑调用一个，括号里是错误码；`next_run` 隔开第二次运行），`stop` 是运行怎样结束。另有几个只在部分场景出现的字段：`log_lines` 是 `events.log` 最后有几行，`waited_retry_after` 是第二次执行有没有等够服务给的 `Retry-After`，`primary_calls` / `backup_calls` 是主模型和备用模型各被调用几次。

## 2. 一次调用，几次执行

<<< @/public/learn-agent-rust/outputs/r11-transient.txt

`transient` 里读取前两次都报“暂时不可用”，第三次成功。工具实际执行了 3 次，模型只收到 1 个结果，而且是成功的那个。重试发生在框架内部，对模型来说这是同一个调用（`id=read-1`），不会看到三条互相矛盾的结果。反过来，如果模型拿到失败后自己再发一次调用，那就是一个新的调用（新的调用 ID），预算和熔断都要再算一次；调用 ID 本身也不会让外部服务自动具备幂等性。

这由 `LlmAgent` 上的两项设置决定：

<<< @/public/learn-agent-rust/code/error-recovery/src/main.rs#agent

`RetryBudget::new(2, 100ms)` 表示最多再试 2 次（一共 3 次），第 k 次重试前的等待上限是 `100ms × 2^(k-1)`（不超过 `max_delay`），实际等待在上限的后一半里随机取，好让一起失败的调用不会同时重试。每次重试都换一个新的工具上下文，失败那次写的状态不会留下（源码注释）。

还要注意重试的层次。模型那一侧，adk-model 的服务客户端自己就带重试（`RetryConfig`，默认开启）；工具这一侧，如果工具内部调用的 SDK 自己也重试，它和这里的重试预算会相乘。没有哪个预算会把所有层的实际尝试加起来，应该明确每一层由谁负责重试。

`attempt-limit` 三次都失败：执行 3 次后放弃，模型收到一个失败结果 `tool.unavailable`。

## 3. 能不能重试，看两件事

<<< @/public/learn-agent-rust/code/error-recovery/src/main.rs#faults

**错误的类别。** 每个错误带一个 `ErrorCategory`，以及一个“要不要重试”的提示 `RetryHint`。提示默认由类别推出：`RateLimited`、`Unavailable`、`Timeout` 可以重试，其余不重试；`NotFound`、`InvalidInput`、`Forbidden` 这类“请求本身有问题”的错误再试也一样。工具也可以在错误上自己给出提示，覆盖默认值（`retry-after` 场景就是这样附上等待时间的）。`missing-file` 读的文件不存在，只执行 1 次。框架看的是这个提示，不看错误文字里有没有 “timeout”，所以**工具作者给错误选的类别和提示，决定了它会不会被重试**。

类别还决定模型能读到多少。“请求本身有问题”这类错误会把错误文字交给模型（`missing-file` 的结果里有“没有这个文件”）；`Unavailable`、`RateLimited` 这类上游故障默认只给类别和错误码，`attempt-limit` 的结果里只有 `tool.unavailable`，看不到“存储暂时不可用”。要让模型看到原文，得打开 `expose_tool_error_messages`。

**工具的副作用。** 工具声明 `ToolEffect`：`ReadOnly`、`Idempotent` 可以重试，`NonIdempotent` 不重试。工具不声明、也没有标成只读时，按 `NonIdempotent` 对待。

<<< @/public/learn-agent-rust/code/error-recovery/src/main.rs#tools

`non-idempotent` 里追加日志报“暂时不可用”，错误本身可以重试，但追加是非幂等的，框架只执行 1 次就把失败交给模型，`log_lines=0`。两件事都成立才会重试。

## 4. 超时：重试，还是“结果未知”

工具超时（默认 300 秒，本章设为 1 秒，也可以按工具单独设）算一种可重试的失败。`timeout-retry` 里读取第一次卡住，超时后重试成功，执行 2 次。

写操作超时就不一样了：

<<< @/public/learn-agent-rust/outputs/r11-timeout-unknown.txt

`timeout-unknown` 里追加先写进了文件，然后卡住。框架在 1 秒后放弃等待，但它不知道工具做到了哪一步，于是不重试，给出 `outcome_unknown`：

```text
Tool 'append_log' timed out after 1s. The call may have taken effect; check its result before calling it again.
```

文件里确实已经有一行（`log_lines=1`）。只有执行到一半被打断（超时或 panic）的非幂等调用才得到 `outcome_unknown`；工具自己返回的错误，框架当作“没有生效”，就是 `non-idempotent` 那样的普通失败。模型被明确告知“可能已经生效，先核对再说”，替身模型据此没有再追加。框架做到这一步为止：怎样核对、要不要补做，要看业务能不能查询结果、有没有幂等身份，这是[专题 2](./side-effect-reliability.md) 的内容。

## 5. 让重试停下：熔断、预算与 `Retry-After`

<<< @/public/learn-agent-rust/outputs/r11-circuit-breaker.txt

**熔断。** `circuit_breaker_threshold(2)` 让同一个工具在一次运行里连续 2 次调用失败后被短路：第三次调用不再执行，直接得到 `not_run`（“temporarily disabled after 2 consecutive failures”）。计数按调用算，一次调用在内部重试了几次都只算一次失败；熔断之前的一次成功会把计数清零，熔断之后工具不再执行，这次运行里也就没有机会清零。熔断只在一次运行内有效，`next_run` 之后的第二次运行重新计数，工具又被执行了两次。

**运行预算。** `budget` 把整次运行的工具调用限制为 1 次，读取第一次失败、重试成功：执行了 2 次，却只算 1 次工具调用，运行照常完成。`RunBudget` 数的是逻辑调用，不是实际执行次数；重试的开销要靠重试预算本身来限。

**`Retry-After`。** `retry-after` 的第一次读取报“限流”，并附上 5 秒的 `Retry-After` 提示（`RetryHint::with_retry_after`）。框架照常按退避重试，第二次执行离第一次远不到 5 秒（`waited_retry_after=no`）：工具重试只看退避，不看这个提示。adk-model 里调用模型服务的客户端会按服务给的等待时间重试，但有上限（`max_server_delay`，默认 60 秒，提示更长就直接返回错误、不再重试）；那是模型请求那一层，本章没有演示。要让工具遵守服务端的等待要求，得由工具或应用自己处理。

**截止时间。** `RunBudget` 有 `max_wall_time`，但它只在下一次模型调用或下一批工具调用之前检查，不会打断已经在进行的重试；而且按真实时钟计、每次运行重新开始。

## 6. 模型自己失败

前面都是工具出错。模型本身也会失败，`LlmAgent` 对模型错误不做重试：

| 场景 | 发生什么 | 运行怎样结束 |
| --- | --- | --- |
| `model-unavailable` | 模型返回“暂时不可用” | 主模型只被调用 1 次，运行以 `model.unavailable` 结束 |
| `model-fallback` | 同样的主模型，外面包一层 `FallbackLlm`，后面接一个备用模型 | 每次请求先试主模型、失败后交给备用模型；两次模型请求（发起读取、给出回答）各一次，运行完成 |
| `refusal` | 模型拒答（`FinishReason::Refusal`） | 拒答的话不算回答，运行以 `model.refusal` 结束 |
| `empty-answer` | 模型回了一个空回答 | 运行以 `model.empty_response` 结束 |

<<< @/public/learn-agent-rust/outputs/r11-model-fallback.txt

`FallbackLlm` 默认在可重试的失败（模型客户端自己的重试用完以后）、模型不存在、额度用完时换下一个模型；第一个给出回应的模型负责这一轮。每次尝试都单独计入运行预算（源码注释）。拒答默认不换模型，可以用 `FallbackTrigger::Refusal` 打开。

拒答和空回答让运行以错误结束。要注意 `refusal` 的轨迹：拒答的那句话仍然作为一条事件先到达（`[helper] text "这个请求我不能处理。"`），之后才是错误。调用方不能只拿最后一条文字当答案，要检查运行是否以错误结束，再决定换个说法、换个模型，还是交给人。

![左边是一次工具调用的恢复路径：先看错误类别和工具副作用，可以重试的按退避再试，非幂等调用超时报告结果未知；右边是让重试停下的几道限制（重试次数、熔断、运行预算）、模型自己失败时的回退与报错，以及仍归应用处理的工具 Retry-After、截止时间与对账。](/learn-agent-rust/figures/r11-recovery-flow.svg)

左边是一次调用怎样走到重试、失败或“结果未知”，右边依次是让重试停下的限制、模型自己失败时的处理、仍归应用的部分。

### 全部场景的实际结果

<!-- r11-results:start -->

| 场景 | 工具实际执行 | 模型收到的工具结果 | 运行结束 | 日志行 | 等够 Retry-After |
| --- | --- | --- | --- | --- | --- |
| `normal` | `1` | `[read_file:ok]` | `completed` | — | — |
| `transient` | `3` | `[read_file:ok]` | `completed` | — | — |
| `attempt-limit` | `3` | `[read_file:failed(tool.unavailable)]` | `completed` | — | — |
| `missing-file` | `1` | `[read_file:failed(tool.file_not_found)]` | `completed` | — | — |
| `retry-after` | `2` | `[read_file:ok]` | `completed` | — | `no` |
| `timeout-retry` | `2` | `[read_file:ok]` | `completed` | — | — |
| `non-idempotent` | `2` | `[read_file:ok,append_log:failed(tool.unavailable)]` | `completed` | `0` | — |
| `timeout-unknown` | `2` | `[read_file:ok,append_log:outcome_unknown(tool.timeout)]` | `completed` | `1` | — |
| `circuit-breaker` | `4` | `[read_file:failed(tool.file_not_found),read_file:failed(tool.file_not_found),read_file:not_run,next_run,read_file:failed(tool.file_not_found),read_file:failed(tool.file_not_found),read_file:not_run]` | `completed` | — | — |
| `budget` | `2` | `[read_file:ok]` | `completed` | — | — |
| `model-unavailable` | `0` | `[]` | `error:model.unavailable` | — | — |
| `model-fallback` | `1` | `[read_file:ok]` | `completed` | — | — |
| `refusal` | `0` | `[]` | `error:model.refusal` | — | — |
| `empty-answer` | `0` | `[]` | `error:model.empty_response` | — | — |

<!-- r11-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（标准库单文件） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal`、`transient`、`backoff` | `normal`、`transient` | 退避由框架完成，带随机抖动，不再打印时间轴。 |
| `attempt-limit` | `attempt-limit` | — |
| `missing-file`、`permanent`、`invalid-input`、`permission-denied` | `missing-file` | 不可重试的类别只演示一个；权限拒绝见第 3 章。 |
| `retry-after`、`retry-after-too-long` | `retry-after` | 框架的工具重试不看 `Retry-After`。 |
| `append-ok`、`append-unknown` | `non-idempotent`、`timeout-unknown` | 非幂等工具不重试；超时报告 `outcome_unknown`。 |
| `call-budget`、`shared-budget` | `budget`、`circuit-breaker` | `RunBudget` 数逻辑调用，不数重试；熔断按运行计。 |
| `wait-budget`、`deadline`、`resume-budget`、`resume-cooldown`、`resume-expired` | （无） | 等待额度、截止时间、跨暂停的账本没有对应的框架设施，仍归应用（见下一节）。 |
| `cancelled-backoff`、`revoked-backoff` | （无） | 取消见第 26 章，撤权见第 3 章。 |
| （无） | `timeout-retry`、`model-unavailable`、`model-fallback`、`refusal`、`empty-answer` | 超时重试与模型失败。 |
| 21 个场景、13 项测试 | 14 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 9 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R11
python3 scripts/generate-learn-agent-rust-figures.py --lesson R11
python3 scripts/verify-agent-longrun-adk.py --lesson R11 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 按错误类别和工具副作用决定重试；一次调用内有限次数、带抖动的退避；模型只看到一个结果。 | 给自己的错误选对类别；给工具声明对副作用。 |
| 工具超时；非幂等工具超时报告 `outcome_unknown`。 | 结果未知以后的核对与补做（专题 2）。 |
| 熔断（一次运行内）；`RunBudget` 限制逻辑调用数。 | 跨运行、跨暂停的总账；整个任务的截止时间与等待额度。 |
| 模型回退 `FallbackLlm`；拒答、空回答以明确的错误结束运行；模型客户端按服务端的等待时间重试。 | 工具调用遵守服务端的 `Retry-After`；拒答以后换说法、换模型还是交给人。 |

旧版自己写的截止时间、等待额度和“暂停后带回账本”在框架里没有直接对应：`RunBudget` 有 `max_wall_time`，但它按真实时钟计，而且每次运行重新开始。一个任务分几次运行完成时，总账要由应用记在运行之外，第 25 章开始讲怎样把任务和运行持久化。

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的错误分类、工具重试、超时、熔断与模型失败，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 默认可重试的类别 | [`adk-core/src/error.rs` · `RetryHint::for_category`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/error.rs#L191-L198) | `RateLimited`、`Unavailable`、`Timeout` 默认可重试，其余默认不重试；工具也可以在错误上自己给出提示 |
| 重试预算与退避 | [`adk-core/src/tool.rs` · `RetryBudget::backoff_delay`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/tool.rs#L749-L760) | 第 k 次重试的上限是 `delay × 2^(k-1)`（不超过 `max_delay`），实际等待在上限的后一半里随机取 |
| 只重试没有副作用的调用 | [`adk-agent/src/llm_agent.rs` 第 3475 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/llm_agent.rs#L3475) | 只读或幂等的工具才套用重试预算；之后逐次执行，可重试的错误或超时才再试，只看退避不看 `Retry-After` |
| 超时后的“结果未知” | [`adk-agent/src/llm_agent.rs` 第 3606 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/llm_agent.rs#L3606) | 执行中途被打断（超时或 panic）的非幂等调用报告 `outcome_unknown`，提醒先核对再调用 |
| 熔断 | [`adk-agent/src/llm_agent.rs` · `CircuitBreakerState`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/llm_agent.rs#L2564-L2568) | 按工具名计连续失败的调用，到阈值后短路；每次运行重新创建，熔断前的一次成功会清零 |
| 模型回退 | [`adk-model/src/fallback.rs` · `FallbackLlm`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-model/src/fallback.rs#L235-L238) | 主模型在可重试的失败、模型不存在、额度用完时交给下一个模型；每次尝试都计入运行预算 |
| 拒答结束运行 | [`adk-agent/src/llm_agent.rs` 第 991 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/llm_agent.rs#L991) | 拒答和格式错误的工具调用都不算回答，运行以错误结束；空回答是 `model.empty_response` |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **把“临时失败”当成“可以重做”。** 还要看工具有没有副作用；非幂等的写入不会被重试。
- **靠错误文字判断能不能重试。** 框架看的是错误上的重试提示（默认由 `ErrorCategory` 推出），由工具作者决定。
- **以为写操作超时就是“没写进去”。** 它是 `outcome_unknown`：可能已经生效，先核对再说。
- **以为工具重试会遵守 `Retry-After`。** 工具重试只看退避，服务端的等待要求要自己处理（模型客户端那一层会遵守）。
- **以为运行预算也限制了重试。** `RunBudget` 数的是逻辑调用，重试由重试预算限。
- **以为熔断是全局的。** 它只在一次运行内有效，下一次运行重新计数。
:::

<!-- transfer-thinking:start -->

## 迁移思考：未知结果需要对账

写操作返回超时，能否按网络错误直接重试？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

先问效果是不是已经发生。非幂等的写入超时，框架给的是 outcome_unknown，不会自动重试；有幂等身份就按约定查询或重放，没有就核对结果或交给人。

把“失败”和“结果未知”分开，恢复策略才不会制造第二笔业务。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

能不能重试取决于两件事：错误会不会自己消失，操作能不能安全地再做一次。ADK-Rust 把这两件事落在 `ErrorCategory` 和 `ToolEffect` 上：只读或幂等的工具遇到可重试的错误或超时，在一次调用内按带抖动的退避有限次重试，模型只看到一个结果；非幂等工具超时得到 `outcome_unknown`，交给应用核对。熔断和运行预算让重试停下，`FallbackLlm` 处理模型不可用，拒答和空回答以明确的错误结束。截止时间、跨运行的账本、工具调用的 `Retry-After` 和结果未知后的对账，仍然要应用自己负责。

## 检查理解

1. `transient` 里工具执行了 3 次，模型为什么只看到 1 个结果？

   <details><summary>参考答案</summary>

   重试发生在 `LlmAgent` 内部，对模型来说是同一个调用 `read-1`。框架只把最后成功的那次结果交给模型，失败的两次不会出现在对话里。

   </details>

2. `non-idempotent` 的错误明明是可重试的“暂时不可用”，为什么只执行了 1 次？

   <details><summary>参考答案</summary>

   追加日志声明为 `NonIdempotent`，再做一次可能多写一行。框架只重试只读或幂等的工具，所以把失败直接交给模型。

   </details>

3. `timeout-unknown` 为什么不报“失败”，而报“结果未知”？

   <details><summary>参考答案</summary>

   超时时框架不知道工具做到了哪一步。这次追加其实已经写进了文件。对非幂等工具，框架只能说“可能已经生效”，让调用方先核对，而不是当作失败重做。

   </details>

4. `budget` 把工具调用限制为 1 次，为什么工具执行了 2 次、运行还能完成？

   <details><summary>参考答案</summary>

   `RunBudget` 数的是逻辑调用。第一次失败后的重试属于同一个调用，不另算一次。重试的开销由重试预算限制。

   </details>

5. 服务返回限流并要求 5 秒后再来，框架会等 5 秒吗？

   <details><summary>参考答案</summary>

   工具重试不会，它只按退避等待，`retry-after` 场景里第二次执行远早于 5 秒。要遵守服务端的等待要求，得在工具或应用里自己处理，并且仍受任务的截止时间约束。模型请求那一层不同：adk-model 的客户端会按服务给的时间等待（不超过 60 秒）。

   </details>

## 参考资料

- [AWS：Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)：超时、重试层次、带抖动的退避。
- [AWS：Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)：带业务身份的幂等请求。
- [RFC 9110 · Retry-After](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3)：服务端建议的等待时间。
- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：错误分类、工具重试、熔断与 `FallbackLlm` 的实现。

下一章是[第 25 章：持久化任务系统](./task-system.md)：把任务和运行保存下来，进程退出以后还能接着做。
