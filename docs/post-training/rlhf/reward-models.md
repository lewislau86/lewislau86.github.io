---
title: "第 7 章 · 奖励建模"
description: "用 Bradley–Terry 模型把分差转换成胜率。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 7 章 · 奖励建模

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./preference-data.md) · [下一篇](./regularization.md)

::: tip 本章学习目标
用 Bradley–Terry 模型把分差转换成胜率。
:::

<PostTrainingMap />

::: info 代码阅读
以下是原书的示意片段，依赖前文定义与张量形状。[对照原章](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/07-reward-models.md)。
:::

奖励模型（Reward Model）是现代RLHF方法的核心组成部分。
奖励模型在强化学习领域被广泛用作环境奖励的代理 <sup><a href="#ref-1">[1]</a></sup>。
这与逆向强化学习（Inverse Reinforcement Learning）密切相关，即通过智能体的行为轨迹来近似其奖励函数 <sup><a href="#ref-2">[2]</a></sup>，以及其他深度强化学习方向。
奖励模型的现代形式，最早被提出用于研究价值对齐（value alignment）问题 <sup><a href="#ref-3">[3]</a></sup>。

常见的偏好奖励模型为 prompt 与回答输出一个标量分数。Bradley-Terry 模型将两个回答的分数差转换为偏好概率；单个分数既不是文本相似度，也不是概率。
本节后面还会介绍Outcome Reward Model（ORM，结果奖励模型，预测补全是否正确）和Process Reward Model（PRM，过程奖励模型，为推理过程中的每一步打分）。
如无特殊说明，本文提到的奖励模型均指预测文本偏好的模型。

## 奖励模型的训练

训练RLHF标准奖励模型有两种主流表达方式——它们在数值上是等价的。
规范做法源自Bradley-Terry偏好模型 <sup><a href="#ref-4">[4]</a></sup>。
Bradley-Terry模型用于衡量同一分布下两个事件（如$i$和$j$）的成对比较满足$i > j$的概率：

<span id="eq:bradterry"></span>

$$
P(i > j) = \frac{p_i}{p_i + p_j}
$$

要训练奖励模型，需要设计一个损失函数，使模型输出满足上述关系。
首先，将语言模型转为输出标量值的模型，该标量可以是未归一化的 logit，而不是概率。
对于同一prompt下的两个补全$y_1$和$y_2$，用奖励模型$r_\theta$分别打分。

奖励模型在成对比较下的“成功概率”可写为：

<span id="eq:bradterryrm"></span>

$$
P(y_1 > y_2) = \frac{\exp(r(y_1))}{\exp(r(y_1)) + \exp(r(y_2))}
$$

最大化上述函数的对数似然（或等价地，最小化负对数似然），即可得到奖励模型的训练损失：

<span id="eq:bradterryrm_deriv"></span>

$$
\begin{aligned}
\theta^* = \arg\max_\theta P(y_w > y_l) &= \arg\max_\theta \frac{\exp(r_\theta(y_w))}{\exp(r_\theta(y_w)) + \exp(r_\theta(y_l))} \\
&= \arg\max_\theta \frac{1}{1 + \exp(-(r_\theta(y_w) - r_\theta(y_l)))} \\
&= \arg\max_\theta \sigma \left( r_\theta(y_w) - r_\theta(y_l) \right) \\
&= \arg\min_\theta - \log \left( \sigma \left(r_\theta(y_w) - r_\theta(y_l)\right) \right)
\end{aligned}
$$

常见的两种写法如下：

- <sup><a href="#ref-5">[5]</a></sup>等采用：

<span id="eq:rewardmodeling1"></span>

$$
\mathcal{L}(\theta) = - \log \left( \sigma \left( r_{\theta}(x, y_w) - r_{\theta}(x, y_l) \right) \right)
$$

- <sup><a href="#ref-6">[6]</a></sup>等采用：

<span id="eq:rewardmodeling2"></span>

$$
\mathcal{L}(\theta) = \log \left( 1 + e^{r_{\theta}(x, y_l) - r_{\theta}(x, y_w)} \right)
$$

## 模型结构

一种常见实现是使用 `AutoModelForSequenceClassification` 并设置 `num_labels=1`：在主干模型的序列表示上添加线性评分头，每个回答独立输出一个标量。具体使用哪个 token 的表示取决于模型的池化实现。

推理时先获得分数 $r(x,y)$；对同一 prompt 的两个回答，再用 $\sigma(r(x,y_1)-r(x,y_2))$ 估计第一个回答更受偏好的概率。不要把单个 logit 当作“被选中概率”。

## 实现示例

奖励模型损失的实现非常简单。
更多的工程挑战在于设置独立的数据加载器和推理流程。
只要数据加载器正确，损失函数可这样写：

```python
import torch.nn as nn
rewards_chosen = model(**inputs_chosen).logits.squeeze(-1)
rewards_rejected = model(**inputs_rejected).logits.squeeze(-1)

loss = -nn.functional.logsigmoid(rewards_chosen - rewards_rejected).mean()
```

一些早期工作只训练 1 个 epoch 以减轻过拟合；训练轮数仍应根据数据规模和验证集表现决定。

## 变体

奖励建模仍是RLHF领域相对探索较少的部分。
许多流行工作对传统奖励模型损失做了修改，但尚未形成统一最佳实践。

### 偏好间隔损失（Preference Margin Loss）

如果标注员给出的是Likert量表上的分数或排序，可以利用这些关系的幅度信息进行训练。
常见做法是将数据二值化（隐含1/0），但利用更多信息有助于提升模型训练效果。
Llama 2提出用两个数据点间的间隔$m(r)$来区分偏好强度：

<span id="eq:rewardmodelingmargin"></span>

$$
\mathcal{L}(\theta) = - \log \left( \sigma \left( r_{\theta}(x, y_w) - r_{\theta}(x, y_l) - m(r) \right) \right)
$$

需要注意的是，Llama 3中去除了margin项，因为团队发现随着规模扩大，收益递减。

### 单prompt多比较的平衡

InstructGPT研究了每个prompt用不同数量补全进行训练的影响，并在奖励模型训练时做了平衡 <sup><a href="#ref-5">[5]</a></sup>。
做法是按prompt对每个比较加权更新损失。
同一 prompt 的比较应共同参与损失计算；当各 prompt 的回答数不同，还需显式做 prompt 内归一化，不能仅靠放进同一 batch 来保证权重平衡。以下假设每组 $K$ 个回答已按偏好从高到低排列：
损失函数如下：

<span id="eq:rewardmodelinginstructgpt"></span>

$$
\mathcal{L}(\theta) = -\mathbb{E}_{(x,y_{1:K})\sim D}\left[\frac{1}{\binom{K}{2}}\sum_{i<j}\log\sigma\left(r_\theta(x,y_i)-r_\theta(x,y_j)\right)\right]
$$

### K-wise损失函数

还有很多其他形式可以用于RLHF中的人类偏好建模。
比如Starling 7B和34B等早期RLHF模型 <sup><a href="#ref-7">[7]</a></sup>，采用了基于Plackett-Luce模型的K-wise损失函数 <sup><a href="#ref-8">[8]</a></sup>。

Zhu等（2023）<sup><a href="#ref-9">[9]</a></sup>形式化如下：
对于某个prompt或状态$s^i$，采样$K$个动作$(a_0^i, a_1^i, \cdots, a_{K-1}^i)$，然后由标注员给出排序$\sigma^i: [K] \mapsto [K]$，其中$\sigma^i(0)$为最优动作。
概率建模如下：

<span id="eq:kwise_rm"></span>

$$
P(\sigma^i|s^i,a_0^i,a_1^i,\ldots,a_{K-1}^i) = \prod_{k=0}^{K-1} \frac{\exp(r_{\theta\star}(s^i,a_{\sigma^i(k)}^i))}{\sum_{j=k}^{K-1}\exp(r_{\theta\star}(s^i,a_{\sigma^i(j)}^i))}
$$

当$K=2$时，退化为成对Bradley-Terry模型。
训练完成后，这类模型在RLHF训练中用法与其他奖励模型类似。

## 结果奖励模型（Outcome Reward Models, ORM）

大多数语言模型及AI系统的*偏好微调*都采用上述Bradley-Terry模型。
对于推理密集型任务，则可以采用Outcome Reward Model（ORM，结果奖励模型）。
ORM 使用回答是否正确的结果标签，样本可表示为 $(x,y,z)$，其中 $z\in\{0,1\}$。这不要求每个正确回答必须与一个错误回答配对。

模型结构与标准奖励模型类似，都是在主模型顶部加一个线性层输出logit（RM），但ORM的训练目标略有不同 <sup><a href="#ref-10">[10]</a></sup>：

> [我们]用联合目标训练验证器，让模型不仅学习原有的语言建模目标，还要学会判断补全是否正确。
> 架构上，验证器是语言模型，在最后的unembedding层加一个小的标量head，对每个token输出预测。
> 这个head仅用一个偏置参数和一个增益参数作用于语言模型输出的logit。

该工作将结果标签用于 token 位置上的辅助预测；这是一种实现方式。ORM 的定义取决于结果级监督，而不要求逐 token 输出，也不要求输出一个分类 token。
形式化地，参考<sup><a href="#ref-11">[11]</a></sup>：

<span id="eq:orm_loss"></span>

$$
\mathcal{L}_{\text{CE}} = -\mathbb{E}_{(s,r)\sim \mathcal{D}}[r\log p_\theta(s) + (1-r)\log(1-p_\theta(s))]
$$

其中$r \in \{0,1\}$为二元标签，1代表正确答案，0代表错误，$p_\theta(s)$为模型预测正确概率。

这类模型仍在使用，但在开源RLHF工具中支持较少。
比如*Let's Verify Step by Step* <sup><a href="#ref-12">[12]</a></sup>用的也是类似ORM，但没有用语言建模损失。
最终损失是每个token的交叉熵，判断最终答案是否正确。

由于支持有限，Outcome Reward Model（ORM）一词在不同文献中定义略有差异。
有些文献（如<sup><a href="#ref-11">[11]</a></sup>）沿用Cobbe等2021年定义，其他文献则不同。

## 过程奖励模型（Process Reward Models, PRM）

过程奖励模型（Process Reward Models, PRMs），最初称为过程监督奖励模型（Process-supervised Reward Models），用于在推理链条的每一步输出分数。
PRM 的监督目标是各个推理步骤，ORM 的监督目标是整个回答。步骤标签常放在步骤末尾的分隔 token 上，其余位置忽略损失；输出位置与评分头的具体结构并不是这些模型类别的定义。

以下为HuggingFace TRL <sup><a href="#ref-13">[13]</a></sup>中每步标签的打包示例：
```
# 获取分隔符token的ID并加入补全序列
separator_ids = tokenizer.encode(step_separator, add_special_tokens=False)
completions_ids = [completion + separator_ids for completion in completions_ids]

# 创建标签
labels = [[-100] * (len(completion) - 1) + [label] for completion, label in zip(completions_ids, labels)]
```

传统上，PRM用语言建模head在每个推理步骤结束时输出token（如遇到双换行或特殊token）。
标签可以是错误、中性、正确三类，也可以是二元标签；分类器输出的是相应类别的分数或概率。
这些标签不一定表示模型是否“走在正确道路上”，而是该步是否正确。

## 奖励模型 vs. 结果RM vs. 过程RM vs. 价值函数

上述各种奖励模型展示了RLHF及后训练中衡量“质量”的多种方式。
下表总结了各类模型的预测内容、训练方式及结构。

| 模型类别 | 预测内容 | 训练方式 | 语言模型结构 |
|----------|----------|----------|--------------|
| **偏好奖励模型** | 回答的相对偏好分数 | 成对或多元比较 | 序列表示与标量评分头 |
| **结果奖励模型** | 回答正确性 | 结果级标签 | 分类头或生成式评分等 |
| **过程奖励模型** | 各步骤的正确性或质量 | 步骤级标签 | 步骤位置上的评分或分类头等 |
| **价值函数** | 当前策略下的期望回报 | 回报目标或自举目标 | 状态表示与标量回归头 |

<span id="tbl:rm_compare"></span>

表 · 奖励模型类型对比。

补充说明：

- 在偏好微调和推理训练中，价值函数常用折扣因子1，这使其与ORM更为接近，但训练损失不同。
- 过程奖励模型可通过从中间状态rollout、收集结果数据来监督。这融合了多种思想，但若损失按推理步标签，则更适合称为PRM。

## 生成式奖励建模

由于偏好数据昂贵，研究者开始探索用现有大语言模型（LLM）充当“裁判”以评判人类偏好或用于评测 <sup><a href="#ref-14">[14]</a></sup>。
核心思想是：用prompt让LLM作为公正裁判，给出评判指令、问题和两个补全（类似人工标注流程）。
MT-Bench <sup><a href="#ref-14">[14]</a></sup> 的评测prompt如下：

```
[System]
Please act as an impartial judge and evaluate the quality of the responses provided by two
AI assistants to the user question displayed below. You should choose the assistant that
follows the user’s instructions and answers the user’s question better. Your evaluation
should consider factors such as the helpfulness, relevance, accuracy, depth, creativity,
and level of detail of their responses. Begin your evaluation by comparing the two
responses and provide a short explanation. Avoid any position biases and ensure that the
order in which the responses were presented does not influence your decision. Do not allow
the length of the responses to influence your evaluation. Do not favor certain names of
the assistants. Be as objective as possible. After providing your explanation, output your
final verdict by strictly following this format: "[[A]]" if assistant A is better, "[[B]]"
if assistant B is better, and "[[C]]" for a tie.
[User Question]
{question}
[The Start of Assistant A’s Answer]
{answer_a}
[The End of Assistant A’s Answer]
[The Start of Assistant B’s Answer]
{answer_b}
[The End of Assistant B’s Answer]
```

由于LLM裁判在评测中的高效，催生了大量基于LLM的评测方法，如AlpacaEval <sup><a href="#ref-15">[15]</a></sup>、Arena-Hard <sup><a href="#ref-16">[16]</a></sup>、WildBench <sup><a href="#ref-17">[17]</a></sup>等，许多团队甚至直接用LLM裁判替代奖励模型生成和利用偏好数据。

“生成式奖励模型”（Generative Reward Models）也成为活跃研究领域 <sup><a href="#ref-18">[18]</a></sup> <sup><a href="#ref-19">[19]</a></sup> <sup><a href="#ref-20">[20]</a></sup>（包括专门训练为“裁判”的模型 <sup><a href="#ref-21">[21]</a></sup>），但在奖励模型评测上，LLM裁判通常不如专业奖励模型，说明奖励建模仍是当前RLHF的重要技术。

一个常用技巧是将LLM裁判的采样温度设为0，以减少评分的随机性。

## 延伸阅读

奖励建模的学术文献在2024年逐步成熟。
早期进展主要集中在建立基准和识别行为模式。
首个奖励模型基准RewardBench为奖励模型测试提供了通用基础设施 <sup><a href="#ref-22">[22]</a></sup>。
此后，奖励模型评测扩展到类似通用后训练模型的多种评测，包括已知答案的准确性评测 <sup><a href="#ref-22">[22]</a></sup>，以及LLM裁判或与其他基准相关的“体验型”评测 <sup><a href="#ref-23">[23]</a></sup>。

新基准示例包括多语种RewardBench（M-RewardBench）<sup><a href="#ref-24">[24]</a></sup>、RAG-RewardBench <sup><a href="#ref-25">[25]</a></sup>、RMB <sup><a href="#ref-26">[26]</a></sup>、RM-Bench <sup><a href="#ref-27">[27]</a></sup>（通用对话）、ReWordBench（拼写错误）<sup><a href="#ref-28">[28]</a></sup>、MJ-Bench <sup><a href="#ref-29">[29]</a></sup>、多模态RewardBench <sup><a href="#ref-30">[30]</a></sup>、VL RewardBench <sup><a href="#ref-31">[31]</a></sup>、VLRMBench <sup><a href="#ref-32">[32]</a></sup>（视觉语言模型）、Preference Proxy Evaluations <sup><a href="#ref-33">[33]</a></sup>、RewardMATH <sup><a href="#ref-34">[34]</a></sup>等。
过程奖励模型（PRM）也有自己的新基准，如PRM Bench <sup><a href="#ref-35">[35]</a></sup>、视觉类VisualProcessBench <sup><a href="#ref-36">[36]</a></sup>和ViLBench <sup><a href="#ref-37">[37]</a></sup>。

想了解奖励模型*训练*的最新进展，可查阅相关新方法，如面向特定方面的奖励模型 <sup><a href="#ref-38">[38]</a></sup>、高质量人类数据集 <sup><a href="#ref-39">[39]</a></sup> <sup><a href="#ref-40">[40]</a></sup>、大规模训练 <sup><a href="#ref-41">[41]</a></sup>、大规模实验 <sup><a href="#ref-42">[42]</a></sup>、数据去偏 <sup><a href="#ref-43">[43]</a></sup>等。

::: warning 常见误区
单条回答的奖励分值缺少统一的概率刻度。
:::

## 本章结论

成对偏好监督的是同一提示下两个候选的相对得分。

## 检查理解

两个分数同时加 10，预测偏好会变吗？

<details><summary>参考答案</summary>

分差保持不变，经过 sigmoid 后的偏好概率也保持不变。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/07-reward-models.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=Reinforcement%20learning%3A%20An%20introduction" target="_blank" rel="noopener">Reinforcement learning: An introduction</a>（2018）</p>

<p id="ref-2">[2] <a href="https://scholar.google.com/scholar?q=Algorithms%20for%20inverse%20reinforcement%20learning." target="_blank" rel="noopener">Algorithms for inverse reinforcement learning.</a>（2000）</p>

<p id="ref-3">[3] <a href="https://arxiv.org/abs/1811.07871" target="_blank" rel="noopener">Scalable agent alignment via reward modeling: a research direction</a>（2018）</p>

<p id="ref-4">[4] <a href="http://www.jstor.org/stable/2334029" target="_blank" rel="noopener">Rank Analysis of Incomplete Block Designs: I. The Method of Paired Comparisons</a>（1952）</p>

<p id="ref-5">[5] <a href="https://scholar.google.com/scholar?q=Training%20language%20models%20to%20follow%20instructions%20with%20human%20feedback" target="_blank" rel="noopener">Training language models to follow instructions with human feedback</a>（2022）</p>

<p id="ref-6">[6] <a href="https://arxiv.org/abs/2112.00861" target="_blank" rel="noopener">A general language assistant as a laboratory for alignment</a>（2021）</p>

<p id="ref-7">[7] <a href="https://scholar.google.com/scholar?q=Starling-7b%3A%20Improving%20helpfulness%20and%20harmlessness%20with%20rlaif" target="_blank" rel="noopener">Starling-7b: Improving helpfulness and harmlessness with rlaif</a>（2024）</p>

<p id="ref-8">[8] <a href="https://scholar.google.com/scholar?q=Learning%20plackett-luce%20mixtures%20from%20partial%20preferences" target="_blank" rel="noopener">Learning plackett-luce mixtures from partial preferences</a>（2019）</p>

<p id="ref-9">[9] <a href="https://scholar.google.com/scholar?q=Principled%20reinforcement%20learning%20with%20human%20feedback%20from%20pairwise%20or%20k-wise%20comparisons" target="_blank" rel="noopener">Principled reinforcement learning with human feedback from pairwise or k-wise comparisons</a>（2023）</p>

<p id="ref-10">[10] <a href="https://arxiv.org/abs/2110.14168" target="_blank" rel="noopener">Training verifiers to solve math word problems</a>（2021）</p>

<p id="ref-11">[11] <a href="https://arxiv.org/abs/2502.06781" target="_blank" rel="noopener">Exploring the Limit of Outcome Reward for Learning Mathematical Reasoning</a>（2025）</p>

<p id="ref-12">[12] <a href="https://arxiv.org/abs/2305.20050" target="_blank" rel="noopener">Let&#x27;s verify step by step</a>（2023）</p>

<p id="ref-13">[13] <a href="https://scholar.google.com/scholar?q=TRL%3A%20Transformer%20Reinforcement%20Learning" target="_blank" rel="noopener">TRL: Transformer Reinforcement Learning</a>（2020）</p>

<p id="ref-14">[14] <a href="https://scholar.google.com/scholar?q=Judging%20llm-as-a-judge%20with%20mt-bench%20and%20chatbot%20arena" target="_blank" rel="noopener">Judging llm-as-a-judge with mt-bench and chatbot arena</a>（2023）</p>

<p id="ref-15">[15] <a href="https://arxiv.org/abs/2404.04475" target="_blank" rel="noopener">Length-controlled alpacaeval: A simple way to debias automatic evaluators</a>（2024）</p>

<p id="ref-16">[16] <a href="https://arxiv.org/abs/2406.11939" target="_blank" rel="noopener">From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline</a>（2024）</p>

<p id="ref-17">[17] <a href="https://arxiv.org/abs/2406.04770" target="_blank" rel="noopener">WILDBENCH: Benchmarking LLMs with Challenging Tasks from Real Users in the Wild</a>（2024）</p>

<p id="ref-18">[18] <a href="https://www.synthlabs.ai/pdf/Generative_Reward_Models.pdf" target="_blank" rel="noopener">Generative Reward Models</a>（2024）</p>

<p id="ref-19">[19] <a href="https://arxiv.org/abs/2408.15240" target="_blank" rel="noopener">Generative verifiers: Reward modeling as next-token prediction</a>（2024）</p>

<p id="ref-20">[20] <a href="https://arxiv.org/abs/2408.11791" target="_blank" rel="noopener">Critique-out-loud reward models</a>（2024）</p>

<p id="ref-21">[21] <a href="https://scholar.google.com/scholar?q=Prometheus%3A%20Inducing%20fine-grained%20evaluation%20capability%20in%20language%20models" target="_blank" rel="noopener">Prometheus: Inducing fine-grained evaluation capability in language models</a>（2023）</p>

<p id="ref-22">[22] <a href="https://arxiv.org/abs/2403.13787" target="_blank" rel="noopener">Rewardbench: Evaluating reward models for language modeling</a>（2024）</p>

<p id="ref-23">[23] <a href="https://arxiv.org/abs/2410.05584" target="_blank" rel="noopener">Rethinking Reward Model Evaluation: Are We Barking up the Wrong Tree?</a>（2024）</p>

<p id="ref-24">[24] <a href="https://arxiv.org/abs/2410.15522" target="_blank" rel="noopener">M-RewardBench: Evaluating Reward Models in Multilingual Settings</a>（2024）</p>

<p id="ref-25">[25] <a href="https://arxiv.org/abs/2412.13746" target="_blank" rel="noopener">RAG-RewardBench: Benchmarking Reward Models in Retrieval Augmented Generation for Preference Alignment</a>（2024）</p>

<p id="ref-26">[26] <a href="https://arxiv.org/abs/2410.09893" target="_blank" rel="noopener">RMB: Comprehensively Benchmarking Reward Models in LLM Alignment</a>（2024）</p>

<p id="ref-27">[27] <a href="https://arxiv.org/abs/2410.16184" target="_blank" rel="noopener">RM-bench: Benchmarking reward models of language models with subtlety and style</a>（2024）</p>

<p id="ref-28">[28] <a href="https://arxiv.org/abs/2503.11751" target="_blank" rel="noopener">reWordBench: Benchmarking and Improving the Robustness of Reward Models with Transformed Inputs</a>（2025）</p>

<p id="ref-29">[29] <a href="https://arxiv.org/abs/2407.04842" target="_blank" rel="noopener">MJ-Bench: Is Your Multimodal Reward Model Really a Good Judge for Text-to-Image Generation?</a>（2024）</p>

<p id="ref-30">[30] <a href="https://arxiv.org/abs/2502.14191" target="_blank" rel="noopener">Multimodal rewardbench: Holistic evaluation of reward models for vision language models</a>（2025）</p>

<p id="ref-31">[31] <a href="https://arxiv.org/abs/2411.17451" target="_blank" rel="noopener">VLRewardBench: A Challenging Benchmark for Vision-Language Generative Reward Models</a>（2024）</p>

<p id="ref-32">[32] <a href="https://arxiv.org/abs/2503.07478" target="_blank" rel="noopener">Vlrmbench: A comprehensive and challenging benchmark for vision-language reward models</a>（2025）</p>

<p id="ref-33">[33] <a href="https://arxiv.org/abs/2410.14872" target="_blank" rel="noopener">How to Evaluate Reward Models for RLHF</a>（2024）</p>

<p id="ref-34">[34] <a href="https://arxiv.org/abs/2410.01729" target="_blank" rel="noopener">Evaluating robustness of reward models for mathematical reasoning</a>（2024）</p>

<p id="ref-35">[35] <a href="https://arxiv.org/abs/2501.03124" target="_blank" rel="noopener">PRMBench: A Fine-grained and Challenging Benchmark for Process-Level Reward Models</a>（2025）</p>

<p id="ref-36">[36] <a href="https://arxiv.org/abs/2503.10291" target="_blank" rel="noopener">VisualPRM: An Effective Process Reward Model for Multimodal Reasoning</a>（2025）</p>

<p id="ref-37">[37] <a href="https://arxiv.org/abs/2503.20271" target="_blank" rel="noopener">ViLBench: A Suite for Vision-Language Process Reward Modeling</a>（2025）</p>

<p id="ref-38">[38] <a href="https://arxiv.org/abs/2406.12845" target="_blank" rel="noopener">Interpretable Preferences via Multi-Objective Reward Modeling and Mixture-of-Experts</a>（2024）</p>

<p id="ref-39">[39] <a href="https://arxiv.org/abs/2406.08673" target="_blank" rel="noopener">HelpSteer2: Open-source dataset for training top-performing reward models</a>（2024）</p>

<p id="ref-40">[40] <a href="https://arxiv.org/abs/2410.01257" target="_blank" rel="noopener">HelpSteer2-Preference: Complementing Ratings with Preferences</a>（2024）</p>

<p id="ref-41">[41] <a href="https://arxiv.org/abs/2406.11704" target="_blank" rel="noopener">Nemotron-4 340B Technical Report</a>（2024）</p>

<p id="ref-42">[42] <a href="https://arxiv.org/abs/2307.09288" target="_blank" rel="noopener">Llama 2: Open foundation and fine-tuned chat models</a>（2023）</p>

<p id="ref-43">[43] <a href="https://arxiv.org/abs/2407.06551" target="_blank" rel="noopener">Offsetbias: Leveraging debiased data for tuning evaluators</a>（2024）</p>

[继续阅读 · 正则化 →](./regularization.md)
