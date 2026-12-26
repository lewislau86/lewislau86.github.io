---
title: "2.2 · 监督微调实践"
description: "跟着训练单元检查聊天模板、数据集和模型切换的位置。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 caeb066fb13ff059e2572c7d067be532d47d3441 -->

# 2.2 · 监督微调实践

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./sft.md) · [下一篇](./dpo.md)

::: tip 本章学习目标
跟着训练单元检查聊天模板、数据集和模型切换的位置。
:::

<PostTrainingMap />

::: info 配套实验
[预览 SFT Notebook](../notebooks/sft.md) · [下载本节学习包](/post-training/labs/sft.zip) · [英文版 Notebook](../notebooks/sft-english.md)

原课示例依赖特定模型和数据。本站保留原课代码供阅读，未重跑训练。
:::

## 先看两次模型切换

打开[中文实验](../notebooks/sft.md)，先别运行训练。找到加载基础模型的单元，记下测试问题。接着找第二次加载模型的位置。这里换上已完成微调的权重，便于观察同一问题在微调前后得到的回答。

## 再跟一次小模型训练

继续向下读，找到 SmolLM2 和 `banghua/DL-SFT-Dataset`。取一条对话，分别圈出用户输入、助手回答和结束标记。将它与训练器实际收到的字符串对照，观察聊天模板怎样把角色边界写进文本。

在最后一个测试单元里核对传给生成函数的模型。把提示原样保留，再补一句训练时没有出现过的请求。比较两次回复时，分别记录“有没有按要求作答”和“内容是否正确”。

[逐格阅读完整实验 →](../notebooks/sft.md)

::: warning 常见误区
加载另一个已微调的模型会同时改变权重来源。
:::

## 本章结论

先固定提示和解码设置，再看同一模型微调前后的输出。

## 检查理解

训练集里每条回答都以相同的问候开头，会发生什么？

<details><summary>参考答案</summary>

问候本身也会得到监督。可以留出明确要求只返回数字的请求，检查模型是否仍然添加问候。

</details>

## 参考资料

[大语言模型后训练 · Datawhale · 本节原稿](https://github.com/datawhalechina/post-training-of-llms/blob/caeb066fb13ff059e2572c7d067be532d47d3441/docs/chapter2/chapter2_2/SFT_in_practice.ipynb)



[继续阅读 · 直接偏好优化基础理论 →](./dpo.md)
