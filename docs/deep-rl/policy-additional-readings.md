---
title: "策略梯度 · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit4/additional-readings.mdx -->

# 策略梯度 · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-8) · [上一篇](./policy-conclusion.md) · [下一篇](./unity-introduction.md)

如果你想深入了解，请参考以下<strong>可选阅读材料</strong>。

## 策略优化介绍

- [Part 3: 策略优化介绍 - Spinning Up 文档](https://spinningup.openai.com/en/latest/spinningup/rl_intro3.html)

## 策略梯度

- [https://johnwlambert.github.io/policy-gradients/](https://johnwlambert.github.io/policy-gradients/)
- [RL - 策略梯度解释](https://jonathan-hui.medium.com/rl-policy-gradients-explained-9b13b688b146)
- [第十三章, 策略梯度理论;  强化学习, Richard Sutton 和 Andrew G. Barto 介绍](http://incompleteideas.net/book/RLbook2020.pdf)

## 执行

- [PyTorch Reinforce 实现](https://github.com/pytorch/examples/blob/main/reinforcement_learning/reinforce.py)
- [从 DDPG 到 PPO 的实现](https://github.com/MrSyee/pg-is-all-you-need)

## 检查理解

同一个状态下，动作的优势为正，策略梯度会把它的概率往哪推？

<details><summary>参考答案</summary>

只看这个样本的贡献，更新会提高所选动作的对数概率。其他样本也会影响最终参数。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit4/additional-readings.mdx)
