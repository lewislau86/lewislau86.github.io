---
title: "强化学习入门 · 测验"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/quiz.mdx -->

# 强化学习入门 · 测验

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-hands-on.md) · [下一篇](./basics-conclusion.md)

学习和[避免自以为是](https://www.coursera.org/lecture/learning-how-to-learn/illusions-of-competence-BuFzf)<strong>的最好方法是对自己进行测试。</strong>这将帮助您找到需要<strong>加强知识的地方</strong>。

### Q1：什么是强化学习？

<details><summary>参考答案</summary>

强化学习是一个<strong>解决控制任务（也称为决策问题）</strong>的框架，它通过构建智能体来从环境中学习，通过试错与环境交互并<strong>接收奖励（正面或负面）作为唯一的反馈</strong> .

</details>

### Q2：定义 RL 循环

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/rl-loop-ex.jpg" alt="Exercise RL Loop" />

每一步：
- 我们的智能体从环境中接收 ______
- 基于那个 ______ 智能体采取 ______
- 我们的智能体将向右移动
- 环境变得 ______
- 环境给智能体一个______

- A. 动作 a₀、动作 a₀、状态 s₀、状态 s₁、奖励 r₁
- B. 状态 s₀、状态 s₀、动作 a₀、新状态 s₁、奖励 r₁
- C. 状态 s₀、状态 s₀、动作 a₀、状态 s₁、动作 a₁

<details><summary>参考答案</summary>

B

智能体根据当前状态选择动作，环境返回新状态和这一步的奖励。

</details>

### Q3：状态和观测有什么区别？

- A. 状态完整描述了环境，没有隐藏信息。
- B. 状态只描述了环境的一部分。
- C. 观测一定能完整描述环境。
- D. 在部分可观测的环境里，观测只揭示了部分状态。
- E. 按本课的例子，国际象棋的完整棋局提供状态。
- F. 国际象棋只提供局部观测。
- G. 平台跳跃游戏的画面展示了整个关卡的状态。
- H. 屏幕只显示角色周围的一部分关卡，提供局部观测。

<details><summary>参考答案</summary>

A、D、E、H

这里区分完整棋局与屏幕上可见的一段关卡。

</details>

### Q4：任务是强化学习问题的实例。任务有哪两种类型？

- A. 回合式任务
- B. 递归任务
- C. 对抗任务
- D. 持续式任务

<details><summary>参考答案</summary>

A、D

回合式任务有起点和终点，持续式任务没有自然终点。

</details>

### Q5：探索/利用权衡是什么？

<details><summary>参考答案</summary>

在强化学习中，我们需要平衡我们探索环境的程度和我们利用我们对环境的了解的程度。

- *探索* 正在通过<strong>尝试随机操作来探索环境，以找到有关环境的更多信息</strong>。

- *利用*是<strong>利用已知信息来最大化回报</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/expexpltradeoff.jpg" alt="Exploration Exploitation Tradeoff" />

</details>

### Q6：什么是策略？

<details><summary>参考答案</summary>

- 策略 π <strong>是我们智能体的大脑</strong>。它是告诉我们在给定状态下采取什么行动的函数。因此它定义了智能体在给定时间的行为。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_1.jpg" alt="Policy" />

</details>

### Q7：什么是基于价值的方法？

<details><summary>参考答案</summary>

- 基于价值的方法是解决强化学习问题的主要方法之一。
- 在基于价值的方法中，我们不是训练策略函数，而是训练一个将状态映射到处于该状态的期望价值的价值函数。

</details>

### Q8：什么是基于策略的方法？

<details><summary>参考答案</summary>

- 在*基于策略的方法*中，我们直接学习了一个<strong>策略函数</strong>。
- 此策略函数<strong>把每个状态映射到该状态下的最佳对应动作</strong>。或者<strong>在该状态下可能采取的行动集合的概率分布</strong>。

</details>

恭喜你完成了这个测验 🥳，如果你错过了一些信息，请花时间再次阅读本章以巩固（😏）你的知识，但是<strong>别担心</strong>：在课程中我们会再次复习这些概念，并且你将<strong>通过实践</strong>加强你的理论知识。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/quiz.mdx)
