---
title: "第 15 章 · 合成数据与蒸馏"
description: "辨认生成数据的教师、筛选过程与学习数据的学生。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 15 章 · 合成数据与蒸馏

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./reasoning.md) · [下一篇](./evaluation.md)

::: tip 本章学习目标
辨认生成数据的教师、筛选过程与学习数据的学生。
:::

<PostTrainingMap />

人类反馈强化学习（RLHF）最初的核心理念，是让人类对模型训练产生直接影响。
在RLHF早期，想要提升模型能力，几乎只能依赖人类数据。

只有人类，才能为问题生成足够高质量的回答用于训练；
只有人类，才能收集到可靠且细致的反馈数据来训练奖励模型。

但随着AI模型能力的提升，这一假设很快被打破。
合成数据的出现——其成本更低、迭代更快——让RLHF从唯一焦点转变为更广义的“后训练”，合成数据成为模型塑造的关键工具。

虽然有不少研究指出合成数据会导致“模型坍塌”或其他性能问题 <sup><a href="#ref-1">[1]</a></sup>，但保留真实数据、累积数据等不同训练设置下也有积极结果 <sup><a href="#ref-2">[2]</a></sup> <sup><a href="#ref-3">[3]</a></sup>。
合成数据*确实可能*导致模型性能下降，但这通常是因为数据高度重复，或仅用模型自身输出（导致分布收窄），数据多样性、筛选与真实数据混合有助于缓解风险，但不保证消除所有性能退化。

顶尖大模型**离不开合成数据**才能达到最佳性能。
现代后训练中的合成数据涉及多个环节——用语言模型从种子样本生成新训练prompt <sup><a href="#ref-4">[4]</a></sup>，修改已有prompt，生成prompt的补全 <sup><a href="#ref-5">[5]</a></sup>，用AI反馈生成偏好数据 <sup><a href="#ref-6">[6]</a></sup>，用AI过滤补全 <sup><a href="#ref-7">[7]</a></sup>，等等。
可以说，合成数据已成为后训练的核心。

合成数据之所以能产生如此深远的影响，是因为GPT-4级别模型的出现。
早期大模型（如Llama 2、GPT-3.5-Turbo）还无法稳定地生成或监督数据流程。
随后，更强模型在部分可验证任务上生成高质量答案的能力明显提升；这不能推广为所有领域都超越人类。
从GPT-3.5到GPT-4的升级，也让“LLM裁判”（LLM-as-a-judge）成为现实。
GPT-4及更强模型在生成反馈或评分时表现得更加稳健、一致。

自此之后，合成数据在大模型训练中的作用只增不减。
不过，人类数据在两个方面依然不可替代：

1. 在模型尚未具备相关能力的边缘领域，仍需人类生成数据。一旦有第一个强模型出现，合成数据便会迅速扩散。
2. 即使学术研究显示合成偏好数据表现同样优秀，主流大模型依然会用到人类偏好数据。人类偏好的真正作用在文献中仍在不断被探讨。

“蒸馏”（distillation）一词，是讨论合成数据在大模型中的最重要概念之一。
蒸馏最早来源于深度学习中的“教师-学生知识蒸馏”技术定义 <sup><a href="#ref-8">[8]</a></sup>。

在业界口语中，蒸馏泛指用更强模型的输出来训练更小的模型。
在后训练阶段，蒸馏主要有两种常见形式：

1. 作为数据引擎，贯穿后训练流程：用于生成指令补全、偏好数据（或宪法AI）、或RL的验证数据。
2. 将特定技能从强模型迁移到弱模型，常见于数学推理、代码等专项能力。

第一种方式随着大模型能力超越人类而愈发流行。
GPT-4级模型让蒸馏能用于复杂任务（如数学、编程等）。
在企业内部，常见做法是先训练一个大型闭源模型（如Claude Opus、Gemini Ultra），内部用来生成更强的下游模型。
在开源生态中，常见做法是用 API 模型生成的输出训练小型开源模型 <sup><a href="#ref-9">[9]</a></sup>。
在这一过程中，精心设计高质量prompt、对教师模型输出进行筛选，是提升最终效果的关键。

将专项技能迁移到小模型，同样遵循蒸馏原则——获取最优训练数据。
近年来，许多论文研究用强模型的小规模数据集提升小模型的对齐能力
<sup><a href="#ref-10">[10]</a></sup>、数学推理 <sup><a href="#ref-11">[11]</a></sup> <sup><a href="#ref-12">[12]</a></sup>、
以及测试时扩展能力 <sup><a href="#ref-13">[13]</a></sup>。

::: warning 常见误区
生成的样本越多，同一种系统性错误也可能重复得越多。
:::

## 本章结论

合成数据的价值取决于任务覆盖与筛选质量。

## 检查理解

只保存教师的最终文本，学生能直接看到教师的词表分布吗？

<details><summary>参考答案</summary>

看不到。文本给出一次采样结果，若要拟合完整软标签，还需要相应的概率或 logits。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/15-synthetic.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=AI%20models%20collapse%20when%20trained%20on%20recursively%20generated%20data" target="_blank" rel="noopener">AI models collapse when trained on recursively generated data</a>（2024）</p>

<p id="ref-2">[2] <a href="https://arxiv.org/abs/2404.01413" target="_blank" rel="noopener">Is model collapse inevitable? breaking the curse of recursion by accumulating real and synthetic data</a>（2024）</p>

<p id="ref-3">[3] <a href="https://scholar.google.com/scholar?q=Beyond%20model%20collapse%3A%20Scaling%20up%20with%20synthesized%20data%20requires%20reinforcement" target="_blank" rel="noopener">Beyond model collapse: Scaling up with synthesized data requires reinforcement</a>（2024）</p>

<p id="ref-4">[4] <a href="https://arxiv.org/abs/2212.10560" target="_blank" rel="noopener">Self-instruct: Aligning language models with self-generated instructions</a>（2022）</p>

<p id="ref-5">[5] <a href="https://scholar.google.com/scholar?q=NuminaMath%207B%20TIR" target="_blank" rel="noopener">NuminaMath 7B TIR</a>（2024）</p>

<p id="ref-6">[6] <a href="https://scholar.google.com/scholar?q=Ultrafeedback%3A%20Boosting%20language%20models%20with%20high-quality%20feedback" target="_blank" rel="noopener">Ultrafeedback: Boosting language models with high-quality feedback</a>（2023）</p>

<p id="ref-7">[7] <a href="https://arxiv.org/abs/2402.00530" target="_blank" rel="noopener">Superfiltering: Weak-to-strong data filtering for fast instruction-tuning</a>（2024）</p>

<p id="ref-8">[8] <a href="https://arxiv.org/abs/1503.02531" target="_blank" rel="noopener">Distilling the knowledge in a neural network</a>（2015）</p>

<p id="ref-9">[9] <a href="https://openreview.net/forum?id=aKkAwZB6JV" target="_blank" rel="noopener">Zephyr: Direct Distillation of LM Alignment</a>（2024）</p>

<p id="ref-10">[10] <a href="https://scholar.google.com/scholar?q=Lima%3A%20Less%20is%20more%20for%20alignment" target="_blank" rel="noopener">Lima: Less is more for alignment</a>（2023）</p>

<p id="ref-11">[11] <a href="https://scholar.google.com/scholar?q=Distilling%20reasoning%20capabilities%20into%20smaller%20language%20models" target="_blank" rel="noopener">Distilling reasoning capabilities into smaller language models</a>（2023）</p>

<p id="ref-12">[12] <a href="https://arxiv.org/abs/2305.02301" target="_blank" rel="noopener">Distilling step-by-step! outperforming larger language models with less training data and smaller model sizes</a>（2023）</p>

<p id="ref-13">[13] <a href="https://arxiv.org/abs/2501.19393" target="_blank" rel="noopener">s1: Simple test-time scaling</a>（2025）</p>

[继续阅读 · 评测 →](./evaluation.md)
