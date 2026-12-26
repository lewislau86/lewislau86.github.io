---
title: "策略梯度 · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit4/introduction.mdx -->

# 策略梯度 · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-8) · [上一篇](./optuna-hands-on.md) · [下一篇](./policy-what-are-policy-based-methods.md)

::: tip 本单元学习目标
从一次采样读懂 REINFORCE 怎样改变动作的概率。
:::

<PostTrainingMap />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/thumbnail.png" alt="thumbnail" />

在上一单元，我们学习了深度 Q-learning。在这种基于价值的深度强化学习算法下，我们<strong>使用深度神经网络去在每一个状态下对每一个可能动作估计不同的 Q 值。</strong>

自从课程开始以来，我们只学习了基于价值的方法，<strong>我们将价值函数估计为寻找最佳策略的中间步骤。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/link-value-policy.jpg" alt="Link value policy" />

在基于价值的方法中，策略 $π$ <strong>因为只是一个在给定状态下只挑选最高价值的动作的函数</strong>（比如贪心策略），所以只存在于动作价值估计中。

但是，通过基于策略的方法，我们可以直接优化策略<strong>而不用通过中间步骤学习价值函数。</strong>

所以今天，<strong>我们将要学习关于基于策略的方法和该方法的一个子集策略梯度</strong>。然后我们将要实现我们第一个策略梯度算法，之后我们再用 CartPole-v1 和 PixelCopter 这两个环境测试他的鲁棒性。

然后你能够针对更高级的环境迭代和改进此实现。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/envs.gif" alt="Environments" />

让我们开始吧！

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit4/introduction.mdx)
