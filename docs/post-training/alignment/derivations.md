---
title: "附录 B · 扩展推导"
description: "从两次选择推到逐 token 对数梯度。"
pageClass: post-training-book
outline: 2
---

# 附录 B · 扩展推导

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./math.md) · [下一篇](./implementation.md)

::: tip 本章学习目标
从两次选择推到逐 token 对数梯度。
:::

<PostTrainingMap />

## 把轨迹梯度拆开

一条轨迹的概率写作 $p_1 p_2$，第二步的条件已经包含第一步的选择。直接对乘积求导会得到两项。

先取对数，得到 $\log p_1 + \log p_2$。再对共享参数求导，梯度就是两项对数梯度相加。这个次序能帮助你读懂为什么同一个最终回报会乘在多个动作的梯度上。

## 对照原书

<PostTrainingReader :page="715" />

<details><summary>按小节跳读中文原书</summary>

- [B.1 逐词元的策略梯度 · PDF 第 715 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=715)
- [B.2 广义优势估计 · PDF 第 716 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=716)
- [B.3 从信赖域到截断 · PDF 第 717 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=717)
- [B.4 从留一法 REINFORCE 导出 GRPO · PDF 第 718 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=718)
- [B.5 截断重要性采样：偏差与方差 · PDF 第 718 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=718)
- [B.6 DPO 梯度及其两个结构性性质 · PDF 第 719 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=719)
- [B.7 为什么 chi-squared 正则化能控制可集中性 · PDF 第 720 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=720)
- [B.8 best-of-n 的 KL 代价 · PDF 第 720 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=720)
- [B.9 带逐轮成本的最优停止 · PDF 第 721 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=721)

</details>

::: warning 常见误区
对数把乘积拆开，条件依赖仍保留在每一项里。
:::

## 本章结论

逐步累积对数概率，给出了计算整条轨迹梯度的办法。

## 检查理解

其中一个观察来自与参数无关的环境，要对它求策略梯度吗？

<details><summary>参考答案</summary>

该环境转移项对策略参数的直接导数为零。观察本身仍影响下一步动作的条件分布。

</details>

## 参考资料

[原书中文 PDF · 附录 B](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=715) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/appendix/appB_derivations.tex)

[继续阅读 · 检查错一格的标签 →](./implementation.md)
