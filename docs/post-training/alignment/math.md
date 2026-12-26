---
title: "附录 A · 数学背景"
description: "计算 KL 散度的方向差异。"
pageClass: post-training-book
outline: 2
---

# 附录 A · 数学背景

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./frontiers.md) · [下一篇](./derivations.md)

::: tip 本章学习目标
计算 KL 散度的方向差异。
:::

<PostTrainingMap />

## 交换两个分布

在两个动作上，令策略概率为 0.8 和 0.2，参考概率各为 0.5。正向和反向计算时，哪一组概率出现在求和的权重位置？

以策略为权重，得到 $0.8 \log 1.6 + 0.2 \log 0.4$，约 0.193。交换顺序后得到 $0.5 \log 0.625 + 0.5 \log 2.5$，约 0.223。两次均使用自然对数。

## 对照原书

<PostTrainingReader :page="707" />

<details><summary>按小节跳读中文原书</summary>

- [A.1 分布之间的散度 · PDF 第 707 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=707)
- [A.2 集中不等式与样本量 · PDF 第 709 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=709)
- [A.3 凸分析与 Gibbs 变分原理 · PDF 第 709 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=709)
- [A.4 策略梯度与得分函数 · PDF 第 710 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=710)
- [A.5 指数族与 softmax 参数化 · PDF 第 711 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=711)
- [A.6 Bradley–Terry 与成对比较 · PDF 第 711 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=711)
- [A.7 序统计量与 best-of-n · PDF 第 712 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=712)
- [A.8 到哪里读更多 · PDF 第 713 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=713)

</details>

::: warning 常见误区
KL 有方向，写“两个模型的距离”容易丢失采样分布信息。
:::

## 本章结论

第一个分布决定了对哪些事件求期望。

## 检查理解

参考策略给某动作零概率，而新策略给正概率，会怎样？

<details><summary>参考答案</summary>

新策略相对参考策略的 KL 为正无穷。该动作的对数比没有有限值。

</details>

## 参考资料

[原书中文 PDF · 附录 A](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=707) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/appendix/appA_math.tex)

[继续阅读 · 把轨迹梯度拆开 →](./derivations.md)
