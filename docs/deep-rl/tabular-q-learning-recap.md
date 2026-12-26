---
title: "Q 学习 · Q 学习回顾"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/q-learning-recap.mdx -->

# Q 学习 · Q 学习回顾

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-q-learning-example.md) · [下一篇](./tabular-glossary.md)

Q-learning 算法是<strong>一种强化学习算法</strong>，具有以下主要特点：

- 它会训练一个 Q 函数，这是一种<strong>动作价值函数</strong>，其内部有一个 Q 表格，用于<strong>存储所有状态-动作对的值</strong>。
- 当给定一个状态和动作时，Q 函数<strong>会在 Q 表格中查找相应的值</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-function-2.jpg" alt="Q function" />

- 在训练完成后，我们会得到一个<strong>最优的Q函数</strong>，<strong>从而获得一个最优的Q表格</strong>。
- 当我们拥有一个<strong>最优的 Q 函数</strong>时，我们就能得到一个最优策略，因为我们知道<strong>在每个状态下应该采取什么最佳动作。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/link-value-policy.jpg" alt="Link value policy" />

然而，在一开始，<strong>我们的 Q 表格是没用的</strong>，<strong>因为它为每个状态-动作对提供了任意的值（通常我们会将 Q 表初始化为全零值）</strong>。但随着我们不断地探索环境并更新Q表格，它将为我们提供越来越好的近似值。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit2/q-learning.jpeg" alt="q-learning.jpeg" />

以下是 Q-learning 算法的伪代码：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-2.jpg" alt="Q-Learning" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/q-learning-recap.mdx)
