---
title: "第 9 章：对比学习：什么应该靠近"
description: "正负样本的选择，怎样塑造模型认为的相似？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 9 章：对比学习：什么应该靠近

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 多视图、正负样本与温度。
- 增强方式和语义保持假设。
- 投影头、批次与负样本偏差。

**建议前置：** [第 4 章 · 怎样判断表征是否有用](./evaluating-representations.md)
:::

<RepresentationLearningMap active="contrastive-learning" />

## 本章要回答的问题

正负样本的选择，怎样塑造模型认为的相似？

本章属于**第二部分 · 学习表征的核心方法**。围绕重构、预测、一致性与压缩，把学习目标落实为可以比较的实验。

## 动手实验设计（待实现）

实现小型对比学习基线，固定批次后比较增强策略和温度。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
