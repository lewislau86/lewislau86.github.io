---
title: "第 17 章 · 工具集成的强化学习"
description: "为交错的工具轨迹标出策略损失范围。"
pageClass: post-training-book
outline: 2
---

# 第 17 章 · 工具集成的强化学习

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./agency.md) · [下一篇](./long-horizon.md)

::: tip 本章学习目标
为交错的工具轨迹标出策略损失范围。
:::

<PostTrainingMap />

## 谁写了这一段 token

一段对话包含用户提问、助手发出的工具参数、工具返回的一张长表、助手给出的最终数字。假设训练目标只覆盖策略的动作，哪两段要算损失？

助手生成的参数与最终回答都要参与。长表应作为后续计算的条件保留，计算策略损失时则屏蔽对应位置。做一次小检查，把表格复制一遍，数一数受监督的 token 是否随之增加。

## 对照原书

<PostTrainingReader :page="417" />

<details><summary>按小节跳读中文原书</summary>

- [17.1 工具为何改变能力边界 · PDF 第 417 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=417)
- [17.2 交错模式及其变体 · PDF 第 419 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=419)
- [17.3 检索与搜索智能体 · PDF 第 422 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=422)
- [17.4 代码与计算类工具 · PDF 第 424 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=424)
- [17.5 工具使用的奖励设计 · PDF 第 426 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=426)
- [17.6 要调用多少次工具？ · PDF 第 428 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=428)
- [17.7 深度研究智能体 · PDF 第 431 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=431)
- [17.8 把环境观测当作稠密监督 · PDF 第 433 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=433)
- [17.9 一套工具强化学习技术栈必须提供什么 · PDF 第 435 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=435)
- [17.10 哪些是真正已知的 · PDF 第 437 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=437)
- [本章小结 · PDF 第 438 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=438)

</details>

::: warning 常见误区
删掉工具观察会让最终答案失去依据。
:::

## 本章结论

保留什么上下文和训练哪些位置是两个独立决定。

## 检查理解

工具返回一千个 token，助手只生成十个，按有效动作平均时分母是什么？

<details><summary>参考答案</summary>

按题设是十个。若另计助手生成的结束符，应将它一并计入有效动作。

</details>

## 参考资料

[原书中文 PDF · 第 17 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=417) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch17_tool_integrated_rl.tex)

[继续阅读 · 十步都做对有多难 →](./long-horizon.md)
