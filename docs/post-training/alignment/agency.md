---
title: "第 16 章 · 从推理到智能体"
description: "把一次查单拆成动作、观察和结束条件。"
pageClass: post-training-book
outline: 2
---

# 第 16 章 · 从推理到智能体

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./beyond-verifiable.md) · [下一篇](./tool-use.md)

::: tip 本章学习目标
把一次查单拆成动作、观察和结束条件。
:::

<PostTrainingMap />

## 环境会回答什么

用户问订单是否已经退款。模型先选择查单，工具返回“已受理”。如果模型立刻回复“已到账”，错误出在把受理状态当成了资金状态。

在纸上分两列，左列写模型主动发出的查询和答复，右列写环境返回的观察。现在加一个动作，查询资金流水。它改变了下一步能看到的证据，也让任务多花一次调用。

## 对照原书

<PostTrainingReader :page="385" />

<details><summary>按小节跳读中文原书</summary>

- [16.1 究竟改变了什么 · PDF 第 385 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=385)
- [16.2 词元级 POMDP · PDF 第 388 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=388)
- [16.3 轮次级 MDP · PDF 第 391 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=391)
- [16.4 观测掩码 · PDF 第 396 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=396)
- [16.5 跨轮次的信用分配 · PDF 第 400 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=400)
- [16.6 时域是内生的 · PDF 第 402 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=402)
- [16.7 新的失效模式 · PDF 第 404 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=404)
- [16.8 关于时域的课程 · PDF 第 405 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=405)
- [16.9 一个最小的智能体式训练循环 · PDF 第 406 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=406)
- [16.10 第四部分路线图 · PDF 第 407 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=407)
- [本章小结 · PDF 第 408 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=408)

</details>

::: warning 常见误区
工具返回的文本进入上下文后，仍然来自环境。
:::

## 本章结论

智能体每次行动都可能改变下一步的信息和可用选择。

## 检查理解

资金接口暂不可用，什么样的结束条件更合适？

<details><summary>参考答案</summary>

说明已确认的受理状态和暂时无法确认的到账状态，避免循环调用或编造结果。

</details>

## 参考资料

[原书中文 PDF · 第 16 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=385) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch16_from_reasoning_to_agency.tex)

[继续阅读 · 谁写了这一段 token →](./tool-use.md)
