---
title: "第 9 章 · 在线、迭代与博弈论式对齐"
description: "设计一次采样、标注与再训练的循环。"
pageClass: post-training-book
outline: 2
---

# 第 9 章 · 在线、迭代与博弈论式对齐

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./direct-alignment.md) · [下一篇](./test-time.md)

::: tip 本章学习目标
设计一次采样、标注与再训练的循环。
:::

<PostTrainingMap />

## 让新错误进入下一轮

第一轮标注主要淘汰了语法错误。再拿这批候选做十轮训练，模型仍很少看到两条语法都合法、只有一条正确去重的情况。

从新策略重新采样，让评审判断更接近的候选。保留一部分旧题用于检查退化，把真正的验证题隔离在循环之外。读到博弈部分时，留意不同偏好人群可能让成对胜负形成环。

## 对照原书

<PostTrainingReader :page="219" />

<details><summary>按小节跳读中文原书</summary>

- [9.1 为什么采样分布至关重要 · PDF 第 219 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=219)
- [9.2 迭代式直接对齐 · PDF 第 221 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=221)
- [9.3 无标签学习 · PDF 第 222 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=222)
- [9.4 探索：把启发式做法变成算法 · PDF 第 224 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=224)
- [9.5 抛弃 Bradley–Terry：把对齐当作博弈 · PDF 第 224 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=224)
- [9.6 迭代之后会出什么问题 · PDF 第 228 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=228)
- [9.7 一份可用的迭代配方 · PDF 第 229 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=229)
- [9.8 哪些结论真正站得住 · PDF 第 230 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=230)
- [本章小结 · PDF 第 231 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=231)

</details>

::: warning 常见误区
更新题库的同时更换评审标准，会让两轮胜率难以直接比较。
:::

## 本章结论

迭代改变了比较对象，也改变了下一轮能获得的反馈。

## 检查理解

A 胜 B、B 胜 C、C 胜 A，单一标量能严格满足三条排序吗？

<details><summary>参考答案</summary>

不能。前两条严格大小关系会推出 A 胜 C，与第三条冲突。

</details>

## 参考资料

[原书中文 PDF · 第 9 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=219) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch09_online_game_theoretic.tex)

[继续阅读 · 多试一次值多少 →](./test-time.md)
