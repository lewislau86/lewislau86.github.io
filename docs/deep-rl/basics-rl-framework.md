---
title: "强化学习入门 · 强化学习框架"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit1/rl-framework.mdx -->

# 强化学习入门 · 强化学习框架

[知识库首页](../index.md) · [全书目录](./index.md#part-2) · [上一篇](./basics-what-is-rl.md) · [下一篇](./basics-tasks.md)

## RL 过程

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/RL_process.jpg" alt="The RL process" />

<p class="post-caption">RL 过程：状态、动作、奖励和下一个状态的循环</p>

<p class="post-caption">来源：<a href="http://incompleteideas.net/book/RLbook2020.pdf">强化学习：导论，Richard Sutton 和 Andrew G. Barto</a></p>

为了理解 RL 过程，让我们想象一个智能体在玩平台游戏：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/RL_process_game.jpg" alt="The RL process" />

- 我们的智能体从<strong>环境</strong>接收到<strong>状态$S_0$</strong>——我们收到游戏的第一帧（环境）。
- 基于<strong>状态$S_0$，</strong>智能体采取<strong>动作$A_0$</strong>——我们的智能体将向右移动。
- 环境进入 <strong>新</strong> <strong>状态 $S_1$</strong> - 新的一帧。
- 环境给智能体一些<strong>奖励 $R_1$</strong> - 我们没有死*（正奖励 +1）*。

此 RL 循环输出一系列<strong>状态、动作、奖励和下一个状态。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/sars.jpg" alt="State, Action, Reward, Next State" />

智能体的目标是_最大化_其累积奖励，<strong>称为期望回报。</strong>

## 奖励假设：强化学习的核心思想

⇒ 为什么智能体的目标是最大化期望回报？

因为 RL 是基于<strong>奖励假设</strong>，即所有目标都可以描述为<strong>期望回报</strong>（期望累积奖励）的最大化。

这就是为什么在强化学习中，<strong>为了获得最佳行为</strong>，我们的目标是学习采取动作以<strong>最大化预期的累积奖励。</strong>

## 马尔可夫性质

在论文中，你会看到 RL 过程称为<strong>马尔可夫决策过程</strong> (Markov Decision Process，MDP)。

我们将在以下单元中再次讨论马尔可夫性质。但是如果你今天需要记住一些关于它的事情，那就是：马尔可夫性质意味着我们的智能体需要<strong>只根据当前状态来决定</strong>采取什么动作，<strong>而不是根据所有状态和动作的历史采取动作</strong>。

## 观测/状态空间

观测/状态是我们的智能体从环境中获取的<strong>信息。</strong>在视频游戏的情况下，它可以是一帧（屏幕截图）。在交易智能体的情况下，它可以是某只股票的价值等。

*观测* 和 *状态* 之间是有区别的，但是：

- *状态s*：是<strong>对世界状态的完整描述</strong>（没有隐藏信息）。在完全可观测的环境中。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/chess.jpg" alt="Chess" />

<p class="post-caption">在国际象棋游戏中，由于我们可以访问整个棋盘信息，因此我们从环境中接收状态。</p>

在国际象棋游戏中，我们可以访问整个棋盘信息，因此我们从环境中接收到一个状态。换句话说，环境被完全观测到。

- *观测 o*：是对状态的<strong>部分描述。</strong>在部分可观测的环境中。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/mario.jpg" alt="Mario" />

<p class="post-caption">在《超级马里奥》中，我们只能看到靠近玩家的部分关卡（level），因此我们接收的是一个观测。</p>

在《超级马里奥》中，我们只能看到靠近玩家的部分关卡，因此我们接收的是一个观测。

在《超级马里奥》中，我们处于一个部分可观测的环境中。<strong>因为我们只看到了关卡的一部分</strong>所以我们只收到一个观测。

::: tip

在本课程中，我们使用术语“状态”来表示状态和观测，但我们将在实现中加以区分。

:::

回顾一下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/obs_space_recap.jpg" alt="Obs space recap" />

## 动作空间

动作空间是<strong>环境中所有可能动作的集合。</strong>

动作可以来自*离散*或*连续空间*：

- *离散空间*：可能动作数量是<strong>有限的</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/mario.jpg" alt="Mario" />

<p class="post-caption">同样，在《超级马里奥》中，我们只有 5 种可能的动作：4 个方向和跳跃</p>

在《超级马里奥》中，我们只有一组有限的动作，因为我们只有 4 个方向和跳跃。

- *连续空间*：可能的动作数量是<strong>无限</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/self_driving_car.jpg" alt="Self Driving Car" />

<p class="post-caption">自动驾驶汽车智能体有无数种可能的动作，因为它可以左转 20°、21.1°、21.2°、鸣喇叭、右转 20°……
</p>

回顾一下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/action_space.jpg" alt="Action space recap" />

考虑这些信息至关重要，因为它<strong>在将来选择 RL 算法时非常重要。</strong>

## 奖励和折扣

奖励是 RL 的基础，因为它是智能体的<strong>唯一反馈</strong>。多亏了它，我们的智能体才知道<strong>所采取的动作是否正确。</strong>

每个时间步的累积奖励 <strong>t</strong> 可以写成：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/rewards_1.jpg" alt="Rewards" />

<p class="post-caption">累计奖励等于该序列所有奖励的总和。
</p>

这相当于：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/rewards_2.jpg" alt="Rewards" />

<p class="post-caption">累计奖励 = rt+1 (rt+k+1 = rt+0+1 = rt+1)+ rt+2 (rt+k+1 = rt+1+1 = rt+2) + . ..
</p>

然而，在现实中，<strong>我们不能就这样累加。</strong>因为较早出现的奖励（在游戏开始时）<strong>更有可能发生</strong>，所以它们比长期的未来奖励更可预测。

假设你的智能体是这只小老鼠，每一步可以移动一个方块，而你的对手是猫（它也可以移动）。老鼠的目标是<strong>在被猫吃掉之前吃掉最多的奶酪。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/rewards_3.jpg" alt="Rewards" />

正如我们在图中看到的，<strong>吃掉我们附近的奶酪的可能性比吃靠近猫的奶酪的可能性更大</strong>（我们离猫越近，它就越危险）。

因此，<strong>即使猫附近的奖励更大（更多奶酪），折扣也会更多</strong>，因为我们不确定是否能够吃掉它。

为了折扣奖励，我们这样做：

1. 我们定义一个称为 gamma 的折扣率，<strong>其必须介于 0 和 1 之间。</strong> 大多数情况下介于 <strong>0.95 和 0.99</strong> 之间。
- gamma 越大，折扣越小。这意味着我们的智能体<strong>更关心长期奖励。</strong>
- 另一方面， gamma 越小，折扣越大。这意味着我们的 <strong>智能体 更关心短期奖励（最近的奶酪）。</strong>

2. 然后，每个奖励将通过 gamma 时间步数的指数来打折扣。随着时间步数的增加，猫离我们越来越近，<strong>因此未来奖励发生的可能性越来越小。</strong>

我们的折扣预期累积奖励是：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/rewards_4.jpg" alt="Rewards" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit1/rl-framework.mdx)
