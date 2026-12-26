---
title: "第 2 章 · 关键相关工作"
description: "沿控制、摘要和指令跟随的研究找出共同问题。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 2 章 · 关键相关工作

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./introduction.md) · [下一篇](./setup.md)

::: tip 本章学习目标
沿控制、摘要和指令跟随的研究找出共同问题。
:::

<PostTrainingMap />

本章将介绍推动RLHF（人类反馈强化学习）领域发展至今的核心论文和项目。
这不是一份关于RLHF及其相关领域的全面综述，而是一个起点，带你梳理这一路走来的关键节点。
内容有意聚焦于促成ChatGPT诞生的近年工作。
在RL领域，关于偏好学习还有大量更深入的研究 <sup><a href="#ref-1">[1]</a></sup>。
如果你需要更详尽的文献列表，建议查阅专门的综述论文 <sup><a href="#ref-2">[2]</a></sup>, <sup><a href="#ref-3">[3]</a></sup>。

## 起源至2018年：基于偏好的强化学习

近年来，随着深度强化学习（Deep RL）的发展，这一领域逐渐被大众熟知，并扩展为各大科技公司探索大语言模型（LLM）应用的主流方向之一。
不过，今天许多RLHF核心技术其实都可以追溯到早期关于“基于偏好强化学习”的文献。

*TAMER: Training an Agent Manually via Evaluative Reinforcement*（TAMER：通过评价型强化手动训练智能体）是利用人类对智能体行为的评价来训练反馈模型的早期代表性工作 <sup><a href="#ref-4">[4]</a></sup>。后来，COACH等方法提出了基于actor-critic结构的算法，将人类正负反馈用于调整优势函数 <sup><a href="#ref-5">[5]</a></sup>。

Christiano等人在2017年的论文是RLHF领域的里程碑，他们首次将RLHF应用于Atari游戏轨迹的偏好学习 <sup><a href="#ref-6">[6]</a></sup>。研究发现，在某些场景下，让人类在多个轨迹间做选择，比直接与环境交互更高效。该方法采用了一些巧妙的设计，尽管如此，成果依然令人印象深刻。
随后，这一方法被进一步扩展，提出了更直接的奖励建模方式 <sup><a href="#ref-7">[7]</a></sup>。
TAMER也在一年后被引入深度学习领域，发展为Deep TAMER <sup><a href="#ref-8">[8]</a></sup>。

这一时期的转折点在于：奖励模型（reward model）被提出作为研究“对齐”（alignment）的通用工具，而不仅仅是解决RL问题的手段 <sup><a href="#ref-9">[9]</a></sup>。

## 2019至2022年：人类偏好驱动的语言模型强化学习

人类反馈强化学习（RLHF），早期也常被称为“基于人类偏好的强化学习”，很快被AI实验室采纳，成为大语言模型扩展能力的重要方法。
大量相关工作始于2019年的GPT-2与2020年的GPT-3之间。
2019年最早的代表作 *Fine-Tuning Language Models from Human Preferences* 与现代RLHF研究有诸多相似之处 <sup><a href="#ref-10">[10]</a></sup>，如奖励模型、KL距离、反馈流程图等——只是当时的评测任务和模型能力有所不同。
此后，RLHF被广泛应用于多种任务。
当时最受关注的应用领域包括：
- 通用文本摘要 <sup><a href="#ref-11">[11]</a></sup>
- 递归式书籍摘要 <sup><a href="#ref-12">[12]</a></sup>
- 指令遵循（InstructGPT）<sup><a href="#ref-13">[13]</a></sup>
- 浏览器辅助问答（WebGPT）<sup><a href="#ref-14">[14]</a></sup>
- 答案引用支持（GopherCite）<sup><a href="#ref-15">[15]</a></sup>
- 通用对话（Sparrow）<sup><a href="#ref-16">[16]</a></sup>

除了应用实践，一些奠定RLHF未来方向的论文也值得关注，包括：
1. 奖励模型过度优化（Reward model over-optimization）<sup><a href="#ref-17">[17]</a></sup>：强化学习优化器可能会对偏好数据过拟合；
2. 语言模型作为对齐研究的通用载体 <sup><a href="#ref-18">[18]</a></sup>；
3. Red teaming（红队测试）<sup><a href="#ref-19">[19]</a></sup>：即评估语言模型安全性的流程。

RLHF在对话模型中的应用也在不断完善。
Anthropic在Claude早期版本中大量采用RLHF <sup><a href="#ref-20">[20]</a></sup>，同时首批RLHF开源工具也陆续出现 <sup><a href="#ref-21">[21]</a></sup>, <sup><a href="#ref-22">[22]</a></sup>, <sup><a href="#ref-23">[23]</a></sup>。

## 2023年至原稿写作时：ChatGPT时代

ChatGPT的发布明确强调了RLHF在其训练中的关键作用 <sup><a href="#ref-24">[24]</a></sup>：

> 我们使用人类反馈强化学习（RLHF）训练了该模型，方法与InstructGPT相同，但数据收集方式略有不同。

自此之后，RLHF被广泛应用于主流大语言模型的训练中。
例如，Anthropic的Constitutional AI（Claude）<sup><a href="#ref-25">[25]</a></sup>，Meta的Llama 2 <sup><a href="#ref-26">[26]</a></sup> 和 Llama 3 <sup><a href="#ref-27">[27]</a></sup>，Nvidia的Nemotron <sup><a href="#ref-28">[28]</a></sup>，Ai2的Tülu 3 <sup><a href="#ref-29">[29]</a></sup> 等等。

如今，RLHF正逐步发展为更广义的“偏好微调”（Preference Fine-Tuning，PreFT）领域，涵盖了许多新兴应用，比如：
- 针对中间推理步骤的过程奖励（process reward）<sup><a href="#ref-30">[30]</a></sup>
- 受直接偏好优化（DPO, Direct Preference Optimization）启发的直接对齐算法 <sup><a href="#ref-31">[31]</a></sup>
- 基于代码或数学题执行反馈的学习 <sup><a href="#ref-32">[32]</a></sup>, <sup><a href="#ref-33">[33]</a></sup>
- 以及受OpenAI o1启发的在线推理方法 <sup><a href="#ref-34">[34]</a></sup>

::: warning 常见误区
比较不同年代的实验要先核对任务与评价者。
:::

## 本章结论

当目标难以写成函数时，人仍可能比较两段行为。

## 检查理解

为什么摘要任务适合收集比较数据？

<details><summary>参考答案</summary>

同一篇文章有多种合理的压缩方式。给定原文后，人可以判断哪条摘要更忠实、更简洁。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/02-related-works.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=A%20survey%20of%20preference-based%20reinforcement%20learning%20methods" target="_blank" rel="noopener">A survey of preference-based reinforcement learning methods</a>（2017）</p>

<p id="ref-2">[2] <a href="https://arxiv.org/abs/2312.14925" target="_blank" rel="noopener">A survey of reinforcement learning from human feedback</a>（2023）</p>

<p id="ref-3">[3] <a href="https://arxiv.org/abs/2307.15217" target="_blank" rel="noopener">Open problems and fundamental limitations of reinforcement learning from human feedback</a>（2023）</p>

<p id="ref-4">[4] <a href="https://scholar.google.com/scholar?q=Tamer%3A%20Training%20an%20agent%20manually%20via%20evaluative%20reinforcement" target="_blank" rel="noopener">Tamer: Training an agent manually via evaluative reinforcement</a>（2008）</p>

<p id="ref-5">[5] <a href="https://scholar.google.com/scholar?q=Interactive%20learning%20from%20policy-dependent%20human%20feedback" target="_blank" rel="noopener">Interactive learning from policy-dependent human feedback</a>（2017）</p>

<p id="ref-6">[6] <a href="https://scholar.google.com/scholar?q=Deep%20reinforcement%20learning%20from%20human%20preferences" target="_blank" rel="noopener">Deep reinforcement learning from human preferences</a>（2017）</p>

<p id="ref-7">[7] <a href="https://scholar.google.com/scholar?q=Reward%20learning%20from%20human%20preferences%20and%20demonstrations%20in%20atari" target="_blank" rel="noopener">Reward learning from human preferences and demonstrations in atari</a>（2018）</p>

<p id="ref-8">[8] <a href="https://scholar.google.com/scholar?q=Deep%20tamer%3A%20Interactive%20agent%20shaping%20in%20high-dimensional%20state%20spaces" target="_blank" rel="noopener">Deep tamer: Interactive agent shaping in high-dimensional state spaces</a>（2018）</p>

<p id="ref-9">[9] <a href="https://arxiv.org/abs/1811.07871" target="_blank" rel="noopener">Scalable agent alignment via reward modeling: a research direction</a>（2018）</p>

<p id="ref-10">[10] <a href="https://arxiv.org/abs/1909.08593" target="_blank" rel="noopener">Fine-tuning language models from human preferences</a>（2019）</p>

<p id="ref-11">[11] <a href="https://scholar.google.com/scholar?q=Learning%20to%20summarize%20with%20human%20feedback" target="_blank" rel="noopener">Learning to summarize with human feedback</a>（2020）</p>

<p id="ref-12">[12] <a href="https://arxiv.org/abs/2109.10862" target="_blank" rel="noopener">Recursively summarizing books with human feedback</a>（2021）</p>

<p id="ref-13">[13] <a href="https://scholar.google.com/scholar?q=Training%20language%20models%20to%20follow%20instructions%20with%20human%20feedback" target="_blank" rel="noopener">Training language models to follow instructions with human feedback</a>（2022）</p>

<p id="ref-14">[14] <a href="https://arxiv.org/abs/2112.09332" target="_blank" rel="noopener">Webgpt: Browser-assisted question-answering with human feedback</a>（2021）</p>

<p id="ref-15">[15] <a href="https://arxiv.org/abs/2203.11147" target="_blank" rel="noopener">Teaching language models to support answers with verified quotes</a>（2022）</p>

<p id="ref-16">[16] <a href="https://arxiv.org/abs/2209.14375" target="_blank" rel="noopener">Improving alignment of dialogue agents via targeted human judgements</a>（2022）</p>

<p id="ref-17">[17] <a href="https://scholar.google.com/scholar?q=Scaling%20laws%20for%20reward%20model%20overoptimization" target="_blank" rel="noopener">Scaling laws for reward model overoptimization</a>（2023）</p>

<p id="ref-18">[18] <a href="https://arxiv.org/abs/2112.00861" target="_blank" rel="noopener">A general language assistant as a laboratory for alignment</a>（2021）</p>

<p id="ref-19">[19] <a href="https://arxiv.org/abs/2209.07858" target="_blank" rel="noopener">Red teaming language models to reduce harms: Methods, scaling behaviors, and lessons learned</a>（2022）</p>

<p id="ref-20">[20] <a href="https://arxiv.org/abs/2204.05862" target="_blank" rel="noopener">Training a helpful and harmless assistant with reinforcement learning from human feedback</a>（2022）</p>

<p id="ref-21">[21] <a href="https://arxiv.org/abs/2210.01241" target="_blank" rel="noopener">Is reinforcement learning (not) for natural language processing: Benchmarks, baselines, and building blocks for natural language policy optimization</a>（2022）</p>

<p id="ref-22">[22] <a href="https://aclanthology.org/2023.emnlp-main.530" target="_blank" rel="noopener">trlX: A Framework for Large Scale Reinforcement Learning from Human Feedback</a>（2023）</p>

<p id="ref-23">[23] <a href="https://scholar.google.com/scholar?q=TRL%3A%20Transformer%20Reinforcement%20Learning" target="_blank" rel="noopener">TRL: Transformer Reinforcement Learning</a>（2020）</p>

<p id="ref-24">[24] <a href="https://scholar.google.com/scholar?q=ChatGPT%3A%20Optimizing%20Language%20Models%20for%20Dialogue" target="_blank" rel="noopener">ChatGPT: Optimizing Language Models for Dialogue</a>（2022）</p>

<p id="ref-25">[25] <a href="https://arxiv.org/abs/2212.08073" target="_blank" rel="noopener">Constitutional ai: Harmlessness from ai feedback</a>（2022）</p>

<p id="ref-26">[26] <a href="https://arxiv.org/abs/2307.09288" target="_blank" rel="noopener">Llama 2: Open foundation and fine-tuned chat models</a>（2023）</p>

<p id="ref-27">[27] <a href="https://arxiv.org/abs/2407.21783" target="_blank" rel="noopener">The llama 3 herd of models</a>（2024）</p>

<p id="ref-28">[28] <a href="https://arxiv.org/abs/2406.11704" target="_blank" rel="noopener">Nemotron-4 340B Technical Report</a>（2024）</p>

<p id="ref-29">[29] <a href="https://arxiv.org/abs/2411.15124" target="_blank" rel="noopener">TÜLU 3: Pushing Frontiers in Open Language Model Post-Training</a>（2024）</p>

<p id="ref-30">[30] <a href="https://arxiv.org/abs/2305.20050" target="_blank" rel="noopener">Let&#x27;s verify step by step</a>（2023）</p>

<p id="ref-31">[31] <a href="https://scholar.google.com/scholar?q=Direct%20preference%20optimization%3A%20Your%20language%20model%20is%20secretly%20a%20reward%20model" target="_blank" rel="noopener">Direct preference optimization: Your language model is secretly a reward model</a>（2024）</p>

<p id="ref-32">[32] <a href="https://arxiv.org/abs/2409.12917" target="_blank" rel="noopener">Training language models to self-correct via reinforcement learning</a>（2024）</p>

<p id="ref-33">[33] <a href="https://arxiv.org/abs/2312.06585" target="_blank" rel="noopener">Beyond human data: Scaling self-training for problem-solving with language models</a>（2023）</p>

<p id="ref-34">[34] <a href="https://openai.com/index/introducing-openai-o1-preview/" target="_blank" rel="noopener">Introducing OpenAI o1-preview</a>（2024）</p>

[继续阅读 · 定义与背景 →](./setup.md)
