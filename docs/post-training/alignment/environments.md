---
title: "第 19 章 · 环境、沙箱与任务供给"
description: "检查训练环境的初始化、隔离与判分。"
pageClass: post-training-book
outline: 2
---

# 第 19 章 · 环境、沙箱与任务供给

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./long-horizon.md) · [下一篇](./self-play.md)

::: tip 本章学习目标
检查训练环境的初始化、隔离与判分。
:::

<PostTrainingMap />

## 重放一次任务

测试要求把一张工单从待处理改成已关闭。第一轮模型完成了操作。第二轮模型什么都没做，也被判成功。

先检查初始快照，再比对两轮各自的事件日志。每轮从独立副本开始，评分时检查目标状态是否变化，是否误改了别的工单。给验证器喂一条空轨迹，能很快发现这一类环境残留。

## 对照原书

<PostTrainingReader :page="477" />

<details><summary>按小节跳读中文原书</summary>

- [19.1 环境是奖励函数的一部分 · PDF 第 477 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=477)
- [19.2 环境类别剖析 · PDF 第 479 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=479)
- [19.3 隔离，以及沙箱池的算术 · PDF 第 480 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=480)
- [19.4 确定性，以及非确定性让组相对估计量付出的代价 · PDF 第 484 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=484)
- [19.5 环境内部的验证 · PDF 第 487 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=487)
- [19.6 习得环境与世界模型 · PDF 第 488 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=488)
- [19.7 任务供给才是真正的瓶颈 · PDF 第 490 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=490)
- [19.8 环境集群、枢纽，以及标准化能买到什么 · PDF 第 493 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=493)
- [19.9 在训练之前先验证一个新环境 · PDF 第 494 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=494)
- [本章小结 · PDF 第 496 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=496)

</details>

::: warning 常见误区
只核对结束状态可能把上一轮留下的结果记给下一轮。
:::

## 本章结论

可重复的环境需要明确起点、允许的操作和独立验证。

## 检查理解

怎样避免两个并发样本互相污染？

<details><summary>参考答案</summary>

为每个样本分配独立状态副本或命名空间，结束后核对并清理各自写入的记录。

</details>

## 参考资料

[原书中文 PDF · 第 19 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=477) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch19_environments.tex)

[继续阅读 · 对手也在变化 →](./self-play.md)
