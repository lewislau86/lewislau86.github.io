---
title: "第 21 章 · 大规模后训练的系统"
description: "为同步训练的一步绘制时间顺序。"
pageClass: post-training-book
outline: 2
---

# 第 21 章 · 大规模后训练的系统

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./self-play.md) · [下一篇](./mismatch.md)

::: tip 本章学习目标
为同步训练的一步绘制时间顺序。
:::

<PostTrainingMap />

## 最慢的那条回答

四个采样工作进程同时开始，分别在第 2、3、4、9 秒交回结果。训练需要整批到齐，更新再用 3 秒。忽略通信，这一步要等多久？

最后一个样本在第 9 秒到达，完成更新时已经过了 12 秒。采样阶段四个进程合计可用 36 个进程秒，实际工作 18 个。读到异步方案时，注意释放等待时间后会引入旧策略样本。

## 对照原书

<PostTrainingReader :page="529" />

<details><summary>按小节跳读中文原书</summary>

- [21.1 一个训练步的解剖 · PDF 第 529 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=529)
- [21.2 同置与分离式 · PDF 第 531 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=531)
- [21.3 RL 回路中的并行 · PDF 第 535 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=535)
- [21.4 内存 · PDF 第 538 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=538)
- [21.5 权重同步 · PDF 第 540 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=540)
- [21.6 异步 · PDF 第 542 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=542)
- [21.7 掉队者问题 · PDF 第 546 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=546)
- [21.8 混合专家的系统问题 · PDF 第 549 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=549)
- [21.9 框架图景，2026 年中 · PDF 第 550 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=550)
- [21.10 调试一次缓慢或坏掉的运行 · PDF 第 552 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=552)
- [本章小结 · PDF 第 554 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=554)

</details>

::: warning 常见误区
平均生成时长描述单个请求，无法直接给出同步批次耗时。
:::

## 本章结论

同步管线的尾部延迟会变成整批等待。

## 检查理解

把最快进程再加速一秒，整步时间会减少吗？

<details><summary>参考答案</summary>

这里仍要等最慢的 9 秒，整步保持 12 秒。

</details>

## 参考资料

[原书中文 PDF · 第 21 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=529) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch21_systems.tex)

[继续阅读 · 同一权重为何算出不同概率 →](./mismatch.md)
