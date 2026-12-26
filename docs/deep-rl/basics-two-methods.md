---
title: "强化学习入门 · 解决强化学习问题的两种主要方法"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/two-methods.mdx -->

# 强化学习入门 · 解决强化学习问题的两种主要方法

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-exp-exp-tradeoff.md) · [下一篇](./basics-deep-rl.md)

::: tip

现在我们已经学习了 RL 框架，我们怎么解决 RL 问题呢？

:::

换句话说，怎么构建一个 RL 智能体，让其能够<strong>挑选最大化期望累计奖励的动作</strong>

## π策略：智能体的大脑

<strong>π</strong>策略是<strong>智能体的大脑</strong>，它是告诉我们在给定状态下<strong>采取什么行动的函数。</strong>因此它<strong>定义了智能体在给定时间的行为</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_1.jpg" alt="Policy" />

<p class="post-caption">思考作为我们智能体大脑的策略，这个函数会告诉我们智能体的动作状态</p>

这个策略是<strong>我们想要学习的函数</strong>的，我们的目标是找到最优策略 π\* ，当智能体根据这个策略行动时返回<strong>最大期望回报</strong>。我们通过<strong>训练</strong>找到 π\*

这里有两种方式去训练我们的智能体找到最优策略π\*:

- <strong>直接型</strong> ，通过教授智能体学习<strong>采取哪个动作</strong>，并给出当前状态：<strong>基于策略方法</strong>
- <strong>间接型</strong> ，通过教授智能体学习哪个<strong>状态更有价值</strong>，并且采取动作<strong>向更有价值的状态行进</strong>：基于价值的方法

## 基于策略方法

在基于策略的方法中，<strong>我们直接学习一个策略函数</strong>

这个函数会定义每个状态和其最佳对应动作之间的映射。我们也可以说它定义了<strong>在那个状态下可能动作集合的概率分布。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_2.jpg" alt="Policy" />

<p class="post-caption">如图所见, 策略 (确定的) <b>直接指示每一步该怎么走.</b></p>

我们有两类策略：

- *确定型*：给定一个状态，策略<strong>返回同样的动作</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_3.jpg" alt="Policy" />

<p class="post-caption">动作 = 策略(状态)</p>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_4.jpg" alt="Policy" />

- *随机型*：结果是一个动作的概率分布

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/policy_5.jpg" alt="Policy" />

<p class="post-caption">策略(动作 | 状态) = 给定当前状态下动作集合的概率分布</p>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/mario.jpg" alt="Mario" />

<p class="post-caption">给定一个初始状态，我们的随机策略将输出该状态下可能动作的概率分布。</p>

回顾一下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/pbm_1.jpg" alt="Pbm recap" />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/pbm_2.jpg" alt="Pbm recap" />

## 基于价值的方法

在基于价值的方法中，相比于训练一个策略函数，我们<strong>学习一个价值函数</strong>，其能将一个状态映射到<strong>该状态</strong>的期望价值。

状态的价值是智能体在<strong>该状态开始，并根据策略行动所能得到的期望折扣回报</strong>。

根据策略执行仅仅代表我们的策略是在那个状态是高价值的

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/value_1.jpg" alt="Value based RL" />

这里我们看的我们的价值函数定义了<strong>每个可能状态的价值</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/value_2.jpg" alt="Value based RL" />

<p class="post-caption">多亏了我们的价值函数，在每一步，我们的策略都会选择价值函数定义的最大值的状态：-7 ，然后是 -6 ，然后是 -5 （依此类推）以达到目标。</p>

多亏了我们的价值函数，在每一步，我们的策略都会选择价值函数定义的最大价值的状态：-7 ，然后是 -6 ，然后是 -5 （以此类推）来达到目标。

回顾一下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/vbm_1.jpg" alt="Vbm recap" />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/vbm_2.jpg" alt="Vbm recap" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/two-methods.mdx)
