---
title: "第 20 章 · 多智能体训练与自博弈"
description: "设计能区分自身进步和对手变化的评测。"
pageClass: post-training-book
outline: 2
---

# 第 20 章 · 多智能体训练与自博弈

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./environments.md) · [下一篇](./systems.md)

::: tip 本章学习目标
设计能区分自身进步和对手变化的评测。
:::

<PostTrainingMap />

## 对手也在变化

一个模型出题，另一个解题。两者一起更新后，解题成功率从一半降到三成。先别断言解题模型退步了。

保留新旧两代出题者与解题者，交叉组成四种配对。固定出题者比较两代解题者，再固定解题者比较题目难度。额外用独立题集检查两者是否只学会了应付彼此。

## 对照原书

<PostTrainingReader :page="503" />

<details><summary>按小节跳读中文原书</summary>

- [20.1 「多智能体」所指为何 · PDF 第 504 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=504)
- [20.2 形式化框架，以及其中迁移不过来的那部分 · PDF 第 505 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=505)
- [20.3 跨智能体的信用分配 · PDF 第 506 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=506)
- [20.4 在用的训练模式，以及各自如何失败 · PDF 第 512 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=512)
- [20.5 作为动作的通信，以及它掩盖了什么 · PDF 第 514 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=514)
- [20.6 智能体式场景下的自博弈 · PDF 第 515 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=515)
- [20.7 辩论、批评与验证博弈 · PDF 第 517 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=517)
- [20.8 一次多智能体采样的算术 · PDF 第 518 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=518)
- [20.9 究竟何时才该按多智能体来训练 · PDF 第 519 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=519)
- [本章小结 · PDF 第 520 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=520)

</details>

::: warning 常见误区
只看同一轮双方交手的结果，会把两个变化叠在一起。
:::

## 本章结论

动态对手提供新挑战，冻结的参照提供可比较的刻度。

## 检查理解

新模型只对新对手表现好，说明了什么？

<details><summary>参考答案</summary>

这支持对特定对手的适应。还要和不同历史版本、不同来源的对手交手，才能评价迁移。

</details>

## 参考资料

[原书中文 PDF · 第 20 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=503) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch20_multi_agent.tex)

[继续阅读 · 最慢的那条回答 →](./systems.md)
