---
title: "第 11 章 · 可验证奖励的强化学习"
description: "写出一个同时检查格式、数值和单位的判分规则。"
pageClass: post-training-book
outline: 2
---

# 第 11 章 · 可验证奖励的强化学习

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./test-time.md) · [下一篇](./group-relative.md)

::: tip 本章学习目标
写出一个同时检查格式、数值和单位的判分规则。
:::

<PostTrainingMap />

## 检查器给谁发奖励

标准答案是 1 米。候选里有“100 厘米”“1 厘米”和“答案是 1，也可能是 2”。如果程序只抽取第一个数字，哪两条会被错误地放行？

第二条单位错，第三条有多个候选，却都会命中数字 1。先规定答案区域，再解析唯一数值和单位，统一尺度后比较。把解析失败、答案错误和执行超时分开记录，才能判断哪种零分最多。

## 对照原书

<PostTrainingReader :page="267" />

<details><summary>按小节跳读中文原书</summary>

- [11.1 这一设定 · PDF 第 267 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=267)
- [11.2 组相对策略优化 · PDF 第 269 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=269)
- [11.3 R1-Zero：在基座模型上使用结果奖励 · PDF 第 271 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=271)
- [11.4 完整的 R1 流水线 · PDF 第 272 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=272)
- [11.5 一次做出不同选择的独立复现 · PDF 第 273 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=273)
- [11.6 可验证任务的奖励设计 · PDF 第 274 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=274)
- [11.7 一份最小可用配方 · PDF 第 276 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=276)
- [11.8 奖励并非你所以为的那样的信号 · PDF 第 277 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=277)
- [本章小结 · PDF 第 278 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=278)

</details>

::: warning 常见误区
可自动执行的检测规则仍然可能奖励错误行为。
:::

## 本章结论

验证器定义了训练实际能看见的正确性。

## 检查理解

怎样检查等价表达不会被误杀？

<details><summary>参考答案</summary>

给同一答案构造合法的等价写法和故意改错的近邻，把两类都放进验证器回归测试。

</details>

## 参考资料

[原书中文 PDF · 第 11 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=267) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch11_rlvr.tex)

[继续阅读 · 一组四条回答 →](./group-relative.md)
