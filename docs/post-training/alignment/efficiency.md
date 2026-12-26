---
title: "第 23 章 · 效率与成本控制"
description: "比较固定预算下的成功数和单位成功成本。"
pageClass: post-training-book
outline: 2
---

# 第 23 章 · 效率与成本控制

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./mismatch.md) · [下一篇](./evaluation.md)

::: tip 本章学习目标
比较固定预算下的成功数和单位成功成本。
:::

<PostTrainingMap />

## 算到每个成功任务

方案甲每题花 2 个预算单位，成功率为 0.5。方案乙多采样一次，每题花 3 个单位，成功率为 0.6。预算是 60，选哪个可以完成更多题？

甲能尝试 30 题，期望完成 15 题。乙能尝试 20 题，期望完成 12 题。两者的预算除以期望成功数分别为 4 和 5。若目标是让某一道关键题尽量成功，选择可能改变。

## 对照原书

<PostTrainingReader :page="589" />

<details><summary>按小节跳读中文原书</summary>

- [23.1 钱花到哪里去了 · PDF 第 589 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=589)
- [23.2 采样效率：不生成没用的词元 · PDF 第 595 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=595)
- [23.3 前缀共享与缓存 · PDF 第 598 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=598)
- [23.4 参数高效的强化学习 · PDF 第 601 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=601)
- [23.5 量化的经济学 · PDF 第 604 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=604)
- [23.6 下一单位算力该花到哪里？ · PDF 第 607 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=607)
- [23.7 蒸馏通常比强化学习更便宜 · PDF 第 609 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=609)
- [23.8 诚实地度量效率 · PDF 第 610 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=610)
- [23.9 一份成本控制清单 · PDF 第 611 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=611)
- [本章小结 · PDF 第 612 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=612)

</details>

::: warning 常见误区
每秒生成更多 token 仍可能让解题成本增加。
:::

## 本章结论

先明确预算约束和优化目标，再比较吞吐与质量。

## 检查理解

乙要达到怎样的成功率才能在总成功数上追平？

<details><summary>参考答案</summary>

20 次尝试需要期望成功 15 次，因此成功率要达到 0.75。

</details>

## 参考资料

[原书中文 PDF · 第 23 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=589) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch23_efficiency.tex)

[继续阅读 · 看两列分数之外的变化 →](./evaluation.md)
