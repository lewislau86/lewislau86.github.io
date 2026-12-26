---
title: "附录 D · 术语表"
description: "区分 rollout、reward、return 与 advantage。"
pageClass: post-training-book
outline: 2
---

# 附录 D · 术语表

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./implementation.md) · [下一篇](../index.md)

::: tip 本章学习目标
区分 rollout、reward、return 与 advantage。
:::

<PostTrainingMap />

## 读懂一条训练日志

日志里写着一次调用花费 1 分，最终任务完成得到 5 分。把动作、观察和评分按时间排好，就得到一条可以检查的 rollout。

若第一步即时奖励是 −1，第二步是 5，不折扣时从第一步看的回报为 4。假设起点价值估计是 3，以这条轨迹的回报减基线，得到优势估计 1。读同名字段时还应检查它是在更新前还是更新后计算的。

## 对照原书

<PostTrainingReader :page="731" />

<details><summary>按小节跳读中文原书</summary>

- [A · PDF 第 731 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=731)
- [B · PDF 第 732 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=732)
- [C · PDF 第 732 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=732)
- [D · PDF 第 732 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=732)
- [E · PDF 第 733 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=733)
- [G · PDF 第 733 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=733)
- [I · PDF 第 734 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=734)
- [K · PDF 第 734 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=734)
- [L · PDF 第 734 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=734)
- [N · PDF 第 734 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=734)
- [O · PDF 第 735 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=735)
- [P · PDF 第 735 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=735)
- [R · PDF 第 735 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=735)
- [S · PDF 第 736 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=736)
- [V · PDF 第 736 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=736)

</details>

::: warning 常见误区
把最后一步的奖励填到所有位置，会丢失前面的行动成本。
:::

## 本章结论

先给每个术语标上时间、范围和单位，再比较不同实现。

## 检查理解

若折扣因子改成 0.8，第一步回报是多少？

<details><summary>参考答案</summary>

即时成本照算，下一步奖励乘以 0.8，所以回报为 −1 + 0.8 × 5 = 3。

</details>

## 参考资料

[原书中文 PDF · 附录 D](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=731) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/appendix/appD_glossary.tex)

[继续阅读 · 返回后训练专栏 →](../index.md)
