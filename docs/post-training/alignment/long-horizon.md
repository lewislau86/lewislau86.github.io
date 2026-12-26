---
title: "第 18 章 · 长时域智能体强化学习"
description: "从单步条件成功率估算长任务的完成率。"
pageClass: post-training-book
outline: 2
---

# 第 18 章 · 长时域智能体强化学习

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./tool-use.md) · [下一篇](./environments.md)

::: tip 本章学习目标
从单步条件成功率估算长任务的完成率。
:::

<PostTrainingMap />

## 十步都做对有多难

把一次报表任务拆成十个必须成功的步骤。假设此前都成功时，下一步成功的概率始终为 0.9。整条链能成功一半吗？

链式相乘得到 $0.9^{10}$，约为 0.349。若允许重试，状态里就要记录剩余次数和前次操作是否生效。训练样本也需要覆盖中间失败后恢复的路径。

## 对照原书

<PostTrainingReader :page="449" />

<details><summary>按小节跳读中文原书</summary>

- [18.1 四项约束的量化 · PDF 第 449 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=449)
- [18.2 一百轮次下的奖励稀疏 · PDF 第 450 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=450)
- [18.3 轮次级信用分配 · PDF 第 454 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=454)
- [18.4 上下文长度与历史管理 · PDF 第 458 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=458)
- [18.5 采样成本与掉队者问题 · PDF 第 462 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=462)
- [18.6 方差与稳定性 · PDF 第 466 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=466)
- [18.7 时域课程 · PDF 第 467 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=467)
- [18.8 已知的与未知的 · PDF 第 468 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=468)
- [本章小结 · PDF 第 469 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=469)

</details>

::: warning 常见误区
从所有步骤混合统计得到的平均成功率，不能直接代入这条连乘式。
:::

## 本章结论

长期任务的可靠性取决于各步条件成功率和失败后的恢复能力。

## 检查理解

可以无条件重试一次付款吗？

<details><summary>参考答案</summary>

不能。应先查询上次是否已生效，并用幂等机制避免重复执行。

</details>

## 参考资料

[原书中文 PDF · 第 18 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=449) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch18_long_horizon.tex)

[继续阅读 · 重放一次任务 →](./environments.md)
