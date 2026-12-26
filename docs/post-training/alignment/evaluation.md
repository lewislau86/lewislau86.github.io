---
title: "第 24 章 · 评测与测量"
description: "读懂配对评测中改对与改错的题数。"
pageClass: post-training-book
outline: 2
---

# 第 24 章 · 评测与测量

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./efficiency.md) · [下一篇](./safety.md)

::: tip 本章学习目标
读懂配对评测中改对与改错的题数。
:::

<PostTrainingMap />

## 看两列分数之外的变化

在同样的 100 道题上，旧模型答对 70 道，新模型答对 73 道。你知道有几道原本能做对的题被改错了吗？

可能只新增 3 道正确，也可能新增 13 道、退步 10 道。将每题结果配对，分别统计都对、都错、仅旧对、仅新对。若要检验差异，可在独立题目的假设下用 McNemar 检验关注两类不一致的样本。

## 对照原书

<PostTrainingReader :page="619" />

<details><summary>按小节跳读中文原书</summary>

- [24.1 我们究竟要测什么，以及为什么难测 · PDF 第 619 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=619)
- [24.2 基准比较的统计学 · PDF 第 621 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=621)
- [24.3 pass@k 及其估计量 · PDF 第 629 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=629)
- [24.4 污染 · PDF 第 631 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=631)
- [24.5 把评判模型当作仪器 · PDF 第 633 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=633)
- [24.6 评测推理模型 · PDF 第 635 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=635)
- [24.7 评测智能体 · PDF 第 638 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=638)
- [24.8 测量后训练破坏了什么 · PDF 第 639 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=639)
- [24.9 一份报告标准 · PDF 第 640 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=640)
- [24.10 开放问题 · PDF 第 641 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=641)
- [本章小结 · PDF 第 641 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=641)

</details>

::: warning 常见误区
同一家族的改写题可能高度相关，估计不确定性时要考虑分组。
:::

## 本章结论

净变化相同的模型，回归风险可以不同。

## 检查理解

第二种情形中，两版都对几题？

<details><summary>参考答案</summary>

旧版答对的 70 题里有 10 题退步，所以共同答对 60 题。

</details>

## 参考资料

[原书中文 PDF · 第 24 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=619) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch24_evaluation.tex)

[继续阅读 · 该拒绝和该完成的请求 →](./safety.md)
