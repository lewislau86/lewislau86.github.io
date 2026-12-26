---
title: "第 6 章 · 面向语言模型的策略梯度方法"
description: "用只含两个动作的策略解释基线为何能减小波动。"
pageClass: post-training-book
outline: 2
---

# 第 6 章 · 面向语言模型的策略梯度方法

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./reward.md) · [下一篇](./rlhf-practice.md)

::: tip 本章学习目标
用只含两个动作的策略解释基线为何能减小波动。
:::

<PostTrainingMap />

## 给动作一个比较基准

面对含糊请求，模型可以直接查询，也可以先澄清。条件相同的历史请求平均得 0.7 分。这次直接查询得 0.5，先澄清得 0.9。

减去同一个基线后，两个动作的权重分别是 −0.2 和 0.2。基线只依赖状态时，按策略求期望，减去的那一项含有所有动作概率之和的梯度。概率之和恒为 1，梯度为零。

## 对照原书

<PostTrainingReader :page="147" />

<details><summary>按小节跳读中文原书</summary>

- [6.1 目标函数及其梯度 · PDF 第 147 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=147)
- [6.2 基线与评论家 · PDF 第 149 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=149)
- [6.3 信赖域：从 TRPO 到 PPO · PDF 第 152 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=152)
- [6.4 KL 正则化目标及其解 · PDF 第 154 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=154)
- [6.5 KL 项的作用 · PDF 第 155 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=155)
- [6.6 一个统一模板 · PDF 第 156 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=156)
- [6.7 这个估计器在代码里长什么样 · PDF 第 157 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=157)
- [6.8 为什么不用基于值或基于模型的方法？ · PDF 第 160 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=160)
- [本章小结 · PDF 第 160 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=160)

</details>

::: warning 常见误区
如果基线偷看了当前选中的动作，刚才的抵消一般就不成立。
:::

## 本章结论

优势把一次表现放回同一状态下比较。

## 检查理解

所有奖励和基线都增加 5，优势怎么变？

<details><summary>参考答案</summary>

差值保持不变，仍是 −0.2 和 0.2。

</details>

## 参考资料

[原书中文 PDF · 第 6 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=147) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch06_policy_gradient.tex)

[继续阅读 · 一次更新需要几份模型 →](./rlhf-practice.md)
