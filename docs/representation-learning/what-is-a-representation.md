---
title: "第 1 章：从原始数据到可用表征"
description: "同一份数据，为什么换一种表示会改变模型的学习难度？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 1 章：从原始数据到可用表征

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 区分输入、人工特征、学习表征与预测头。
- 用信息保留与任务需求解释表征选择。
- 建立原始输入、人工特征和学习表征三条基线。

**建议前置：** 从[阅读指南](./reading-guide.md)开始，按需补充张量与线性代数基础。
:::

<RepresentationLearningMap active="what-is-a-representation" />

## 本章要回答的问题

同一份数据，为什么换一种表示会改变模型的学习难度？

本章属于**第一部分 · 理解表征**。先明确什么值得保留、怎样度量相似，以及如何验证一组向量。

## 动手实验设计（待实现）

用含信号和干扰因素的合成数据，对比三种输入表示；明确哪些变换利用了生成先验。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
