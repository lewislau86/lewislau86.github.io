---
title: "强化学习入门 · 任务类型"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/tasks.mdx -->

# 强化学习入门 · 任务类型

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-rl-framework.md) · [下一篇](./basics-exp-exp-tradeoff.md)

一个任务是一个强化学习问题的<strong>实例</strong>。我们可以有两种类型的任务：<strong>偶发性</strong>和<strong>持续性</strong>。

## 回合制任务

在这种情况下，我们有一个起点和一个终点 <strong>（终止状态）。这会创建一个回合</strong>：状态、动作、奖励和新状态的列表。

例如，想一想《超级马里奥》：一个回合从新马里奥的启动开始，到<strong>你被杀或到达关卡终点时结束。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/mario.jpg" alt="Mario" />

<p class="post-caption">新回合的开始。
</p>

## 持续任务

这些是永远持续的任务（没有终止状态）。在这种情况下，智能体必须<strong>学习如何选择最佳动作并同时与环境交互。</strong>

例如，进行自动股票交易的代理。对于这个任务，没有起点和终点状态。 <strong>智能体一直运行，直到我们决定停止它。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/stock.jpg" alt="Stock Market" />

回顾一下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/tasks.jpg" alt="Tasks recap" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/tasks.mdx)
