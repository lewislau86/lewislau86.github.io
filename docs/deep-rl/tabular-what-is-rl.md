---
title: "Q 学习 · 什么是强化学习？简要回顾"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/what-is-rl.mdx -->

# Q 学习 · 什么是强化学习？简要回顾

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-introduction.md) · [下一篇](./tabular-two-types-value-based-methods.md)

在强化学习中，我们构建一个能<strong>做智能决策</strong>的智能体。例如，一个<strong>学习玩电子游戏</strong>的智能体，或一个能够通过决定<strong>商品的购入种类和售出时间</strong>从而<strong>最大化收益</strong>的交易智能体。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/rl-process.jpg" alt="RL process" />

但是为了做出比较聪明的决策，我们的智能体需要从环境中学习，<strong>通过试错的方法与环境交互</strong>，并接受奖励（正向或负向）<strong>作为唯一反馈</strong>，以此进行学习。

智能体的目标是最大化累计期望奖励（基于奖励假设）

<strong>智能体的决策过程称作策略π</strong>：给定一个状态，一个策略将输出一个动作或一个动作的概率分布。也就是说，给定一个环境的观察，策略将会输出一个行动（或每一个动作的概率），智能体将会执行该动作。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/policy.jpg" alt="Policy" />

我们的目标是找到一个最优的策略π*，也就是一个能够获得最好的累计期望奖励的策略。

找到这个最优策略（从而解决强化学习问题），<strong>有两种主要的强化学习方法</strong>：

- 基于策略的方法：<strong>直接训练策略</strong>，从而根据给定的状态来学习要执行的动作。
- 基于价值的方法：<strong>训练一个价值函数</strong>来学习<strong>哪个状态更有价值</strong>，并用这个价值函数<strong>采取对应的动作</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/two-approaches.jpg" alt="Two RL approaches" />

在本单元中，我们将<strong>深入学习基于价值的方法</strong>。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/what-is-rl.mdx)
