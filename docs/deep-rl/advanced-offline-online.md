---
title: "强化学习前沿 · 离线与在线强化学习"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unitbonus3/offline-online.mdx -->

# 强化学习前沿 · 离线与在线强化学习

[知识库首页](../index.md) · [全书目录](./index.md#part-14) · [上一篇](./advanced-model-based.md) · [下一篇](./advanced-rlhf.md)

深度强化学习是一个<strong>构建决策智能体的框架</strong>。这些智能体旨在通过与环境的互动和接收奖励作为唯一的反馈，<strong>通过试错来学习最佳行为（策略）</strong>。

智能体的目标是<strong>最大化其累积奖励</strong>，即回报。因为强化学习基于*奖励假设*：所有目标都可以描述为<strong>期望累积奖励的最大化</strong>。

深度强化学习智能体使用<strong>经验的批次进行学习</strong>。问题是，它们如何收集经验？

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit12/offlinevsonlinerl.gif" alt="Unit bonus 3 thumbnail" />

<p class="post-caption">离线与在线强化学习设置对比<a href="https://offline-rl.github.io/">图</a></p>

- 在*在线强化学习中*，也就是我们在本课程中学到的内容，智能体<strong>直接收集数据</strong>：通过与环境的交互，它收集一批经验数据。然后，它立即（或通过某个重放缓冲区）利用这些经验数据进行学习（更新策略）。

但这意味着<strong>你要么直接在真实世界中训练智能体，要么拥有一个模拟器</strong>。如果没有模拟器，你需要构建一个，这可能非常复杂（如何在环境中反映现实世界的复杂性？）、昂贵且不安全（如果模拟器存在缺陷，可能提供竞争优势，智能体将利用这些缺陷）。

- 另一方面，在*离线强化学习*中，智能体<strong>只使用从其他智能体或人类演示中收集的数据</strong>。它<strong>不与环境进行交互。</strong>

该过程如下：
- 使用一个或多个策略和/或人类交互来<strong>创建数据集</strong>。
- 在<strong>此数据集上运行离线强化学习</strong>以学习一种策略。

这种方法有一个缺点：*反事实查询问题*。如果我们的智能体<strong>决定做某件我们没有数据的事情</strong>，我们该怎么办？例如，在交叉口右转，但我们没有这样的轨迹。

关于这个问题存在一些解决方案，如果想要了解更多关于离线强化学习的内容，可以观看[这个视频](https://www.youtube.com/watch?v=k08N5a0gG0A)。

## 补充阅读

如需了解更多信息，我们建议你查阅以下资源：

- [离线强化学习，Sergei Levine 的讲座](https://www.youtube.com/watch?v=qgZPZREor5I)
- [离线强化学习：教程、综述和对未解决问题的展望](https://arxiv.org/abs/2005.01643)

## 作者

本节内容由<a href="https://twitter.com/ThomasSimonini"> Thomas Simonini </a>撰写。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unitbonus3/offline-online.mdx)
