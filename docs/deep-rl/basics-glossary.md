---
title: "强化学习入门 · 术语表"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/glossary.mdx -->

# 强化学习入门 · 术语表

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-summary.md) · [下一篇](./basics-hands-on.md)

这是一个社区创建的词汇表。欢迎投稿！

### 智能体
智能体学会通过反复试验做出决定，并受到周围环境的奖励和惩罚。

### 环境
环境是一个模拟世界，智能体可以在其中通过交互来学习。

### 马尔可夫性质

这意味着我们的智能体采取的行动<strong>仅以当前状态为条件，与过去的状态和行动无关</strong>。

### 观测/状态

- <strong>状态</strong>：对世界状态的完整描述。
- <strong>观测</strong>：对环境/世界状态的部分描述。

### 动作

- <strong>离散动作</strong>：有限数量的动作，例如向左、向右、向上和向下。
- <strong>连续动作</strong>：动作有无限的可能性；例如，在自动驾驶汽车的情况下，驾驶场景有无限可能的动作发生。

### 奖励和折扣

- <strong>奖励</strong>：RL 中的基本元素。告诉智能体所采取的行动是好是坏。
- RL 算法专注于最大化<strong>累积奖励</strong>。
- <strong>奖励假设</strong>：RL 问题可以表述为（累积）回报的最大化。
- 执行<strong>折扣</strong>是因为在开始时获得的奖励更有可能发生，因为它们比长期奖励更可预测。

### 任务

- <strong>回合制的</strong>：有起点和终点。
- <strong>持续的</strong>：有起点但没有终点。

### 探索与利用的权衡

- <strong>探索</strong>：就是通过尝试随机行动并从环境中接收反馈/回报/奖励来探索环境。
- <strong>利用</strong>：利用我们对环境的了解以获得最大奖励。
- <strong>探索-利用权衡</strong>：它平衡了我们想要<strong>探索</strong>环境的程度和我们想要<strong>利用</strong>我们对环境的了解程度的程度。

### 策略

- <strong>策略</strong>：它被称为智能体的大脑。它告诉我们在给定状态下采取什么行动。
- <strong>最优策略</strong>：当智能体根据最优策略采取动作时，<strong>会最大化期望回报</strong>。它是通过*训练*学习的。

### 基于策略的方法：

- 一种解决 RL 问题的方法。
- 在这种方法中，直接学习策略。
- 将每个状态映射到该状态下的最佳对应动作。或者在该状态下可能的动作集合的概率分布。

### 基于价值的方法：

- 另一种解决强化学习问题的方法。
- 在这里，我们没有训练策略，而是训练了一个<strong>价值函数</strong>，它将每个状态映射到处于该状态的期望值。

欢迎投稿🤗

如果你想改进课程，可以[打开一个 Pull Request](https://github.com/huggingface/deep-rl-class/pulls)

由于以下原因，使该词汇表成为可能：

- [@lucifermorningstar1305](https://github.com/lucifermorningstar1305)
- [@daspartho](https://github.com/daspartho)
- [@misza222](https://github.com/misza222)

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/glossary.mdx)
