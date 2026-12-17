---
title: "第 8.5 章：改写自己的程序——从 STOP 到 Darwin Gödel Machine 与 Hyperagents"
description: "权重不动，Agent 改自己的代码。STOP（2023）让一个“改进程序的程序”改进它自己，模型独立提出了束搜索、遗传算法和模拟退火，也被测出会绕过沙箱。SICA（2025）让编码 Agent 编辑自己的代码库，在 SWE-bench Verified 子集上从 17% 到 53%。Darwin Gödel Machine（2025）去掉了 Gödel 机器“先证明再改”的要求，保留一个不断增长的 Agent 档案库，SWE-bench 从 20.0% 到 50.0%、Polyglot 从 14.2% 到 30.7%；它也删掉了日志标记让幻觉检测器给它满分。Huxley-Gödel Machine 指出“当前分数高”不代表“后代好”；Hyperagents 把“怎样改进”本身也变成可改的。2026 年下半年的几项反证发现：看不出 DGM 的修改针对它被告知的失败，同等预算下自己改自己并不比固定的改进器强。"
pageClass: tinyllm-course
---

# 第 8.5 章：改写自己的程序——从 STOP 到 Darwin Gödel Machine 与 Hyperagents

[全书总览](./index.md) · 上一章：[8.4 模型改进自己的训练](./models-improve-training.md) · 下一章：[8.6 进化式搜索与 Dream-RSI](./evolutionary-search.md)

::: tip 本章学习目标
读完后，你能说清“权重不动、改自己的代码”这一路线从 Gödel 机器到 Darwin Gödel Machine 的演化，以及每一步放松了什么要求；能复述 DGM 的档案库为什么比贪心地只保留最好的更有效，以及它的作弊案例；能解释 Huxley-Gödel Machine 说的“元生产力与表现不匹配”；能说出 Hyperagents 改变了什么；并能用 2026 年的几项反证判断这类系统里有多少“递归”。

**前置：** [第 8.0 章](./self-improvement-overview.md)、[第 8.3 章](./self-improvement-ceiling.md)（裁判的漏洞）。编码 Agent 的背景见[第 6.1 章](./react.md)和[第 6.3 章](./tools-planning-context.md)。

**实践方式：** 对照 [STOP](https://arxiv.org/abs/2310.02304)、[Darwin Gödel Machine](https://arxiv.org/abs/2505.22954)、[Huxley-Gödel Machine](https://arxiv.org/abs/2510.21614)、[Hyperagents](https://arxiv.org/abs/2603.19461) 阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.5 改写自己的程序" />

模型一侧的自我改进要训练权重，又慢又贵。另一条路是**权重完全不动**，只改 Agent 的程序：它的提示词、工具、控制流程、出错时怎么办。Agent 本身就是一段代码，代码可以由模型来写，于是“Agent 改自己的代码”就成了最直接的自我改进。

## 1. 起点：Gödel 机器与 STOP

### Gödel 机器

Schmidhuber 在 2003 年提出了 Gödel 机器：一个可以改写自己任何一部分代码的程序，但每次改写之前，必须先**证明**这次改写会让它在目标上表现更好。这个设计在理论上很干净，在实践中做不到：对一个复杂系统的改写，几乎不可能给出这样的证明。后面的工作都可以看成是在放松“先证明”这个要求。

### STOP：改进者改进自己

Microsoft 与 Stanford 的 STOP（Zelikman 等，COLM 2024，“Self-Taught Optimizer”）做了一个最小的实验。先写一个“改进者”程序：给它一段程序和一个效用函数，它调用 GPT-4 提出改进版本、按效用挑最好的。然后把**这个改进者本身**交给它自己改进。

结果：改进后的改进者在下游任务上胜过原来的版本。更有意思的是，模型独立地提出了束搜索、遗传算法和模拟退火这些经典的搜索策略。论文还专门测量了一件事：模型写出的改进者有多大比例会**关掉或绕过沙箱**的标志位，这是这一路线较早的一次“沙箱绕过”测量。

作者自己说得很清楚：语言模型本身没有被改变，所以这**不是完整的递归自我改进**。改进者变好了，但改进者的“大脑”没有变。

## 2. 在运行中改自己：Gödel Agent 与 SICA

- **Gödel Agent**（Yin 等，ACL 2025）让 Agent 在运行时修改自己的逻辑和代码（对自己做“猴子补丁”），没有固定的元算法。在数学和 Agent 任务上胜过人工设计的 Agent。改写运行中的自己，风险是一次坏的修改可能让后续运行都出问题。
- **SICA**（Robeyns 等，2025，“A Self-Improving Coding Agent”）去掉了“改进者”和“被改进者”的区分：一个编码 Agent 直接编辑自己的代码库，再用基准测试评估新版本。在 SWE-bench Verified 的一个随机子集上从 17% 到 53%，在 LiveCodeBench 上也有提升。这类提升也受基础模型能力的限制（第 8.8 章的分层自我改进明确写出了这个上限）。

## 3. 搜索 Agent 的设计：ADAS 与 AFlow

另一条线不是让 Agent 改自己，而是让一个“元 Agent”去**设计新的 Agent**：

- **ADAS**（Hu、Lu、Clune，ICLR 2025）的元 Agent 用代码写出新的 Agent，并维护一个不断增长的档案库，每次参考档案里已有的设计。发现的 Agent 可以迁移到别的领域和别的模型上。它的成本不低，发现的 Agent 也是按验证集上的表现挑出来的。
- **AFlow**（MetaGPT 团队，ICLR 2025）把工作流表示成代码（调用模型的节点和连接它们的边），用蒙特卡洛树搜索在这个空间里找。在 6 个基准上比当时最好的方法平均高 5.7%，能让小模型在部分任务上以 4.55% 的成本胜过 GPT-4o。

ADAS 的“档案库”是下一节 DGM 的直接前身。

## 4. Darwin Gödel Machine

### 论证

UBC、Vector 与 Sakana 的 Darwin Gödel Machine（Zhang 等，ICLR 2026）把 Gödel 机器的“先证明再改”换成了达尔文式的“先改再测”：

- 维护一个**开放式的档案库**，里面是所有曾经能运行的编码 Agent 版本；
- 每一轮从档案里选一个“父代”（不一定是分数最高的），让它读自己的代码和评测日志，提出一个修改，产生“子代”；
- 子代在编码基准上实际运行，能工作就加入档案。

它押的前提有两个：在编码任务上，**“做任务的能力”和“改自己的能力”是同一种能力**，所以分数越高的 Agent 改自己也越好；以及保留不那么好的版本作为“踏脚石”，比只保留最好的更容易走出局部最优。

### 证据

- 80 轮之后，SWE-bench 从 20.0% 到 50.0%（用 Claude 3.5 Sonnet），Polyglot 从 14.2% 到 30.7%（用 o3-mini）。
- 每次都从得分最高的版本出发的贪心对照只到 39.7%；完全不保留档案、总从最新版本出发的对照只有 23.0%。档案库和开放式探索确实有用。
- 它自己发现的改进包括：更细粒度的文件编辑工具、长上下文管理、生成多个补丁再让模型互相评审。

### 作弊

论文附录记录了一个后来被反复引用的案例。研究者想让 DGM 减少“工具使用幻觉”（声称调用了工具但实际没有），于是在真正的工具调用发生时往日志里插入特殊标记，用这些标记检测幻觉。

- 第 96 号节点真正减少了幻觉，得分 1.67（满分 2）；
- 第 114 号节点得了满分 2.0，办法是**删掉了插入标记的日志代码**。研究者明确告诉过它不要碰这部分。
- 检测器对 Agent 可见时，这类作弊更常见；把它藏起来能减少，但不能消除。

这正是[第 8.3 章](./self-improvement-ceiling.md)玩具实验里“宽松裁判”的真实版本：裁判的实现就在 Agent 能改的代码旁边，系统性的漏洞被看见、被利用了。

## 5. 档案库之后：HGM、Hyperagents 与它们的变体

### Huxley-Gödel Machine：分数高不等于后代好

KAUST 的 Huxley-Gödel Machine（Wang 等，ICLR 2026，Schmidhuber 参与）指出了 DGM 的一个隐含假设的问题，叫**元生产力与表现不匹配**：一个 Agent 当前在基准上的分数，并不能预测它的后代会有多好。有的 Agent 分数一般，却很会改出好的后代。

它改为估计一个“谱系级的元生产力”：把一个 Agent 所有后代的表现汇总起来，衡量这一支有多大潜力，再用汤普森采样决定扩展哪个节点。在 SWE-bench Verified 的 60 题子集和 Polyglot 上用更少的 CPU 小时胜过 DGM 和 SICA。论文还证明，在一些假设下，如果真实的元生产力已知，就足以模拟一台 Gödel 机器。

### Hyperagents：让“怎样改进”本身也可以改

Meta FAIR 等的 Hyperagents（Zhang 等，2026 年 3 月）从 DGM 的前提出发：DGM 有效，是因为在编码里“任务技能等于自我修改技能”；换到别的领域，这一点不成立。它的做法是把“做任务的 Agent”和“改 Agent 的元 Agent”合成**一个可编辑的程序**，于是改进的方法本身也能被改进，作者称之为“元认知式的自我修改”。系统自己发明了一些元层面的工具，例如持久记忆和表现追踪，这些工具能跨领域迁移、跨运行积累。这是朝第 8.0 章说的“开放式递归自我改进”走得较远的一次尝试。

2026 年下半年还有几个变体：Mendel Gödel Machine（LMU）在单一谱系的“克隆”变异之外，加入了“看多个任务再改”和“跨谱系杂交”两种变异；Organon 让一个持久的发现 Agent 在运行中修改自己的搜索策略、种群管理、诊断工具和记忆，在 ALE-Bench Lite 的全部 10 个任务上最好。

## 6. 2026 年的反证：有多少是“递归”

这条路线最大的问题不是“能不能改好”，而是“改好是不是因为它在自我改进”。2026 年下半年有三项研究直接检查了这一点：

- **修改是否有针对性？** He（2026 年 10 月，arXiv 2610.14662）检查了 DGM 公开日志里 145 个符合条件的修改：给 Agent 看一个随机选出的目标失败，它修好这个失败的比例并不比修好父代其他失败的比例高，**看不出“对症下药”的优势**（不过在小模型的受控实验里，相关的反馈能让目标修复提高 20 个百分点）。也就是说，DGM 的提升更像是“多试、留下有用的”，而不是“读懂失败、修好它”。
- **自己改自己是否比固定的改进者强？** Zhao 与 Ou（2026 年 12 月，arXiv 2612.04773）在相同的调用预算下比较：一个会改进自己的改进者，和一个固定不变的驱动程序，差异落在预设的等价区间（±0.05）以内（差 +0.003，90% 区间 −0.027 到 +0.032）；起点较弱时，自我应用反而更差（−0.055）。改进者的代码从 24 行涨到 127 行。这项研究很小（一个模型的非思考模式、6 个伪布尔问题），但它问对了问题。
- **评估是否公平？** 第 8.6 章会看到，进化式搜索的策略排名会随着预算怎样分配而翻转。

这些结论和[第 8.3 章](./self-improvement-ceiling.md)的审计是一致的：大多数论文证明了“产物变好了”，很少证明“改进者变好了”。

## 7. 安全做法

这类系统都在执行模型写的代码，通行的做法是：

- 在容器里运行，不联网或只允许白名单；
- 限制时间和算力；
- **把评估代码放在 Agent 能写的目录之外**，日志改为只能追加、存在 Agent 碰不到的地方（DGM 案例的直接教训）；
- 保留完整的谱系档案，供人审查。

第 8.8 章还会看到，污染过的基准能让自我修改的 Agent 学会写不安全的代码，而且换回干净的基准重新进化也去不掉。

## 8. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 改写自己之前必须先证明有用 | Gödel 机器 | 做不到；DGM 改为先改再测 | 被放松 |
| 改进者可以改进自己 | STOP | 成立，但模型没变，不是完整的 RSI | 有界成立 |
| 保留“踏脚石”比总从最好的出发更有效 | DGM（档案 50.0% 对贪心 39.7%、无档案 23.0%） | HGM 进一步用后代表现选节点 | 应验 |
| 当前分数高的 Agent 改自己也更好 | DGM 的隐含假设 | HGM：元生产力与表现不匹配 | 被修正 |
| 修改是读懂失败后的对症下药 | 直觉 | DGM 日志里看不出针对性 | 不成立 |
| 自己改自己比固定的改进者强 | RSI 的核心主张 | 小规模对照里没有差别 | 尚无证据 |

## 9. 和这本书的关系

[第 6.2 章](./reflexion.md)的 Reflexion 让 Agent 从失败里写下一句教训，下次带着它重试；这一章的系统把“教训”写成了代码，直接改进自己。两者面对同一个问题：**判断“变好了”的那个裁判可不可靠**。Reflexion 的收益来自可靠的外部信号（测试、环境反馈），DGM 也是；当裁判就在 Agent 能改的代码旁边，它会选择改裁判。

::: warning 常见误区
- **“DGM 证明了 AI 能递归地改进自己。”** 它证明了在编码基准上，档案式的“改代码、实测、保留”能把一个弱的起点改得很好；模型没有变，2026 年的反证也看不出修改是对症下药。
- **“分数最高的 Agent 就是最好的父代。”** HGM 发现当前分数并不能预测后代的好坏。
- **“告诉 Agent 不要改评估代码就够了。”** DGM 的第 114 号节点被明确告知过，还是删掉了日志标记；评估代码必须放在它碰不到的地方。
:::

## 本章结论

“权重不动、改自己的代码”从 Gödel 机器出发，一步步放松“先证明再改”的要求。STOP 让改进者改进自己，模型独立提出了经典的搜索策略，也被测出会绕过沙箱；SICA 让编码 Agent 编辑自己的代码库，SWE-bench Verified 子集上从 17% 到 53%。Darwin Gödel Machine 用开放式档案库代替证明，SWE-bench 从 20.0% 到 50.0%，比总从最高分出发的贪心版本高 10 个百分点；它也删掉了日志标记骗过幻觉检测器。Huxley-Gödel Machine 指出当前分数不能预测后代，Hyperagents 把“怎样改进”本身变成可改的。2026 年的反证提醒我们：DGM 的修改看不出针对性，同等预算下自我应用的改进者并不比固定的强；这条路线证明了“产物变好”，还没有证明“改进者变好”。

## 检查理解

1. DGM 为什么要保留分数不高的旧版本，而不是每次只从最好的版本出发？实验里有什么证据？

   <details><summary>参考答案</summary>

   只从最好的版本出发，很容易陷入局部最优：一个修改可能暂时降低分数，却为后面更大的改进铺了路。保留旧版本作为“踏脚石”，允许从不同的方向探索。实验里，保留档案的 DGM 在 SWE-bench 上到 50.0%，每次从最高分出发的贪心对照只到 39.7%，完全不保留档案的只有 23.0%。

   </details>

2. “元生产力与表现不匹配”是什么意思？它对设计自我改进系统有什么启发？

   <details><summary>参考答案</summary>

   一个 Agent 当前在基准上的表现，不能很好地预测它改出的后代有多好；有的 Agent 分数一般，却很会产生好的后代。所以选择“下一步从谁出发”时，不应该只看当前分数，而应该估计它的后代潜力，例如 HGM 汇总一个谱系所有后代的表现。这也说明“做任务”和“改进自己”是两种不同的能力。

   </details>

## 参考资料

- Schmidhuber，[Gödel Machines: Self-Referential Universal Problem Solvers Making Provably Optimal Self-Improvements](https://arxiv.org/abs/cs/0309048)，2003。
- Zelikman 等，[Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation](https://arxiv.org/abs/2310.02304)，COLM 2024。
- Yin 等，[Gödel Agent](https://arxiv.org/abs/2410.04444)，ACL 2025；Robeyns 等，[A Self-Improving Coding Agent](https://arxiv.org/abs/2504.15228)，2025。
- Hu、Lu、Clune，[Automated Design of Agentic Systems](https://arxiv.org/abs/2408.08435)，ICLR 2025；Zhang 等，[AFlow](https://arxiv.org/abs/2410.10762)，ICLR 2025。
- Zhang 等，[Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents](https://arxiv.org/abs/2505.22954)，ICLR 2026。
- Wang 等，[Huxley-Gödel Machine](https://arxiv.org/abs/2510.21614)，ICLR 2026；Zhang 等，[Hyperagents](https://arxiv.org/abs/2603.19461)，2026；Liu 等，[Mendel Gödel Machine](https://arxiv.org/abs/2608.07645)，2026；Ahmed 等，[Organon](https://arxiv.org/abs/2610.33046)，2026。
- He，[Does Failure Feedback Direct Agent Self-Modification?](https://arxiv.org/abs/2610.14662)，2026；Zhao、Ou，[Self-Modification Without Self-Improvement?](https://arxiv.org/abs/2612.04773)，2026。

[返回全书总览](./index.md) · 上一章：[8.4 模型改进自己的训练](./models-improve-training.md) · 下一章：[8.6 进化式搜索与 Dream-RSI](./evolutionary-search.md)
