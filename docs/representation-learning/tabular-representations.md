---
title: "第 23 章：表格表征：从字段到特征空间"
description: "数值、类别与字段交互该怎样共同表示？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 23 章：表格表征：从字段到特征空间

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 类别嵌入与数值变换。
- 缺失值、字段交互与输入约定。
- 传统特征和学习表征的公平对照。

**建议前置：** [第 5 章 · 自编码器与重构表征](./autoencoders.md)、[第 4 章 · 怎样判断表征是否有用](./evaluating-representations.md)
:::

<RepresentationLearningMap active="tabular-representations" />

## 本章要回答的问题

数值、类别与字段交互该怎样共同表示？

本章属于**第五部分 · 其他数据类型的表征**。每种类型一章，建立概念、跑一个小实验，再了解进一步研究的入口。

## 动手实验设计（待实现）

在同一留出划分上比较人工编码和学习表征，并设置简单模型基线。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
