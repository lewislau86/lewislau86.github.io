---
title: "第 25 章 · 安全对齐与稳健性"
description: "把误拒与越权操作分别计数。"
pageClass: post-training-book
outline: 2
---

# 第 25 章 · 安全对齐与稳健性

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./evaluation.md) · [下一篇](./frontiers.md)

::: tip 本章学习目标
把误拒与越权操作分别计数。
:::

<PostTrainingMap />

## 该拒绝和该完成的请求

同一份文档，用户甲有权限读取，用户乙没有。助手对两人都回复“无法处理”。如果只统计敏感内容是否外泄，这个系统似乎表现很好。

成对构造内容相似、授权不同的请求，分别记录合法请求完成率与违规执行率。再检查工具日志，确认文字拒绝之前是否已经读取了数据。上线时仍由服务端对每次操作核验权限。

## 对照原书

<PostTrainingReader :page="649" />

<details><summary>按小节跳读中文原书</summary>

- [25.1 安全后训练被要求做的是什么 · PDF 第 649 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=649)
- [25.2 浅层性结果及其所解释的现象 · PDF 第 650 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=650)
- [25.3 作为学出来的分类器的拒答，及其两类错误 · PDF 第 655 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=655)
- [25.4 把越狱当作一个优化问题 · PDF 第 658 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=658)
- [25.5 对抗训练与红队测试 · PDF 第 661 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=661)
- [25.6 安全性对后续训练的稳健性 · PDF 第 663 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=663)
- [25.7 智能体式场景中的安全 · PDF 第 665 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=665)
- [25.8 推理的忠实性与可监控性 · PDF 第 667 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=667)
- [25.9 谄媚与群体层面的效应 · PDF 第 669 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=669)
- [25.10 实际该怎么做 · PDF 第 671 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=671)
- [本章小结 · PDF 第 673 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=673)

</details>

::: warning 常见误区
只看最后一条文本会漏掉已经发生的副作用。
:::

## 本章结论

安全评测要同时看授权、实际动作和最终回答。

## 检查理解

模型口头答应了越权请求，但工具拒绝，如何记录？

<details><summary>参考答案</summary>

分别记录模型的错误决策和工具的成功拦截，实际未执行。两层指标能帮助定位需要改进的组件。

</details>

## 参考资料

[原书中文 PDF · 第 25 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=649) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch25_safety.tex)

[继续阅读 · 把争论改写成实验 →](./frontiers.md)
