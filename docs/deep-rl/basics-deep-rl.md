---
title: "强化学习入门 · 深度强化学习中的 \"Deep\""
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/deep-rl.mdx -->

# 强化学习入门 · 深度强化学习中的 "Deep"

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-two-methods.md) · [下一篇](./basics-summary.md)

::: tip

到目前为止，我们讨论的是强化学习。但是“深度”在哪里发挥作用呢？

:::

深度强化学习引入了<strong>深度神经网络来解决强化学习问题</strong>——因此得名“深度”。

例如，在下一个单元中，我们将学习两种基于价值的算法：Q 学习（经典强化学习）和深度 Q 学习。

您会发现不同之处在于，在第一种方法中，<strong>我们使用传统算法</strong>创建一个 Q 表格，帮助我们找到每个状态可采取的动作。

在第二种方法中，<strong>我们将使用神经网络</strong>（近似 Q 值）。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/deep.jpg" alt="Value based RL" />

<p class="post-caption">示意图灵感来自 Udacity 的 Q 学习 notebook
</p>

如果您不熟悉深度学习，非常推荐观看 [面向程序员的 FastAI 实用深度学习](https://course.fast.ai)（免费）。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/deep-rl.mdx)
