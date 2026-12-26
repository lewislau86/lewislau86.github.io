---
title: "第 12 章 · 组相对策略优化的解剖"
description: "从二元奖励手算 GRPO 的组内相对优势。"
pageClass: post-training-book
outline: 2
---

# 第 12 章 · 组相对策略优化的解剖

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./rlvr.md) · [下一篇](./credit.md)

::: tip 本章学习目标
从二元奖励手算 GRPO 的组内相对优势。
:::

<PostTrainingMap />

## 一组四条回答

同一道题采了四次，奖励依次是 1、0、0、1。先用总体标准差，暂时略去数值稳定项。每个正确回答能得到多大的优势？

均值为 0.5。四项与均值相差的绝对值都是 0.5，总体标准差也是 0.5。居中再相除，得到 1、−1、−1、1。把四条回答按题分好组以后，才能沿回答中的有效 token 展开这些权重。

## 对照原书

<PostTrainingReader :page="283" />

<details><summary>按小节跳读中文原书</summary>

- [12.1 十种病理 · PDF 第 283 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=283)
- [12.2 归一化器：长度偏置 · PDF 第 284 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=284)
- [12.3 归一化器：难度偏置 · PDF 第 286 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=286)
- [12.4 退化组 · PDF 第 287 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=287)
- [12.5 词元级与序列级重要性比值 · PDF 第 288 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=288)
- [12.6 非对称截断与熵 · PDF 第 291 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=291)
- [12.7 长度控制 · PDF 第 294 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=294)
- [12.8 KL 之争 · PDF 第 294 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=294)
- [12.9 基于值的分支 · PDF 第 295 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=295)
- [12.10 混合专家模型的特有问题 · PDF 第 296 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=296)
- [12.11 设计空间 · PDF 第 296 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=296)
- [12.12 为什么这一文献中的大多数比较都检验效能不足 · PDF 第 296 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=296)
- [12.13 哪些已成定论，哪些还没有 · PDF 第 299 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=299)
- [本章小结 · PDF 第 299 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=299)

</details>

::: warning 常见误区
把不同提示的回答混到一组，会把题目难度掺进比较。
:::

## 本章结论

分组方式和归一化约定共同决定更新权重。

## 检查理解

四条都答对时该怎么办？

<details><summary>参考答案</summary>

居中后全为零，标准差也为零。分母需要稳定项或显式处理，这组没有提供结果上的相对优劣。

</details>

## 参考资料

[原书中文 PDF · 第 12 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=283) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch12_group_relative.tex)

[继续阅读 · 最终失败是哪一步造成的 →](./credit.md)
