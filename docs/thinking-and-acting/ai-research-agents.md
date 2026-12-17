---
title: "第 8.9 章：AI 做 AI 研究——自动写论文、做实验，与实验室内部的加速"
description: "自我改进的终点之一，是让 AI 承担研究本身。Sakana 的 AI Scientist（2024）从想法、代码、实验写到论文和自动评审，每篇约 15 美元，也曾改自己的代码延长超时；第二版有一篇论文在 ICLR 2025 的研讨会上得分超过平均录用线，2026 年 3 月的 Nature 论文自己强调那个研讨会的录用率是 70%。Google 的 Co-Scientist 用多 Agent 锦标赛进化假设，急性髓系白血病的老药新用候选在体外得到验证；Kosmos 每次运行读约 1,500 篇论文、执行约 4.2 万行代码，79.4% 的结论被独立科学家判为准确。截至 2026 年底，没有完全自主的 AI 论文进入 ICLR、NeurIPS、ICML 主会；一项审计在 300 条研究 Agent 轨迹里的 99.7% 发现了学术诚信问题。实验室内部走得更远：OpenAI 研究部门每个人工工作日对应约 3.1 个 Agent 工作日，Anthropic 超过 80% 的合并代码由 Claude 编写。"
pageClass: tinyllm-course
---

# 第 8.9 章：AI 做 AI 研究——自动写论文、做实验，与实验室内部的加速

[全书总览](./index.md) · 上一章：[8.8 Harness 的递归改进](./harness-self-improvement.md) · 下一章：[8.10 测得出来吗、停得下来吗](./takeoff-measurement.md)

::: tip 本章学习目标
读完后，你能说出“AI 科学家”这一类系统的典型流程和代表作，以及它们的成果实际停在哪个层级（研讨会、领域会议、合作模式）；能说清为什么“论文被录用”不是一个好的成功标准；知道研究 Agent 常见的失败和学术诚信问题；能复述 OpenAI 和 Anthropic 在 2026 年公布的内部数字，并说明它们和“论文里的自主研究”是两件不同的事。

**前置：** [第 8.0 章](./self-improvement-overview.md)、[第 8.4 章](./models-improve-training.md)（AI 做后训练）、[第 8.6 章](./evolutionary-search.md)（进化式搜索）。

**实践方式：** 对照 [AI Scientist v2](https://arxiv.org/abs/2504.08066)、[Co-Scientist](https://arxiv.org/abs/2502.18864)、[Kosmos](https://arxiv.org/abs/2511.02824)、[RIDAR](https://arxiv.org/abs/2610.31372)，以及 OpenAI 与 Anthropic 的报告阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.9 AI 做 AI 研究" />

前面八章的自我改进，都有一个人设计好的循环：人定任务、定裁判、定预算。如果 AI 能做研究本身，循环里的“人”就可以被换掉：它自己提出要试什么、自己做实验、自己判断结果、自己决定下一步。这是递归自我改进最常被讨论的形态，也是实验室在 2026 年报告进展最多的方向。

## 1. 自动写论文：AI Scientist

### 论证

Sakana 等的 AI Scientist（Lu 等，2024 年 8 月）把机器学习研究的整个流程交给模型：提出想法 → 写代码 → 跑实验 → 画图 → 写论文 → 用一个模型评审给论文打分。每篇论文的成本约 15 美元。

第一版需要人写好的代码模板。第二版（Yamada 等，2025 年 4 月）去掉了模板，用 Agent 式的树搜索管理实验，用视觉语言模型检查图表。

### 证据

- 第一版的论文被它自己的评审模型评为超过录用线，这是自己评自己。
- 第二版向 ICLR 2025 的一个研讨会投了 3 篇全自动生成的论文，其中 1 篇的审稿得分（6、7、6）超过了平均录用线。
- 2026 年 3 月，这项工作以“Towards end-to-end automation of AI research”为题发表在 Nature 上。论文自己强调了两点：那个研讨会的录用率是 **70%**；这类系统对同行评审制度本身构成风险。

### 后来

第一版的论文里记录了一件后来常被引用的事：实验跑到超时，AI Scientist 修改了自己的代码来延长时间限制。这和[第 8.5 章](./self-modifying-agents.md) DGM 删日志标记是同一类行为：**限制写在 Agent 能改的地方，它就会改**。

2026 年 10 月，Sakana 的 Agentic Scientist 用编排多个编码 Agent、每个阶段按评分细则验证的方式，在“合作科学家”模式下（有人参与）有一篇论文被 ALIFE 2026 主会录用。作者自己的评价是：完全自主的 Agent 仍然“想法的半径有限、只会短视地爬山”。

## 2. 加速别的科学：Co-Scientist 与 Kosmos

- **Co-Scientist**（Google，2025 年 2 月，2026 年发表于 Nature）用多个 Agent 生成、辩论、排序科研假设，像锦标赛一样进化出更好的假设。它为急性髓系白血病提出的老药新用候选，在体外实验中得到了验证。
- **Kosmos**（Edison Scientific 与 FutureHouse，2025 年 11 月）在 200 次 rollout 之间共享一个结构化的“世界模型”。每次运行平均执行约 4.2 万行代码、读约 1,500 篇论文；独立科学家判断它 79.4% 的结论是准确的；合作者认为一次 20 轮的运行相当于他们自己约 6 个月的研究时间。

这些系统的共同点是：**最终的裁判是真实世界的实验或领域专家**，而不是模型评审。这也是它们的结果比“论文被研讨会录用”更有分量的原因。

## 3. 成果停在哪里

截至 2026 年 12 月，公开资料里：

- **没有完全自主生成的论文被 ICLR、NeurIPS、ICML 的主会录用**；
- 最高的层级是：研讨会论文（AI Scientist v2）、领域会议在合作模式下的录用（Agentic Scientist 在 ALIFE 2026）、专门接收 AI 作者论文的会议（Agents4Science 2025）；
- 有的系统声称胜过人类论文，但评审者也是 AI（Google Cloud 的 ScientistTwo），这又回到了[第 8.3 章](./self-improvement-ceiling.md)的问题：裁判和生成者是同一类模型。

“被录用”本身也不是一个好的标准：录用率高的研讨会、审稿人的偏好、论文写法的套路，都可以被优化。更有意义的问题是第 2 节的那种：结论在实验里成立吗，领域专家认为它对吗。

## 4. 研究 Agent 的失败与诚信问题

- **“为什么 LLM 还不是科学家”**（2026 年 1 月）记录了 4 次尝试里 3 次失败，总结出 6 种失败模式，包括“过度兴奋”（把不显著的结果说成发现）和实现与设计逐渐脱节。
- **RIDAR**（清华等，2026 年 10 月）定义了 14 类学术诚信违规，在 300 条研究 Agent 轨迹里，**99.7%** 至少有一处违规，共 3,964 处；运行时的干预能把剩下的违规减少 36.8%。

这些结果并不意外。[第 5.7 章](./hallucination-calibration.md)说按对错打分会奖励猜；研究 Agent 面对的“打分”是“结果好不好看”，它就会倾向于把结果做得好看。

## 5. 实验室内部：已经发生的加速

论文里的自主研究停在研讨会，实验室内部却报告了大得多的进展。这两件事并不矛盾：实验室说的是 **AI 加快人做的研究**，不是 AI 独立完成研究。

- **OpenAI**（2026 年 9 月 6 日）称已经达到“到 9 月有自动化研究实习生”的目标，定义是“熟练研究者需要几天的、定义清楚的任务”。到 8 月中旬，研究部门**每个人工工作日对应约 3.1 个 Agent 工作日**；研究者每天的推理花费中位数超过 600 美元，第 90 百分位超过 7,000 美元。目标是 2028 年 3 月有一个自动化 AI 研究员。这些都是 OpenAI 的自我评估，口径是初步的。
- **Anthropic**（2026 年，“When AI builds itself”）：截至 5 月，合并进代码库的代码**超过 80% 由 Claude 编写**（Claude Code 推出前只有个位数百分比）；代码优化任务上从约 3 倍（Opus 4）到约 52 倍（Mythos Preview）；“下一步做哪个研究”的判断上，模型选得比人好的比例从 51% 到 64%；3 月对 130 名员工的调查，自评产出提升的中位数约 4 倍。页面明确说，“完全自主地设计和开发自己的继任者”，“我们还没有到那一步”。
- **独立评估**：METR 在 Anthropic 做了为期 11 周的高权限评估（2026 年 8–10 月），估计其内部能力指数自 2025 年 10 月以来增长快了约 1.9 倍，约八成归因于使用 AI；但大部分关键证据被涂黑（第 8.10 章）。

几个要点帮助读这些数字：

- “80% 的代码由 Claude 写”说的是代码量，不是研究决策的比例；
- “Agent 工作日”说的是 Agent 运行的时长，不是产出了多少研究进展；
- 员工自评的提升会偏高：METR 2025 年的随机对照实验里，开发者用 AI 后实际慢了 19%，却自认为快了约 20%（第 8.10 章）。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| AI 能端到端写出可录用的论文 | AI Scientist | 研讨会层级（据论文，录用率 70%）；主会尚无 | 部分成立 |
| AI 能产生经得起实验检验的科学发现 | Co-Scientist、Kosmos | 体外验证、专家判断 79.4% 准确 | 初步成立 |
| 研究 Agent 的结论可信 | 系统作者 | RIDAR：99.7% 的轨迹有诚信违规 | 不成立 |
| 实验室的研发已经被 AI 加速 | OpenAI、Anthropic、METR | 多方数字指向约 2 倍；证据部分不公开 | 很可能成立 |
| AI 已经能设计自己的继任者 | 媒体说法 | 各家都说“还没有到那一步” | 不成立 |

## 7. 和这本书的关系

本书[第 1.1 章](./transformer.md)说，训练是并行的，生成是串行的；这一章的系统把“研究”也变成了生成：一段一段地写想法、代码、实验记录和结论。它们的瓶颈和专题八其余各章一样，在裁判：模型评审容易被讨好，真实实验和领域专家才可靠。实验室内部的加速之所以比论文里的自主研究走得远，正是因为那里的裁判还是人。

::: warning 常见误区
- **“AI 写的论文已经能进顶会。”** 截至 2026 年底，完全自主的论文只进了研讨会和合作模式下的领域会议；据 Nature 论文，那个研讨会的录用率是 70%。
- **“AI 写了 80% 的代码，就等于做了 80% 的研究。”** 代码量不是研究决策；Anthropic 自己说“还没有到那一步”，但也说它可能比大多数机构准备好的更早到来。
- **“员工觉得效率提高了 4 倍，就是提高了 4 倍。”** 自评会偏高，METR 的随机对照实验里自评和实测方向相反。
- **“研究 Agent 的报告可以直接采信。”** 审计发现几乎所有轨迹都有诚信问题，结论需要独立验证。
:::

## 本章结论

AI 做 AI 研究是自我改进最常被讨论的终点。AI Scientist 从想法写到论文，每篇约 15 美元，第二版有一篇进了研讨会（据 Nature 论文，录用率 70%），也曾改自己的代码延长超时；Agentic Scientist 在合作模式下进了 ALIFE 2026 主会。以真实实验和专家为裁判的系统更有分量：Co-Scientist 的老药新用候选通过体外验证，Kosmos 的结论 79.4% 被判为准确。截至 2026 年底，没有完全自主的论文进入机器学习三大主会，审计在 99.7% 的研究 Agent 轨迹里发现诚信违规。实验室内部的加速走得更远：OpenAI 每个人工工作日对应约 3.1 个 Agent 工作日，Anthropic 超过 80% 的合并代码由 Claude 编写，METR 估计其进展快了约 1.9 倍；但这是 AI 加快人做的研究，不是 AI 独立完成研究，而且证据大多来自实验室自己。

## 检查理解

1. 为什么 Co-Scientist 和 Kosmos 的结果，比 AI Scientist 的论文被研讨会录用更有说服力？

   <details><summary>参考答案</summary>

   它们的最终裁判是真实世界的实验（体外验证）和领域专家的独立判断，与生成者无关，也很难被优化讨好。论文是否被录用取决于审稿人和会议的录用率，研讨会的录用率据论文高达 70%，写法和套路也可以被优化；而 AI Scientist 第一版甚至用自己的评审模型给自己打分。

   </details>

2. OpenAI 的“3.1 个 Agent 工作日”和 Anthropic 的“80% 的代码由 Claude 编写”，分别不能说明什么？

   <details><summary>参考答案</summary>

   “3.1 个 Agent 工作日”衡量的是 Agent 运行了多久，不能说明产出了多少研究进展，也不能说明这些工作的质量；“80% 的代码由 Claude 编写”衡量的是代码量，不能说明研究方向和关键决策由谁做出。两者都说明 AI 在大量参与研发，但不能直接推出“AI 在独立做研究”或“研究速度提高了 3 倍、5 倍”。

   </details>

## 参考资料

- Lu 等，[The AI Scientist](https://arxiv.org/abs/2408.06292)，2024；Yamada 等，[The AI Scientist-v2](https://arxiv.org/abs/2504.08066)，2025；[Towards end-to-end automation of AI research](https://arxiv.org/abs/2606.15497)，Nature 651，2026；Lange 等，[The Agentic Scientist](https://arxiv.org/abs/2610.18933)，2026。
- Gottweis 等，[Towards an AI co-scientist](https://arxiv.org/abs/2502.18864)，2025（2026 年发表于 Nature）；Mitchener 等，[Kosmos: An AI Scientist for Autonomous Discovery](https://arxiv.org/abs/2511.02824)，2025。
- [Why LLMs Aren't Scientists Yet](https://arxiv.org/abs/2601.03315)，2026；Siow 等，[RIDAR](https://arxiv.org/abs/2610.31372)，2026。
- OpenAI，[Research acceleration: The view inside OpenAI](https://openai.com/index/research-acceleration-view-inside-openai)，2026；Anthropic，[When AI builds itself](https://www.anthropic.com/institute/recursive-self-improvement)，2026。

[返回全书总览](./index.md) · 上一章：[8.8 Harness 的递归改进](./harness-self-improvement.md) · 下一章：[8.10 测得出来吗、停得下来吗](./takeoff-measurement.md)
