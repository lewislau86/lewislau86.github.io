---
title: "近端策略优化 · PPO 的直觉"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit8/intuition-behind-ppo.mdx -->

# 近端策略优化 · PPO 的直觉

[知识库首页](../index.md) · [全书目录](./index.md#part-12) · [上一篇](./ppo-introduction.md) · [下一篇](./ppo-clipped-surrogate-objective.md)

近端策略优化(PPO)的理念是通过限制你每一个训练时期你对于策略的改变来提升训练策略的稳定性：<strong>我们想要避免过大的策略更新。</strong>

我们有两个理由：
- 我们经验上知道，在训练过程中采用更小的策略更新<strong>更有可能收敛到最优解。</strong>
- 策略更新中过大的步长可能会导致“坠崖”(得到一个糟糕的策略)，<strong>并且需要很长时间去恢复，甚至没有恢复的可能性。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit9/cliff.jpg" alt="Policy Update cliff" />

<p class="post-caption">采用较小的策略更新可以提高训练稳定性。</p>

<p class="post-caption">这是从强化学习领域的“近端策略优化”（PPO）算法中的修改版本。<a href="https://jonathan-hui.medium.com/rl-proximal-policy-optimization-ppo-explained-77f014ec3f12">由 Jonathan Hui 解释</a></p>

<strong>所以在使用 PPO 时，我们更新策略非常保守</strong>。为此，我们需要使用当前和以前的策略之间的比率计算来衡量与前一项策略相比，当前策略的变化是多少。并且我们把这个范围限制在了 $[1 - \epsilon, 1 + \epsilon]$ 之间，<strong>这意味着我们去除了当前策略离旧策略太远的激励（因此有了近端策略这个术语）。</strong>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit8/intuition-behind-ppo.mdx)
