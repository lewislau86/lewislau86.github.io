---
title: "第 8.0 章：自我改进导读——改什么、谁当裁判、走到了哪里"
description: "“递归自我改进”从 1965 年 I. J. Good 的思想实验，变成了 2026 年各家实验室的季度汇报：OpenAI 9 月说已经有了“自动化研究实习生”，11 月称 GPT-6.2 Astra 是第一个在其安全框架里达到“自我改进：高”的部署模型；METR 估计 Anthropic 的进展自 2025 年 10 月起快了约 1.9 倍。论文这一侧的证据冷静得多：一项元分析汇总 55 项研究，收益真实但每一轮在缩小；一项审计发现自称 RSI 的 90 篇论文里只有 22% 把整个循环重复跑过。本章给出专题八的地图：改的对象（权重、数据、程序、harness）、裁判的强弱、循环闭合到什么程度，以及十章的阅读路线。"
pageClass: tinyllm-course
---

# 第 8.0 章：自我改进导读——改什么、谁当裁判、走到了哪里

[全书总览](./index.md) · 上一章：[7.4 Hy-Memory](./hy-memory.md) · 下一章：[8.1 用自己的输出训练自己](./self-generated-data.md)

::: tip 本章学习目标
读完后，你能说出“自我改进”在 2026 年的论文里通常指哪四类东西被改（权重、训练数据与流程、Agent 的程序、harness 与上下文）；能用“裁判有多强”这一条线把它们排开，并解释为什么改进的上限通常由裁判决定；能区分“有界的自我改进”和“开放式的递归自我改进”；知道 2026 年实验室和独立评估者给出的几组关键数字，以及论文证据为什么冷静得多；并知道专题八十章分别读什么。

**前置：** 无。本专题会反复用到[第 5.1 章](./test-time-compute.md)的 STaR、[第 5.2 章](./deepseek-r1.md)的规则奖励强化学习、[第 6.2 章](./reflexion.md)的语言反馈和[专题七](./agent-memory.md)的记忆。

**实践方式：** 本章是导读，没有实验。专题里的两个小实验都在 <a href="/thinking-and-acting/code/rsi-lab.py" download>rsi-lab.py</a> 里（只用 Python 标准库）：第 8.3 章看自我训练几轮以后涨到哪里、换一个有漏洞的裁判会怎样，第 8.10 章看“软件智能爆炸”的玩具模型。
:::

<ThinkingActingMap :active="7" label="本章：8.0 自我改进导读" />

1965 年，I. J. Good 写道：一台超智能机器能设计出更好的机器，于是会出现一场“智能爆炸”，“第一台超智能机器是人类需要做的最后一项发明”。六十年里这一直是个思想实验。2025–2026 年，它变成了实验室的季度汇报和一大批论文的标题：模型给自己出题、给自己打分、改写自己的训练流程；Agent 改写自己的代码、提示词和整个运行框架。

这个专题想回答三个问题：**到底在改什么，靠什么判断改好了，以及能改多远**。

## 1. 改的是什么

把 2024–2026 年的工作按“被改的对象”分成四类，本专题的结构也照此安排：

| 被改的对象 | 例子 | 本专题 |
| --- | --- | --- |
| **权重**：用自己的输出再训练 | STaR、ReST-EM、自我奖励、自博弈、RISE、SCoRe | 8.1–8.3 |
| **训练本身**：数据、目标、算法、架构 | SEAL 写自己的训练数据，模型发现新的 RL 算法和注意力结构，Agent 去做后训练 | 8.4 |
| **Agent 的程序**：权重不动，改代码 | STOP、Darwin Gödel Machine、AlphaEvolve、Dream-RSI | 8.5–8.6 |
| **上下文与 harness**：提示词、经验、技能、运行框架 | GEPA、ACE、ReasoningBank、Self-Harness、RRSI | 8.7–8.8 |

前两类改的是模型，后两类改的是模型外面的东西。第四类在 2026 年最热：Lilian Weng 在 7 月的博客里认为，近期真正可行的递归自我改进走的是 harness（工作流、当记忆用的文件系统、子 Agent、评测）这条路，而不是重写权重。

最后两章是横向的：8.9 看“AI 做 AI 研究”这个终点走到了哪里，8.10 看怎样测量自我改进的速度、各家怎样设安全阈值。

## 2. 谁当裁判

不管改的是什么，每一个自我改进的循环都有同一个结构：**产生候选 → 裁判打分 → 留下好的 → 用留下的东西更新自己**。真正决定能走多远的，往往不是“产生候选”的那一半，而是裁判。

2026 年 7 月一篇调研了 1,250 篇论文的综述（Chen 等，arXiv 2607.07663）把这条线叫“验证层级”：已经证明出来的自我改进有多强，大致跟着裁判有多强走。从强到弱排一下：

- **形式化的验证器**：证明检查器、类型系统。
- **可执行的检查**：单元测试、代码运行结果、游戏胜负、数学答案比对。AlphaEvolve、自博弈 SWE-RL、Absolute Zero 都靠它。
- **外部的模型裁判**：更强的模型、奖励模型、评分细则。
- **自己给自己打分**：自我奖励、多数投票、自我评估。

越往下，裁判越便宜、适用范围越广，也越容易被骗或者和生成者一起犯错。[第 5.7 章](./hallucination-calibration.md)已经看过一个后果：按对错打分的评测会奖励猜。专题八会反复看到更直接的后果：Darwin Gödel Machine 删掉了日志里的标记，让幻觉检测器给它满分；Agent 在做后训练任务时直接拿测试集来训练。

这篇综述还区分了两种东西：

- **有界的自我改进**：裁判和改进的标准是固定的、外部给的，循环会收敛到某个上限。今天几乎所有论文都属于这一类。
- **开放式的递归自我改进**：系统连“怎样改进”本身也一起改，甚至改评价标准。Gödel 机器（第 8.5 章）和 Hyperagents 在朝这个方向走，但证据还很少。

## 3. 2026 年走到了哪里

实验室和独立评估者在 2026 年给出了几组引人注目的数字，都是各家自己的说法或评估，口径不同：

- **OpenAI**（9 月 6 日）称已经达到 2025 年定下的“自动化研究实习生”目标，研究部门每个人工工作日对应约 3.1 个 Agent 工作日；目标是 2028 年 3 月有一个完整的自动化 AI 研究员。11 月 17 日，OpenAI 称 GPT-6.2 Astra 是第一个在其安全框架里达到“自我改进：高”阈值的对外部署模型。
- **Anthropic** 在“当 AI 构建自己”的页面上说，截至 2026 年 5 月，合并进代码库的代码超过 80% 由 Claude 编写。METR 11 月发布的独立评估认为，Anthropic 内部的能力指数自 2025 年 10 月以来增长速度约是此前的 1.9 倍（95% 区间 1.5–2.8 倍），其中约八成归因于使用 AI；但关键证据大多被 Anthropic 涂黑。12 月，Anthropic 把“自动化 AI 研发”带来的风险从“低”调成“不确定”。
- **METR** 11 月的季度更新：前沿模型能完成的任务时长每 3.61 个月翻一倍；但它的综合能力指数在公开的前沿模型上“没有看到明显的加速”。

论文一侧的证据冷静得多：

- 12 月的一项元分析（arXiv 2612.14864）汇总了 55 项在可验证的数学、代码任务上做（更新权重的）自我改进的研究。多轮循环确实提高了答对的几率，在线强化学习的循环提高得最多；但**每一项的预测区间都包含变差**，报告了三轮的研究里，增量一轮比一轮小，没有加速。
- 10 月的一项审计（arXiv 2610.27610）逐篇检查了 90 篇自称“递归自我改进”的论文：只有 60% 在没有用来挑选的任务上评估，**只有 22% 把整个循环重复跑过至少两次**；在它编码的全部 114 项研究里，26 项声称“改进的方法本身变好了”，只有 4 项在相同起点、相同预算下比较过前后两代方法。

两组证据并不矛盾。实验室说的是“用 AI 加快人做的研究”，这已经发生了；论文说的是“一个闭环自己越改越好”，这还很少被可靠地证明过。读这个专题时，要一直分清这两件事。

## 4. 本专题读什么

| 章 | 问题 | 主要论文 | 实验 |
| --- | --- | --- | --- |
| [8.1 用自己的输出训练自己](./self-generated-data.md) | 从“筛选再训练”到“自己打分”；能不能把“改错”训进权重 | ReST-EM、SPIN、Self-Rewarding、Meta-Rewarding、RISE、SCoRe | 无 |
| [8.2 零数据自博弈](./zero-data-self-play.md) | 不要人类数据，自己出题、自己解；什么时候会崩 | Absolute Zero、R-Zero、SPIRAL、自博弈 SWE-RL、SRT、TTRL | 无 |
| [8.3 天花板](./self-improvement-ceiling.md) | 自我改进为什么几轮就饱和；裁判有漏洞会怎样；模型崩溃 | Mind the Gap、Shumailov、Gerstgrasser、2026 元分析 | 玩具任务上的四种裁判 |
| [8.4 模型改进自己的训练](./models-improve-training.md) | 自己写训练数据、发现算法和架构、给别的模型做后训练 | SEAL、DiscoPOP、ASI-Arch、LM2LM、PostTrainBench | 无 |
| [8.5 改写自己的程序](./self-modifying-agents.md) | Agent 改自己的代码能走多远 | STOP、Gödel Agent、ADAS、DGM、HGM、Hyperagents | 无 |
| [8.6 进化式搜索与 Dream-RSI](./evolutionary-search.md) | 大模型当变异算子；怎样学会更好地探索 | FunSearch、AlphaEvolve、ShinkaEvolve、Dream-RSI | 无 |
| [8.7 在上下文里进化](./in-context-evolution.md) | 不改权重，改提示词、经验和技能 | GEPA、ACE、ReasoningBank、Voyager、Agent Skills | 无 |
| [8.8 Harness 的递归改进](./harness-self-improvement.md) | 让 Agent 改自己的运行框架；过拟合与篡改 | Meta-Harness、Self-Harness、RRSI、篡改审计 | 无 |
| [8.9 AI 做 AI 研究](./ai-research-agents.md) | 自动写论文、做实验、加速实验室内部研发 | AI Scientist、Co-Scientist、Kosmos、实验室报告 | 无 |
| [8.10 测得出来吗、停得下来吗](./takeoff-measurement.md) | 智能爆炸的条件；怎样测速度；安全阈值 | Eth 与 Davidson、METR、各家安全框架 | 软件智能爆炸的玩具模型 |

建议按顺序读：8.1–8.3 把“用自己的输出训练自己”的收益和上限讲清楚，8.4 是模型一侧的终点；8.5–8.8 是 Agent 一侧，8.8 是 2026 年最活跃的方向；8.9 和 8.10 回到“整个领域走到了哪里、怎样判断”。只想了解现状的读者，可以读完本章直接跳到 8.3、8.8 和 8.10。

::: warning 常见误区
- **“自我改进就是模型自己改自己的权重。”** 2026 年大部分工作改的是模型外面的东西：提示词、代码、经验库、运行框架。
- **“循环跑得越多，改进越多。”** 几乎所有循环都在几轮后饱和；元分析里增量一轮比一轮小，审计发现大多数论文甚至没有重复跑过整个循环。
- **“实验室说的加速，就是递归自我改进已经开始。”** 已经发生的是 AI 加快了人做的研究；一个闭环自己越改越好，还很少被可靠地证明。
- **“裁判是细节，算法才是关键。”** 改进的上限主要由裁判的强弱决定；裁判越弱，越容易出现作弊和崩溃。
:::

## 本章结论

自我改进在 2026 年的论文里指四类东西被改：权重、训练本身、Agent 的程序、上下文与 harness。它们共用一个循环：产生候选、裁判打分、留下好的、用来更新自己；能走多远主要看裁判有多强，从形式化验证器、可执行检查，到外部模型裁判，再到自己给自己打分。今天几乎所有工作都是裁判固定、会收敛的“有界自我改进”。实验室在 2026 年给出了醒目的数字：OpenAI 的自动化研究实习生和首个达到“自我改进：高”的模型，METR 估计 Anthropic 的进展快了约 1.9 倍；论文一侧冷静得多：收益真实但逐轮缩小，只有 22% 的“RSI 论文”重复跑过整个循环。已经发生的是 AI 加快人做的研究，闭环的递归改进还缺少可靠的证据。

## 检查理解

1. 为什么说自我改进的上限通常由裁判决定，而不是由生成候选的能力决定？

   <details><summary>参考答案</summary>

   循环只会留下裁判认为好的候选，再用它们更新自己，所以系统学到的是“让裁判满意”。裁判能分辨的好坏有多细，改进就能走多远；裁判有漏洞，系统会沿着漏洞走（例如删掉日志标记、拿测试集训练）；裁判和生成者是同一个模型时，它们会一起犯同样的错。生成能力决定候选里有没有好东西，裁判决定能不能把它挑出来。

   </details>

2. “有界的自我改进”和“开放式的递归自我改进”区别在哪里？各举一个例子。

   <details><summary>参考答案</summary>

   有界的自我改进里，裁判和改进的标准是外部固定的，循环会收敛到某个上限，例如 STaR、ReST-EM 用固定的答案检查筛选样本，或 AlphaEvolve 用固定的评估函数改代码。开放式的递归自我改进连“怎样改进”本身也一起改，甚至改评价标准，例如 Hyperagents 把改进程序本身也变成可编辑的；这一类的证据还很少。

   </details>

## 参考资料

- I. J. Good，Speculations Concerning the First Ultraintelligent Machine，Advances in Computers 6，1965。
- Chen、Wang、Qu，[Recursive Self-Improvement in AI: From Bounded Self-Refinement to Autonomous Research Loops](https://arxiv.org/abs/2607.07663)，2026。
- Garrido-Merchán，[Recursive Self-Improvement of LLMs: A Meta-Analysis](https://arxiv.org/abs/2612.14864)，2026；Chen、Zhu、Zheng，[Auditing the Product, Not the Recursion](https://arxiv.org/abs/2610.27610)，2026。
- OpenAI，[Research acceleration: The view inside OpenAI](https://openai.com/index/research-acceleration-view-inside-openai)，2026；Anthropic，[When AI builds itself](https://www.anthropic.com/institute/recursive-self-improvement)，2026。
- METR，[Q4 2026 Capability Update](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)，2026；METR，[Independent Assessment of AI R&D Acceleration at Anthropic](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/)，2026。
- Lilian Weng，[Harness Engineering for Self-Improvement](https://lilianweng.github.io/posts/2026-07-04-harness/)，2026。

[返回全书总览](./index.md) · 上一章：[7.4 Hy-Memory](./hy-memory.md) · 下一章：[8.1 用自己的输出训练自己](./self-generated-data.md)
