---
title: "第 10 章 · 推理与测试时计算"
description: "分开计算候选覆盖率和最终答对率。"
pageClass: post-training-book
outline: 2
---

# 第 10 章 · 推理与测试时计算

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./online-alignment.md) · [下一篇](./rlvr.md)

::: tip 本章学习目标
分开计算候选覆盖率和最终答对率。
:::

<PostTrainingMap />

## 多试一次值多少

假设一次独立生成答对的概率为 0.4。连续试三次，只要有一次正确就算覆盖。这个指标会比一次答对率高多少？

三次都错的概率为 $0.6^3 = 0.216$，至少一次正确的概率为 0.784。现在撤掉知道金标准的裁判，交给一个会选错的排序器。最终命中率还要看它能否把正确答案挑出来。

## 对照原书

<PostTrainingReader :page="237" />

<details><summary>按小节跳读中文原书</summary>

- [10.1 思维链是计算，不是解释 · PDF 第 237 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=237)
- [10.2 推理计算这条轴 · PDF 第 239 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=239)
- [10.3 无验证器的聚合：自洽性 · PDF 第 242 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=242)
- [10.4 有验证器的聚合：best-of-n · PDF 第 245 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=245)
- [10.5 验证器比生成器更值 · PDF 第 251 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=251)
- [10.6 在部分解上做搜索 · PDF 第 253 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=253)
- [10.7 顺序修订与自我纠正 · PDF 第 256 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=256)
- [10.8 用训练计算换推理计算 · PDF 第 258 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=258)
- [10.9 通往第三部分的桥梁 · PDF 第 260 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=260)
- [本章小结 · PDF 第 262 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=262)

</details>

::: warning 常见误区
高度相关的采样不满足独立假设。
:::

## 本章结论

候选覆盖率给出了只能从候选中选择时的上限。

## 检查理解

如果三个输出始终完全相同呢？

<details><summary>参考答案</summary>

在每次边际正确率仍为 0.4 的条件下，覆盖率就是 0.4。

</details>

## 参考资料

[原书中文 PDF · 第 10 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=237) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch10_test_time_compute.tex)

[继续阅读 · 检查器给谁发奖励 →](./rlvr.md)
