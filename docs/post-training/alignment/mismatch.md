---
title: "第 22 章 · 采样与训练的失配"
description: "用实际采样概率核对训练端计算的概率比。"
pageClass: post-training-book
outline: 2
---

# 第 22 章 · 采样与训练的失配

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./systems.md) · [下一篇](./efficiency.md)

::: tip 本章学习目标
用实际采样概率核对训练端计算的概率比。
:::

<PostTrainingMap />

## 同一权重为何算出不同概率

推理端开启截断采样，只保留概率为 0.6 和 0.2 的两个词，其他词合计 0.2。第一个词实际被抽到的概率是多少？

候选集重新归一化后，第一个词概率为 0.75。若训练端仍用完整词表的 0.6，目标与行为概率之比是 0.8。即使权重没有变化，两个概率也已经不同。还应记录温度、精度和策略版本。

## 对照原书

<PostTrainingReader :page="561" />

<details><summary>按小节跳读中文原书</summary>

- [22.1 是四个策略，不是三个 · PDF 第 561 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=561)
- [22.2 测量它 · PDF 第 563 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=563)
- [22.3 被腐蚀的比值为什么会毁掉训练 · PDF 第 567 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=567)
- [22.4 修正一：截尾重要性采样 · PDF 第 569 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=569)
- [22.5 修正二：修好数值 · PDF 第 572 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=572)
- [22.6 修正三：结构性回避 · PDF 第 574 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=574)
- [22.7 温度与采样失配 · PDF 第 575 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=575)
- [22.8 陈旧度：另一种离策略性 · PDF 第 578 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=578)
- [22.9 优化了错误的策略 · PDF 第 579 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=579)
- [22.10 一份清单 · PDF 第 580 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=580)
- [本章小结 · PDF 第 582 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=582)

</details>

::: warning 常见误区
完全截掉的词在采样分布下概率为零，简单加权无法补回缺失的样本。
:::

## 本章结论

比较概率前要写清每个概率由哪条生成路径计算。

## 检查理解

关闭截断且其余条件完全相同，更新前比值应接近多少？

<details><summary>参考答案</summary>

相同分布下比值为 1。若仍明显偏离，继续查分词、前缀、权重同步与数值精度。

</details>

## 参考资料

[原书中文 PDF · 第 22 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=561) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch22_rollout_mismatch.tex)

[继续阅读 · 算到每个成功任务 →](./efficiency.md)
