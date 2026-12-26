---
title: "附录 C · 参考实现"
description: "用三个 token 核对因果模型的 logits 与标签。"
pageClass: post-training-book
outline: 2
---

# 附录 C · 参考实现

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./derivations.md) · [下一篇](./glossary.md)

::: tip 本章学习目标
用三个 token 核对因果模型的 logits 与标签。
:::

<PostTrainingMap />

## 检查错一格的标签

输入依次为提示 P、回答 A、结束符 E。模型每个位置输出下一词分布。为了给 A 和 E 计分，你会读取哪两个位置？

在 P 所在位置读取 A 的对数概率，在 A 所在位置读取 E 的对数概率。先让预测和标签对齐，再应用与目标标签对应的回答掩码。用这条短序列查验向量化实现，比直接查看一整批张量容易。

## 对照原书

<PostTrainingReader :page="723" />

<details><summary>按小节跳读中文原书</summary>

- [C.1 逐词元的对数概率 · PDF 第 723 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=723)
- [C.2 组相对优势 · PDF 第 724 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=724)
- [C.3 策略优化损失 · PDF 第 725 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=725)
- [C.4 面向采样失配的截断重要性采样 · PDF 第 726 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=726)
- [C.5 直接偏好优化及其变体 · PDF 第 726 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=726)
- [C.6 多轮轨迹的损失掩码 · PDF 第 727 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=727)
- [C.7 一个最小但完整的训练步 · PDF 第 728 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=728)
- [C.8 一份诊断契约 · PDF 第 729 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=729)
- [C.9 可复现性检查清单 · PDF 第 729 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=729)

</details>

::: warning 常见误区
若框架内部已经移动过标签，外层再移一次会错过一个位置。
:::

## 本章结论

每个损失项都应能追溯到预测位置、目标 token 和有效标记。

## 检查理解

如果只统计正文 A，掩码保留哪个预测位置？

<details><summary>参考答案</summary>

保留 P 位置产生的分布，并选出其中 A 对应的那一项。

</details>

## 参考资料

[原书中文 PDF · 附录 C](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=723) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/appendix/appC_implementation.tex)

[继续阅读 · 读懂一条训练日志 →](./glossary.md)
