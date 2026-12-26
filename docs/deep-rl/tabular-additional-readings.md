---
title: "Q 学习 · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/additional-readings.mdx -->

# Q 学习 · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-conclusion.md) · [下一篇](./dqn-introduction.md)

如果你想更深入地学习，这些是可供选择的阅读材料。

## 蒙特卡洛与时序差分学习

深入了解蒙特卡洛和时序差分学习的资料：

- [为什么时序差分法（TD）的方差比蒙特卡洛(MC)方法低？](https://stats.stackexchange.com/questions/355820/why-do-temporal-difference-td-methods-have-lower-variance-than-monte-carlo-met)
- [何时更倾向于使用蒙特卡洛方法而非时序差分法？](https://stats.stackexchange.com/questions/336974/when-are-monte-carlo-methods-preferred-over-temporal-difference-ones)

## Q 学习

- [强化学习导论，Richard Sutton和Andrew G. Barto 第5、6、7章](http://incompleteideas.net/book/RLbook2020.pdf)
- [深度强化学习基础系列，Pieter Abbeel的L2深度Q学习](https://youtu.be/Psrhxy88zww)

## 检查理解

初始 Q 表全为零。向右得到 1 分，学习率为 0.1，这一格变成多少？

<details><summary>参考答案</summary>

下一状态各动作的估值都为零，更新目标为 1。这一格从 0 变成 $0 + 0.1 × (1 - 0) = 0.1$。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/additional-readings.mdx)
