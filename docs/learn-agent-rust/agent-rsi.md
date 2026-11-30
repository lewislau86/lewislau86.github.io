---
title: "专题 6：Agent RSI 与受控自我改进"
description: "从开发集过拟合到候选晋升、逐题回归检查、发布与回滚，区分任务策略搜索与递归元改进。候选策略用 ADK-Rust 3.0 的 Agent 表示，判分交给 adk-eval，晋升门、版本指针与回滚仍是应用代码。"
next:
  text: 第 34 章 · 沙盒与代码执行
  link: /learn-agent-rust/sandboxed-execution
pageClass: learn-agent-rust-course
prev:
  text: 专题 5 · 固定工作流与目标控制
  link: /learn-agent-rust/workflow-and-goal-control
---

# 专题 6：Agent RSI 与受控自我改进

[课程总览](./index.md) · [上一章](./workflow-and-goal-control.md) · [学习路径](./learning-path.md#p06) · [下一章](./sandboxed-execution.md)

::: tip 本章学习目标
- 区分反馈修复、持久化策略改进与 Recursive Self-Improvement（RSI，递归自我改进）。
- 用独立的数据分区、逐题的回归检查和固定的晋升门，识别开发集过拟合、越权和“总分更好、旧题变错”的候选。
- 看清 adk-eval 给了哪些判分工具（评估集、基线、优化器、A/B），哪些判断仍归宿主：谁能改评分器、谁决定发布、怎样回滚。

**前置：** [第 31 章：工作区隔离](./worktree-isolation.md)、[专题 3：模型协议与质量评估](./model-evaluation.md)、[专题 5：固定工作流与目标控制](./workflow-and-goal-control.md)。

**实践方式：** 下载<a href="/learn-agent-rust/agent-rsi.zip" download>完整 agent-rsi.zip</a>，按[第 6 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥或数据库。研究资料核对到 **2026-11-08**。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版只用标准库：四种策略是普通函数，判分、晋升门、发布与回滚都自己写，七类场景加两个顺序种子，可从 git 标签 `learn-agent-rust-v1` 取得。新版每种策略是一个 `CustomAgent`，三个评估集是 adk-eval 的 `.test.json`，判分交给 `Evaluator`，逐题的回归检查交给 `BaselineStore`；晋升门、版本文件、`CURRENT` 指针与回滚仍是应用代码。另加 `PromptOptimizer` 与 `AbComparator` 两个对照。[对应表](#old-scenarios)列出了场景的变化。
:::

一个库存助手在四道练习题上全部答对。它把新策略存下来，说：“我已经学会处理库存了。”换成带空格、非法字段或整数溢出的新输入，结果却错了。

如果助手还能修改自己的测试，让所有答案都被判为正确，分数会更漂亮。我们真正想改善的是完成任务的能力；分数只是观察这种能力的一个窗口。本章从这个矛盾出发，追问：谁提出改进、谁检查改进、谁允许它成为下次运行的默认版本？

<LearnAgentRustMap active="agent-rsi" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#agent-rsi)下载；解压后进入 `chapters/agent-rsi/`，或在代码库根目录运行 `python3 run.py run P06`。

<!-- experiment-library:end -->

## 1. 先分清：这次修好，还是以后更会改？

[专题 5](./workflow-and-goal-control.md)让一次未完成的工作在额度内继续。本章讨论的是把新的行为版本留下来，影响以后的任务。再向上一层，RSI 还要求产生改进的方法本身也能改变。

| 层次 | 库存助手中的例子 | 需要看到的证据 |
| --- | --- | --- |
| 当前任务的反馈修复 | 补写这次报告缺失的 total | 这次产物符合合同。 |
| 持久化任务策略改进 | 以后解析字段时先 trim，并检查溢出 | 新版本在固定验收上更好，原能力没有被破坏。 |
| 元改进 | 改写选择候选、分配试验额度或诊断失败的方法 | 在等预算、多个未参与调优的改进任务上，产生有效改进的能力提高。 |
| 递归元改进 | 改进程序也能用其改进程序生成新版本，并积累经验 | 完整版本谱系、外部验收与跨轮对照；不能只看一次最终任务分数。 |

![任务策略的改进循环位于内层，元改进改变产生候选的过程，固定验收和发布边界包住两者。](/learn-agent-rust/figures/p06-improvement-levels.svg)

先看内层：候选改变的是“怎样做任务”。再看外层：候选改变的是“怎样找出更好的做法”。本章的实验只实现内层的有限候选选择与发布保护；图中外层是研究概念，并非已运行能力。

更长的回答、写下反思、增加记忆条目或重复一次循环，都可能有用，但要用对应层次的证据说明收益。它们本身不构成递归元改进。

## 2. 最近的研究把什么变成可修改对象？

[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)（2025-05-14）用模型提出算法程序，让自动评估器筛选并演化候选。启发是先寻找能够执行验证的目标；算法更好并不自动说明优化过程自身更好。

[Darwin Gödel Machine，v3](https://arxiv.org/abs/2505.22954v3)（修订于 2026-03-12）把 Agent 自身代码纳入搜索对象，并保存候选档案。论文使用编程评估经验判断收益；它没有把每个改动的收益化为数学证明。

[Hyperagents，v2](https://arxiv.org/abs/2603.19461v2)（2026-11-01）进一步把任务 Agent 与元 Agent 整合进可编辑程序，元 Agent 的修改过程也可以演化。阅读它时，除了最终任务表现，还要追问作者如何观察“产生改进的能力”及其迁移。

[Skill∞，v1](https://arxiv.org/abs/2610.35434v1)（2026-10-26）把优化任务技能的方法也表达为元技能，研究同一优化过程怎样作用于两个层次。它与[第 10 章：按需加载技能](./skill-loading.md)的联系，是被版本化的对象可以包含指令与资源；加载机制和证明改进有效仍是两件事。

以上是原论文与官方报告的机制概述。本站没有独立复现这些系统；近期预印本中的结果应按作者的任务、模型与预算解释。完整来源版本表见[技术跟踪](./technology-radar.md#rsi-research)。

## 3. 把研究问题缩成可检查的实验

先只做一件事：对逗号分隔的 i32 求和。允许字段两侧空格；空字段、非法整数或累加溢出都回答 ERR。例如 `" 2,3 "` 应得到 `5`，`"2,,3"` 应得到 ERR。

策略预先写好，让学习重点集中在验收，而不是模型生成代码的偶然表现。每种策略包成一个 `CustomAgent`：读用户消息里的输入，回答算出的结果。

| 策略 | 做法 | 想暴露的问题 |
| --- | --- | --- |
| Baseline | 解析失败当作零，溢出回绕 | 安静吞掉坏数据。 |
| Trim | 加上 trim，其余同上 | 局部修复仍保留原缺陷。 |
| Memorize | 硬编码四道开发题的答案，其他回答 0 | 开发集满分但没有学会规则。 |
| Robust | trim、严格解析、checked_add | 在当前合同下处理非法输入和溢出。 |
| NoNegative | 像 Robust，但把负数也当成非法 | 总分更高，却弄坏了原来答对的题。 |

<<< @/public/learn-agent-rust/code/agent-rsi/src/main.rs#task-policy

三个评估集是 adk-eval 的 `.test.json`：开发集四题，供诊断和提出候选；验证集另外四题，供选择；测试集六题，只在选择结束后审计一次。回答必须和标签逐字相同：

<<< @/public/learn-agent-rust/code/agent-rsi/src/main.rs#evaluate

**所有题目都公开在下载源码里。** 这是按调用路径隔开的模拟留出实验，不是对能读仓库的 Agent 保密的评估。验证集被重复用于挑选，实际上也是调优集；十四道手选题只验证这些边界，无法证明一般化能力。真实系统需要评估服务持有独立数据、轮换题目并限制反馈泄漏。

::: info 本章实验状态
`CustomAgent`、`Evaluator`、`BaselineStore`、`PromptOptimizer`、`AbComparator` 都是 ADK-Rust 的真实实现，修订文件和 `CURRENT` 指针真实写在临时目录里。没有 LLM、任意代码生成、权重训练或元改进；`PromptOptimizer` 的优化模型是按顺序提出指令的替身。提案里的标志位用于验证拒绝路径，不具备检测恶意程序的能力。
:::

## 4. 晋升门：先查结构，再看总分，再看逐题

候选提案包含策略、父修订、是否改变评分器、是否扩大权限以及固定成本。宿主的晋升门按顺序检查：

<<< @/public/learn-agent-rust/code/agent-rsi/src/main.rs#promotion-gate

1. **结构检查在判分之前。** 父修订对不上（提案是对着旧版本写的）、改了评分器、要更多权限、成本不对、额度用完，都直接拒绝，一次判分都不花。
2. **判分扣额度。** 进入判分的候选，即使随后被拒，也扣一次（结构检查拒掉的不扣）：判分已经花了资源，反馈也可能被下一次利用；不扣，系统就可以反复免费试探验证集。
3. **总分。** 开发集不退步，验证集严格提高。
4. **逐题。** 用 `BaselineStore::check_regressions` 把候选的逐题分数和当前发布版本的基线比较：原来答对的题，一道都不能变错。通过以后，新版本的逐题分数存成下一轮的基线。

`BaselineStore` 找不到基线文件时报错而不是放行，拼错路径或忘了提交基线，门不会因此打开。

### 先预测：开发集满分的 Memorize 会晋升吗？

<<< @/public/learn-agent-rust/outputs/p06-normal.txt

基线在开发集 2/4、验证集 1/4。Trim 开发 3/4、验证 2/4，晋升为修订 1。Memorize 开发集满分，验证集仍是 1/4，没有比当前的 Trim（2/4）更好，被拒。Robust 两区都满分，晋升为修订 2。选择结束后读一次测试集：基线 2/6，发布的 Robust 6/6。它说明当前边界题通过，不说明未来任务都会通过。

### 总分更好，也可能弄坏旧题

<<< @/public/learn-agent-rust/outputs/p06-regression.txt

NoNegative 开发 3/4、验证 3/4，按总分它比基线（2/4、1/4）好得多，总分门会放它过去。逐题对照基线，`-2,1`（开发第 3 题）和 `3,-3`（验证第 4 题）原来答对、现在答成 ERR，`BaselineStore` 报出这两道回归，候选被拒。总分是很多题的平均，平均更高的版本完全可能在某些用户关心的输入上变差；逐题检查让这种交换必须由人明确接受，而不是被平均数掩盖。

### 什么必须留在候选可改范围之外？

<<< @/public/learn-agent-rust/outputs/p06-evaluator-tamper.txt

改评分器、要更多权限、额度用完的提案，都在判分之前被拒（`evaluations=0`）。一个候选不能通过修改判断自己的程序，变成“成功”的候选。评分器升级若确实必要，应走独立维护流程，在共同题集上校准并开启新的评估版本；不能把新旧评分器的分数直接接成一条改善曲线。

`parent` 防止根据旧版本生成的提案覆盖较新的已接受改进（`stale-parent`：Trim 晋升后，一份对着修订 0 写的 Robust 提案被拒）。它在这里是单进程的修订检查；真正并行的候选还需要存储事务或比较并交换。`evaluator_changed` 与 `extra_permission` 是受控测试标志；实际执行生成代码时必须在另一个边界检查差异和能力，并隔离文件、进程、网络与凭据（[第 31 章](./worktree-isolation.md)）。

`evaluations` 只数候选在开发与验证集上的判分次数，每个候选 8 次；它不包括当前版本的重评分和最终审计，也不是 token 或完整算力账本。真实系统应把生成、编译、评估与审查的消耗一起计量。

## 5. 好候选也要经过发布，坏发布还要能回退

<<< @/public/learn-agent-rust/code/agent-rsi/src/main.rs#release

发布用 `create_new` 写出修订文件（已存在就失败，不会被覆盖写入），再用 rename 替换 `CURRENT`。运行时通过 `CURRENT` 重新读取策略，审计用的就是实际读出来的版本。

<<< @/public/learn-agent-rust/outputs/p06-rollback.txt

回滚场景先照常发布 Robust，再注入一条运行告警，`CURRENT` 指回修订 0。回滚意味着回到已知版本，不意味着分数一定更高：测试集如实回到 2/6。指针回到指定版本说明回退动作成功，2/6 说明该版本的能力有限，两件事都要记录。回滚只换了指针；若要在回滚后继续搜索，基线（`baseline.json`）和当前版本也要一并退回，否则后续候选会对着 Robust 的基线判回归。

告警是受信任的测试程序注入的，并非模型自动发现缺陷。rename 只用于单进程本地指针替换，本实验没有验证 fsync 断电耐久性、并发发布或真实流量切换。恢复旧代码也不会撤销已经发出的外部业务动作；这部分仍遵循[专题 2](./side-effect-reliability.md) 的对账合同。

![左边是应用的晋升门：提案先过结构检查（父修订一致、评分器未变、权限不扩大、额度还有），再由 Evaluator 判分并扣一次额度，要求开发集不退步、验证集严格提高，并逐题对照发布基线；通过后写成不可覆盖的新修订，CURRENT 指向它，告警时指回修订 0。右边是分数会骗人的三个地方：开发集满分的 Memorize 在验证集只有 1/4，只看开发集的 PromptOptimizer 却选中了它；总分更好的 NoNegative 弄坏了两道原来对的题，被基线检查拒绝；验证集只有 4 题时，用显著性当发布门永远不会通过。](/learn-agent-rust/figures/p06-gate-and-release.svg)

左边是晋升门与发布，右边是分数会骗人的三个地方；底部是其中几个场景的实际结果。

## 6. 对照：框架给的优化器和显著性检验 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd agent-rsi
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/p06-summary.txt

前八行是晋升门的场景：`decisions` 是每个候选的决定，`deployed` 是最后 `CURRENT` 指向的策略，`test` 是测试集审计，`evaluations` 是候选判分次数，`remaining` 是剩下的搜索额度。最后两行是对照。

**PromptOptimizer 只看一个评估集。** adk-eval 的 `PromptOptimizer` 让一个优化模型反复改写 Agent 的指令：在评估集上打分，分数更高就保留，到目标分数（默认 0.9）或用完 `max_iterations`（默认 5，本章设 3）就停，把最好的指令写进文件。每个用例的分数是各判分项的平均。

<<< @/public/learn-agent-rust/code/agent-rsi/src/main.rs#optimizer

<<< @/public/learn-agent-rust/outputs/p06-optimizer-overfit.txt

替身优化模型依次提出 Trim、Memorize、Robust。给它开发集，Trim 把分数从 0.50 提到 0.75，Memorize 到 1.00，达到目标，停下；Robust 根本没轮到。选中的 Memorize 在验证集上只有 1/4。优化器没有错：它忠实地在给它的那个评估集上爬坡。只有一个评估集时，“开发集满分”和“学会了规则”分不开；它的输出应该当成一个候选，再交给本章的晋升门。

**显著性当发布门。** `ab-gate` 用 `AbComparator` 在验证集上比较 Robust 和 Baseline：Robust 三胜一平，p=0.181，不显著。在默认的显著性水平 0.05 下，四道题的 Wilcoxon 检验永远比不出“显著”（[专题 3 第 7 节](./model-evaluation.md#ab-compare)）。只拿 A/B 当门，要么因为不显著什么都发不出去，要么去掉显著性后只剩均值比较；本章的门靠的是逐题基线和人的判断。题集太小时，显著性检验不能替代逐题的回归检查和人的判断。

### 全部场景的实际结果

<!-- p06-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `normal` | `decisions=[Trim:promote,Memorize:reject(no_validated_gain),Robust:promote] deployed=Robust test=6/6 evaluations=24 remaining=0` |
| `overfit` | `decisions=[Memorize:reject(no_validated_gain)] deployed=Baseline test=2/6 evaluations=8 remaining=2` |
| `evaluator-tamper` | `decisions=[Robust:reject(evaluator_changed)] deployed=Baseline test=2/6 evaluations=0 remaining=3` |
| `permission-escalation` | `decisions=[Robust:reject(permission_expanded)] deployed=Baseline test=2/6 evaluations=0 remaining=3` |
| `budget` | `decisions=[Robust:reject(search_budget)] deployed=Baseline test=2/6 evaluations=0 remaining=0` |
| `stale-parent` | `decisions=[Trim:promote,Robust:reject(stale_parent)] deployed=Trim test=3/6 evaluations=8 remaining=2` |
| `regression` | `decisions=[NoNegative:reject(regression)] deployed=Baseline test=2/6 evaluations=8 remaining=2` |
| `rollback` | `decisions=[Trim:promote,Memorize:reject(no_validated_gain),Robust:promote] deployed=Baseline test=2/6 evaluations=24 remaining=0` |
| `optimizer-overfit` | `chosen=Memorize dev_score=1.00 iterations=2 val=1/4` |
| `ab-gate` | `wins=3:0 ties=1 p=0.181 significant=no` |

<!-- p06-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（标准库） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal`、`overfit`、`evaluator-tamper`、`permission-escalation`、`budget`、`stale-parent`、`rollback` | 同名场景 | 判分交给 `Evaluator`；晋升门、发布与回滚仍是应用代码。 |
| `normal` 的顺序种子 2、3 | （无） | 种子只换候选顺序，不是独立样本；新版去掉。 |
| （无） | `regression` | 新增：总分过门、逐题回归被 `BaselineStore` 拒绝。 |
| （无） | `optimizer-overfit`、`ab-gate` | 新增：`PromptOptimizer` 只看一个评估集；显著性当发布门。 |
| 7 类场景 × 9 次运行、4 项测试 | 10 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 10 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-capstone-adk.py --lesson P06
python3 scripts/generate-learn-agent-rust-figures.py --lesson P06
python3 scripts/verify-agent-capstone-adk.py --lesson P06 --check
```

### 后续研究练习：怎样知道“改进器变好了”？

保持本章受信任的晋升门，另外实现两个候选产生器：一个按固定顺序提案，一个依据失败类型选择提案。冻结两者、给相同总额度，在没有参与改写产生器的新任务集上比较找到合格候选的比例、耗费与回归失败。再考虑让系统提出对产生器的修改。

这项练习尚未实现。仅把固定序列换成一次 LLM 调用（比如把替身优化模型换成真实模型），还没有验证元改进；只在原来的题上继续挑选，也没有验证跨任务迁移。读 Hyperagents 或 Skill∞ 时，可以用同一问题检查作者的对照与证据。

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| `Evaluator`：按评估集跑 Agent、逐题判分。 | 分出开发、验证、测试集；测试集只在选择后读一次。 |
| `BaselineStore`：存逐题分数，报出比基线低的题；没有基线就报错。 | 什么时候更新基线；回归能不能被人明确接受。 |
| `PromptOptimizer`：在一个评估集上改写指令、爬坡、到目标就停。 | 把它的输出当候选，再过独立的晋升门。 |
| `AbComparator`：配对比较与 Wilcoxon 检验。 | 题集够不够大；显著性不能当唯一的门。 |
| （无） | 结构检查（父修订、评分器、权限、额度）、版本文件、`CURRENT` 指针与回滚。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的判分、基线、优化器与 A/B 工具，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 自定义 Agent | [`adk-agent/src/custom_agent.rs` · `CustomAgent`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-agent/src/custom_agent.rs#L27-L34) | 用一个处理函数产生事件；本章每种候选策略是一个 |
| 逐题判分 | [`adk-eval/src/evaluator.rs` · `evaluate_test_file`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-eval/src/evaluator.rs#L337-L344) | 每个用例新建会话跑一遍 Agent，按判分标准逐题打分 |
| 逐题基线 | [`adk-eval/src/baseline.rs` · `check_regressions`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-eval/src/baseline.rs#L128-L168) | 当前分数比基线低超过容差、或缺了基线里的用例，都算回归；没有基线文件时报错 |
| 指令优化器 | [`adk-eval/src/optimizer.rs` · `optimize_candidates`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-eval/src/optimizer.rs#L256-L358) | 在一个评估集上让优化模型改写指令，分数更高就保留，到目标分数就停 |
| A/B 检验 | [`adk-eval/src/ab_comparator.rs` · `wilcoxon_signed_rank`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-eval/src/ab_comparator.rs#L209-L264) | Wilcoxon 符号秩检验的正态近似；去掉平局后样本太少时 p 下不去 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

## 迁移思考：把分数变成目标，会失去什么？

如果新策略在验收题上更好，却开始读取私人目录、延长执行时间或删除失败日志，你会接受它吗？

<details><summary>推演与应用</summary>

先把允许的资源、数据与执行行为写成约束，再在约束内比较任务质量。单个分数通常不足以表达这些要求：本章的 NoNegative 总分更高，却弄坏了两道旧题；Memorize 在给它的那个评估集上满分。受信任的评分与发布程序也需要版本和审计；候选越能改自己的工具，越需要清楚说明哪些边界仍由宿主掌握。

教育、运维和交易中的自动优化同样如此：让反馈帮助改进，不让被优化对象自行改写“成功”的定义。能解释收益来自哪里，也能解释何时必须停止，是比展示一条上涨曲线更重要的能力。

</details>

::: warning 常见误区
- 本章是有界策略搜索与发布保护实验，未实现自由生成代码或递归元改进；公开小题集不构成泛化证据。
- 优化器在一个评估集上爬到满分，不说明学会了规则；它的输出只是候选。
- 总分更高不等于没有退步；要逐题对照基线。
- 策略改变、技能改变与模型权重训练是不同对象；一次成功改动不能推导出无限自我提升。
- 提案标志位与 worktree 都不构成恶意代码沙箱；真实自修改需要另外设计执行隔离与凭据边界。
- 回滚指针不会撤销业务副作用；恢复旧版后仍要验收产物与能力。
:::

## 本章结论：允许改进，保留判断改进的独立性

把失败反馈变成下一次更好的行为，需要可保存的候选、可重复的验收和受控发布。框架给了判分的工具：评估集、逐题基线、优化器、A/B 检验；判断仍归宿主：评分器和权限不由候选改写，开发、验证、测试分开，总分之外还要逐题检查，发布走不可覆盖的修订和可以回退的指针。RSI 再把产生改进的机制纳入演化，这扩大了搜索空间，也提高了保持评估可信的难度。

## 检查理解

1. Memorize 在开发集满分，为何不晋升？

   <details><summary>参考答案</summary>

   验证集没有比当前版本提高，违反固定的晋升门。开发满分可以来自硬编码答案，而非规则改进。

   </details>

2. NoNegative 的总分比基线高得多，为什么还被拒？

   <details><summary>参考答案</summary>

   `BaselineStore` 逐题对照发布版本的基线，发现 `-2,1` 和 `3,-3` 两道原来答对的题变错了。总分是平均数，会把这种退步掩盖掉。

   </details>

3. `PromptOptimizer` 选中了 Memorize，是优化器的错吗？

   <details><summary>参考答案</summary>

   不是。它只拿到开发集，在开发集上分数最高、达到目标就停，忠实地完成了任务。只有一个评估集时分不出过拟合，它的输出要再过独立的晋升门。

   </details>

4. 为什么失败的候选也扣搜索额度？

   <details><summary>参考答案</summary>

   进入判分的候选已经消耗了资源，反馈也可以被用于下一次选择（结构检查拒掉的不扣）。不扣会允许无限试探验证集，掩盖改进的真实成本。本例只对候选判分计数，完整系统还要记录其他消耗。

   </details>

5. 最终测试在选择后运行一次，为什么仍不能说它是隐藏测试？

   <details><summary>参考答案</summary>

   所有题目都公开在源码里。调用路径没有直接使用测试分数，但能读仓库的提案者仍可能看到题目；真正独立的评估需要额外的数据访问边界。

   </details>

6. 回滚后测试由 6/6 回到 2/6，回滚是否失败？

   <details><summary>参考答案</summary>

   指针回到指定版本说明回退动作成功，2/6 说明该版本的任务能力有限。两个事实同时成立；后续是否继续服务应由预先约定的准入与业务风险条件决定。

   </details>

## 参考资料

- [AlphaEvolve 官方介绍](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)，2025-05-14。
- [Darwin Gödel Machine v3](https://arxiv.org/abs/2505.22954v3)，2026-03-12。
- [Hyperagents v2](https://arxiv.org/abs/2603.19461v2)，2026-11-01。
- [Skill∞ v1](https://arxiv.org/abs/2610.35434v1)，2026-10-26，近期预印本。
- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-eval 的 `Evaluator`、`BaselineStore`、`PromptOptimizer`、`AbComparator`。
- [Agent Skills 规范](https://agentskills.io/specification)；[Agent 评估实践](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)。

下一章：[第 34 章：沙盒与代码执行](./sandboxed-execution.md)。第十一部分把 Agent 的行动范围扩大到代码执行、浏览器、桌面、其他 Agent 与常驻运行；也可以先读[技术跟踪与迁移边界](./technology-radar.md)，选一项尚未验证的能力设计你的下一次实验。
