---
title: "第 6.2 章：Reflexion——语言反馈与反思记忆"
description: "Reflexion（2023）不改权重，让 Agent 失败后用一段话总结教训，存进记忆，下次重试时读：ALFWorld 134 个任务做成 130 个，HumanEval 报告 91%。后来的研究把它拆开看：收益几乎都来自可靠的外部信号（环境的成功判定、标准答案、自己写的测试）；没有外部反馈时，模型自我纠错会让成绩下降；瓶颈在“发现错误”，不在“改正错误”。推理模型的“wait”九成以上只是确认原答案。2025–2026 年的做法是：给 Agent 一个能运行的检查，再把跨任务的教训整理成可维护的手册。"
pageClass: tinyllm-course
---

# 第 6.2 章：Reflexion——语言反馈与反思记忆

[全书总览](./index.md) · 上一章：[6.1 ReAct](./react.md) · 下一章：[6.3 工具使用、规划与上下文管理](./tools-planning-context.md)

::: tip 本章学习目标
读完后，你能说出 Reflexion 的三个部分（执行者、评估者、自我反思）和它的“语言记忆”；能指出它的成绩依赖哪一种外部信号，为什么 MBPP 上反而变差；能复述“模型不能自我纠正推理”的证据，以及“发现错误难、改正错误容易”这个结论；并知道 2025–2026 年的 Agent 怎样把反馈用在实处。

**前置：** [第 6.1 章](./react.md)（ReAct）。Agent 记忆的整体框架见[第 7.1 章](./agent-memory.md)。

**实践方式：** 对照 [Shinn 等 2023](https://arxiv.org/abs/2303.11366) 的表 1–3、§4 阅读。本章没有实验。
:::

<ThinkingActingMap :active="5" label="本章：6.2 Reflexion" />

ReAct 能查、能做，但做错了就错了，下一次面对同样的任务还会犯同样的错。强化学习的办法是根据奖励更新权重，这对大模型来说既贵又慢。Reflexion 换了一条路：失败以后，让模型用一段话写下“哪里错了、下次该怎么做”，存起来，下一次尝试时把这段话放进上下文。它把这叫**语言强化**：不改权重，只改记忆。

## 1. 三个部分和一块记忆

Shinn 等（arXiv 2303.11366，NeurIPS 2023）的系统有三个模型（§3）：

- **执行者**（Actor）：生成行动，比如一个 ReAct 式的 Agent，或者写代码的模型。
- **评估者**（Evaluator）：给这次尝试打分，可以是环境给的成功信号、和标准答案比对、启发式规则，或者另一个模型。
- **自我反思**（Self-Reflection）：读这次的轨迹和分数，写一段文字总结，存进**长期记忆**。

记忆很小，通常只存 1 到 3 条反思（为了不超出上下文）。循环一直进行，直到评估者判定成功，或者次数用完。

## 2. 证据

- **ALFWorld**（文字版的虚拟家庭）：ReAct 加 Reflexion 在 134 个任务里做成 130 个，连续 12 次重试仍在进步；只用 ReAct 在第 6、7 次后就不涨了。这里的“重试”是同一个任务重置后再来一次。
- **HotpotQA**：每次尝试后告诉 Agent 答案对不对（和标准答案比对），反思比“只记住上次的轨迹”高 8 个百分点。
- **写代码**：模型先给自己写最多 6 个单元测试，用测试结果当反馈。HumanEval（Python）上 91.0%，同期 GPT-4 是 80.1%（表 1）。

## 3. 收益从哪里来

细看会发现，每个任务的收益都依赖一个**可靠的外部信号**。

ALFWorld 的成功判定来自环境；HotpotQA 用的是标准答案，等于告诉了模型“你错了”，Google DeepMind 的 Huang 等后来把这类做法归为“用了标准答案”。写代码时用的是自己写的测试，论文的表 2 说明了这些测试有多可靠：HumanEval 上测试全过、代码却是错的情况只有 1.4%，所以成绩很好；MBPP 上这个比例是 16.3%，模型被错误的测试骗着提前提交，Reflexion 的成绩是 77.1%，反而**低于**不反思的 80.1%。表 3 的消融更直接：去掉测试只留反思，成绩从 0.60 掉到 0.52，比什么都不做还差；只留测试、不反思，是 0.60，没有提高；两者都有才是 0.68。

2024 年普林斯顿的 Kapoor 等（“AI Agents That Matter”）复查发现，Reflexion 只在 164 道 HumanEval 题里的 161 道上评测、没有说明；用全部 164 道重跑 5 次，Reflexion 是 87.8%，而直接用 GPT-4 是 89.6%。他们的结论是：在 HumanEval 上，“最先进”的 Agent 架构并不比简单的基线（比如失败就重试）强。

## 4. 没有外部反馈，自我纠错会变差

Huang 等（arXiv 2310.01798，ICLR 2024）专门测了“只靠自己”的纠错：让模型检查自己的答案、找问题、再改，不告诉它对错。结果所有模型在所有基准上都变差了（表 3）：GPT-3.5 在 CommonsenseQA 上从 75.8% 掉到 38.1%，GPT-4 在 GSM8K 上从 95.5% 掉到 89.0%。原因是模型判断不了自己的推理对不对，改的时候更常把对的改成错的。如果用标准答案决定何时停止，成绩就会上升，但那只说明“有一个知道答案的裁判”时能提高。Self-Refine（arXiv 2303.17651）在数学题上的提升也只有 0 到 0.2 个百分点，作者自己说原因是模型无法准确判断有没有错。

那问题出在哪一步？Tyen 等（ACL 2024 Findings）把纠错拆成“找到错误”和“改正错误”两步：告诉模型第一个错误在哪一步，五个推理任务上的成绩都提高了；让它自己找，大多找不到。**瓶颈在发现错误，不在改正错误。**Kamoi 等的综述（TACL 2024）总结了三条：只靠提示的自我反馈，除了少数特别合适的任务，没有成功的例子；有可靠的外部反馈时有效；大规模微调可以让模型学会纠错。

最后一条有直接的证据。Google DeepMind 的 SCoRe（arXiv 2409.12917）用多轮强化学习训练模型改自己的答案：基座模型在 MATH 上第二次作答比第一次低 11.2 个百分点，SCoRe 训练后高 4.4 个百分点；HumanEval 上第二次比第一次高 12.2 个百分点。

## 5. 推理模型的“wait”

推理模型把反思写进了思考：想到一个答案，再说“wait”，回头检查（[第 5.2 章](./deepseek-r1.md)）。这些反思有没有用？Kang 等（arXiv 2510.08308，2025）统计了 8 个推理模型在 5 个数学数据集上的反思：**九成以上只是确认原来的答案**，把错的改成对的大多不到 2%。用更多反思步骤的数据训练，提升的主要是第一个答案的正确率，而不是改错的能力；按题目提前停止思考，能省 24.5% 的 token，准确率最多降 2.9%。本专题 [第 5.2 章](./deepseek-r1.md)的小实验也看到，答错的轨迹里反思词反而更多。

## 6. 2025–2026 年：能运行的检查，和可维护的教训

两个结论在实践里留了下来。

**第一，给 Agent 一个能运行的检查。** 写代码的 Agent 把“评估者”换成了真实的执行结果：OpenAI 的 Codex（2025-05）介绍里说它“可以反复运行测试，直到通过”；Claude Code 的最佳实践专门有一节“给 Claude 一个可以运行的检查”：有了一个能判断通过或失败的检查，Claude 改完代码会自己运行，坏了就读输出、修好再跑。这正是 Reflexion 在 HumanEval 上成功、在 MBPP 上失败的那个变量：检查越可靠，反思越有用。

**第二，把跨任务的教训整理起来。** Reflexion 的记忆只在同一个任务的几次重试之间用，只存 1 到 3 条。后来的工作把教训带到别的任务上：ExpeL（2023）从训练任务里提炼“见解”并可以增删改；Agent Workflow Memory（2024）总结可复用的工作流程，WebArena 上成功率相对提高 51.1%；ACE（arXiv 2510.04618，ICLR 2026）把上下文当成一本不断修订的“手册”，由生成、反思、整理三个角色逐条增量更新，作者特别指出，每次整篇重写会让手册越写越短、丢掉细节（他们称为“上下文坍塌”）。这些和专题七的 Agent 记忆是同一个问题：教训怎样写下来、怎样修订、怎样在需要时被读到（[第 7.1 章](./agent-memory.md)）。

## 7. 2026 年回看

| Reflexion 的主张 | 现在 |
| --- | --- |
| 不改权重，用语言反馈也能让 Agent 进步 | 成立，但前提是有可靠的外部信号；只靠模型自评会变差 |
| 自我反思是关键部件 | 被修正：反思要配上可靠的评估者（环境、测试、标准答案）才有用；评估者不可靠时，反思帮不上忙甚至有害 |
| HumanEval 91% | 复查后约 88%，不比直接用 GPT-4 强 |
| 反思存成短期的几条记忆 | 发展为跨任务、可增删改的经验库和“手册” |
| 推理时让模型自己检查 | 推理模型的反思九成是确认；能改错的能力要靠专门训练（SCoRe）或外部检查 |

## 8. 和这本书的关系

“思考与行动之间”的反馈回路有两段：行动之后读回观察（6.1），以及失败之后总结教训（6.2）。这一章的结论很朴素：**反馈的质量决定了反思的价值**。它把后面两个专题连了起来：教训要存进记忆（专题七），而“让 Agent 根据反馈改进自己”再往前走一步，就是改进 Agent 本身的提示、工具和流程（专题八的自我改进），那里同样要问：判断“变好了”的那个裁判可不可靠。

::: warning 常见误区
- **“Reflexion 证明了模型能自我纠错。”** 它的收益依赖外部信号；没有外部反馈时，Huang 等发现自我纠错让所有模型的成绩下降。
- **“反思越多越好。”** Reflexion 自己的消融里，只反思不测试比什么都不做还差；推理模型的反思九成以上只是确认。
- **“模型改不对错误。”** 改是能改的，难的是找到错误在哪；告诉它错误的位置，模型通常能改好。
:::

## 本章结论

Reflexion 让 Agent 失败后用一段话总结教训，存进小小的记忆，下次重试时读，不更新权重。它在 ALFWorld 上做成 134 个任务中的 130 个，HumanEval 上报告 91%。但收益几乎都来自可靠的外部信号：环境的成功判定、标准答案、自己写的测试；测试不可靠时（MBPP）成绩反而下降，复查后 HumanEval 的优势也消失了。没有外部反馈时，模型的自我纠错会让成绩变差，瓶颈在发现错误而不在改正；推理模型的“wait”九成以上只是确认。2025–2026 年留下来的做法是：给 Agent 一个能运行的检查，把跨任务的教训整理成可增量修订的经验库。

## 检查理解

1. 为什么 Reflexion 在 HumanEval 上有效，在 MBPP 上反而变差？

   <details><summary>参考答案</summary>

   两者都用模型自己写的测试当反馈。HumanEval 上这些测试很可靠，测试全过而代码错误的情况只有 1.4%，反馈准确，反思就有用；MBPP 上这个比例是 16.3%，错误的测试让模型以为自己做对了、提前提交，或者朝错误的方向改，结果低于不反思的基线。说明反思的价值取决于评估者的可靠性。

   </details>

2. Huang 等的实验里，用标准答案决定何时停止，自我纠错能提高成绩；不用，就下降。为什么？

   <details><summary>参考答案</summary>

   用标准答案停止，相当于告诉模型“你现在对了，别再改”和“你还是错的，继续改”，错误的检测由裁判完成，模型只负责改，而改正本来就相对容易。不用标准答案时，模型要自己判断对错，它判断不准，经常把对的改成错的，所以平均成绩下降。这和 Tyen 等“发现错误是瓶颈”的结论一致。

   </details>

## 参考资料

- Shinn 等，[Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366)，NeurIPS 2023。
- Madaan 等，[Self-Refine](https://arxiv.org/abs/2303.17651)，2023；Gou 等，[CRITIC](https://arxiv.org/abs/2305.11738)，ICLR 2024。
- Huang 等，[Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798)，ICLR 2024。
- Tyen 等，[LLMs cannot find reasoning errors, but can correct them given the error location](https://aclanthology.org/2024.findings-acl.826/)，Findings of ACL 2024；Kamoi 等，[When Can LLMs Actually Correct Their Own Mistakes?](https://aclanthology.org/2024.tacl-1.78/)，TACL 2024。
- Kumar 等，[Training Language Models to Self-Correct via Reinforcement Learning](https://arxiv.org/abs/2409.12917)，2024（SCoRe）。
- Kapoor 等，[AI Agents That Matter](https://arxiv.org/abs/2407.01502)，2024。
- Kang 等，[First Try Matters: Revisiting the Role of Reflection in Reasoning Models](https://arxiv.org/abs/2510.08308)，2025。
- Zhao 等，[ExpeL](https://arxiv.org/abs/2308.10144)，AAAI 2024；Wang 等，[Agent Workflow Memory](https://arxiv.org/abs/2409.07429)，2024；Zhang 等，[Agentic Context Engineering](https://arxiv.org/abs/2510.04618)，ICLR 2026。
- Anthropic，[Claude Code best practices](https://code.claude.com/docs/en/best-practices)；OpenAI，[Introducing Codex](https://openai.com/index/introducing-codex/)，2025。

[返回全书总览](./index.md) · 上一章：[6.1 ReAct](./react.md) · 下一章：[6.3 工具使用、规划与上下文管理](./tools-planning-context.md)
