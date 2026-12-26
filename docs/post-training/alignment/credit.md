---
title: "第 13 章 · 信用分配与过程监督"
description: "利用同一前缀的多次续写估计中间决策价值。"
pageClass: post-training-book
outline: 2
---

# 第 13 章 · 信用分配与过程监督

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./group-relative.md) · [下一篇](./what-rl-teaches.md)

::: tip 本章学习目标
利用同一前缀的多次续写估计中间决策价值。
:::

<PostTrainingMap />

## 最终失败是哪一步造成的

助手查对了客户，却选错了月份。结果验证只返回失败。若把整段轨迹里的所有动作都同样压低，正确的查找动作也会受影响。

冻结一个策略，从选月份之前的同一状态出发，分别指定两个日期范围。随后各自多次采样到结束，比较成功比例。这种分支实验在估计改变当前选择后，后续成功机会如何变化。

## 对照原书

<PostTrainingReader :page="303" />

<details><summary>按小节跳读中文原书</summary>

- [13.1 精确表述这个问题 · PDF 第 303 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=303)
- [13.2 过程奖励模型 · PDF 第 306 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=306)
- [13.3 隐式与派生的过程奖励 · PDF 第 310 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=310)
- [13.4 蒙特卡洛前缀值 · PDF 第 313 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=313)
- [13.5 片段级与轮次级的信用 · PDF 第 317 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=317)
- [13.6 树状采样与共享前缀 · PDF 第 318 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=318)
- [13.7 更细的信用真的有用吗？ · PDF 第 320 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=320)
- [13.8 信用分配：一个推理时还是训练时的选择 · PDF 第 322 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=322)
- [本章小结 · PDF 第 324 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=324)

</details>

::: warning 常见误区
若重放时数据库状态已经变化，两次续写不再可比。
:::

## 本章结论

过程监督要说明判断的是步骤本身，还是它对最终成功率的影响。

## 检查理解

只续写一次得到一成一败，可以断言第一个动作更好吗？

<details><summary>参考答案</summary>

随机续写也可能造成差异。应比较多次重复的成功率和不确定性。

</details>

## 参考资料

[原书中文 PDF · 第 13 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=303) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch13_credit_assignment.tex)

[继续阅读 · 会做和常做之间 →](./what-rl-teaches.md)
