---
title: "第 7 章 · RLHF 的工程实践"
description: "按输入输出区分策略、价值、奖励和参考模型。"
pageClass: post-training-book
outline: 2
---

# 第 7 章 · RLHF 的工程实践

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./policy-gradient.md) · [下一篇](./direct-alignment.md)

::: tip 本章学习目标
按输入输出区分策略、价值、奖励和参考模型。
:::

<PostTrainingMap />

## 一次更新需要几份模型

记录一条回答的生成过程。生成器留下每一步实际采样的对数概率，评分器给最终答案打分。现在训练器还想知道，走到一半时本来能拿多少分。

价值模型根据前缀估计未来回报。参考模型给出固定参照，帮助监控行为偏移。更新中的策略还要重新计算当前概率，才能跟当时的采样记录比较。把这几列加在同一条轨迹上，就能追溯一个异常比值。

## 对照原书

<PostTrainingReader :page="163" />

<details><summary>按小节跳读中文原书</summary>

- [7.1 标准流水线及其代价 · PDF 第 163 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=163)
- [7.2 KL 放进奖励，还是放进损失 · PDF 第 165 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=165)
- [7.3 奖励的后处理 · PDF 第 169 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=169)
- [7.4 优势与回报的处理 · PDF 第 172 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=172)
- [7.5 关于实现细节的那批文献 · PDF 第 174 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=174)
- [7.6 诊断，以及一次健康的训练长什么样 · PDF 第 174 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=174)
- [7.7 真正要紧的超参数 · PDF 第 179 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=179)
- [7.8 迭代式与在线 RLHF · PDF 第 181 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=181)
- [7.9 取代它的是什么，以及它还有什么用 · PDF 第 183 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=183)
- [本章小结 · PDF 第 184 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=184)

</details>

::: warning 常见误区
模型角色的数量与显存中独立权重副本的数量可以不同。
:::

## 本章结论

先弄清每一列对应的分布和时间，再考虑共享、缓存与部署。

## 检查理解

参考模型的概率能代替旧采样概率吗？

<details><summary>参考答案</summary>

只有两者确实来自相同分布时才行。策略更新后，固定参考通常已经和采样策略不同。

</details>

## 参考资料

[原书中文 PDF · 第 7 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=163) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch07_rlhf_practice.tex)

[继续阅读 · 两条回答都降了概率 →](./direct-alignment.md)
