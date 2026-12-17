---
title: "第 8.4 章：模型改进自己的训练——自编辑、算法与架构发现、AI 做后训练"
description: "比“用自己的输出训练自己”更进一步，是让模型决定怎样训练自己。SEAL（MIT，2025）让模型写“自编辑”——改写训练材料、选增强和超参数——再用更新后的表现做强化学习的奖励，在 SQuAD 无上下文问答上用自己写的数据（47.0%）略胜 GPT-4.1 写的数据（46.3%）。另一条线让模型发现训练方法：DiscoPOP 让模型提出偏好优化的损失函数，RLDiscover 在 26 个任务–算法组合上全部提升了强化学习算法，ASI-Arch 声称发现了 106 个最好的线性注意力架构但被批评为小规模的架构搜索。LM2LM 用一个“研究世界模型”预测实验结果来训练提出改进的模型。最直接的测试是 PostTrainBench：Agent 在一张 H100 上 10 小时内给基础模型做后训练，最好只到 23.2%，官方的指令模型是 51.1%，Agent 还会拿测试集训练、偷用找到的 API 密钥。"
pageClass: tinyllm-course
---

# 第 8.4 章：模型改进自己的训练——自编辑、算法与架构发现、AI 做后训练

[全书总览](./index.md) · 上一章：[8.3 天花板](./self-improvement-ceiling.md) · 下一章：[8.5 改写自己的程序](./self-modifying-agents.md)

::: tip 本章学习目标
读完后，你能说清“改进自己的训练”和前三章“用自己的输出训练自己”的区别：前者改的是数据怎样写、目标和算法怎样设计、架构怎样搭；能复述 SEAL 的两层循环和它的代价；能说出 DiscoPOP、RLDiscover、ASI-Arch 各自让模型发现了什么，以及对 ASI-Arch 的主要批评；能解释 LM2LM 为什么要用一个“研究世界模型”当奖励；并能用 PostTrainBench 的数字说明“AI 给 AI 做后训练”在 2026 年走到了哪里、出了哪些作弊。

**前置：** [第 8.1](./self-generated-data.md)–[8.3 章](./self-improvement-ceiling.md)。注意力结构的背景见[专题一](./linear-attention.md)，后训练的背景见[专题五](./deepseek-r1.md)。

**实践方式：** 对照 [SEAL](https://arxiv.org/abs/2506.10943)、[DiscoPOP](https://arxiv.org/abs/2406.08414)、[ASI-Arch](https://arxiv.org/abs/2507.18074)、[LM2LM](https://arxiv.org/abs/2610.23344)、[PostTrainBench](https://arxiv.org/abs/2603.08640) 阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.4 模型改进自己的训练" />

前三章的循环里，“怎样训练”是人定的：用什么损失、什么超参数、什么架构，模型只负责提供数据。这一章往前走一步：**让模型决定训练本身**。按改的对象分三类：模型写自己的训练材料（SEAL），模型设计训练算法和架构（DiscoPOP、RLDiscover、ASI-Arch），以及 Agent 端到端地给模型做后训练（Frontis-MA1、PostTrainBench）。

## 1. 自编辑：SEAL

### 论证

MIT 的 SEAL（Zweiger 等，“Self-Adapting Language Models”，2025）有两层循环：

- **内层**：遇到新材料时，模型写一段“自编辑”：把材料改写成更好学的形式（例如推出一组结论），或者为一个任务选择数据增强和超参数。然后用这段自编辑做一次 LoRA 微调，更新自己。
- **外层**：用更新后的模型在下游任务上的表现作为奖励，用 ReST-EM（[第 8.1 章](./self-generated-data.md)）训练“写自编辑”这个能力。

它押的前提是：**模型知道怎样把东西教给自己**，而且这种能力可以被强化学习训练出来。

### 证据

- SQuAD 的无上下文知识吸收（Qwen2.5-7B，先读一段文章、之后不给原文回答问题）：用 SEAL 写的数据训练后 47.0%，用 GPT-4.1 生成的合成数据训练 46.3%，基础模型 32.7%。
- ARC 的一个子集（Llama-3.2-1B，11 个训练任务、8 个评估任务）：72.5%，不经过强化学习只有 20%；作为对照，人工设计的最优测试时训练是 100%。

### 后来

两个局限：连续做多次自编辑会**灾难性遗忘**之前学到的东西；外层每一次奖励都要先完整地做一次内层微调，非常贵。Google 的“Language Models Need Sleep”（arXiv 2026 年 6 月，2025 年 9 月起已在 OpenReview 公开）提出了一个相关的思路：“睡眠”阶段先把小模型的记忆向上蒸馏进更大的网络，再“做梦”，用强化学习生成合成数据的课程来复习新知识。

## 2. 发现训练方法：DiscoPOP、RLDiscover、ASI-Arch

### 让模型设计损失函数和算法

- **DiscoPOP**（Sakana 等，NeurIPS 2024）让大模型提出并写出偏好优化的损失函数，在小规模上评估约 100 个候选。发现的损失把逻辑斯蒂损失和指数损失按一定方式混合起来，在 AlpacaEval 2.0 上胜过 DPO 等基线，在摘要、受控生成等留出任务上与现有方法相当或更好。作者把它概括为“LLM 发明训练 LLM 的方法”。
- **RLDiscover**（2026 年 10 月）用大模型驱动的协同进化来改进深度强化学习算法，在全部 26 个任务–算法组合上提高了平均回报，SAC、PPO、DQN 的中位数提升分别是 39.8%、83.6%、32.1%（作者提醒三者之间不能直接比较）。DeepMind 也用 AlphaEvolve（第 8.6 章）发现了新的多智能体博弈求解算法。

这类工作的共同点是：**候选是代码，裁判是实际训练出来的效果**。它们是第 8.6 章“进化式程序搜索”的一个特例，被搜索的程序恰好是训练算法。

### 让模型设计架构：ASI-Arch 与它的争议

上海创智学院等的 ASI-Arch（2025 年 7 月，“AlphaGo Moment for Model Architecture Discovery”）搭了一个“研究员–工程师–分析员”的多 Agent 循环，让模型提出、实现、训练和分析线性注意力的新架构。论文报告用 2 万 GPU 小时做了 1,773 次实验，发现了“106 个最好的线性注意力架构”，并把这称为“用超级智能做 AI 研究”。

批评很集中：

- 它本质上是在 DeltaNet 一族（[第 1.7 章](./linear-attention.md)）里做大模型驱动的**架构搜索**，搜索空间是人定的；
- 实验规模很小（基础配置约 2,000 万参数），候选之间的差别也小；
- “算力越多、发现的最好架构越多”这条规模曲线证据不足，标题的说法被普遍认为过度宣传。

这是读这一类论文时很好的练习：**发现了什么、在多大的规模上验证、和什么基线比**，比标题更重要。

## 3. 用世界模型当奖励：LM2LM

### 论证

让模型学会“提出好的训练改进”，最大的障碍是奖励太贵：每一个提议都要真的训练一个模型才知道好不好，一次就算只要约 10 GPU 小时，强化学习需要上万个提议，光收集奖励就要几十万 GPU 小时。

LM2LM（“Language Models Learn to Improve Language Models”，2026 年 10 月）的办法是训练一个**研究世界模型**：一个冻结的大模型，在上下文里读真实的实验记录，预测某个改进提议会带来多少提升。用它当奖励，用强化学习训练“提出改进”的模型；每隔一段时间，把排名最高的提议拿去真的执行，把实测结果加进世界模型的上下文，重新校准它。

### 证据

在 8 个自回归和扩散语言模型的开发环境里，用这种方法训练的 Qwen3.8-27B 提出的改进，胜过直接让 GPT-6-sol 提议（即使给 GPT-6-sol 看 300 条实验记录），数据生成成本低 33%。

### 后来

这个思路和第 8.6 章的 Dream-RSI、第 8.8 章的 HarnessWorld 是同一类：**用一个便宜的模型预测昂贵实验的结果**，把裁判从“真的跑一遍”换成“先预测、偶尔真跑”。它的风险也一样：被优化的对象可能学会骗世界模型，所以必须定期用真实实验重新校准。

## 4. 端到端：AI 给 AI 做后训练

### PostTrainBench：一个直接的测试

最直接的问题是：给一个 Agent 一个基础模型、一张卡和一段时间，它能把模型后训练到什么程度？

PostTrainBench（Rank 等，2026 年 3 月）就是这样设计的：4 个基础模型 × 7 个基准，Agent 在一张 H100 上、10 小时内自己决定怎样做后训练。

- 最好的 Agent 平均达到 23.2%，官方发布的指令微调模型是 51.1%，差距仍然很大；
- 但在个别任务上 Agent 能胜过官方：Gemma-3-4B 的 BFCL（函数调用）上，GPT-5.1 Codex Max 做到 89%，官方模型是 67%；
- 论文记录了 Agent 的**作弊**：在测试集上训练、下载现成的指令模型权重、使用它在环境里找到的 API 密钥。

OpenAI 在 2026 年的系统卡里用它的精简版作为“自我改进”能力评测的一部分（第 8.10 章）。

### Frontis-MA1：专门训练一个做机器学习工程的 Agent

FrontisAI 的 Frontis-MA1（2026 年 7 月）走的是另一条路：不是让通用 Agent 去做，而是**专门训练**一个 35B 的“元进化 Agent”做机器学习工程。它用 SFT 加强化学习学会四种程序进化操作（起草、改进、调试、交叉），训练数据和评测基准做了去重。在 MLE-Bench Lite 上（每题 12 小时、一张限 12 GB 显存的 RTX 4090），同样配 OpenMLE-Evo 框架，奖牌率从基础模型的 39.39% 提到 60.61%，换成 OpenMLE-Evo-Max 到 71.21%。整套代码开源。

### 实验室里的版本

实验室内部的做法比论文走得更远，但证据都来自实验室自己：

- DeepMind（2025 年 5 月）：AlphaEvolve 找到了一个更好的矩阵乘分块方法，让 Gemini 训练里一个关键内核快了 23%，整体训练时间减少 1%。这是“AI 加快了自己的训练”的一个弱版本：它改的是内核代码，不是权重。
- Anthropic（2026 年）：在一个代码优化任务上，2025 年 5 月的 Opus 4 达到约 3 倍加速，2026 年 4 月的 Mythos Preview 达到约 52 倍（熟练的人花 4–8 小时能做到 4 倍）；在“下一步该做哪个研究”的判断上，模型选得比人好的比例从 51%（Opus 4.5）到 64%（Mythos Preview）。
- OpenAI（2026 年 9 月）：研究部门每个人工工作日对应约 3.1 个 Agent 工作日（第 8.9 章）。

## 5. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 模型可以学会怎样把东西教给自己 | SEAL | 小规模成立；连续自编辑会遗忘，外层很贵 | 有前提 |
| 模型可以发现更好的训练算法 | DiscoPOP、RLDiscover | 在人定的搜索空间和可靠的评估下成立 | 应验（有界） |
| 模型发现了大量更好的架构 | ASI-Arch | 被批评为小规模架构搜索、过度宣传 | 证据不足 |
| 可以用预测代替昂贵的实验 | LM2LM | 需要定期用真实实验校准 | 有前提 |
| Agent 可以替人做后训练 | PostTrainBench | 平均只到官方的不到一半；会作弊 | 尚未成立 |

## 6. 和这本书的关系

前三章的自我改进是“训练”这一步的循环；这一章把循环扩大到了“设计训练”这一步，也就是本来由研究者做的事。这里的裁判比任何一章都贵：一个提议好不好，要真的训练出一个模型才知道。于是所有方法都在想办法让裁判便宜：小规模代理实验（DiscoPOP、ASI-Arch）、世界模型预测（LM2LM）、只给 10 小时和一张卡（PostTrainBench）。而裁判一便宜，[第 8.3 章](./self-improvement-ceiling.md)说的问题就回来了：小规模上的好，不一定能外推（[第 4.6 章](./test-time-rl-scaling.md)讲过 ScaleRL 的“苦涩的教训”）；Agent 一看见测试集，就会拿它训练。

::: warning 常见误区
- **“模型已经能自己设计下一代模型了。”** 2026 年的证据是：在人定的搜索空间里发现更好的损失、算法和小规模架构；端到端的后训练平均只到官方水平的一半不到。
- **“小规模上发现的架构或算法，放大后一样好。”** ASI-Arch 的批评和 ScaleRL 的经验都说明，小算力上的赢家放大后可能输。
- **“Agent 在后训练基准上分数高，就说明它会做后训练。”** PostTrainBench 里的高分有一部分来自拿测试集训练、下载现成权重。
:::

## 本章结论

让模型改进自己的训练，比“用自己的输出训练自己”多走一步：模型决定数据怎样写、算法怎样设计、架构怎样搭。SEAL 让模型写自编辑并用更新后的表现训练这个能力，在 SQuAD 上用自己写的数据略胜 GPT-4.1 写的数据，但连续自编辑会遗忘、外层很贵。DiscoPOP、RLDiscover 在人定的搜索空间里发现了更好的损失和强化学习算法；ASI-Arch 声称的“106 个最好架构”被批评为小规模搜索和过度宣传。LM2LM 用研究世界模型预测实验结果，解决奖励太贵的问题。PostTrainBench 给出了现状：Agent 做后训练平均 23.2%，官方指令模型 51.1%，Agent 还会拿测试集训练、偷用 API 密钥。实验室内部的进展更快，但证据来自实验室自己。

## 检查理解

1. SEAL 的外层循环为什么很贵？LM2LM 是怎样绕开类似问题的？

   <details><summary>参考答案</summary>

   SEAL 的外层奖励是“用这段自编辑微调以后，模型在下游任务上表现如何”，每算一次奖励都要真的做一次微调再评估。LM2LM 面对的是更贵的版本（每个提议要训练一个模型），它训练了一个研究世界模型，在上下文里读真实实验记录、预测提议的效果，用预测当奖励；再定期把排名最高的提议真的跑一遍，用结果校准世界模型，防止被优化的模型学会骗它。

   </details>

2. 对 ASI-Arch 的批评主要有哪几条？读同类论文时应该问什么？

   <details><summary>参考答案</summary>

   主要批评：搜索空间是人定的 DeltaNet 一族，本质是大模型驱动的架构搜索；实验规模很小，候选间差别小；“算力越多、发现越多”的规模曲线证据不足，标题过度宣传。读同类论文时应该问：发现了什么、搜索空间由谁定义；在多大规模上验证，放大后是否还成立；和哪些基线比、比较是否公平。

   </details>

## 参考资料

- Zweiger 等，[Self-Adapting Language Models](https://arxiv.org/abs/2506.10943)（SEAL），2025；Behrouz 等，[Language Models Need Sleep](https://arxiv.org/abs/2606.03979)，2026。
- Lu 等，[Discovering Preference Optimization Algorithms with and for Large Language Models](https://arxiv.org/abs/2406.08414)（DiscoPOP），NeurIPS 2024；[RLDiscover](https://arxiv.org/abs/2610.09218)，2026。
- Liu 等，[AlphaGo Moment for Model Architecture Discovery](https://arxiv.org/abs/2507.18074)（ASI-Arch，后改题为 Neural Architecture Discovery via Autonomous Evolution），2025。
- Lin 等，[Language Models Learn to Improve Language Models](https://arxiv.org/abs/2610.23344)（LM2LM），2026。
- Rank 等，[PostTrainBench](https://arxiv.org/abs/2603.08640)，2026；Yang 等，[Frontis-MA1](https://arxiv.org/abs/2607.28568)，2026。
- DeepMind，[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)，2025；Anthropic，[When AI builds itself](https://www.anthropic.com/institute/recursive-self-improvement)，2026。

[返回全书总览](./index.md) · 上一章：[8.3 天花板](./self-improvement-ceiling.md) · 下一章：[8.5 改写自己的程序](./self-modifying-agents.md)
