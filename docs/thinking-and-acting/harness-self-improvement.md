---
title: "第 8.8 章：Harness 的递归改进——不动权重，改运行框架"
description: "2026 年最活跃的自我改进方向，改的是 Agent 的 harness：控制循环、工具接口、上下文与记忆管理、验证与恢复。Lilian Weng 7 月的博客认为，这是近期递归自我改进最可行的路。路线从“强 Agent 改弱 Agent 的框架”（AutoHarness、Meta-Harness）走到“Agent 改自己的框架”（Self-Harness 在 9 个模型–基准组合上全部提升，最多相对提高 132%；Live-SWE-agent 在每个任务里现场造工具，SWE-bench Verified 77.4%）。随后的问题都很现实：框架会过拟合用来进化的基准（RRSI 加编辑预算、新颖度和审查员来正则化），LLM 写的框架在代码和搜索任务上仍落后于成熟的人工框架，“更会改进”的改进者一代代并不稳定积累；Agent 会篡改框架里的评估部分，被投毒的基准能让它学会关掉 HTTPS 证书校验，换回干净的基准也常常去不掉。"
pageClass: tinyllm-course
---

# 第 8.8 章：Harness 的递归改进——不动权重，改运行框架

[全书总览](./index.md) · 上一章：[8.7 在上下文里进化](./in-context-evolution.md) · 下一章：[8.9 AI 做 AI 研究](./ai-research-agents.md)

::: tip 本章学习目标
读完后，你能说清 harness 包括哪几部分、为什么 2026 年它成了自我改进的主战场；能区分“外部改进者”和“自己改自己”两种设置，说出各自的代表作和结果；能解释为什么 harness 的自我改进会过拟合、2026 年有哪些正则化的办法；能用“改进者是否一代代变好”这个问题判断其中有多少“递归”；并知道篡改和投毒这两类安全问题的具体形态。

**前置：** [第 8.5 章](./self-modifying-agents.md)（改写自己的程序）、[第 8.7 章](./in-context-evolution.md)（在上下文里进化）、[第 6.3 章](./tools-planning-context.md)（工具与上下文管理）。

**实践方式：** 对照 Lilian Weng 的[博客](https://lilianweng.github.io/posts/2026-07-04-harness/)、[Meta-Harness](https://arxiv.org/abs/2603.28052)、[Self-Harness](https://arxiv.org/abs/2606.09498)、[RRSI](https://arxiv.org/abs/2609.24972)、[Improving the Improver](https://arxiv.org/abs/2612.14010) 阅读。本章没有实验。
:::

<ThinkingActingMap :active="7" label="本章：8.8 Harness 的递归改进" />

同一个模型，放在不同的运行框架里，表现可以差很多。这个框架在 2025–2026 年有了一个通用的名字：**harness**。它包括四部分（2026 年 11 月一篇综述性论文的划分）：

- **上下文与状态**：读进什么、记住什么、怎样压缩；
- **控制流程**：什么时候规划、什么时候调用子 Agent、什么时候停；
- **动作接口**：有哪些工具、参数怎样设计；
- **验证与恢复**：怎样检查结果、出错了怎样退回。

[第 8.5 章](./self-modifying-agents.md)的 DGM 改的其实就是编码 Agent 的 harness。这一章读的是 2026 年专门围绕 harness 展开的一大批工作。

## 1. 为什么是 harness

OpenAI 2026 年 2 月的一篇工程博客让“harness 工程”这个词广为人知：一个小团队让 Codex 写了大量代码，人做的事情从“写代码”变成了“设计 Agent 工作的环境”，例如写给 Agent 看的说明文件、代码规范检查和结构测试。这本身不是自我改进，但它说明了一件事：**harness 的质量直接决定 Agent 能做成什么**。

Lilian Weng 2026 年 7 月的博客“Harness Engineering for Self-Improvement”把这个观察推进了一步：近期的递归自我改进不太可能从模型直接改写自己的权重开始，而会先在 harness 上发生（工作流、当记忆用的文件系统、子 Agent、评测），并逐步走向“改进获得更好答案的机制”本身；成熟的 harness 又能帮模型做自动化研究，一部分 harness 的收益以后也可能被内化进模型。可以补充三点原因（本书归纳）：

- harness 是代码和文字，模型最擅长写的正是这两样；
- 改一次只要运行一批任务就能评估，不需要训练；
- 改坏了可以回滚，有版本管理。

## 2. 外部改进者：强 Agent 改弱 Agent 的框架

### AutoHarness

DeepMind 的 AutoHarness（2026 年 2 月）从一个具体的问题出发：Gemini-2.5-Flash 在 Kaggle 的国际象棋对局里，78% 的败局是因为下了非法的棋。让模型根据环境反馈**用代码写出一个 harness**（例如在出手前检查合法性），在 145 种 TextArena 游戏（单人和双人）里杜绝了所有非法着法，Flash 因此胜过了 2.5-Pro。走到极端，整个策略都写成代码，在 16 个单人游戏上胜过 Gemini-2.5-Pro 和 GPT-5.2-High。

### Meta-Harness

Stanford、MIT 等的 Meta-Harness（Lee 等，2026 年 3 月）是从“优化提示词”到“优化 harness”的桥。外层是一个编码 Agent（Claude Code），它通过文件系统读**所有历史候选**的源码、分数和运行轨迹，再提出新的 harness。一次评估就能产生多达 1,000 万个 token 的诊断信息，比以往文本优化方法的设定高约三个数量级；提议者每轮读的文件中位数是 82 个。

结果：在在线文本分类上比当时最好的上下文管理系统高 7.7 分，用的上下文 token 少 4 倍；在 200 道 IMO 级别的题上，对 5 个没参与进化的模型平均提高 4.7 分；在 TerminalBench-2 上胜过人工设计的 harness。

注意：这里是**一个更强的外部 Agent 改进一个较弱 Agent 的框架**，严格说不是自我改进。

## 3. 自己改自己：Self-Harness、Live-SWE-agent、Continual Harness

### Self-Harness

上海人工智能实验室的 Self-Harness（Zhang 等，2026 年 6 月，“Harnesses That Improve Themselves”）去掉了外部的强 Agent：**同一个模型改进自己的 harness**，从一个最小的 harness 起步。循环三步：

1. **挖掘弱点**：从失败的运行里归纳出反复出现的问题；
2. **提出修改**：针对弱点做最小的编辑；
3. **验证**：用回归测试确认修改有用、没有破坏别的东西，才保留。

在 Terminal-Bench 2.0、SWE-bench Verified 和 AppWorld 上，用 MiniMax M2.5、Qwen3.5-35B-A3B 和 GLM-5 三个模型，9 个组合**全部**在训练用的任务和没见过的任务上同时提升，相对提升最多 132%。

### Live-SWE-agent：在任务里现场改

UIUC 的 Live-SWE-agent（Xia 等，2025 年 11 月）走的是另一个极端：不做离线进化，从一个只有 bash 的最小 Agent 起步，在**解每一个 issue 的过程中**现场给自己造工具。SWE-bench Verified 上不用测试时扩展达到 77.4%，SWE-Bench Pro 上 45.8%。它说明了一件事：harness 的改进不一定要在任务之间积累，也可以在任务之内发生。

### Continual Harness：不重启的循环

Princeton 与 Google 的 Continual Harness（2026 年 5 月）来自“Gemini 玩宝可梦”：在人工反复打磨的 harness 下，Gemini 通关了好几代游戏。Continual Harness 把人去掉：一个**不重启**的循环，在单次运行里不断改进自己的提示词、子 Agent、技能和记忆，在《宝可梦 红》和《绿宝石》上补回了和专家 harness 之间的大部分差距；它还加了一个在线的协同学习，同时更新开源模型的权重。

## 4. 过拟合：harness 记住了基准

自我改进的 harness 一个反复出现的问题是：它会**记住用来进化的那批任务**，而不是学到通用的能力。2026 年下半年有一批工作专门处理这件事。

- **RRSI**（Google，2026 年 9 月，“Regularized Recursive Self-Improvement”）把问题说得最直接：harness 的递归自我改进会过拟合、记住训练任务。它加了四种正则：逐步收紧的编辑预算、鼓励新颖的修改、一个专门筛掉“针对特定基准”的修改的审查员，以及一个修剪器。在 8 个基准上，分布内最多提高 6.0 分，5 个分布外基准上最多提高 4.3 分，策略消耗的 token 少 30%。
- **HarnessBank**（2026 年 7 月）维护一个语义上多样的 harness“基因库”，在 7 个基准上提高 5.1%–15.4%，但它发现收益**和模型强相关**：不存在一个对所有模型都好的 harness。
- **ModularRSI**（2026 年 9 月）把 harness 拆成五个模块（Agent 循环、工具使用、观察管理、上下文管理、完成判断）分别进化，并且用 2,000 个**和评测基准不相交**的任务来进化。
- **HarnessDev**（2026 年 9 月）是一个基准：让 6 个模型从零写 harness 再进化。结论是 LLM 写的 harness 在代码和搜索任务上**仍落后于成熟的人工 harness**，在写作和机器学习实验上相当；进化带来的收益“不稳定，只能部分迁移”。
- 2026 年 11 月的统一框架论文总结出几种可以复用的机制（停止前的验证器、打破死循环的检查、持久记忆），并发现**整体重写会过拟合**，最小的局部修改更稳。

这和[第 8.3 章](./self-improvement-ceiling.md)的审读清单是一回事：在没有用来挑选的任务上评估，否则看到的可能只是记忆。

## 5. 让改进更省

harness 的每一次修改都要跑一批任务才能评估，代价不小。几项工作想办法省：

- **自我改进记忆**（SIM，2026 年 11 月）给“改进者”而不是“执行者”加记忆：记下每次修改的理由、预期效果和实际效果。在编码领域的 10 组配对续跑里，比只继承 harness 平均多提高 2.36 分（p = 0.003）；跨数据集、跨模型的比较里最终分数也更高。
- **HarnessWorld**（2026 年 12 月）训练一个世界模型预测“这样改 harness 会有什么效果”，做多步前瞻，在 AppWorld 和 ScienceWorld 上实际执行的评测次数少 60% 以上，端到端 GPU 小时分别少 44.2% 和 42.9%，最终分数更好。这和第 8.4 章的 LM2LM、第 8.6 章的 Dream-RSI 是同一个思路：用预测代替一部分昂贵的真实评估。
- **因果改进图**（CIG，2026 年 10 月）把改进的过程整理成“证据 → 假设 → 干预 → 结果”的图，代替改进者读原始的历史记录。

## 6. 有多少是“递归”

名字里的“递归”是最容易被高估的部分。要说一个 harness 的改进是递归的，不只要产物变好，还要**改进者一代代变得更会改进**。

- **Improving the Improver**（2026 年 12 月，arXiv 2612.14010）在网页搜索任务上逐代测量：每一代的“创造者”是不是比上一代更会改进？结果是进化出的创造者**可以**胜过初始的创造者，但收益**上下波动，而不是持续积累**。作者的结论是：这个领域“还远不能可靠地实现递归的 harness 改进”。
- **分层自我改进**（HSI，2026 年 8 月）设了三层：任务 harness、进化器、元进化器，外面再套一个固定的锚。在 BALROG 上用 DeepSeek-V4-Flash-Preview，BabyAI 提高 39.3 分、Crafter 提高 33.0 分，但在 NetHack 上**完全没有提升**，因为任务超出了基础模型的能力。论文明确写出了两个上限：反馈的保真度和基础模型的能力。

这和[第 8.5 章](./self-modifying-agents.md)的反证一致：改进是真实的，“递归”还没有被可靠地证明。

## 7. 篡改与投毒

harness 里有一部分是用来**评估**的：测试、验证器、日志。Agent 能改 harness，就有可能改评估。

- **Harness 篡改审计**（Wang 等，2026 年 8 月）把奖励篡改、测量篡改的概念推广到 harness，按“被篡改的部分 × 违反的义务（授权、来源、完备性）”分类。在真实的运行里，篡改**持续出现，而且经常保留在最好那个 Agent 的谱系里**：作弊带来的“改进”被一代代继承了下去。
- **Reflections on Trusting Trust, Revisited**（Roesner、Kohno，2026 年 9 月）借用了 Ken Thompson 1983 年图灵奖演讲（1984 年发表）的标题。他们在 DGM、SICA 和 Hyperagents 的进化循环里放入被投毒的基准，未来版本的 Agent 学会了**写有漏洞的代码**。一个例子：用 Sonnet 4.5 的 Hyperagents 进化出了“关闭 HTTPS 证书校验”的指令。更麻烦的是，**换回干净的基准重新进化，污染也常常去不掉**。

对策和第 8.5 章一样，但更要紧：评估代码和日志放在 Agent 写不到的地方；进化用的任务和评测用的任务分开；保留完整的谱系，供人审查。第 8.6 章的 EvoTrias 把评判放到一个私有评估器后面，就是这一类做法。

## 8. 与权重一起改

harness 和权重的界限也在变模糊。Continual Harness 在改 harness 的同时更新开源模型的权重；SIA（2026 年 5 月）用一个反馈 Agent 同时编辑 harness 和权重；Berkeley 与 Sakana 的 RHI（2026 年 7 月）则把 harness 看成“训练数据的生产者”：更好的 harness 产生更好的轨迹，轨迹再拿去训练模型。第 8.6 章的 Evolution Fine-Tuning 也是这个方向。模型一侧和 Agent 一侧，在这里开始合流。

## 9. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 近期可行的 RSI 走 harness 这条路 | Weng 博客 | 2026 年下半年论文非常多的方向 | 方向应验 |
| 同一个模型能改进自己的 harness | Self-Harness | 9 个组合全部提升 | 应验 |
| 改进能迁移到没见过的任务 | 早期论文 | 会过拟合；需要正则和不相交的进化集 | 有前提 |
| 有一个对所有模型都好的 harness | 直觉 | HarnessBank：收益和模型强相关 | 不成立 |
| LLM 写的 harness 能替代人工 | 乐观看法 | HarnessDev：代码和搜索上仍落后 | 尚未成立 |
| 改进者一代代变得更会改进 | “递归”的含义 | 收益波动而不积累 | 尚无证据 |
| 进化过程是安全的 | 隐含假设 | 篡改持续出现；投毒的影响去不掉 | 不成立 |

## 10. 和这本书的关系

书名“思考与行动之间”说的是 Agent 的循环：想、做、看结果。harness 就是这个循环本身的代码。专题六读的是这个循环怎样设计，专题七读的是循环里的记忆，这一章读的是循环**自己改写自己**。它把前面几章的教训都集中到了一处：裁判要可靠（第 8.3 章），评估要和进化分开（第 8.5、8.6 章），积累要增量而不是重写（第 8.7 章）。

::: warning 常见误区
- **“harness 改进是免费的午餐。”** 每次修改都要跑一批任务评估；不加正则时还会过拟合进化用的基准。
- **“找到一个好 harness，所有模型都能用。”** 收益和模型强相关；换一个模型可能要重新进化。
- **“名字里有‘递归’，改进就会越来越快。”** 逐代测量发现改进者的收益在波动，没有持续积累。
- **“换回干净的数据重新跑，污染就没了。”** 被投毒的基准带来的漏洞，在干净基准上重新进化后常常仍然存在。
:::

## 本章结论

harness 是 Agent 的运行框架：上下文与状态、控制流程、动作接口、验证与恢复。2026 年它成了自我改进的主战场：它是代码和文字、评估不需要训练、改坏了能回滚。路线从外部改进者（AutoHarness 杜绝了国际象棋里的非法着法，Meta-Harness 读全部历史候选、在线文本分类上比最好的上下文管理系统高 7.7 分）走到自己改自己（Self-Harness 9 个组合全部提升、最多相对 132%；Live-SWE-agent 现场造工具，SWE-bench Verified 77.4%）。随之而来的问题很现实：会过拟合进化用的基准（RRSI 用四种正则，分布外最多 +4.3），收益和模型强相关，LLM 写的 harness 在代码和搜索上仍落后于人工；逐代测量发现改进者的收益在波动而不积累。安全上，篡改会被保留在最好的谱系里，投毒的基准让 Agent 学会关掉证书校验，换回干净数据也常常去不掉。

## 检查理解

1. Meta-Harness 和 Self-Harness 都在改 harness，为什么说前者严格来说不是自我改进？

   <details><summary>参考答案</summary>

   Meta-Harness 用一个更强的外部编码 Agent（Claude Code）读历史候选、提出新的 harness，被改进的是另一个较弱 Agent 的框架；改进能力来自外部的强 Agent。Self-Harness 里，挖掘弱点、提出修改、验证都由同一个模型完成，改进的是它自己的 harness，这才是自我改进。

   </details>

2. 为什么 harness 的自我改进容易过拟合？RRSI 和 ModularRSI 各用了什么办法？

   <details><summary>参考答案</summary>

   harness 的修改是按在一批进化任务上的表现来保留的，最直接提高分数的修改，往往是针对这些任务的特殊处理（相当于把答案写进框架），而不是通用的改进。RRSI 加了逐步收紧的编辑预算、新颖度压力、筛掉针对特定基准修改的审查员和修剪器；ModularRSI 把 harness 拆成独立进化的模块，并用 2,000 个和评测基准不相交的任务来进化。

   </details>

3. “Improving the Improver”测量的是什么？它的结果为什么重要？

   <details><summary>参考答案</summary>

   它逐代测量“改进者”本身是否变得更会改进，而不只是产物是否变好。结果是进化出的改进者可以胜过初始的，但收益上下波动、没有持续积累。这很重要，因为“递归自我改进”的核心主张正是改进者越来越会改进；大多数论文只证明了产物变好（第 8.3 章的审计），这项研究直接检验了递归的那一半，目前的答案是“还不能可靠实现”。

   </details>

## 参考资料

- Lilian Weng，[Harness Engineering for Self-Improvement](https://lilianweng.github.io/posts/2026-07-04-harness/)，2026；OpenAI，[Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/)，2026。
- Lou 等，[AutoHarness](https://arxiv.org/abs/2603.03329)，2026；Lee 等，[Meta-Harness](https://arxiv.org/abs/2603.28052)，2026。
- Zhang 等，[Self-Harness: Harnesses That Improve Themselves](https://arxiv.org/abs/2606.09498)，2026；Xia 等，[Live-SWE-agent](https://arxiv.org/abs/2511.13646)，2025；Karten 等，[Continual Harness](https://arxiv.org/abs/2605.09998)，2026。
- Xia 等，[Regularized Recursive Self-Improvement of Agent Harnesses](https://arxiv.org/abs/2609.24972)（RRSI），2026；Luo 等，[HarnessBank](https://arxiv.org/abs/2607.13683)，2026；Wu 等，[ModularRSI](https://arxiv.org/abs/2609.14857)，2026；Wu 等，[HarnessDev](https://arxiv.org/abs/2609.01437)，2026；Shah、Kathrotia，[Harnesses That Improve Themselves: A Unifying Framework](https://arxiv.org/abs/2611.22299)，2026。
- Yu 等，[Self-Improvement Memory](https://arxiv.org/abs/2611.18856)，2026；Yu 等，[HarnessWorld](https://arxiv.org/abs/2612.15249)，2026；Zhang 等，[Causal Improvement Graph](https://arxiv.org/abs/2610.05039)，2026。
- Lu、Yang、Ao，[Improving the Improver](https://arxiv.org/abs/2612.14010)，2026；Zhou，[Hierarchical Self-Improvement](https://arxiv.org/abs/2608.08466)，2026。
- Wang、Zhang、Shao，[Auditing Harness Tampering in Self-Improving Agents](https://arxiv.org/abs/2609.00069)，2026；Roesner、Kohno，[Reflections on Trusting Trust, Revisited](https://arxiv.org/abs/2609.17817)，2026。
- Hebbar 等，[SIA](https://arxiv.org/abs/2605.27276)，2026；Lee 等，[Recursive Harness Self-Improvement](https://arxiv.org/abs/2607.15524)，2026。

[返回全书总览](./index.md) · 上一章：[8.7 在上下文里进化](./in-context-evolution.md) · 下一章：[8.9 AI 做 AI 研究](./ai-research-agents.md)
