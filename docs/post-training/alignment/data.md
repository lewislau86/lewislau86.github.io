---
title: "第 4 章 · 后训练的数据"
description: "用任务来源划分训练集和验证集。"
pageClass: post-training-book
outline: 2
---

# 第 4 章 · 后训练的数据

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./sft.md) · [下一篇](./reward.md)

::: tip 本章学习目标
用任务来源划分训练集和验证集。
:::

<PostTrainingMap />

## 一道题的十种说法

同一条销售报表需求，人工改写成十种问法。随机抽两句验证，模型在训练时已经见过另外八句，连表名和过滤条件都一样。

给每个原始需求一个组号，先切分组号，再把改写跟回原组。若线上经常接触陌生表结构，还要单独留出整套新表。两个划分分别回答能否迁移到新需求、能否迁移到新结构。

## 对照原书

<PostTrainingReader :page="89" />

<details><summary>按小节跳读中文原书</summary>

- [4.1 后训练数据的四种类型 · PDF 第 89 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=89)
- [4.2 人工标注及其统计性质 · PDF 第 91 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=91)
- [4.3 合成指令数据 · PDF 第 94 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=94)
- [4.4 选择：少即是多，以及何时并非如此 · PDF 第 98 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=98)
- [4.5 难度、可学习性与课程 · PDF 第 102 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=102)
- [4.6 去污染 · PDF 第 105 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=105)
- [4.7 中训练与继续预训练 · PDF 第 107 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=107)
- [4.8 智能体训练的数据 · PDF 第 110 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=110)
- [4.9 来源、许可与可复现性 · PDF 第 111 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=111)
- [本章小结 · PDF 第 112 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=112)

</details>

::: warning 常见误区
只做字符串去重会遗漏语义相同的改写。
:::

## 本章结论

评测时想让模型面对哪种新变化，就沿哪个维度留出数据。

## 检查理解

同一题的正例和负例能分到两侧吗？

<details><summary>参考答案</summary>

应放在同一侧。它们共享问题、上下文和生成来源，拆开会泄露任务信息。

</details>

## 参考资料

[原书中文 PDF · 第 4 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=89) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch04_data.tex)

[继续阅读 · 分差怎样变成偏好 →](./reward.md)
