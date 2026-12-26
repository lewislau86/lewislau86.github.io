---
title: "第 2 章 · 预备知识：作为策略的语言模型"
description: "用两个动作算出一条生成路径的概率。"
pageClass: post-training-book
outline: 2
---

# 第 2 章 · 预备知识：作为策略的语言模型

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./paradigm.md) · [下一篇](./sft.md)

::: tip 本章学习目标
用两个动作算出一条生成路径的概率。
:::

<PostTrainingMap />

## 前缀改变了概率

把生成缩到两步。模型有 0.6 的概率先选“查询”，在已经选了“查询”时，有 0.5 的概率再选“去重”。另一条路从“澄清”开始。

走完指定路径的概率是 $0.6 × 0.5 = 0.3$。第二个数只描述已经进入“查询”的分支。把前缀换成“澄清”，就要重新向模型取一行分布。公式里的状态，正是做决定时模型能看到的上下文。

## 对照原书

<PostTrainingReader :page="49" />

<details><summary>按小节跳读中文原书</summary>

- [2.1 作为条件分布的自回归模型 · PDF 第 49 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=49)
- [2.2 两种决策过程视角 · PDF 第 51 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=51)
- [2.3 语言模型 MDP 的特殊之处 · PDF 第 52 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=52)
- [2.4 散度及其估计量 · PDF 第 54 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=54)
- [2.5 熵，以及它为何会坍缩 · PDF 第 56 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=56)
- [2.6 重要性采样与离策略程度 · PDF 第 57 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=57)
- [2.7 蒙特卡洛估计与基线 · PDF 第 58 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=58)
- [2.8 度量策略：pass@k 及其同类 · PDF 第 59 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=59)
- [2.9 优化札记 · PDF 第 60 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=60)
- [本章小结 · PDF 第 61 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=61)

</details>

::: warning 常见误区
把两个边际概率相乘，隐含了独立性假设。
:::

## 本章结论

自回归策略把轨迹拆成逐步的条件选择。

## 检查理解

第二步概率升为 0.8，第一步不变，整条路径的概率是多少？

<details><summary>参考答案</summary>

相乘得到 0.48。单步的改善要乘上到达这一步的概率。

</details>

## 参考资料

[原书中文 PDF · 第 2 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=49) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch02_preliminaries.tex)

[继续阅读 · 长答案的一票有多重 →](./sft.md)
