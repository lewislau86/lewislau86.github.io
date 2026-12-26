---
title: "Actor-Critic · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit6/introduction.mdx -->

# Actor-Critic · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-10) · [上一篇](./unity-conclusion.md) · [下一篇](./actor-critic-variance-problem.md)

::: tip 本单元学习目标
分清负责选动作的策略和负责估值的评论员，理解优势的符号。
:::

<PostTrainingMap />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit8/thumbnail.png" alt="Thumbnail" />

在第 4 单元中，我们了解了我们的第一个基于策略的算法，称为 <strong>Reinforce</strong>。

在基于策略的方法中，<strong>我们的目标是直接优化策略而不使用价值函数</strong>。 更准确地说，Reinforce 是 *基于策略的方法* 子类的一部分，称为 *策略梯度方法*。 该子类通过<strong>使用梯度上升</strong>估计最优策略的权重来直接优化策略。

我们看到 Reinforce 运作良好。 然而，因为我们使用蒙特卡洛采样来估计回报（我们使用整个回报来计算回报），<strong>我们在策略梯度估计方面存在明显的差异</strong>。

请记住，策略梯度估计是<strong>回报增长最快的方向</strong>。 换句话说，如何更新我们的策略权重，使带来良好回报的行动更有可能被采取。 我们在本单元中进一步研究的蒙特卡洛方差<strong>会导致训练速度变慢，因为我们需要大量样本来缓解该问题</strong>。

因此，今天我们将研究 <strong>演员--评论员方法</strong>，这是一种结合了基于价值和基于策略的方法的混合架构，通过减少方差来帮助稳定训练：

- *一个演员* 控制 <strong>我们的 智能体 的行为方式</strong>（基于策略的方法）
- *评论家* 衡量 <strong>采取的行动的好坏</strong> (基于价值的方法)

我们将研究其中一种混合方法 高级演员--评论员方法 (A2C)，<strong>并在机器人环境中使用 Stable-Baselines3 训练我们的智能体</strong>。 我们将训练两个机器人：

- 一个蜘蛛🕷️正在学习如何移动。
- 一个机械臂 🦾 正在移动向正确的位置。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit8/environments.gif" alt="Environments" />

听起来很令人兴奋？ 让我们开始吧！

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit6/introduction.mdx)
