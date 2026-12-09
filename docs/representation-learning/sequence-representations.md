---
title: "第 20 章：序列编码与自监督预训练"
description: "能否从大量无标签行情中学到预测所需的状态？"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

<!-- generated:representation-learning-plan -->

# 第 20 章：序列编码与自监督预训练

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
- 卷积、循环与注意力编码器的统一输入输出。
- 序列池化与局部事件保留。
- 掩码、预测与对比目标的时间语义。

**建议前置：** [第 19 章 · 盘口、订单流与人工表征](./order-book-features.md)、[第 8 章 · 预测式表征与潜在空间](./predictive-learning.md)、[第 9 章 · 对比学习：什么应该靠近](./contrastive-learning.md)
:::

<RepresentationLearningMap active="sequence-representations" />

## 本章要回答的问题

能否从大量无标签行情中学到预测所需的状态？

本章属于**第四部分 · 时间序列与 L1／L2**。让盘口与订单流成为贯穿案例，围绕未来方向或收益预测建立严格的时间评估。

## 动手实验设计（待实现）

固定计算预算和评估窗口，比较从头训练、冻结预训练编码器与微调。

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
