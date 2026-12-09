---
title: "第 15 章：句向量与语义对比学习"
description: "怎样让整句话的向量适合语义比较？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 15 章：句向量与语义对比学习

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 双编码器与句子级训练信号。
- 正负句对、难负例和伪负例。
- 从语言模型到句子表征的适配。

**建议前置：** [第 14 章 · 大模型内部的上下文表征](./contextual-representations.md)、[第 9 章 · 对比学习：什么应该靠近](./contrastive-learning.md)
:::

<RepresentationLearningMap active="sentence-embeddings" />

## 本章要回答的问题

怎样让整句话的向量适合语义比较？

本章属于**第三部分 · 语言与大模型语义表征**。从 token 向量进入上下文、句向量与领域适配，最后用语义检索检验。

## 动手实验设计（待实现）

固定评估集合，比较基础模型池化与句子级训练，并记录训练数据来源。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
