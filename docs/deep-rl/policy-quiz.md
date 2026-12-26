---
title: "策略梯度 · 测验"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit4/quiz.mdx -->

# 策略梯度 · 测验

[知识库首页](../index.md) · [全书目录](./index.md#part-8) · [上一篇](./policy-hands-on.md) · [下一篇](./policy-conclusion.md)

学习和[避免自以为是](https://www.coursera.org/lecture/learning-how-to-learn/illusions-of-competence-BuFzf)<strong>的最好方法是对自己进行测试。</strong>这将帮助您找到需要<strong>加强知识的地方</strong>。

### Q1: 策略梯度相比于价值函数方法的优势有哪些？（选择所有适用项）

- A. 策略梯度方法可以学习随机策略
- B. 策略梯度方法在高维动作空间和连续动作空间中更有效
- C. 策略梯度算法大部分时间都能收敛到全局最优解。

<details><summary>参考答案</summary>

A、B

C 项　不，大部分时候是局部最优而不是全局最优。

</details>

### Q2: 什么是策略梯度定理?

<details><summary>参考答案</summary>

*策略梯度定理*是一个公式，它将帮助我们将目标函数重构成一个可微的函数，不涉及状态分布的微分。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/policy_gradient_theorem.png" alt="Policy Gradient" />

</details>

### Q3: 基于策略的方法和策略梯度方法的区别是什么？ (选择所有适用选项)

- A. 基于策略的方法是策略梯度方法的子集
- B. 策略梯度的方法是基于策略的方法的子集
- C. 在基于策略的方法中，我们可以通过使用诸如爬山、模拟退火或进化策略等技术来间接地最大化目标函数的局部逼近，从而优化参数 θ。
- D. 在策略梯度方法中，我们通过对目标函数表现的梯度上升来直接优化参数 θ。

<details><summary>参考答案</summary>

B、C、D

</details>

### Q4:为什么我们使用梯度上升而不是梯度下降来优化 J(θ)?

- A. 我们想要最小化 J(θ)，而梯度上升法提供了 J(θ) 最陡峭上升方向的方向。
- B. 我们希望最大化 J(θ)，而梯度上升给出了 J(θ) 最陡峭的上升方向。

<details><summary>参考答案</summary>

B

</details>

恭喜你完成测试 🥳, 如果你忘了某些部分，可以回顾相关章节去强化一下相关知识点 (😏) 。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit4/quiz.mdx)
