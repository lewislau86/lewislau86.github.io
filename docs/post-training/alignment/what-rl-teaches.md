---
title: "第 14 章 · 强化学习究竟教会了什么？"
description: "用不同采样预算检查训练改变了什么。"
pageClass: post-training-book
outline: 2
---

# 第 14 章 · 强化学习究竟教会了什么？

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./credit.md) · [下一篇](./beyond-verifiable.md)

::: tip 本章学习目标
用不同采样预算检查训练改变了什么。
:::

<PostTrainingMap />

## 会做和常做之间

假设同一批题中，有一道题在训练前的 20 个候选里只出现一次正确解，训练后有 12 次。模型学会了一项全新的能力吗？

这道题已经观察到旧模型成功，因此最稳妥的说法是正确轨迹更常出现。再找训练前一直失败的题，扩大采样预算，核对去重后的解法，并检查题目是否进入训练集。

## 对照原书

<PostTrainingReader :page="329" />

<details><summary>按小节跳读中文原书</summary>

- [14.1 把问题说精确 · PDF 第 329 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=329)
- [14.2 悲观一方的论据 · PDF 第 332 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=332)
- [14.3 多样性与模式坍缩 · PDF 第 336 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=336)
- [14.4 乐观一方的论据 · PDF 第 338 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=338)
- [14.5 2026 年的调和 · PDF 第 339 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=339)
- [14.6 锐化何时有害：一个刻画 · PDF 第 342 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=342)
- [14.7 pass@k 应该成为目标函数吗？ · PDF 第 344 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=344)
- [14.8 强化学习与蒸馏之比较 · PDF 第 346 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=346)
- [14.9 该下什么结论，以及如何为你自己的模型测量它 · PDF 第 348 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=348)
- [14.10 开放问题 · PDF 第 350 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=350)
- [本章小结 · PDF 第 351 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=351)

</details>

::: warning 常见误区
有限次采样没有命中，仍可能是概率太低。
:::

## 本章结论

一次成功率与大预算覆盖率描述能力的不同侧面。

## 检查理解

为什么比较时还要固定最大输出长度？

<details><summary>参考答案</summary>

更长的推理预算本身可能提高成功率，会混入训练效果。

</details>

## 参考资料

[原书中文 PDF · 第 14 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=329) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch14_what_rl_teaches.tex)

[继续阅读 · 给开放题拆分评分标准 →](./beyond-verifiable.md)
