---
title: "Q 学习 · 两种基于值的方法"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/two-types-value-based-methods.mdx -->

# Q 学习 · 两种基于值的方法

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-what-is-rl.md) · [下一篇](./tabular-bellman-equation.md)

在基于价值的方法中，<strong>我们将学习一个价值函数</strong>，该价值函数可以估算在某个状态下所能获得的预期回报，即它<strong>将一个状态映射到处于该状态的期望值</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/vbm-1.jpg" alt="Value Based Methods" />

一个状态的价值是智能体<strong>按照给定策略</strong>，<strong>从当前状态开始行动</strong>所能获得的预期折扣回报。

::: tip

按照给定策略行动是什么意思呢？因为在基于价值的方法中没有策略，我们训练的是价值函数，而不是策略。

:::

要记得<strong>智能体的目标是有一个最优策略π\*。</strong>

为了找到最优策略，我们使用两种不同的方法进行学习：

- *基于策略的方法：* <strong>直接训练策略</strong>，以选择在给定状态下采取的动作（或者在该状态下的动作概率分布）。在这种情况下，我们<strong>没有价值函数。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/two-approaches-2.jpg" alt="Two RL approaches" />

策略以状态为输入，输出在该状态下要采取的动作（确定性策略：给定状态输出一个动作的策略，与随机策略相反，随机策略输出动作的概率分布）。

因此，<strong>我们不是直接设定策略的行为；而是通过训练来设定行为。</strong>

- *基于价值的方法：* <strong>通过训练一个价值函数来间接地确定策略。</strong>这个价值函数会输出一个状态或者状态-动作对的价值。给定这个价值函数，我们的策略<strong>将采取相应的动作。</strong>

由于策略没有被训练/学习，<strong>我们需要指定它的行为。</strong>例如，如果我们想要一个策略，使得其满足：给定价值函数，它将总是采取能够带来最大奖励的动作。这意味着<strong>我们需要定义一个贪心策略。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/two-approaches-3.jpg" alt="Two RL approaches" />

<p class="post-caption">给定一个状态，动作-价值函数会输出在该状态下每个动作的价值。然后，我们预定义的贪心策略会根据状态或状态-动作对选择具有最高价值的动作。</p>

因此，无论我们使用哪种方法来解决问题，<strong>我们都要有一个策略</strong>。在基于价值的方法中，我们不需要训练策略：策略<strong>只是一个简单的预先指定的函数</strong>（例如贪心策略），它使用价值函数给出的值来选择动作。

所以区别在于：

- 在基于策略的方法中，<strong>通过直接训练策略来找到最优策略（表示为π\*）。</strong>
- 在基于价值的方法中，<strong>找到最优价值函数（表示为Q\*或V\*，我们稍后会讨论区别）意味着拥有了最优策略。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/link-value-policy.jpg" alt="Link between value and policy" />

其实大多数时候，在基于价值的方法中，我们会使用<strong>Epsilon贪心策略</strong>来处理探索和利用之间的权衡问题；在本单元第二部分讨论Q-Learning时，我们会谈到这个问题。

所以，现在我们有两种类型的基于价值的函数：

## 状态价值函数

策略π下的状态价值函数如下所示：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/state-value-function-1.jpg" alt="State value function" />

对于每个状态，状态价值函数会输出智能体按照给定策略<strong>从当前状态开始行动</strong>所能获得的预期回报（也可以理解为所有未来的时间步）。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/state-value-function-2.jpg" alt="State value function" />

<p class="post-caption">如果我们取价值为-7的状态：它表示在该状态下按照我们的策略（贪心策略）采取行动，所以是：右，右，右，下，下，右，右。</p>

## 动作价值函数

在动作价值函数中，对于每个状态和动作对，动作价值函数会输出智能体按照给定策略，从当前状态开始行动所能获得的<strong>预期回报</strong>。

在策略$π$下，智能体在状态$s$中执行动作$a$的价值计算如下所示：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/action-state-value-function-1.jpg" alt="Action State value function" />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/action-state-value-function-2.jpg" alt="Action State value function" />

我们可以看到两者之间的区别是：

- 在状态价值函数中，我们计算<strong>状态 $S_t$ 的价值</strong>
- 在动作价值函数中，我们计算<strong>状态-动作对（$S_t, A_t$）的价值，即在该状态下采取该动作的价值。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/two-types.jpg" alt="Two types of value function" />

<p class="post-caption">
注意：我们没有为动作价值函数示例中的所有状态-动作对都填上数值。</p>

无论哪种情况，无论我们选择哪种价值函数（状态价值或动作价值函数），<strong>返回的值都是期望回报。</strong>

然而，问题是这意味着<strong>要计算每个状态或状态-动作对的价值，我们需要求智能体从该状态开始可以获得的所有奖励的总和。</strong>

该过程计算成本可能比较高，所以接下来<strong>我们将要用到贝尔曼方程。</strong>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/two-types-value-based-methods.mdx)
