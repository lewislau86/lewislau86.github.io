---
title: "强化学习前沿 · 强化学习中的语言模型"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unitbonus3/language-models.mdx -->

# 强化学习前沿 · 强化学习中的语言模型

[知识库首页](../index.md) · [全书目录](./index.md#part-14) · [上一篇](./advanced-decision-transformers.md) · [下一篇](./advanced-curriculum-learning.md)

## 语言模型为智能体编码有用的知识

<strong>语言模型</strong>（Language Models，LM）在操作文本方面展示了令人印象深刻的能力，例如问答或甚至逐步推理。此外，它们对大规模文本语料库的训练使它们能够<strong>编码各种知识，包括有关我们世界的物理规则的抽象知识</strong>（例如对象可做什么，旋转对象时会发生什么等）。

最近研究的一个常规问题是，这种知识是否可以使机器人等智能体在解决日常任务时受益。虽然这些工作展示了有趣的结果，但所提出的智能体缺乏任何学习方法。这种限制<strong>阻止了这些智能体适应环境（例如纠正错误的知识）或学习新技能。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit12/language.png" alt="Language" />

<p class="post-caption">来源：<a href="https://ai.googleblog.com/2022/08/towards-helpful-robots-grounding.html">朝着有用的机器人前进：将语言与机器人的可行动性相结合</a></p>

## LMs 和 RL

因此，语言模型可以提供关于世界的知识，而强化学习可以通过与环境的交互来调整和纠正这些知识，因此两者之间存在潜在的协同作用。从强化学习的角度来看，这尤其有趣，因为强化学习领域主要依赖于 <strong>Tabula-rasa</strong> 设置，即智能体从零开始学习所有知识，导致：

1) 采样效率低下

2) 从人的角度来看，出现了意想不到的行为

作为首次尝试，论文["Grounding Large Language Models with Online Reinforcement Learning"](https://arxiv.org/abs/2302.02662v1) 解决了<strong>使用 PPO (Proximal Policy Optimization) 将 LM 适应或对齐到文本环境</strong>的问题。他们展示了，LM 中编码的知识导致了对环境的快速适应（高效采样的 RL 智能体开辟了途径），而且这样的知识使得 LM 在对齐后更好地推广到新任务。

[观看演示视频](https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit12/papier_v4.mp4)

在[“Guiding Pretraining in Reinforcement Learning with Large Language Models”](https://arxiv.org/abs/2302.06692)中研究的另一个方向是冻结语言模型（LM），但利用其知识来<strong>指导强化学习智能体的探索</strong>。这种方法使得强化学习智能体能够朝着对人类有意义和合理有用的行为方向进行引导，而无需在训练过程中需要人类参与。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit12/language2.png" alt="Language" />

<p class="post-caption"> 来源： <a href="https://ai.googleblog.com/2022/08/towards-helpful-robots-grounding.html"> 朝着有用的机器人前进：将语言与机器人的可行动性相结</a>  </p>

这些工作还存在一些限制，使得它们仍然非常初步，例如需要将智能体的观测转换为文本，然后将其输入到语言模型中，以及与非常大的语言模型进行交互的计算成本。

## 补充阅读

如需了解更多信息，推荐查阅以下资源：

- [Google Research, 2022及以后：机器人技术](https://ai.googleblog.com/2023/02/google-research-2022-beyond-robotics.html)
- [为互动决策制定预训练语言模型](https://arxiv.org/abs/2202.01771)
- [使用在线强化学习对大型语言模型进行基于现实情境的建立](https://arxiv.org/abs/2302.02662v1)
- [利用大型语言模型指导强化学习中的预训练](https://arxiv.org/abs/2302.06692)

## 作者

本节由<a href="https://twitter.com/ClementRomac"> Clément Romac </a>撰写

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unitbonus3/language-models.mdx)
