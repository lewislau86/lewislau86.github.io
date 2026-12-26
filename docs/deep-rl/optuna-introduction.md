---
title: "超参数调优 · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unitbonus2/introduction.mdx -->

# 超参数调优 · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-7) · [上一篇](./dqn-additional-readings.md) · [下一篇](./optuna.md)

::: tip 本单元学习目标
区分一次训练和一次超参数搜索，读懂 Optuna 用什么指标挑选配置。
:::

<PostTrainingMap />

深度强化学习中最关键的任务之一是<strong>找到一组好的训练超参数</strong>。

<img loading="lazy" src="https://raw.githubusercontent.com/optuna/optuna/master/docs/image/optuna-logo.png" alt="Optuna Logo" />

[Optuna](https://optuna.org/) 是一个帮你自动搜索的库。在本单元中，我们将研究一些<strong>自动超参数调整背后的理论</strong>。我们将首先尝试手动优化上一单元中学习的 DQN 的参数。然后，学习如何使用 Optuna 自动执行搜索。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unitbonus2/introduction.mdx)
