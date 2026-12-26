---
title: "深度 Q 学习 · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit3/additional-readings.mdx -->

# 深度 Q 学习 · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-6) · [上一篇](./dqn-conclusion.md) · [下一篇](./optuna-introduction.md)

如果你想深入了解，请参考以下<strong>可选阅读材料</strong>。

- [深度强化学习基础系列, Pieter Abbeel 的 L2 深度 Q 学习](https://youtu.be/Psrhxy88zww)
- [使用深度强化学习玩雅达利系列游戏](https://arxiv.org/abs/1312.5602)
- [双深度 Q-learning](https://papers.nips.cc/paper/2010/hash/091d584fced301b442654dd8c23b3fc9-Abstract.html)
- [优先级经验回放](https://arxiv.org/abs/1511.05952)

## 检查理解

只看一帧球的位置，能判断它正往哪边飞吗？

<details><summary>参考答案</summary>

同一位置可以对应不同方向。比较连续几帧的位置变化，网络才有线索判断运动方向。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit3/additional-readings.mdx)
