---
title: "第 5 章 · 偏好建模与奖励模型"
description: "把一组奖励分差换算成成对偏好概率。"
pageClass: post-training-book
outline: 2
---

# 第 5 章 · 偏好建模与奖励模型

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./data.md) · [下一篇](./policy-gradient.md)

::: tip 本章学习目标
把一组奖励分差换算成成对偏好概率。
:::

<PostTrainingMap />

## 分差怎样变成偏好

评审在查询 A 和 B 之间做选择。一个奖励模型给 A 打 3 分，给 B 打 2 分。你能据此说 A 有多大概率在数据库里执行成功吗？

在 Bradley–Terry 模型下，A 胜过 B 的概率是 $1/(1+e^{-1})$，约为 0.731。把两分都减去 3，偏好概率不变。若要预测执行是否成功，还要收集这项结果的标签并检查校准。

## 对照原书

<PostTrainingReader :page="119" />

<details><summary>按小节跳读中文原书</summary>

- [5.1 奖励模型是用来做什么的 · PDF 第 119 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=119)
- [5.2 Bradley–Terry 模型及其亲属 · PDF 第 120 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=120)
- [5.3 架构与训练 · PDF 第 124 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=124)
- [5.4 准确率上限与校准 · PDF 第 127 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=127)
- [5.5 系统性偏差 · PDF 第 130 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=130)
- [5.6 生成式奖励模型与 LLM-as-judge · PDF 第 133 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=133)
- [5.7 过程奖励模型与结果奖励模型 · PDF 第 136 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=136)
- [5.8 奖励作弊与过度优化 · PDF 第 136 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=136)
- [5.9 在不断变化的流水线中维护奖励模型 · PDF 第 140 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=140)
- [5.10 何时不需要奖励模型 · PDF 第 141 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=141)
- [本章小结 · PDF 第 142 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=142)

</details>

::: warning 常见误区
比较胜率取决于对手。换一个 B，数字就会改变。
:::

## 本章结论

奖励差衡量相对偏好，解释它时需要指定比较对象。

## 检查理解

若两个分数相等，预测胜率是多少？

<details><summary>参考答案</summary>

分差为零，指数项为 1，胜率为一半。

</details>

## 参考资料

[原书中文 PDF · 第 5 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=119) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch05_reward_models.tex)

[继续阅读 · 给动作一个比较基准 →](./policy-gradient.md)
