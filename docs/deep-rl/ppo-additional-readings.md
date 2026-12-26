---
title: "近端策略优化 · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit8/additional-readings.mdx -->

# 近端策略优化 · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-12) · [上一篇](./ppo-conclusion.md) · [下一篇](./doom-introduction-sf.md)

如果你想更深入了解的话，这里有一些<strong>可选读物</strong>。

## 关于 PPO 解释

- [由 Daniel Bick 所撰写的关于近端策略优化的连贯、独立解释](https://fse.studenttheses.ub.rug.nl/25709/1/mAI_2021_BickD.pdf)
- [理解强化学习中近端优化策略算法的方法](https://stackoverflow.com/questions/46422845/what-is-the-way-to-understand-proximal-policy-optimization-algorithm-in-rl)
- [深度强化学习基础系列， Pieter Abbeel 写的关于 L4 TRPO 和 PPO](https://youtu.be/KjWF8VIMGiY)
- [OpenAI PPO 博文](https://openai.com/blog/openai-baselines-ppo/)
- [Spinning Up RL PPO](https://spinningup.openai.com/en/latest/algorithms/ppo.html)
- [近端优化策略算法的论文](https://arxiv.org/abs/1707.06347)

## PPO 操作细节

- [PPO 的 37 个实现细节](https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/)
- [第一部分，共三部分—— PPO 实现：11 个核心实现细节](https://www.youtube.com/watch?v=MEt6rrxH8W4)

## 重要性采样

- [重要性采样解释](https://youtu.be/C3p2wI4RAi8)

## 检查理解

优势为正，裁剪参数为 0.2，概率比从 1.3 升到 1.4，裁剪目标会继续增加吗？

<details><summary>参考答案</summary>

不会。两次都取 1.2 乘以优势。裁剪限制的是这个样本带来的优化激励，实际概率比仍可能越过边界。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit8/additional-readings.mdx)
