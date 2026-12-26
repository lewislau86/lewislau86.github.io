---
title: "第 26 章 · 开放问题与前沿"
description: "将一句能力主张变成可以被反驳的预测。"
pageClass: post-training-book
outline: 2
---

# 第 26 章 · 开放问题与前沿

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./safety.md) · [下一篇](./math.md)

::: tip 本章学习目标
将一句能力主张变成可以被反驳的预测。
:::

<PostTrainingMap />

## 把争论改写成实验

有人说，强化学习只让模型更常抽到它本来就会的答案。你打算怎样找出能区分“更常抽到”和“出现新解法”的证据？

预先定义什么算不同解法，固定训练与评测题的隔离方式。对前后模型分配相同的多档生成预算，记录每题的首次成功位置、不同解法和验证结果。再对旧模型难题追加探索，单独报告这部分成本。

## 对照原书

<PostTrainingReader :page="679" />

<details><summary>按小节跳读中文原书</summary>

- [26.1 本书确立了什么 · PDF 第 679 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=679)
- [26.2 激发问题仍然开放，但如今被提得更好了 · PDF 第 680 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=680)
- [26.3 不是代理的目标函数 · PDF 第 681 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=681)
- [26.4 信用分配在长时域上仍未解决 · PDF 第 683 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=683)
- [26.5 环境是瓶颈，而这是一个内核为研究问题的工程瓶颈 · PDF 第 685 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=685)
- [26.6 数值，以及我们实际在优化的那个目标 · PDF 第 686 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=686)
- [26.7 我们测不出自己在做什么 · PDF 第 688 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=688)
- [26.8 值得关注的几条汇合 · PDF 第 690 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=690)
- [26.9 本书未能妥善处理的问题 · PDF 第 692 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=692)
- [26.10 一段收尾的论证 · PDF 第 693 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=693)
- [本章小结 · PDF 第 695 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=695)

</details>

::: warning 常见误区
比较两个榜单数字很难区分训练、工具和采样预算带来的变化。
:::

## 本章结论

好问题要给出相互竞争的解释，以及能削弱各自解释的观测。

## 检查理解

增大旧模型预算后找到了相同解法，原先的判断怎样调整？

<details><summary>参考答案</summary>

这削弱了该题必须靠训练获得新解法的说法，仍可能支持训练提高了采样效率。

</details>

## 参考资料

[原书中文 PDF · 第 26 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=679) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch26_frontiers.tex)

[继续阅读 · 交换两个分布 →](./math.md)
