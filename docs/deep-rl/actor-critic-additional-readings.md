---
title: "Actor-Critic · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit6/additional-readings.mdx -->

# Actor-Critic · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-10) · [上一篇](./actor-critic-conclusion.md) · [下一篇](./marl-introduction.md)

## 强化学习中的偏差--方差权衡

如果你想更深入地研究深度强化学习中的偏差--方差权衡问题，你可以查看这两篇文章：

- [了解（深度）强化学习中的偏差/方差权衡](https://blog.mlreview.com/making-sense-of-the-bias-variance-trade-off-in-deep-reinforcement-learning-79cf1e83d565)
- [强化学习中的偏差--方差权衡](https://www.endtoend.ai/blog/bias-variance-tradeoff-in-reinforcement-learning/)

## 优势函数

- [优势函数, SpinningUp RL](https://spinningup.openai.com/en/latest/spinningup/rl_intro.html?highlight=advantage%20functio#advantage-functions)

## 演员--评论员方法

- [深度RL系列的基础，L3策略梯度和优势估计，作者：Pieter Abbeel](https://www.youtube.com/watch?v=AKbX1Zvo7r8)
- [A2C 论文: Asynchronous Methods for Deep Reinforcement Learning](https://arxiv.org/abs/1602.01783v2)

## 检查理解

估计回报是 6，状态价值基线是 8，优势是多少？

<details><summary>参考答案</summary>

优势为 $6 - 8 = -2$。这次选择的结果低于该状态下的预期。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit6/additional-readings.mdx)
