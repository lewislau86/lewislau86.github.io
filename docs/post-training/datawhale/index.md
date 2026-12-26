---
title: 大语言模型后训练 · Datawhale
description: 通过 SFT、DPO、在线强化学习三组实验学习如何准备后训练数据和反馈。
pageClass: post-training-book
---

# 大语言模型后训练

[后训练专栏](../index.md) · [从 1.1 开始阅读 →](./introduction.md)

问模型“你是谁”，它接着写了下一句提问。如果想让它直接回答，应该给一条合适的示范，还是拿两种答案让人比较？读到在线强化学习时，再把问题换成能自动判分的数学题。

<PostTrainingMap />

## 怎样读这本书

每章先读原理，再打开实践页。第一次看代码时只跟踪三件事，输入数据的一行长什么样、谁给出训练信号、最后测的是哪个模型。

| 实践 | 先找到 | 配套实验 |
| --- | --- | --- |
| SFT | 聊天模板里助手回答的起点 | [中文](../notebooks/sft.md) · [英文](../notebooks/sft-english.md) |
| DPO | 同一个提示下两条回答的顺序 | [偏好对与训练器](../notebooks/dpo.md) |
| GRPO | 同一道题的多次采样与评分 | [数学题与验证器](../notebooks/grpo.md) |

::: info 关于这个版本
本书收录 [Datawhale 中文教程](https://github.com/datawhalechina/post-training-of-llms)，源自 [DeepLearning.AI 短课](https://www.deeplearning.ai/short-courses/post-training-of-llms/)。中文整理由李柯辰、朱广恩、王泽宇、王海洪、张宏历、朱伯湘、蔡煊琪等完成。2.2 的原稿为 Notebook，本站另写阅读指引。学习包保留上游依赖和路径，模型权重与数据集需自行准备。
:::

<!-- toc -->

## 第 1 章 · 走进后训练 {#part-1}

- [1.1 · 课程介绍](./introduction.md)<br>沿一个助手的训练过程，找出预训练和后训练各自的任务。
- [1.2 · 后训练技术介绍](./feedback.md)<br>从同一个 SQL 任务构造示范、偏好对与可执行的奖励。

## 第 2 章 · 监督微调 {#part-2}

- [2.1 · 监督微调基础理论](./sft.md)<br>从条件概率读懂 SFT 损失，比较全参数微调和参数高效微调。
- [2.2 · 监督微调实践](./sft-practice.md)<br>跟着训练单元检查聊天模板、数据集和模型切换的位置。

## 第 3 章 · 直接偏好优化 {#part-3}

- [3.1 · 直接偏好优化基础理论](./dpo.md)<br>在 DPO 公式里找出优选、次选回答及各自的参考概率。
- [3.2 · 直接偏好优化实践](./dpo-practice.md)<br>把身份问答整理成共享同一提示的 chosen 和 rejected。

## 第 4 章 · 在线强化学习 {#part-4}

- [4.1 · 在线强化学习基础理论](./online-rl.md)<br>追踪一次采样、评分和更新，读懂 PPO 的概率比。
- [4.2 · 在线强化学习实践](./grpo-practice.md)<br>沿 GSM8K 实例检查答案提取、奖励函数与 GRPO 分组。

## 第 5 章 · 方法选择 {#part-5}

- [5.1 · 课程总结](./summary.md)<br>为新任务选择反馈形式，并设计能力保持性检查。
