---
title: "第 3 章 · 监督微调"
description: "手算按 token 平均和按样本平均的差异。"
pageClass: post-training-book
outline: 2
---

# 第 3 章 · 监督微调

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./policy.md) · [下一篇](./data.md)

::: tip 本章学习目标
手算按 token 平均和按样本平均的差异。
:::

<PostTrainingMap />

## 长答案的一票有多重

同一批里有两个示范。短回答有 2 个受监督的 token，平均损失为 3。长回答有 8 个，平均损失为 1。你希望训练日志里的平均值是多少？

把所有有效位置放在一起，结果是 $(2 × 3 + 8 × 1)/10 = 1.4$。先给每条回答算均值再平均，结果是 $(3+1)/2 = 2$。读训练器实现时，先找忽略标签，再找除数。

## 对照原书

<PostTrainingReader :page="65" />

<details><summary>按小节跳读中文原书</summary>

- [3.1 目标函数 · PDF 第 65 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=65)
- [3.2 作为模仿学习的 SFT 及其局限 · PDF 第 67 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=67)
- [3.3 真正重要的损失构造细节 · PDF 第 69 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=69)
- [3.4 对话模板与训练/部署契约 · PDF 第 73 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=73)
- [3.5 超参数与调度，附带理由 · PDF 第 75 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=75)
- [3.6 灾难性遗忘与数据配比设计 · PDF 第 77 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=77)
- [3.7 参数高效微调 · PDF 第 78 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=78)
- [3.8 拒绝采样微调与专家迭代 · PDF 第 81 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=81)
- [3.9 长思维链 SFT · PDF 第 83 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=83)
- [本章小结 · PDF 第 85 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=85)

</details>

::: warning 常见误区
填充位置若进入分母，补齐到不同长度就会改变损失。
:::

## 本章结论

平均顺序决定每条示范对目标函数的权重。

## 检查理解

短回答后面再补 6 个被屏蔽的位置，两个结果怎么变？

<details><summary>参考答案</summary>

有效 token 的集合没有变化，结果仍为 1.4 和 2。

</details>

## 参考资料

[原书中文 PDF · 第 3 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=65) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch03_sft.tex)

[继续阅读 · 一道题的十种说法 →](./data.md)
