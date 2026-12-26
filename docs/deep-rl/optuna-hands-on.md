---
title: "超参数调优 · 动手实践"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unitbonus2/hands-on.mdx -->

# 超参数调优 · 动手实践

[知识库首页](../index.md) · [全书目录](./index.md#part-7) · [上一篇](./optuna.md) · [下一篇](./policy-introduction.md)

现在你已经学习了如何使用 Optuna，我们会提供一些想法来应用你所学的：

1️⃣ 通过使用 Optuna 找到一组更好的超参数，<strong>打败你的 LunarLander-v2 智能体结果</strong>。你也可以尝试使用其他环境，例如 MountainCar-v0 和 CartPole-v1。

2️⃣ <strong>打败你的 SpaceInvaders 智能体结果。</strong>

通过这样做，您将看到 Optuna 在训练更好的智能体上是多么有价值和强大，

玩得开心！

最后我们很乐意去听听你对于该课程的想法来帮助我们提升他。如果你有任何反馈，请 👉 [填写表格](https://forms.gle/BzKXWzLAGZESGNaE9)

### 保持热爱，奔赴山海 🤗

## 检查理解

挑出最高分的配置后，还要换一组随机种子吗？

<details><summary>参考答案</summary>

需要。搜索过程已经用过这些分数，重新评估可以检查结果是否依赖碰巧有利的随机条件。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unitbonus2/hands-on.mdx)
