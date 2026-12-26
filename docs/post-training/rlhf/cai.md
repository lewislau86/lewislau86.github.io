---
title: "第 13 章 · 宪法 AI 与 AI 反馈"
description: "分开检查评判原则、生成回答和提供反馈的模型。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 13 章 · 宪法 AI 与 AI 反馈

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./direct-alignment.md) · [下一篇](./reasoning.md)

::: tip 本章学习目标
分开检查评判原则、生成回答和提供反馈的模型。
:::

<PostTrainingMap />

基于AI反馈的强化学习（RL from AI Feedback，RLAIF）是一套更广泛的技术体系，用于利用AI生成或增强反馈数据，包括成对偏好数据 <sup><a href="#ref-1">[1]</a></sup> <sup><a href="#ref-2">[2]</a></sup> <sup><a href="#ref-3">[3]</a></sup>。
采用RLAIF的动机有很多：可以完全替代或补充人工反馈。
原稿写作时期，作者观察到 AI 反馈常比人工标注便宜；具体成本取决于任务难度、输出长度、模型价格、人工复核与质量要求，不能把某一时期的单条报价视为通用成本。
这种成本差异让更多团队和个人有机会参与RLHF实验，打破了高昂数据门槛。
除了价格，AI反馈与人类反馈在性能上也有不同的权衡，这些差异仍在持续研究中。
在技能类评测上，AI反馈的最佳表现与人类数据大致相当，但在人类数据是否能让模型在实际产品或新型训练（如角色训练）中获得更细致可控性，目前尚无定论。

RLAIF一词最早由Anthropic在*Constitutional AI: Harmlessness from AI Feedback* <sup><a href="#ref-4">[4]</a></sup>提出，这一工作最初让AI社区对相关方法的关系产生了一些混淆。
自CAI（Constitutional AI）论文发布、RLAIF正式提出后，RLAIF已成为后训练和RLHF文献中的默认方法——实际案例远超统计所能覆盖。
可以理解为，CAI是引发RLAIF领域爆发的起点。

关于人类数据与AI反馈数据的区别，有一个经验法则：

1. 人类标注员之间可能存在较大的分歧；
2. 固定 AI 裁判的输出可能更一致，但也可能重复其系统性偏差。

这只是经验性观察，不是普遍的偏差-方差定理。人类标注也会有系统性偏差，AI 反馈也可能有较高随机性。

许多学术论文表明，AI偏好数据可在RLHF流程中替代人工反馈并获得很强的评测分数 <sup><a href="#ref-5">[5]</a></sup>，但也反映出学术界RLHF与工业界最佳实践的分野。

## 宪法AI（Constitutional AI, CAI）

宪法AI（CAI）是Anthropic在Claude系列模型中广泛应用的、最早大规模使用合成数据进行RLHF训练的方法。
CAI主要有两种合成数据用法：

1. 对指令微调数据进行批判，遵循一套原则（如“答案是否鼓励暴力”“答案是否真实”）。模型生成回答后，会根据宪法中的原则逐条检视并不断修正，最终用这些数据微调模型。
2. 利用语言模型，根据宪法中的随机原则判断哪一个补全更好，从而生成成对偏好数据（类似于原则驱动奖励模型）。之后，RLHF流程用这些合成偏好数据继续训练，也就是RLAIF的由来。

CAI最为人熟知的是第二种——合成偏好数据，但其指令数据方法也被广泛用于后训练中的数据筛选和合成数据生成。

CAI可形式化描述如下：

Anthropic通过一套人工书写的原则（constitution），用 LLM 生成用于微调的 AI 偏好数据与指令数据；生成和评价可以使用同一模型体系的不同调用或检查点 <sup><a href="#ref-4">[4]</a></sup>。
一份宪法$\mathcal{C}$是若干条具体原则的集合，指明批判阶段应关注的方面。
指令数据的生成方法是：反复采样宪法中的原则$c_i \in \mathcal{C}$，让模型根据$c_i$修订其最新输出$y^i$以更好地对齐prompt $x$，最终得到一系列变体$\{y^0, y^1, ..., y^n\}$，每一步都对应一个原则。
最终的数据点是prompt $x$和最终补全$y^n$。

偏好数据的生成更简单：用$\mathcal{C}$的子集作为反馈模型的上下文，给定prompt $x$、一组原则$\{c_0, ..., c_n\}$和两个补全$y_0$、$y_1$（分别标记为A、B，来自早期RLHF数据集），让反馈模型判断A/B哪个更好，并将其概率作为奖励模型的训练样本。

## 专用LLM裁判模型

随着RLAIF和“LLM裁判”（LLM-as-a-judge）的普及，越来越多人关注：我们是否应该用同一个模型生成回复和评价，还是分开？
为此，业界推出了多种专用评判模型，如Shepherd <sup><a href="#ref-6">[6]</a></sup>、CriticLLM <sup><a href="#ref-7">[7]</a></sup>，以及用于性能评测的Auto-J <sup><a href="#ref-8">[8]</a></sup>、Prometheus <sup><a href="#ref-9">[9]</a></sup>、Prometheus 2 <sup><a href="#ref-10">[10]</a></sup>、Prometheus-Vision <sup><a href="#ref-11">[11]</a></sup>等，但这些模型尚未在主流训练流程中广泛采用。

## 延伸阅读

关于宪法AI的相关研究和扩展很多，但目前鲜有被证明能显著改进RLHF和后训练流程的公开方案。
这里列出一些值得关注的方向：

- OpenAI发布了Model Spec <sup><a href="#ref-12">[12]</a></sup>，明确声明了模型的预期行为，并探索让模型直接参考该文档进行对齐（类似CAI思路）。OpenAI还用Deliberative Alignment <sup><a href="#ref-13">[13]</a></sup>训练o1等推理模型，使其能参考安全或行为政策进行自我对齐。
- Anthropic持续在模型训练中应用CAI，不断更新Claude的宪法 <sup><a href="#ref-14">[14]</a></sup>，并研究人群集体如何收敛于某些原则及其对模型行为的影响 <sup><a href="#ref-15">[15]</a></sup>。
- 开源社区也在尝试将CAI应用于开源数据集 <sup><a href="#ref-16">[16]</a></sup>，以及探索LLM间对话数据生成 <sup><a href="#ref-17">[17]</a></sup>。
- 也有研究用原则驱动偏好或反馈结合不同优化方法，如<sup><a href="#ref-18">[18]</a></sup>用原则作为奖励模型上下文（用于Dromedary模型训练 <sup><a href="#ref-19">[19]</a></sup>），<sup><a href="#ref-20">[20]</a></sup>用原则提升RLHF流程中人工判断的准确性。

::: warning 常见误区
自动评价也会继承原则和评判模型的偏差。
:::

## 本章结论

AI 反馈把部分标注工作移到原则设计与评判质量审核。

## 检查理解

怎样发现评判模型偏爱排在首位的回答？

<details><summary>参考答案</summary>

固定回答内容，交换候选顺序再判一次，统计同一内容获胜是否稳定。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/13-cai.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=Rlaif%3A%20Scaling%20reinforcement%20learning%20from%20human%20feedback%20with%20ai%20feedback" target="_blank" rel="noopener">Rlaif: Scaling reinforcement learning from human feedback with ai feedback</a>（2023）</p>

<p id="ref-2">[2] <a href="https://arxiv.org/abs/2402.12366" target="_blank" rel="noopener">A Critical Evaluation of AI Feedback for Aligning Large Language Models</a>（2024）</p>

<p id="ref-3">[3] <a href="https://arxiv.org/abs/2402.07896" target="_blank" rel="noopener">Suppressing Pink Elephants with Direct Principle Feedback</a>（2024）</p>

<p id="ref-4">[4] <a href="https://arxiv.org/abs/2212.08073" target="_blank" rel="noopener">Constitutional ai: Harmlessness from ai feedback</a>（2022）</p>

<p id="ref-5">[5] <a href="https://arxiv.org/abs/2410.19133" target="_blank" rel="noopener">Hybrid Preferences: Learning to Route Instances for Human vs. AI Feedback</a>（2024）</p>

<p id="ref-6">[6] <a href="https://arxiv.org/abs/2308.04592" target="_blank" rel="noopener">Shepherd: A critic for language model generation</a>（2023）</p>

<p id="ref-7">[7] <a href="https://arxiv.org/abs/2311.18702" target="_blank" rel="noopener">CritiqueLLM: Towards an informative critique generation model for evaluation of large language model generation</a>（2023）</p>

<p id="ref-8">[8] <a href="https://arxiv.org/abs/2310.05470" target="_blank" rel="noopener">Generative Judge for Evaluating Alignment</a>（2023）</p>

<p id="ref-9">[9] <a href="https://scholar.google.com/scholar?q=Prometheus%3A%20Inducing%20fine-grained%20evaluation%20capability%20in%20language%20models" target="_blank" rel="noopener">Prometheus: Inducing fine-grained evaluation capability in language models</a>（2023）</p>

<p id="ref-10">[10] <a href="https://arxiv.org/abs/2405.01535" target="_blank" rel="noopener">Prometheus 2: An open source language model specialized in evaluating other language models</a>（2024）</p>

<p id="ref-11">[11] <a href="https://scholar.google.com/scholar?q=Prometheus-vision%3A%20Vision-language%20model%20as%20a%20judge%20for%20fine-grained%20evaluation" target="_blank" rel="noopener">Prometheus-vision: Vision-language model as a judge for fine-grained evaluation</a>（2024）</p>

<p id="ref-12">[12] <a href="https://openai.com/index/introducing-the-model-spec/" target="_blank" rel="noopener">Introducing the Model Spec</a>（2024）</p>

<p id="ref-13">[13] <a href="https://arxiv.org/abs/2412.16339" target="_blank" rel="noopener">Deliberative alignment: Reasoning enables safer language models</a>（2024）</p>

<p id="ref-14">[14] <a href="https://www.anthropic.com/news/claudes-constitution" target="_blank" rel="noopener">Claude’s Constitution</a>（2023）</p>

<p id="ref-15">[15] <a href="https://scholar.google.com/scholar?q=Collective%20Constitutional%20AI%3A%20Aligning%20a%20Language%20Model%20with%20Public%20Input" target="_blank" rel="noopener">Collective Constitutional AI: Aligning a Language Model with Public Input</a>（2023）</p>

<p id="ref-16">[16] <a href="https://scholar.google.com/scholar?q=Constitutional%20AI%20Recipe" target="_blank" rel="noopener">Constitutional AI Recipe</a>（2024）</p>

<p id="ref-17">[17] <a href="https://arxiv.org/abs/2407.18421" target="_blank" rel="noopener">Self-directed synthetic dialogues and revisions technical report</a>（2024）</p>

<p id="ref-18">[18] <a href="https://openreview.net/forum?id=p40XRfBX96" target="_blank" rel="noopener">Principle-Driven Self-Alignment of Language Models from Scratch with Minimal Human Supervision</a>（2023）</p>

<p id="ref-19">[19] <a href="https://openreview.net/forum?id=xJbsmB8UMx" target="_blank" rel="noopener">SALMON: Self-Alignment with Principle-Following Reward Models</a>（2024）</p>

<p id="ref-20">[20] <a href="https://arxiv.org/abs/2209.14375" target="_blank" rel="noopener">Improving alignment of dialogue agents via targeted human judgements</a>（2022）</p>

[继续阅读 · 推理训练与推理时扩展 →](./reasoning.md)
