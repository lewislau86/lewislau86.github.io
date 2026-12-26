---
title: "Q 学习 · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/introduction.mdx -->

# Q 学习 · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./live.md) · [下一篇](./tabular-what-is-rl.md)

::: tip 本单元学习目标
在迷宫里手算一次 Q 表更新，找出即时奖励和下一状态的估计各占哪一项。
:::

<PostTrainingMap />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/thumbnail.jpg" alt="Unit 2 thumbnail" />

在本节课程的第一单元中，我们已经学习了强化学习、强化学习训练过程以及不同的解决强化学习的方法。我们还<strong>训练了第一个智能体并将其上传到了HuggingFace社区</strong>。

在本单元，我们将<strong>更深入的学习一种强化学习的方法：基于价值的方法</strong>，并开始学习第一个强化学习算法：<strong>Q-learning算法</strong>。

我们还会<strong>从零开始实现第一个Q-learning强化学习智能体</strong>，并在两个环境中训练它。

1. Frozen-Lake-v1 (不打滑的版本): 在这里我们的智能体需要通过在冰面(F)上行走并躲避冰坑(H)，<strong>使其从初始状态(S)到目标状态(G)</strong>。
2. 自动出租车：在这里我们的智能体需要<strong>学习在城市中行驶</strong>从而<strong>把乘客从点A送到点B</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/envs.gif" alt="Environments" />

我们具体要学习以下内容：

- 学习<strong>基于价值的方法</strong>。
- 了解<strong>蒙特卡洛和时序差分学习之间的区别</strong>。
- 理解并实现我们的<strong>第一个强化学习算法</strong>：Q-learning。

<strong>如果你想要进一步学习 Deep Q-learning 算法，那一定要重视本单元的基础学习</strong>。Deep Q-learning 是第一个在部分 Atari 游戏上（如breakout, 太空入侵者等）表现超过人类的深度强化学习算法。

现在让我们开始吧！🚀

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/introduction.mdx)
