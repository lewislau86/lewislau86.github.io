---
title: "专题 5：固定工作流与目标控制"
description: "外层是应用的固定步骤（冻结合同、执行、独立验收、交接），中间的执行循环交给 ADK-Rust 3.0 的 LoopAgent；验收者每轮重读真实文件，停滞、受阻、轮数或预算用完就交接，继续时累计额度不清零。对照 adk-harness 的目标引擎：完成只和它的检查一样可靠。"
pageClass: learn-agent-rust-course
prev:
  text: 专题 4 · 生产准入与演练
  link: /learn-agent-rust/production-readiness
next:
  text: 专题 6 · Agent RSI 与受控自我改进
  link: /learn-agent-rust/agent-rsi
---

# 专题 5：固定工作流与目标控制

[课程总览](./index.md) · [学习路径](./learning-path.md) · [课程架构](./architecture.md)

::: tip 本章学习目标
- 划清固定业务步骤与内部执行循环的责任：哪些步骤由应用写死，哪些交给框架的循环。
- 分开记录“执行者说完成了”“合同满足了”“这一轮怎样结束的”，以真实文件决定能否完成。
- 给继续执行设置停滞判断、轮数上限和跨运行的累计额度，停下时留一份可接手的交接记录。

**前置：** [第 21 章：评估、反思与有界修复](./evaluator-reflection.md)（`LoopAgent` 与评估者）、[第 24 章：错误分类与恢复](./error-recovery.md)。

**实践方式：** 下载<a href="/learn-agent-rust/workflow-and-goal-control.zip" download>完整 workflow-and-goal-control.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥，对照场景需要 `sh` 与 `grep`。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 serde 和标准库自己写控制器：冻结的合同、每轮的执行与验收、累计预算（模型、工具、字节、轮次）、停滞判断、交接记录，覆盖 22 种停止原因，可从 git 标签 `learn-agent-rust-v1` 取得。新版的执行循环交给 adk-agent 的 `LoopAgent`，一次运行的预算交给 `RunBudget`；合同、独立验收、累计额度和交接仍是应用代码。另加 adk-harness（Beta）目标引擎的对照。[对应表](#old-scenarios)列出了场景的变化。
:::

让一个执行者读库存文件，写出核对表。它说“完成了”，程序也没有报错。打开 report.txt，只有苹果和梨，没有总计。

这次运行结束了，用户的目标还没完成。直接收工会交付残缺的结果；把“继续直到完成”写成无限循环，又可能让执行者一遍遍写同一份错表。

第 21 章已经用 `LoopAgent` 加评估者做过“写—评—改”。这一章往外再走一步：循环外面还有一层应用自己的固定步骤。它在循环开始前冻结合同，在循环结束后（不管是怎样结束的）再独立验收一次，没完成就写交接记录；“继续”跨运行时，额度不清零。

<LearnAgentRustMap active="workflow-and-goal-control" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#workflow-and-goal-control)下载；解压后进入 `chapters/workflow-and-goal-control/`，或在代码库根目录运行 `python3 run.py run P05`。

<!-- experiment-library:end -->

::: info 本章实验状态
`LoopAgent`、`LlmAgent`、`CustomAgent`、`RunBudget`，以及 adk-harness 的 `GoalSpec`、`UntilCheckAgent`、评分模型的调用与解析都是 ADK-Rust 的真实实现；文件读写真实发生，对照场景的 `until` 命令真的作为子进程运行。执行者和评分模型是按规则回复的替身。一个进程，跨进程续跑没有演示。adk-harness 在 ADK-Rust 3.0 里是 Beta。
:::

## 1. 先运行：十二个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd workflow-and-goal-control
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/p05-summary.txt

`outcome` 是外层给出的结果：`satisfied`（合同满足）、`handoff`（没完成，交接）、`blocked`（输入缺失、不能解析或执行中被改，交给人）；最后三个对照场景写成 `goal:目标状态`。`model_calls` 是执行者一共调用了几次模型，`accepted` 是应用的独立验收是否通过，`report` 是 report.txt 最后的内容（`,` 表示换行，`[-]` 表示没有这个文件）。

## 2. 先写一份合同

<<< @/public/learn-agent-rust/code/workflow-and-goal-control/src/main.rs#contract

准备步骤读 source.txt，冻结期望值：apples=7、pears=11、total=18，并记下当时输入的内容。完成条件在执行之前定下来，执行者改不了它。验收重新读两个真实文件：

| 观察到的情况 | 判断 | 外层怎么办 |
| --- | --- | --- |
| 三个字段各出现一次、都对，输入没变 | 满足 | 完成 |
| 缺字段、数字错、字段重复 | 可修复 | 还有轮数、有进展就再来一轮 |
| 输入缺失、不能解析，或执行期间被改了 | 受阻 | 交给人 |

可修复只表示“还有希望”，不保证下一轮能修好。输入变了算受阻，因为合同是按旧输入定的，用哪一份要人决定。

执行者是按脚本回复的替身：它不读输入，每一轮直接写下一份脚本里的报告。`read_source` 工具挂着，换成真实模型时才会用到；验收只看文件，执行者是怎样写出来的不影响判断。

## 3. 外层固定，循环交给框架

<<< @/public/learn-agent-rust/code/workflow-and-goal-control/src/main.rs#workflow

外层四步是普通的 Rust 代码：准备 → 执行循环 → 独立验收 → 完成或交接。中间的执行循环是 `LoopAgent`，每一轮先运行执行者，再运行验收者：

<<< @/public/learn-agent-rust/code/workflow-and-goal-control/src/main.rs#acceptance

验收者不看执行者说了什么，只看文件。满足或受阻就上报（escalate）结束循环；可修复但对的字段没超过此前最好的一轮，判定停滞，也上报停下；有进展就让循环进入下一轮。

为什么外层不写成 `SequentialAgent`？可以，但内层循环的上报会一路传到外层，让后面的“独立验收、交接”步骤也不运行（[第 23 章](./pattern-composition.md)演示过，需要一个适配器把上报清掉）。本章把固定步骤留在应用代码里，循环怎样结束都不影响它们。

## 4. 执行者说完成了，不算数

<<< @/public/learn-agent-rust/outputs/p05-false-final.txt

第一轮执行者写了 apples 和 pears，说“完成了”。验收者读文件：2/3 个字段对，可修复，再来一轮。第二轮写对了，满足，循环结束；外层再验收一次，确认满足。执行者两次都说“完成了”，只有第二次是真的。

**停滞。** `wrong-total` 的执行者每次都把总计写成 17：第一轮 2/3 对，第二轮还是 2/3，验收者判定停滞，上报停下。外层验收不通过，写交接记录。多给十轮也只是重复同一个错。

**轮数用完。** `loop-cap` 的执行者每轮多对一个字段，有进展，但循环只给了 2 轮。`LoopAgent` 轮数用完时安静地结束，不报错，也没有人上报；外层照样独立验收，发现不满足，写交接记录。外层不能因为循环“正常结束”就当成完成。

**输入变了。** `changed-source` 里合同冻结之后，有人把苹果改成了 8。执行者照旧写了 7、11、18，验收者发现输入变了，判定受阻，交给人。

**已经满足、没有输入。** `already-satisfied` 在准备时就发现报告已经满足合同，一次模型都不调用；`missing-source` 没有输入，冻结不了合同，直接交给人。输入不能解析（比如缺 apples 那一行）走同一条路径，没有单独的场景。

## 5. 运行预算与累计额度

执行者每一轮调用两次模型：一次写报告，一次说“完成了”。`model-budget` 给这次运行设了 `RunBudget` 模型调用上限 3：第一轮用掉 2 次，第二轮第 3 次调用写出了 apples 和 pears，第 4 次调用在发出之前被拦下，运行以 `budget.model_calls` 错误结束。外层照样验收，不满足，交接，原因写明是预算用完。

`continue-budget` 前半段和它一样，外层写下交接记录；用户读了记录，说“继续”：

<<< @/public/learn-agent-rust/outputs/p05-continue-budget.txt

`RunConfig` 里只给 `RunBudget` 时，`Runner` 每次运行新建一个计数器（[第 23 章](./pattern-composition.md)提过）。新的一次运行如果照样给 3 次，“继续”就成了无限续命。同一进程里可以把同一个 `budget_tracker` 传给下一次运行来共用计数器，但它只在内存里，进程退出就没了。所以本章由应用另记一笔累计额度：总共 5 次，第一次运行用了 3 次，第二次只给剩下的 2 次。第二次运行用完这 2 次仍然没写对，再次交接。

累计的只有模型调用。轮数上限每次运行重新算，第二次运行又有 3 轮；停滞判断用的“此前最好”记在验收者的内存里。真正跨进程续跑时，累计额度和这些进度都要存到应用自己的存储里，本章只在一个进程里演示。

交接记录写在 handoff.json 里：结果、原因（运行怎样结束、对了几个字段）、冻结的合同、当时的报告、已经用了几次模型调用，给接手的人看。

## 6. 对照：目标引擎（Beta） {#goal-engine}

adk-harness 有一个目标引擎：给目标配一条 `until` 命令（退出码 0 算通过）、一份评分标准，或者两者都配（命令通过后才评分）。`UntilCheckAgent` 每一轮检查一次；完成、轮数或评分次数用完、目标被取消，都会上报结束循环。

<<< @/public/learn-agent-rust/code/workflow-and-goal-control/src/main.rs#goal

| 场景 | 检查 | 目标状态 | 独立验收 |
| --- | --- | --- | --- |
| `goal-until-pass` | `grep -qx 'total=18' report.txt` | 第 2 轮 done | 通过 |
| `goal-until-exhausted` | 同上，执行者一直写 17 | 3 轮后 exhausted | 不通过 |
| `goal-rubric-fooled` | 评分标准“列出了苹果和梨”“总计等于两者之和”，评分模型很宽松 | 第 1 轮 done | 不通过 |

<<< @/public/learn-agent-rust/outputs/p05-goal-rubric-fooled.txt

`until` 命令只检查了总计那一行，评分模型只看有没有 apples 和 pears。目标引擎忠实地执行了它们：命令通过就是 done，评分说通过就是 done。`goal-rubric-fooled` 里总计是 17，评分模型却全部给了通过，目标状态是 done，应用的独立验收不通过。

目标状态也很粗：只有运行中、完成、耗尽、取消四种，“为什么没完成”要看目标记录里的 `last_check`（命令的退出码）和 `last_grade`（评分结果）。完成只和检查一样可靠；检查越接近合同本身（比如用一个核对全部字段的脚本当 `until`），越值得信。

目标引擎也有停滞检测（连续 3 次检查结果相同，或一轮没有调用工具），但只在挂上 adk-kernel 时生效，而且是把运行挂起等人，不是上报结束；本章没有挂。

![左边是应用的固定步骤：准备时冻结合同，中间的执行循环交给 LoopAgent（执行者写、验收者重读真实文件，满足、受阻或停滞就停，轮数有上限），循环结束后外层再独立验收一次，满足才算完成，否则写交接记录；右边是继续与完成由谁说了算：运行预算默认每次运行从零开始，继续时应用另记累计额度；目标引擎按 until 命令或评分模型判断完成，宽松的评分模型会放过错的报告，独立验收仍然需要。](/learn-agent-rust/figures/p05-outer-steps.svg)

左边是应用的固定步骤与框架的循环，右边是继续与完成由谁说了算；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- p05-results:start -->

| 场景 | 结果 | 模型调用 | 独立验收 | report.txt |
| --- | --- | --- | --- | --- |
| `normal` | `satisfied` | `2` | — | `[apples=7,pears=11,total=18]` |
| `false-final` | `satisfied` | `4` | — | `[apples=7,pears=11,total=18]` |
| `wrong-total` | `handoff` | `4` | — | `[apples=7,pears=11,total=17]` |
| `loop-cap` | `handoff` | `4` | — | `[apples=7,pears=11]` |
| `changed-source` | `blocked` | `2` | — | `[apples=7,pears=11,total=18]` |
| `already-satisfied` | `satisfied` | `0` | — | `[apples=7,pears=11,total=18]` |
| `missing-source` | `blocked` | `0` | — | `[-]` |
| `model-budget` | `handoff` | `3` | — | `[apples=7,pears=11]` |
| `continue-budget` | `handoff` | `5` | — | `[apples=7,pears=11,total=17]` |
| `goal-until-pass` | `goal:done` | `4` | `yes` | `[apples=7,pears=11,total=18]` |
| `goal-until-exhausted` | `goal:exhausted` | `6` | `no` | `[apples=7,pears=11,total=17]` |
| `goal-rubric-fooled` | `goal:done` | `2` | `no` | `[apples=7,pears=11,total=17]` |

<!-- p05-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（自写控制器） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal` | `normal` | — |
| `continue-success`、`wrong-total`（收到反馈后补齐或改正） | `false-final` | 执行循环交给 `LoopAgent`；新版的 `false-final` 是“说完成了，其实缺一行，下一轮补上”。 |
| `false-final`（只说完成、不写文件）、`no-progress`、`invalid-report` | `wrong-total` | 停滞由验收者判断（对的字段没超过此前最好）；新版的 `wrong-total` 一直写错总计。字段重复由单元测试覆盖。 |
| `episode-limit` | `loop-cap` | `LoopAgent` 轮数用完时安静结束，外层照样验收。 |
| `changed-source` | `changed-source` | — |
| `already-satisfied` | `already-satisfied` | — |
| `missing-source`、`malformed-source` | `missing-source` | 冻结不了合同就交给人；不能解析走同一条路径，没有单独场景。 |
| `model-budget`、`exact-budget` | `model-budget` | 一次运行的上限交给 `RunBudget`。 |
| （无） | `continue-budget` | 新增：继续时框架预算清零，应用的累计额度不清零。 |
| `tool-budget`、`byte-budget` | （无） | `RunBudget` 也能限工具调用（`max_tool_calls`）；字节预算本章没有演示。 |
| `missing-final` | （无） | 新版不看执行者的结束语，只看文件。 |
| `explicit-handoff` | （无） | 新版的执行者没有主动请求交给人的通道。 |
| `denied-path` | （无） | 路径权限见[第 3 章](./permissions.md)。 |
| `tool-write-failed`、`model-error`、`valid-then-model-error`、`cancelled-after-read` | （无） | 工具失败、模型失败见[第 24 章](./error-recovery.md)，取消见[第 26 章](./background-tasks.md)；本章不逐个演示。交接原因会写明运行以哪个错误码结束。 |
| （无） | `goal-until-pass`、`goal-until-exhausted`、`goal-rubric-fooled` | 新增：adk-harness（Beta）目标引擎的对照。 |
| 22 个场景 + 2 个命令行拒绝 | 12 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 12 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-capstone-adk.py --lesson P05
python3 scripts/generate-learn-agent-rust-figures.py --lesson P05
python3 scripts/verify-agent-capstone-adk.py --lesson P05 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| `LoopAgent`：按轮运行执行者与验收者，有人上报就停，轮数用完安静结束。 | 冻结合同；验收者怎样判断满足、受阻、停滞；循环结束后再独立验收。 |
| `RunBudget`：一次运行的模型调用上限，超了在发出前拦下；传入同一个计数器可在进程内跨运行共用。 | 跨进程的累计额度；交接记录。 |
| 目标引擎（Beta）：每轮跑 `until` 命令或评分，完成或耗尽就停。 | 让检查足够接近合同；不把目标状态当成验收。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的执行循环、运行预算与目标引擎，在 ADK-Rust 里分布在这几处（adk-harness 为 Beta）：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 执行循环 | [`adk-agent/src/workflow/loop_agent.rs` · `LoopAgent`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/workflow/loop_agent.rs#L18-L28) | 依次运行子 Agent，直到有人上报（escalate）或轮数用完；轮数用完时安静地结束，不报错 |
| 运行预算 | [`adk-core/src/budget.rs` · `RunBudget`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/budget.rs#L128-L160) | 一次运行里模型调用、工具调用、费用、墙钟的上限；每次运行新建计数器 |
| 目标与检查命令 | [`adk-harness/src/goal.rs` · `GoalSpec`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/goal.rs#L248-L261) | 目标文字、`until` 命令（退出码 0 算完成）、评分标准、最多几轮 |
| 每轮的检查 | [`adk-harness/src/goal.rs` · `UntilCheckAgent::finish_check`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/goal.rs#L1251-L1343) | 先跑 `until` 命令，通过了再让评分模型打分；都通过算完成，轮数用完算耗尽 |
| 评分模型 | [`adk-eval/src/outcome.rs` · `OutcomeGrader::grade`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-eval/src/outcome.rs#L221-L273) | 把任务、标准和交付物交给模型，读回每条标准是否通过；读不懂回复时全部算失败 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **把执行者的“完成了”当完成。** 完成看真实产物与冻结的合同。
- **把循环正常结束当完成。** `LoopAgent` 轮数用完时不报错；外层要自己验收。
- **以为多给几轮就能修好。** 没有进展的重试只是重复同一个错；要判断停滞。
- **以为“继续”有新预算。** 框架的预算默认每次运行从零计数；要累计，就共用计数器或由应用记账。
- **把目标引擎的 done 当验收。** 它只和 `until` 命令或评分模型一样可靠。
:::

<!-- transfer-thinking:start -->

## 迁移思考：继续必须消耗有限资源

把最大轮次调得很大、每次“继续”都重新给足预算，就能保证最终完成吗？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不能。写不对总计的执行者，多给十轮也是重复同一个错；本章的验收者看到“对的字段没超过此前最好”就停下交接。框架的预算默认按一次运行算，用户说“继续”时新的运行从零开始，所以应用要另记累计额度，续跑只能用剩下的部分。停下来留一份写清停在哪里的交接记录，比无限重来更有用。

把“目标达标”“执行状态”“资源消耗”分开记录：完成看真实产物，继续看进展，额度跨运行累计。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

固定的业务步骤留在外层应用代码里：执行前冻结合同，循环结束后（不管是满足、受阻、停滞、轮数用完还是预算用完）再独立验收一次，没完成就写交接记录。中间的执行循环交给 `LoopAgent`，验收者每轮重读真实文件，不信执行者的话。框架的预算默认按一次运行算，“继续”时要由应用记住累计额度。目标引擎能按命令或评分自动判断完成，但它的 done 只和检查一样可靠。

## 检查理解

1. `false-final` 里执行者第一轮也说“完成了”，为什么还要再来一轮？

   <details><summary>参考答案</summary>

   验收者不看执行者说了什么，只读真实文件：报告缺 total，2/3 个字段对，判为可修复，循环进入下一轮。

   </details>

2. `loop-cap` 的循环没有报错就结束了，外层为什么还写了交接记录？

   <details><summary>参考答案</summary>

   `LoopAgent` 轮数用完时安静结束，不代表目标完成。外层独立验收发现只有 2/3 个字段对，于是交接。

   </details>

3. `continue-budget` 里第二次运行为什么只能调用 2 次模型？

   <details><summary>参考答案</summary>

   框架的 `RunBudget` 每次运行从零开始；应用另记累计额度，总共 5 次，第一次运行用了 3 次，第二次只给剩下的 2 次。

   </details>

4. `changed-source` 的报告和冻结的合同完全对得上，为什么既不算满足，也不算可修复？

   <details><summary>参考答案</summary>

   合同是按冻结时的输入定的，输入在执行期间变了。按旧合同算满足，交付的却可能是过时的数字；让执行者按新输入重写，又等于悄悄换了合同。用哪一份要人决定，所以判为受阻。

   </details>

5. `goal-rubric-fooled` 的目标状态是 done，为什么还说没完成？

   <details><summary>参考答案</summary>

   评分模型只看有没有苹果和梨两行，没核对总计，把错的报告判为通过。目标引擎忠实执行了这个检查；按冻结的合同独立验收，总计是 17，不满足。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：`LoopAgent`、`RunBudget`、adk-harness 的目标引擎与 adk-eval 的评分模型。
- Anthropic：[Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)（2025-11-26）：交接材料与逐项推进。
- [第 21 章：评估、反思与有界修复](./evaluator-reflection.md)：`LoopAgent` 加评估者的基本形态。

下一章：[专题 6：Agent RSI 与受控自我改进](./agent-rsi.md)。当“改进”本身也交给程序去搜索时，怎样让门控不被绕过。
