---
title: "第 8.6 章：进化式搜索与 Dream-RSI——大模型当变异算子，历史当模拟器"
description: "FunSearch（2023）和 AlphaEvolve（2025）把大模型放进进化算法：模型负责提出代码的修改，自动评估函数负责打分，档案库负责保留好的程序。AlphaEvolve 找到了 48 次标量乘法完成 4×4 复矩阵乘法的方法，为 Google 的调度系统回收了 0.7% 的算力，让 Gemini 训练的一个关键内核快了 23%；陶哲轩等用它在 67 个数学问题上做了系统的探索。开源的 OpenEvolve、ShinkaEvolve、AdaEvolve 让这套方法普及到系统研究和算法竞赛。2026 年的问题转向“怎样更好地搜索”：Dream-RSI 把过去的发现记录回放成一个便宜的模拟器，在里面评估新的探索策略再拿到真实任务上用；同时，IBM 的研究发现搜索策略的排名会随预算的分法翻转，单种子的比较可能选错赢家。"
pageClass: tinyllm-course
---

# 第 8.6 章：进化式搜索与 Dream-RSI——大模型当变异算子，历史当模拟器

[全书总览](./index.md) · 上一章：[8.5 改写自己的程序](./self-modifying-agents.md) · 下一章：[8.7 在上下文里进化](./in-context-evolution.md)

::: tip 本章学习目标
读完后，你能画出 FunSearch 和 AlphaEvolve 的循环（候选程序、大模型变异、自动评估、档案库），说清它们为什么只适用于“有可靠评估函数”的问题；能说出 AlphaEvolve 在数学、Google 基础设施和 Gemini 训练上的几项结果，以及“AI 加快了自己的训练”在这里是什么意思；知道开源后继者各改进了什么；能解释 Dream-RSI 怎样用历史记录当模拟器来改进探索策略；并能说出评估进化式搜索时最容易犯的错误。

**前置：** [第 8.5 章](./self-modifying-agents.md)（档案库与踏脚石）、[第 8.3 章](./self-improvement-ceiling.md)（裁判的强弱）。

**实践方式：** 对照 [AlphaEvolve 白皮书](https://arxiv.org/abs/2506.13131)、[陶哲轩等](https://arxiv.org/abs/2511.02864)、[ShinkaEvolve](https://arxiv.org/abs/2509.19349)、[Dream-RSI](https://arxiv.org/abs/2609.14858)、[Evolution or Illusion?](https://arxiv.org/abs/2609.19799) 阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.6 进化式搜索与 Dream-RSI" />

[第 8.5 章](./self-modifying-agents.md)的 Agent 改的是自己。这一章的系统改的是**别的程序**：一个排序算法、一个调度规则、一个数学构造、一个 GPU 内核。它们和自我改进的关系有两层：被改的程序有时正是用来训练模型的代码（AlphaEvolve 加快了 Gemini 的训练）；而 2026 年的研究开始改进**搜索过程本身**（Dream-RSI）。

## 1. 循环：大模型当变异算子

FunSearch（DeepMind，Nature，2023 年 12 月在线发表）和 AlphaEvolve（DeepMind，2025）用的是同一个循环：

1. 一个**档案库**里存着已经评估过的程序和它们的分数；
2. 从档案里挑几个程序放进提示词，让大模型提出**修改**（这一步相当于进化算法里的“变异”和“交叉”，只是由模型来做，而且改得有意义）；
3. **自动评估函数**运行新程序、打分；
4. 好的程序进入档案，重复。

FunSearch 只进化一个 Python 函数，用的是岛模型（几个相对独立的子种群），找到了比已知更大的 cap set 构造和更好的在线装箱启发式。AlphaEvolve 把它扩大了：进化**整个代码文件**，用 Gemini Flash 和 Pro 的组合（快的模型多产出、强的模型偶尔给高质量的修改），评估可以是多目标的。

这个循环的前提写在第 3 步里：**必须有一个可靠、自动的评估函数**。数学构造（检查一下就知道是不是更好）、算法（跑一下就知道快不快）、系统调度（模拟一下就知道省多少）都满足；“写一篇好文章”就不满足。这是[第 8.0 章](./self-improvement-overview.md)“验证层级”里“可执行的检查”那一层。

## 2. AlphaEvolve 的结果

### 证据

- **数学**：找到了用 48 次标量乘法完成两个 4×4 复数矩阵相乘的方法，是这一设定下 56 年来第一次改进 Strassen 算法。在一批数学问题上，它大多重新找到了已知最好的构造，并改进了其中一部分。
- **Google 基础设施**：为 Borg 集群调度器找到一个启发式规则，平均回收了 Google 全部算力的 0.7%，已在生产中运行一年以上；简化了 TPU 的一段 Verilog 电路。
- **Gemini 训练**：找到一个更好的矩阵乘分块方法，让 Gemini 训练里一个关键内核快了 23%，整体训练时间减少 1%；FlashAttention 内核最多快 32.5%。

### 后来：数学家怎样用它

2025 年 11 月，Georgiev、Gómez-Serrano、陶哲轩和 Wagner 发表了一份系统的使用报告：在分析、组合、几何和数论的 67 个问题上用 AlphaEvolve 做探索。大多数情况下它重新找到了已知最好的结果，在几个问题上有改进，有时还能从有限的例子里推广出一般的公式；证明则交给 Deep Think 和 AlphaProof。这份报告的价值在于它很冷静：AlphaEvolve 擅长的是**大规模、有明确目标的构造搜索**，而不是提出新的数学概念。

### “AI 加快了自己的训练”是什么意思

23% 的内核加速、1% 的训练时间，常被引用为“AI 已经在改进自己”。准确的说法是：AI 改进了**训练它的代码**中的一小段，而不是它的权重或训练方法；而且这一段的评估函数（内核跑得多快）非常清楚。这是递归自我改进的一个弱版本，也是今天最可靠的版本。

## 3. 开源的后继者

AlphaEvolve 没有开源，社区很快做出了替代品：

- **OpenEvolve**（2025）：最主要的开源复现，后来的工作大多拿它当基线。
- **ADRS**（Berkeley，“Barbarians at the Gate”，2025）用 OpenEvolve 做系统研究：MoE 的负载均衡、多区域调度、事务调度，最多 5 倍的运行时间改进或 50% 的成本下降。作者的论点是：系统研究天然有可靠的评估器（模拟器、基准），特别适合这种方法。
- **ShinkaEvolve**（Sakana，2025）关注样本效率：平衡探索与利用的父代选择、按代码新颖度拒绝重复的候选、用多臂老虎机在几个模型之间分配调用。只用 150 个样本就找到了圆堆积问题的新最好结果。它也被用来进化 AIME 的 Agent 运行框架和 MoE 的负载均衡损失。
- **AdaEvolve**（Berkeley，2026 年 2 月）用分层的自适应控制（局部、全局的老虎机，加上元层面的指导），在 185 个问题上胜过 OpenEvolve、GEPA 和 ShinkaEvolve。

还有两个方向值得一提。**Evolution Fine-Tuning**（2026 年 6 月）把进化搜索的 15.6 万条轨迹拿来训练模型，2B–9B 的模型在 22 个没见过的任务上平均提高 10.22%：搜索的经验被蒸馏进了权重，这是 Agent 一侧和模型一侧的一座桥。**EvoTrias**（2026 年 11 月）把“治理、提议、评判”三种权力分开，评判放在一个 Agent 看不到的**私有评估器**后面，让基准分数保持可信；开放的提议环节能扩展到 68 万行的工业代码仓库，把治理与提议分开还省下 64% 的 token。

## 4. Dream-RSI：用历史当模拟器

### 论证

上面的系统都在改进“被搜索的程序”，搜索策略本身（从档案里挑谁、让模型往哪个方向改、什么时候放弃一条路）是人写死的。Dream-RSI（Zheng 等，Google 与马里兰大学，2026 年 9 月，“Recursive Self-Improvement through Evolving Worlds”）想让搜索策略也能自我改进。

它的做法有三步：

1. 在编码或发现 Agent 外面加一个很薄的编排层，把它的**探索策略**变成显式的、可以编程的东西；Agent 本身不变。
2. 关键的观察：**过去积累下来的发现树，本身就是一个模拟器**。每一次真实的探索都留下了“在这个状态下做了这个选择，结果是什么”的记录。新的探索策略可以先在这些记录上“回放”（论文称之为“做梦”），便宜地评估它会走得怎样。
3. 在模拟器里表现好的策略拿到真实任务上运行；新的真实运行又扩充了模拟器的记录，循环闭合。

它押的前提是：**历史记录足够丰富时，离线评估一个新策略的结果，能大致预测它在线上的表现**。这和[第 8.4 章](./models-improve-training.md)的 LM2LM 用“研究世界模型”代替真实实验是同一个思路。

### 证据

论文在算法工程、数学优化、GPU 内核和 harness 优化 4 个领域的 9 个任务上评估，摘要的结论很保守：“质量有竞争力，并在若干设定下提高了发现效率”。正文给出的数字主要是效率上的：Lasso 求解器上比 SimpleTES 少用最多 162 倍的 Agent 调用，KernelBench 上用少 1.79–2.43 倍的代数达到相近的速度；harness 优化上，TerminalBench 2.1 从 0.7247 提到 0.8090。

### 后来

Dream-RSI 的意义在于方向：它把自我改进的对象从“产物”挪到了“产生产物的过程”。这恰好回应了[第 8.3 章](./self-improvement-ceiling.md)的审计：大多数论文证明的是产物变好，很少证明改进者变好。用回放评估策略，本身就是一种“在相同起点、相同数据上比较不同的改进方法”的机制。同期的 RSI-Anything（2026 年 10 月）把世界模型放进更一般的改进循环里，思路类似。

风险也一样：模拟器只包含过去走过的路，一个擅长“在旧记录上表现好”的策略，可能只是学会了过去的偏好；所以它必须持续用真实运行更新记录。

## 5. 评估的陷阱

进化式搜索论文的比较特别容易出问题。IBM 的 Oved 等（2026 年 9 月，“Evolution or Illusion?”）发现：

- 同样的总预算，分成“多个种子 × 少轮次”还是“少种子 × 多轮次”，**不同搜索策略的排名会翻转**；
- 只看一个种子可能选错赢家：在一个任务上，单种子时最差的策略到 40 个种子时变成最好（3 种策略、5 个任务）。

同一组作者随后指出，比较不同策略时应该**在相同的 token 预算下**比，而不是相同的候选程序数：一个候选的成本从 1.6 万到 3.9 万 token 不等；按 token 对齐后，进化相对独立采样的优势大多消失，15 个任务–方法组合里有 12 个只高 5% 以内。这和第 8.3 章的审读清单一致：重复跑、算力对齐、看方差。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 大模型可以当有意义的变异算子 | FunSearch、AlphaEvolve | 开源复现普遍有效 | 应验 |
| 只适用于有可靠评估函数的问题 | 两篇论文自己的限定 | 系统研究、数学构造、内核优化最成功 | 应验 |
| AI 加快了自己的训练 | AlphaEvolve（23% 内核、1% 训练时间） | 成立，但改的是训练代码的一小段 | 弱版本成立 |
| 能做出新的数学 | 媒体报道 | 陶哲轩等：擅长构造搜索，证明交给别的系统 | 部分成立 |
| 搜索策略本身可以自我改进 | Dream-RSI | 方向成立，摘要只报告“有竞争力” | 证据初步 |
| 策略之间的比较可靠 | 早期论文 | 排名随预算分法翻转，单种子会选错 | 不可靠 |

## 7. 和这本书的关系

这一章的系统都在“生成”和“验证”之间分工：大模型负责生成看起来有希望的修改，评估函数负责最终裁决。它们之所以比前几章的自我训练更稳，是因为裁判是**外部的、可执行的、Agent 改不了的**；EvoTrias 把评估器放到私有的地方，是把这一点做成了制度。[第 4.6 章](./test-time-rl-scaling.md)说推理时多花算力能换来更好的答案，进化式搜索是这件事最大规模的版本：花几千上万次模型调用，换一个更好的程序。

::: warning 常见误区
- **“AlphaEvolve 能解决任何问题。”** 它需要一个可靠、自动的评估函数；没有清楚的分数，就没有进化的方向。
- **“AlphaEvolve 让 Gemini 改进了自己。”** 它改进的是训练 Gemini 的一个内核，不是权重，也不是训练方法。
- **“一次运行的结果能说明哪种搜索策略更好。”** 策略排名会随种子和预算的分法翻转，必须重复跑、对齐算力。
:::

## 本章结论

FunSearch 和 AlphaEvolve 把大模型放进进化算法：档案库保留好的程序，大模型提出修改，自动评估函数打分。它只适用于有可靠评估的问题，但在这些问题上非常成功：AlphaEvolve 用 48 次标量乘法完成 4×4 复矩阵乘法，为 Google 回收 0.7% 的算力，让 Gemini 训练的一个关键内核快 23%、训练时间减少 1%；陶哲轩等的报告说明它擅长大规模构造搜索。OpenEvolve、ShinkaEvolve、AdaEvolve 让方法普及，EvoTrias 把评估器放到 Agent 看不到的地方。Dream-RSI 把改进的对象挪到搜索过程本身：用过去的发现记录回放评估新的探索策略，再拿到真实任务上运行。评估这类系统时，策略排名会随预算的分法翻转，必须重复运行、对齐算力。

## 检查理解

1. 为什么说 AlphaEvolve 的裁判比第 8.2 章的多数投票可靠得多？这种可靠性有什么代价？

   <details><summary>参考答案</summary>

   AlphaEvolve 的裁判是运行程序得到的客观分数（乘法次数、运行时间、回收的算力），由代码执行决定，被搜索的程序改不了它；多数投票只看回答之间是否一致，模型可以靠输出相同答案骗过它。代价是适用范围窄：只有能写出自动评估函数的问题才能用，开放式的任务做不了。

   </details>

2. Dream-RSI 的“做梦”是指什么？它要成立需要什么前提？

   <details><summary>参考答案</summary>

   指把过去真实探索留下的发现树当作模拟器，在上面回放、离线评估一个新的探索策略会走得怎样，而不必每次都真的运行。前提是历史记录足够丰富，离线评估的结果能大致预测策略在真实任务上的表现；所以新的真实运行必须不断加入记录，否则策略可能只学会了过去记录里的偏好。

   </details>

## 参考资料

- Romera-Paredes 等，[Mathematical discoveries from program search with large language models](https://www.nature.com/articles/s41586-023-06924-6)（FunSearch），Nature 625，2024。
- Novikov 等，[AlphaEvolve: A coding agent for scientific and algorithmic discovery](https://arxiv.org/abs/2506.13131)，2025；DeepMind，[AlphaEvolve 博客](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)，2025。
- Georgiev、Gómez-Serrano、Tao、Wagner，[Mathematical exploration and discovery at scale](https://arxiv.org/abs/2511.02864)，2025。
- [OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve)；Cheng 等，[Barbarians at the Gate: How AI is Upending Systems Research](https://arxiv.org/abs/2510.06189)，2025；Lange 等，[ShinkaEvolve](https://arxiv.org/abs/2509.19349)，2025；Cemri 等，[AdaEvolve](https://arxiv.org/abs/2602.20133)，2026。
- Lee 等，[Evolution Fine-Tuning](https://arxiv.org/abs/2606.29082)，2026；Ai 等，[Where Autonomy Belongs: A Separation of Powers for Agentic Program Evolution](https://arxiv.org/abs/2611.15309)（EvoTrias），2026。
- Zheng 等，[Dream-RSI: Recursive Self-Improvement through Evolving Worlds](https://arxiv.org/abs/2609.14858)，2026；[RSI-Anything](https://arxiv.org/abs/2610.13912)，2026。
- Oved 等，[Evolution or Illusion?](https://arxiv.org/abs/2609.19799)，2026；Oved 等，[LLM Evolutionary Search Strategies Should be Compared by Tokens](https://arxiv.org/abs/2610.23977)，2026。

[返回全书总览](./index.md) · 上一章：[8.5 改写自己的程序](./self-modifying-agents.md) · 下一章：[8.7 在上下文里进化](./in-context-evolution.md)
