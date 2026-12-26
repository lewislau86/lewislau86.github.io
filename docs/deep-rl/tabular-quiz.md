---
title: "Q 学习 · Q 学习测验"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/quiz2.mdx -->

# Q 学习 · Q 学习测验

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-hands-on.md) · [下一篇](./tabular-conclusion.md)

想要获得最佳的学习效果并[避免产生自以为是的幻觉](https://www.coursera.org/lecture/learning-how-to-learn/illusions-of-competence-BuFzf)，<strong>对自己进行测试</strong>是非常重要的。这会帮助你找到<strong>需要加强知识的领域</strong>。

### 问题一：什么是 Q-learning？

- A. 一个用来训练 Q 函数的算法
- B. 一个价值函数
- C. 一个用于确定在特定状态下采取特定动作的价值的算法
- D. 一个表格

<details><summary>参考答案</summary>

A、C

B 项　一个动作价值函数，因为它决定了在特定状态下采取特定动作的价值

D 项　Q 函数不是 Q 表格，它是一个用于填充 Q 表格的算法

</details>

### 问题二：什么是Q表格？

- A. Q 表格是一个在 Q-learning 中使用的算法
- B. Q 表格是智能体的内部记忆
- C. Q 表格中每一个单元都对应一个状态价值

<details><summary>参考答案</summary>

B

C 项　每一个单元都对应一个状态价值对的价值，而非一个状态价值

</details>

### 问题三：为什么有了最优 Q 函数 Q * 就意味着有了最优的策略？

<details><summary>参考答案</summary>

因为有了最优的 Q 函数， 我们就知道了在每个状态下应该采取的最优动作，所以这意味着我们有了最优的策略。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/link-value-policy.jpg" alt="link value policy" />

</details>

### 问题四：解释一下什么是 Epsilon 贪心策略？

<details><summary>参考答案</summary>

Epsilon贪心策略是一种处理探索和利用平衡问题的方法。

该方法思想为我们定义 epsilon ε = 1.0：

- 当概率为 *1 — ɛ* 时：让智能体进行利用（即智能体选择一个具有最高状态动作对价值的动作）

- 当概率为 *ɛ* 时：让智能体进行探索（尝试随机动作）

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-4.jpg" alt="Epsilon Greedy" />

</details>

### 问题五：怎么更新一个状态动作对的Q值？

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/q-update-ex.jpg" alt="Q Update exercise" />

<details><summary>参考答案</summary>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/q-update-solution.jpg" alt="Q Update exercise" />

</details>

### 问题六：同策略学习和异策略学习的区别是什么？

<details><summary>参考答案</summary>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/off-on-4.jpg" alt="On/off policy" />

</details>

恭喜完成了以上的测验🥳，如果你对以上的内容还没有完全掌握，可以进行回顾以加强你的知识掌握程度(😏) 。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/quiz2.mdx)
