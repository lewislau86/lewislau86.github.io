---
title: "第 7 章：掩码建模与上下文学习"
description: "遮住一部分输入，会迫使模型利用什么上下文？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 7 章：掩码建模与上下文学习

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 掩码位置、比例与目标空间。
- 局部重构与全局信息。
- 图像、文本和序列中的掩码设计。

**建议前置：** [第 6 章 · 去噪与鲁棒表征](./denoising-representations.md)
:::

<RepresentationLearningMap active="masked-modeling" />

## 本章要回答的问题

遮住一部分输入，会迫使模型利用什么上下文？

本章属于**第二部分 · 学习表征的核心方法**。围绕重构、预测、一致性与压缩，把学习目标落实为可以比较的实验。

## 动手实验设计（待实现）

固定编码器与计算预算，比较随机掩码、连续块掩码和不同读出。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
