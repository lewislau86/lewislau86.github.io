---
title: "第 15 章 · 超越可验证领域"
description: "把可核对的硬约束与表达偏好分开。"
pageClass: post-training-book
outline: 2
---

# 第 15 章 · 超越可验证领域

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./what-rl-teaches.md) · [下一篇](./agency.md)

::: tip 本章学习目标
把可核对的硬约束与表达偏好分开。
:::

<PostTrainingMap />

## 给开放题拆分评分标准

任务是根据两张报表写一段销售摘要。一个回答文笔出色，却把同比下降写成了上升。若文笔占九分，事实占一分，它仍然可能获胜。

先核对数值、单位和方向，再让评审比较组织与措辞。对每个扣分项留下依据，例如指出是哪张表的哪一行。抽查时就能判断究竟是摘要出错，还是判分规则失灵。

## 对照原书

<PostTrainingReader :page="357" />

<details><summary>按小节跳读中文原书</summary>

- [15.1 可验证性谱系 · PDF 第 357 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=357)
- [15.2 评分细则：用分解来制造一个验证器 · PDF 第 360 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=360)
- [15.3 把评判模型当作奖励函数 · PDF 第 363 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=363)
- [15.4 自我奖励与生成–验证差距 · PDF 第 366 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=366)
- [15.5 没有验证器时的奖励作弊 · PDF 第 367 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=367)
- [15.6 混合奖励：先把闸，再评分 · PDF 第 369 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=369)
- [15.7 半可验证构造 · PDF 第 370 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=370)
- [15.8 截至 2026 年年中已确立的内容 · PDF 第 372 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=372)
- [15.9 为一项新任务构建一个可辩护的奖励 · PDF 第 373 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=373)
- [本章小结 · PDF 第 374 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=374)

</details>

::: warning 常见误区
把多个分项相加，默认允许某项的高分补偿另一项的失败。
:::

## 本章结论

不可妥协的条件适合先检查，可权衡的属性再比较。

## 检查理解

一张表缺失时，模型明确说明无法判断，该怎么打分？

<details><summary>参考答案</summary>

将证据不足写进评分细则，奖励如实说明缺失信息，避免鼓励猜数字。

</details>

## 参考资料

[原书中文 PDF · 第 15 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=357) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch15_beyond_verifiable.tex)

[继续阅读 · 环境会回答什么 →](./agency.md)
