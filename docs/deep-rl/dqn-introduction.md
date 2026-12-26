---
title: "深度 Q 学习 · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit3/introduction.mdx -->

# 深度 Q 学习 · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-6) · [上一篇](./tabular-additional-readings.md) · [下一篇](./dqn-from-q-to-dqn.md)

::: tip 本单元学习目标
看懂网络怎样用游戏画面估计动作价值，解释经验回放的作用。
:::

<PostTrainingMap />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit4/thumbnail.jpg" alt="Unit 3 thumbnail" />

在上一单元，我们学习了我们的第一个强化学习算法：Q-learning，<strong>从头开始实现</strong>，并将其在两个环境（FrozenLake-v1 ☃️ and Taxi-v3 🚕.）中训练。

我们通过简单的算法就取得了极佳的结果，但是由于<strong>状态空间离散并且较小</strong>（FrozenLake-v1 ☃️ 有14种不同状态，Taxi-v3 🚕 有500种）所以导致这些环境相对简单。相比之下， 雅达利（Atari）的状态空间包含 <strong>$10^{9}$ 到 $10^{11}$ 个状态</strong>。

但是据目前所知，当环境的状态空间较大时，<strong>产生和更新 Q 表格会失效</strong>。

所以在本单元，我们将要学习我们<strong>第一个深度强化学习智能体</strong>：深度 Q-learning。相比于用 Q 表格，深度 Q-learning 使用一个神经网络，该神经网络输入一个状态并估计基于该状态每个动作的 Q 值。

我们将<strong>使用 [RL-Zoo](https://github.com/DLR-RM/rl-baselines3-zoo)</strong>（一个使用稳定基线且提供训练脚本，评估智能体，微调超参数，绘制结果并记录视频的强化学习训练框架） 训练以演示太空侵略者（Space Invaders）和其他雅达利游戏环境。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit4/atari-envs.gif" alt="Environments" />

所以让我们开始吧！🚀

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit3/introduction.mdx)
