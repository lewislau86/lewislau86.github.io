---
title: "第 4 章 · 训练概览"
description: "画出策略、参考模型和奖励模型的数据流。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 4 章 · 训练概览

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./setup.md) · [下一篇](./preferences.md)

::: tip 本章学习目标
画出策略、参考模型和奖励模型的数据流。
:::

<PostTrainingMap />

## 问题形式化

人类反馈强化学习（RLHF）的优化过程是在标准强化学习（RL）框架基础上发展而来的。
在RL中，智能体根据环境状态$s$，从策略$\pi$中采样动作$a$，以最大化奖励$r$ <sup><a href="#ref-1">[1]</a></sup>。
传统RL中，环境会根据转移函数或动态函数 $p(s_{t+1}|s_t, a_t)$ 进行演化。
因此，在无限时域、折扣回报的情境下，RL智能体的目标是求解如下优化问题：

<span id="eq:rl_opt"></span>

$$
J(\pi) = \mathbb{E}_{\tau \sim \pi} \left[ \sum_{t=0}^{\infty} \gamma^t r(s_t, a_t) \right],
$$

其中$\gamma$为折扣因子（取值 $0\leq\gamma<1$），用于平衡即时奖励与未来奖励的重要性。
第11章将详细讨论优化该目标的多种方法。

<span id="fig:rl"></span>

![标准RL循环](/post-training/rlhf/images/rl.png)

<p class="post-caption">标准RL循环</p>

[图 4.1](./optimization.md#fig:rl) 展示了标准RL循环的示意图，并可与[图 4.2](./optimization.md#fig:rlhf)进行对比。

## 标准RL设置的调整

从标准RL到RLHF，核心有以下几个变化：

1. 奖励函数被奖励模型替代。在RLHF中，使用一个学习得到的人类偏好模型 $r_\theta(s_t, a_t)$（或其他分类模型）来代替传统的环境奖励函数。这让设计者在方法和结果上拥有更高的灵活性和可控性。
2. 单轮任务可建模为上下文 bandit：prompt 是上下文，完整回复是一个动作。但若以 token 为动作，状态仍随 token 拼接而转移；多轮对话或工具交互还包含外部环境的转移。
3. 回答级奖励。RLHF通常将奖励分配给整条生成序列（即多个token组成的完整回复），而不是对每一步细致打分，这类似于bandit问题。

在上述单轮、回答级建模下，可省略时间步求和，但仍保留奖励模型。用 $\theta$ 表示策略参数、$\phi$ 表示奖励模型参数，目标为：

<span id="eq:rl_opt_int"></span>

$$
J(\pi) = \mathbb{E}_{x\sim\mathcal{D},\,y\sim\pi_\theta(\cdot\mid x)}[r_\phi(x,y)].
$$

因此，虽然RLHF在优化器和问题设定上深受RL启发，但其具体动作实现与传统RL有很大不同。

<span id="fig:rlhf"></span>

![标准RLHF循环](/post-training/rlhf/images/rlhf.png)

<p class="post-caption">标准RLHF循环</p>

## 优化工具

本书将详细介绍多种主流的RLHF优化技术。
后训练常用的工具包括：

- **奖励建模**（第7章）：训练一个模型来捕捉偏好数据中的信号，输出一个标量奖励，用于衡量未来文本的优劣。
- **指令微调**（第9章）：RLHF的前置步骤，通过模仿精选示例，让模型学会当前主流的问答交互格式。
- **拒绝采样**（第10章）：最基础的RLHF方法，用奖励模型筛选指令微调生成的候选补全，以模仿人类偏好。
- **策略梯度**（第11章）：RLHF经典案例中用于根据奖励模型信号优化语言模型参数的强化学习算法。
- **直接对齐算法**（第12章）：直接利用成对偏好数据优化策略，无需先训练中间奖励模型。

现代RLHF模型通常先进行指令微调，随后结合上述多种优化手段。

## RLHF典型流程示例

InstructGPT 等公开工作描述了经典的三阶段后训练流程；不能据此断言 ChatGPT 的完整训练细节 <sup><a href="#ref-2">[2]</a></sup> <sup><a href="#ref-3">[3]</a></sup> <sup><a href="#ref-4">[4]</a></sup>。
在“基础”语言模型（即大规模网页文本上训练的next-token预测模型）之上，依次进行如下三步（见[图 4.3](./optimization.md#fig:rlhf-basic-repeat)）：

1. **指令微调（SFT）**：利用示范回答，让模型适应指令与问答格式。
2. **奖励模型训练**：比较同一 prompt 下的多个回答，学习偏好评分。成对数据比较的是回答，而不是两个 prompt。
3. **策略优化**：从训练 prompt 生成回答，再根据奖励模型与正则化信号更新策略。数据规模与来源依具体系统而定。

完成RLHF后，模型即可上线服务用户。这个流程是现代RLHF的基础，后续的流程在此基础上不断扩展，引入更多阶段和更多数据。

<span id="fig:rlhf-basic-repeat"></span>

![早期RLHF三阶段流程示意图：SFT、奖励模型、优化。](/post-training/rlhf/images/rlhf-basic.png)

<p class="post-caption">早期RLHF三阶段流程示意图：SFT、奖励模型、优化。</p>

现代后训练流程通常涉及更多模型版本。
如下[图 4.4](./optimization.md#fig:rlhf-complex)所示，模型在收敛前要经历多轮训练迭代。

<span id="fig:rlhf-complex"></span>

![现代后训练多轮流程示意图。](/post-training/rlhf/images/rlhf-complex.png)

<p class="post-caption">现代后训练多轮流程示意图。</p>

## 微调与正则化

RLHF是在强大的基础模型上进行的，因此需要控制优化过程，防止模型偏离初始策略太远。
为了在微调阶段取得良好效果，RLHF通常采用多种正则化方法来约束优化过程。
最常见的做法是在优化目标中加入距离惩罚项，用于衡量当前RLHF策略与初始策略之间的差异：

<span id="eq:rlhf_opt_eq"></span>

$$
J(\pi) = \mathbb{E}_{x\sim\mathcal{D}}\!\left[\mathbb{E}_{y\sim\pi_\theta(\cdot\mid x)}r_\phi(x,y) - \beta D_{\mathrm{KL}}\!\left(\pi_\theta(\cdot\mid x)\|\pi_{\mathrm{ref}}(\cdot\mid x)\right)\right].
$$

在这个公式下，RLHF训练的一个重要研究方向就是如何合理利用“KL预算”，即控制模型与初始模型的距离。
更多细节可参考第8章“正则化”部分。

::: warning 常见误区
上一轮用于采样的策略与长期冻结的参考策略承担不同角色。
:::

## 本章结论

评价候选、限制偏移和改变生成概率由不同环节完成。

## 检查理解

采样一次以后，哪一个模型决定奖励分数？

<details><summary>参考答案</summary>

在经典的奖励模型管线里，奖励模型读入提示和回答给出分数。参考策略提供正则化所需的对数概率。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/04-optimization.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=Reinforcement%20learning%3A%20An%20introduction" target="_blank" rel="noopener">Reinforcement learning: An introduction</a>（2018）</p>

<p id="ref-2">[2] <a href="https://scholar.google.com/scholar?q=Illustrating%20Reinforcement%20Learning%20from%20Human%20Feedback%20%28RLHF%29" target="_blank" rel="noopener">Illustrating Reinforcement Learning from Human Feedback (RLHF)</a>（2022）</p>

<p id="ref-3">[3] <a href="https://scholar.google.com/scholar?q=Training%20language%20models%20to%20follow%20instructions%20with%20human%20feedback" target="_blank" rel="noopener">Training language models to follow instructions with human feedback</a>（2022）</p>

<p id="ref-4">[4] <a href="https://arxiv.org/abs/2204.05862" target="_blank" rel="noopener">Training a helpful and harmless assistant with reinforcement learning from human feedback</a>（2022）</p>

[继续阅读 · 偏好的本质 →](./preferences.md)
