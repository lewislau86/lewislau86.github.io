---
title: "第 18 章：从 L1／L2 数据到预测任务"
description: "模型在什么时候看到了什么，又要预测哪个未来？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 18 章：从 L1／L2 数据到预测任务

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 快照、事件与字段语义的核对。
- 时间对齐、窗口和标签期限。
- 数据质量与训练边界。

**建议前置：** [第 4 章 · 怎样判断表征是否有用](./evaluating-representations.md)
:::

<RepresentationLearningMap active="market-data-and-targets" />

## 本章要回答的问题

模型在什么时候看到了什么，又要预测哪个未来？

本章属于**第四部分 · 时间序列与 L1／L2**。让盘口与订单流成为贯穿案例，围绕未来方向或收益预测建立严格的时间评估。

## 动手实验设计（待实现）

先用公开或合成样例构造窗口与标签，检查输入截止时刻和跨界样本。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
