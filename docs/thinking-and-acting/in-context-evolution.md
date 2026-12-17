---
title: "第 8.7 章：在上下文里进化——提示词、经验手册与技能库"
description: "不改权重、也不改 Agent 的代码，只改它读进上下文的东西：提示词、积累的经验、可复用的技能。Promptbreeder（2023）连“怎样改提示词”的提示词也一起进化；DSPy 的 MIPRO 优化多阶段程序的指令和示例；GEPA（ICLR 2026 口头报告）用自然语言反思轨迹，平均比 GRPO 强化学习高 6%、最多 20%，用的 rollout 最多少 35 倍。ACE 把上下文当成一本不断增补的“作战手册”，避开“越写越短”和“上下文塌缩”两种失败，Agent 任务上提高 10.6%。经验与技能一线：Voyager 的可执行技能库、Agent Workflow Memory 从过去的运行里归纳工作流、ReasoningBank 同时从成功和失败里提炼策略；Anthropic 2025 年 10 月推出的 Agent Skills 让 Agent 可以给自己写新技能。"
pageClass: tinyllm-course
---

# 第 8.7 章：在上下文里进化——提示词、经验手册与技能库

[全书总览](./index.md) · 上一章：[8.6 进化式搜索与 Dream-RSI](./evolutionary-search.md) · 下一章：[8.8 Harness 的递归改进](./harness-self-improvement.md)

::: tip 本章学习目标
读完后，你能说清“在上下文里进化”改的是什么、和改权重、改代码各有什么取舍；能复述 GEPA 为什么能用少得多的 rollout 胜过 GRPO；能说出 ACE 要避免的两种失败；能区分三种经验的形式（可执行的技能、归纳出的工作流、提炼出的策略），说出各自的代表作；知道 Agent Skills 是什么、带来了什么风险；并能说清这一章和专题七的记忆、第 6.2 章的 Reflexion 是什么关系。

**前置：** [第 6.2 章](./reflexion.md)（语言反馈与反思记忆）、[第 6.3 章](./tools-planning-context.md)（上下文管理）、[第 7.1 章](./agent-memory.md)（Agent 记忆的层级）。

**实践方式：** 对照 [GEPA](https://arxiv.org/abs/2507.19457)、[ACE](https://arxiv.org/abs/2510.04618)、[Voyager](https://arxiv.org/abs/2305.16291)、[ReasoningBank](https://arxiv.org/abs/2509.25140) 和 [Agent Skills 公告](https://www.anthropic.com/news/skills)阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.7 在上下文里进化" />

改权重要训练，改代码要冒改坏自己的风险。还有一个更便宜的地方可以改：**模型读进上下文的东西**。同一个模型，换一段更好的指令、带上一份过去总结的经验、调用一个以前写好的技能，表现可以差很多。这一章读的工作都只改这一层，它们是 2025–2026 年落地最快的自我改进。

## 1. 进化提示词

### Promptbreeder：连“怎么改”也一起进化

DeepMind 的 Promptbreeder（Fernando 等，2023）维护一群任务提示词，用大模型对它们做变异，按在训练集上的表现选择。它的特别之处在于**自我指涉**：用来变异任务提示词的“变异提示词”本身也在进化。在算术和常识推理基准上胜过思维链和 Plan-and-Solve 这类人工设计的提示。

### DSPy 与 TextGrad：把程序当成可以优化的对象

- **MIPRO**（Opsahl-Ong 等，EMNLP 2024）是 DSPy 框架里的优化器：一个多阶段的语言模型程序（例如检索、推理、回答三步），每一步都有指令和少样本示例。MIPRO 用一个代理模型加上对“提议”的元优化，联合搜索所有步骤的指令和示例；在 Llama-3-8B 上最多提高 13%，7 个程序里有 5 个最好。
- **TextGrad**（Yuksekgonul 等，2024）把“反向传播”换成文字：让模型对输出写批评意见，再沿着计算图把意见传回去，修改每一步的提示或中间结果。GPQA 上 GPT-4o 零样本从 51% 到 55%。

### GEPA：反思胜过强化学习

GEPA（Agrawal 等，ICLR 2026 口头报告，“Reflective Prompt Evolution Can Outperform Reinforcement Learning”）回答了一个直接的问题：对一个复杂的 Agent 程序，是用强化学习调权重好，还是让模型反思、改提示词好？

它的做法是：让模型用自然语言**读自己的完整轨迹**（推理过程、工具调用、评估结果），诊断哪里出了问题，提出改进后的提示词；同时保留一个**帕累托前沿**（在不同训练样本上各有所长的一批候选），从前沿里选下一轮的父代，而不是只留平均最好的一个。

结果：平均比 GRPO 高 6%、最多高 20%，用的 rollout **最多少 35 倍**；比 MIPROv2 高 10% 以上（AIME-2025 上高 12%）。原因可以和[第 8.3 章](./self-improvement-ceiling.md)对照着理解：强化学习每条轨迹只得到一个标量奖励，信息很少；反思能从一条失败轨迹里读出“为什么错”，信息多得多。

## 2. 上下文当作手册：ACE

### 论证

Stanford 等的 ACE（Zhang 等，ICLR 2026，“Agentic Context Engineering”）不再找“一段最好的提示词”，而是把上下文当成一本**不断增补的作战手册**：生成者执行任务，反思者从结果里提炼经验，整理者把经验以小的增量写进手册，而不是每次重写整本。

它点名要避免两种失败：

- **越写越短**：每次让模型重写提示词，它倾向于压缩，细节和领域知识逐渐丢失；
- **上下文塌缩**：反复整体重写时，积累的细节会随时间被侵蚀，甚至在某一次重写中大幅丢失。

增量更新加上去重和整理，是它对这两种失败的回答。

### 证据

Agent 任务上提高 10.6%，金融任务上提高 8.6%；在 AppWorld 上用一个更小的开源模型达到了排行榜上最好的生产级 Agent 的水平。

### 后来

[第 6.3 章](./tools-planning-context.md)讨论过上下文的压缩和清理：那是为了“装得下”。ACE 关心的是相反的方向：怎样让上下文**积累**有用的东西又不变成垃圾堆。2026 年 3 月的 Meta-Harness 把它推到下一层：让一个编码 Agent 读所有历史候选的代码、分数和轨迹，改的不只是提示词，而是整个运行框架。那是第 8.8 章的起点。

## 3. 积累经验：技能、工作流与策略

另一类工作不改提示词，而是让 Agent 把经验存下来，以后再用。存的形式有三种。

### 可执行的技能：Voyager

NVIDIA 等的 Voyager（Wang 等，2023）在《我的世界》里探索：一个自动课程不断提出新目标，Agent 写代码完成它；成功的代码经过自我验证后存进**技能库**，以后遇到相似的目标直接调用、组合。和此前最好的方法相比，收集到的不同物品多 3.3 倍，科技树里程碑最多快 15.3 倍。技能是代码，所以可以组合、可以复用、可以验证。

### 归纳出的工作流：Agent Workflow Memory

CMU 等的 Agent Workflow Memory（Wang 等，2024）从过去的运行里归纳出可复用的**工作流**（完成一类任务的步骤序列），离线或在线地加进记忆。在 Mind2Web 和 WebArena 上，成功率分别相对提高 24.6% 和 51.1%。

### 提炼出的策略：Memento 与 ReasoningBank

- **Memento**（UCL 等，2025，“Fine-tuning LLM Agents without Fine-tuning LLMs”）把过去的案例存进记忆，并学习一个“该取哪个案例”的选择策略，相当于在记忆上做在线强化学习，不动模型权重。GAIA 验证集上 pass@3 达到 87.88%。
- **ReasoningBank**（Google，ICLR 2026）从**自己判断的成功和失败**里提炼可迁移的推理策略，存成结构化的条目；它还把记忆和测试时扩展结合起来（多跑几次、对比成功与失败的轨迹，提炼更好的策略）。在网页和软件工程任务上，胜过直接存原始轨迹或只存成功经验的记忆。

“只存成功”和“也存失败”的区别值得注意：失败里有“什么不该做”的信息，这正是[第 6.2 章](./reflexion.md) Reflexion 的出发点。

## 4. Agent 自己写技能：Agent Skills

2025 年 10 月，Anthropic 推出了 Agent Skills：一个技能就是一个文件夹，里面有一份 `SKILL.md`（开头写明名称和用途）和可选的脚本、资料。Agent 平时只看到技能的名称和简介，需要时才读入完整内容（渐进披露），所以可以装很多技能而不占满上下文。其中有一个“技能生成器”技能，引导 Claude 生成新技能的 `SKILL.md`，让它可以**给自己写新的技能**。2025 年 12 月，它作为开放标准发布。

这把 Voyager 的想法变成了日常工具：Agent 在工作中发现一个反复出现的流程，就把它写成技能，下次直接用。它也带来了新的风险：技能里可以有脚本，一个恶意的技能可能让 Agent 执行和它声称的用途不符的操作。自己写技能的 Agent，也可能把错误的做法固化下来。

## 5. 改上下文、改代码、改权重：怎么选

| 改什么 | 成本 | 可逆性 | 能学到什么 | 主要风险 |
| --- | --- | --- | --- | --- |
| 上下文（本章） | 低：几次到几百次调用 | 高：换回旧版本即可 | 指令、经验、流程、技能 | 越写越短、上下文塌缩、技能污染 |
| 代码与 harness（第 8.5、8.8 章） | 中 | 中：要有版本管理 | 工具、控制流程、错误处理 | 改坏自己、篡改评估 |
| 权重（第 8.1–8.4 章） | 高：要训练 | 低 | 模型本身的能力 | 遗忘、塌缩、作弊被固化 |

GEPA 的结果说明，在很多任务上，**最便宜的那一层已经能拿到和强化学习相当甚至更好的收益**。代价是这些收益绑在特定的模型和任务上：换一个模型，提示词和经验未必还适用。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 提示词可以自动进化 | Promptbreeder、MIPRO | 成为 DSPy 等框架的标准功能 | 应验 |
| 反思比标量奖励的信息多 | GEPA | 用少得多的 rollout 胜过 GRPO | 应验 |
| 上下文应该增量积累而不是整体重写 | ACE | 被 2026 年的 harness 研究继承 | 应验 |
| 经验应该同时存成功和失败 | ReasoningBank | 胜过只存成功的记忆 | 应验 |
| Agent 可以给自己写技能 | Voyager、Agent Skills | 进入日常工具；带来技能污染的风险 | 应验，有风险 |

## 7. 和这本书的关系

专题七读的是 Agent 怎样**记住**：存什么、怎样召回、怎样用上。这一章读的是同一套机制被用来**变强**：记住的不只是事实，还有做事的方法。它和[第 6.2 章](./reflexion.md)的 Reflexion 一脉相承：Reflexion 写下一句教训，ACE 写下一本手册，Voyager 写下一个技能。三者共同的前提是：**有一个可靠的信号告诉它哪次是成功的**，这又回到了第 8.3 章的裁判问题。

::: warning 常见误区
- **“不改权重的方法都是小打小闹。”** GEPA 平均胜过 GRPO 6%，用的 rollout 最多少 35 倍；在很多任务上，改上下文是性价比最高的自我改进。
- **“每次让模型重写提示词，提示词就越来越好。”** ACE 发现整体重写会越写越短、甚至突然塌缩；增量更新更稳。
- **“只记住成功的经验就够了。”** ReasoningBank 发现同时提炼失败的经验更好。
- **“Agent 自己写的技能都可以放心用。”** 技能里有可执行的脚本，错误或恶意的技能会被反复调用。
:::

## 本章结论

在上下文里进化，只改模型读进来的东西：提示词、经验、技能。Promptbreeder 连变异提示词也一起进化，MIPRO 联合优化多阶段程序的指令和示例，GEPA 用自然语言反思完整轨迹、保留帕累托前沿，平均比 GRPO 高 6%、最多 20%，rollout 最多少 35 倍。ACE 把上下文当成增量积累的手册，避开越写越短和上下文塌缩，Agent 任务上提高 10.6%。经验有三种形式：Voyager 的可执行技能、Agent Workflow Memory 的工作流、Memento 和 ReasoningBank 提炼的策略，后者同时从成功和失败里学。Agent Skills 让 Agent 可以给自己写新技能，也带来了技能污染的风险。这一层成本最低、最容易回滚，收益常常不输强化学习，但绑在特定的模型和任务上。

## 检查理解

1. GEPA 为什么能用少得多的 rollout 胜过 GRPO？

   <details><summary>参考答案</summary>

   GRPO 每条轨迹只得到一个标量奖励（对或错、几分），能告诉模型“这次好不好”，却不能告诉它“为什么”。GEPA 让模型用自然语言读完整的轨迹（推理、工具调用、评估信息），诊断失败的原因，直接写出改进后的提示词；一条失败轨迹里能读出的信息比一个标量多得多。再加上帕累托前沿保留了在不同样本上各有所长的候选，搜索不容易陷在局部。

   </details>

2. ACE 说的“越写越短”和“上下文塌缩”分别是什么？增量更新为什么能避免？

   <details><summary>参考答案</summary>

   越写越短：每次让模型整体重写提示词，它倾向于概括、压缩，领域细节和具体经验逐渐丢失。上下文塌缩：反复整体重写时，某一次重写可能大幅删掉积累的内容，表现突然下降。增量更新只往手册里添加或修改小的条目，不重写整本，已有的内容不会在一次重写中丢失；再配合去重和整理，控制手册的增长。

   </details>

## 参考资料

- Fernando 等，[Promptbreeder: Self-Referential Self-Improvement Via Prompt Evolution](https://arxiv.org/abs/2309.16797)，2023。
- Opsahl-Ong 等，[Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs](https://arxiv.org/abs/2406.11695)（MIPRO），EMNLP 2024；Yuksekgonul 等，[TextGrad](https://arxiv.org/abs/2406.07496)，2024（后发表于 Nature，2025）。
- Agrawal 等，[GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning](https://arxiv.org/abs/2507.19457)，ICLR 2026。
- Zhang 等，[Agentic Context Engineering](https://arxiv.org/abs/2510.04618)（ACE），ICLR 2026；Lee 等，[Meta-Harness](https://arxiv.org/abs/2603.28052)，2026。
- Wang 等，[Voyager](https://arxiv.org/abs/2305.16291)，2023；Wang 等，[Agent Workflow Memory](https://arxiv.org/abs/2409.07429)，2024；Zhou 等，[Memento: Fine-tuning LLM Agents without Fine-tuning LLMs](https://arxiv.org/abs/2508.16153)，2025；Ouyang 等，[ReasoningBank](https://arxiv.org/abs/2509.25140)，ICLR 2026。
- Anthropic，[Introducing Agent Skills](https://www.anthropic.com/news/skills)，2025；Anthropic，[Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)，2025。
- Gao 等，[A Survey of Self-Evolving Agents](https://arxiv.org/abs/2507.21046)，2025。

[返回全书总览](./index.md) · 上一章：[8.6 进化式搜索与 Dream-RSI](./evolutionary-search.md) · 下一章：[8.8 Harness 的递归改进](./harness-self-improvement.md)
