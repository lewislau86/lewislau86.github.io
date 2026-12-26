---
title: "Actor-Critic · Reinforce 中的方差问题"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit6/variance-problem.mdx -->

# Actor-Critic · Reinforce 中的方差问题

[知识库首页](../index.md) · [全书目录](./index.md#part-10) · [上一篇](./actor-critic-introduction.md) · [下一篇](./actor-critic-advantage-actor-critic.md)

在 Reinforce 中，我们想要<strong>根据回报的高低来成比例地增加轨迹中动作的概率</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit8/pg.jpg" alt="Reinforce" />

- 如果<strong>回报高</strong>，我们将<strong>提高</strong>（状态，动作）组合的概率。
- 否则，如果<strong>回报率低</strong>，它会<strong>降低</strong>（状态、动作）组合的概率。

回报 $R(\tau)$ 是使用*蒙特卡洛采样*计算的。 我们收集轨迹并计算折扣回报，<strong>并使用该分数来增加或减少在该轨迹中采取的每个动作的概率</strong>。 如果回报较好，所有动作都将通过增加采取动作的可能性来“加强”。

$R(\tau) = R_{t+1} + \gamma R_{t+2} + \gamma^2 R_{t+3} + ...$

这种方法的优点是<strong>它是无偏的， 由于我们没有估算回报</strong>，因此我们仅使用我们获得的真实回报。

鉴于环境的随机性(回合中的随机事件)和策略的随机性，<strong>轨迹可能导致不同的回报，这可能导致高方差。</strong>因此，相同的起始状态可能导致非常不同的回报。
正因为如此，<strong>从同一状态开始的回报在不同的回合之间可能会有很大的不同。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit8/variance.jpg" alt="variance" />

解决方案是通过<strong>使用大量轨迹来减轻方差，希望在任何一个轨迹中引入的方差将总体减少，并提供对回报的“真实”估计。</strong>

然而，增加批量大小会明显<strong>降低样本效率</strong>。 所以我们需要找到额外的机制来减少方差。

如果你想更深入地研究深度强化学习中的方差和偏差权衡问题，你可以查看这两篇文章：

- [理解（深度）强化学习中的偏差/方差权衡](https://blog.mlreview.com/making-sense-of-the-bias-variance-trade-off-in-deep-reinforcement-learning-79cf1e83d565)
- [强化学习中的偏差-方差权衡](https://www.endtoend.ai/blog/bias-variance-tradeoff-in-reinforcement-learning/)

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit6/variance-problem.mdx)
