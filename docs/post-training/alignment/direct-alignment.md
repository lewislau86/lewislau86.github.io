---
title: "第 8 章 · 直接对齐算法"
description: "手算 DPO 的相对间隔，解释训练曲线。"
pageClass: post-training-book
outline: 2
---

# 第 8 章 · 直接对齐算法

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./rlhf-practice.md) · [下一篇](./online-alignment.md)

::: tip 本章学习目标
手算 DPO 的相对间隔，解释训练曲线。
:::

<PostTrainingMap />

## 两条回答都降了概率

参考模型给优选和次选回答的概率分别为 0.4 与 0.2。更新后变成 0.3 与 0.1。先猜一猜，偏好损失会上升还是下降？

优选与次选之比从 2 变成 3。扣除参考模型的对数比，得到 $\log 3 - \log 2 = \log(1.5)$。对固定正系数，间隔变大，单对损失下降。与此同时，另一些回答获得了空出来的概率。

## 对照原书

<PostTrainingReader :page="191" />

<details><summary>按小节跳读中文原书</summary>

- [8.1 不用强化学习，从奖励直达策略 · PDF 第 191 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=191)
- [8.2 DPO 是什么，不是什么 · PDF 第 194 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=194)
- [8.3 设计空间：一个框架，五十种算法 · PDF 第 196 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=196)
- [8.4 按病理编排的目录 · PDF 第 198 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=198)
- [8.5 似然位移 · PDF 第 201 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=201)
- [8.6 长度 · PDF 第 203 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=203)
- [8.7 覆盖性、过度优化与 chiPO · PDF 第 206 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=206)
- [8.8 粒度：在样本对之下与之上 · PDF 第 207 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=207)
- [8.9 参考策略 · PDF 第 208 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=208)
- [8.10 直接对齐与策略优化之比较 · PDF 第 209 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=209)
- [8.11 一份可用的配方 · PDF 第 210 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=210)
- [8.12 2026 年直接对齐所处的位置 · PDF 第 211 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=211)
- [本章小结 · PDF 第 212 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=212)

</details>

::: warning 常见误区
只看损失下降，很难发现优选回答的绝对概率也下降了。
:::

## 本章结论

偏好间隔、优选似然和实际采样质量值得分别记录。

## 检查理解

如果两条回答都按相同比例缩小呢？

<details><summary>参考答案</summary>

比值不变，间隔不变，这一对的损失也不变。

</details>

## 参考资料

[原书中文 PDF · 第 8 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=191) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch08_direct_alignment.tex)

[继续阅读 · 让新错误进入下一轮 →](./online-alignment.md)
