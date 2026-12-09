---
title: "第 22 章：视觉表征：从像素到语义"
description: "整图向量与局部特征，分别适合什么问题？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 22 章：视觉表征：从像素到语义

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 视觉编码器与预训练特征。
- 全局池化和局部 patch 表征。
- 图像检索与局部任务评估。

**建议前置：** [第 4 章 · 怎样判断表征是否有用](./evaluating-representations.md)
:::

<RepresentationLearningMap active="visual-representations" />

## 本章要回答的问题

整图向量与局部特征，分别适合什么问题？

本章属于**第五部分 · 其他数据类型的表征**。每种类型一章，建立概念、跑一个小实验，再了解进一步研究的入口。

## 动手实验设计（待实现）

提取预训练图像向量做相似检索，并比较整图与局部特征的读出。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
