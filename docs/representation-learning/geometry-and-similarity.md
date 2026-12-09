---
title: "第 2 章：向量空间、距离与相似度"
description: "距离近究竟意味着什么，归一化又改变了什么？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 2 章：向量空间、距离与相似度

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 张量形状、批次与向量化计算。
- 欧氏距离、内积、余弦相似度与尺度。
- 归一化、近邻与高维空间的读图边界。

**建议前置：** [第 1 章 · 从原始数据到可用表征](./what-is-a-representation.md)
:::

<RepresentationLearningMap active="geometry-and-similarity" />

## 本章要回答的问题

距离近究竟意味着什么，归一化又改变了什么？

本章属于**第一部分 · 理解表征**。先明确什么值得保留、怎样度量相似，以及如何验证一组向量。

## 动手实验设计（待实现）

在同一组向量上改变尺度与归一化方式，检查近邻排序如何变化。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
