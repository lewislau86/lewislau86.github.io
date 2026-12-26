---
title: "Unity ML-Agents · ML-Agents 的工作原理？"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit5/how-mlagents-works.mdx -->

# Unity ML-Agents · ML-Agents 的工作原理？

[知识库首页](../index.md) · [全书目录](./index.md#part-9) · [上一篇](./unity-introduction.md) · [下一篇](./unity-snowball-target.md)

在训练我们的智能体前 ，我们需要理解 <strong>什么是 ML-Agents 并且他是怎么工作的</strong>。

## 什么是 Unity ML-Agents?

[Unity ML-Agents](https://github.com/Unity-Technologies/ml-agents) 是游戏引擎 Unity 的一个工具包，<strong>这个工具包允许我们使用 Unity 创建环境或者用预置环境来训练我们的智能体</strong>。

ML-Agents 是 [Unity Technologies](https://unity.com/)， Unity 的开发者们， 研发的。该引擎是 Firewatch, Cuphead, 和 Cities: Skylines 等游戏创作者使用的最著名的游戏引擎之一。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit5/firewatch.jpeg" alt="Firewatch" />

<p class="post-caption">Unity 制作的 Firewatch </p>

## 六个组成部分

在 Unity ML-Agents 中, 你有六个非常重要的部分：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit5/mlagents-1.png" alt="MLAgents" />

<p class="post-caption">来源：<a href="https://unity-technologies.github.io/ml-agents/">Unity ML-Agents 文档</a> </p>

- 第一个部分就是 *Learning Environment*, 这个部分包含了<strong>Unity 场景 (环境) 和环境元素</strong> (游戏角色)。
- 第二个部分是 *Python Low-level API*, 这个部分包含了<strong>低等级 Python 接口，其作用是用来交互和操作环境的</strong>。这是我们用来开始训练的 API。
- 然后是 *External Communicator* ，<strong>这部分连接了学习环境(用 C# 编写的) 和低等级 Python API</strong>。
- *Python trainers*: <strong>使用 PyTorch 制作的强化算法(PPO、SAC……)</strong>。
- *Gym wrapper*: 将 RL 环境封装在 gym wrapper 中。
- *PettingZoo wrapper*: PettingZoo 是多智能体的 gym wrapper。

## 学习组件内部

在学习组件中，我们有<strong>三个重要元素</strong>：

- 首先是<strong>智能体组件</strong>，是场景的演员。我们<strong>将通过优化其策略</strong>(这将告诉我们在每个状态下采取什么动作)来训练训练智能体。该策略称为 *Brain*。
- 最后，还有 *学院*。该组件<strong>协调智能体及其决策过程</strong>。将这个学院想象成处理 Python API 请求的老师。

为了更好地理解它的作用，让我们记住 RL 过程。这可以建模为一个循环，其工作方式如下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/RL_process.jpg" alt="The RL process" />

<p class="post-caption">RL 过程：状态、动作、奖励和下一个状态的循环</p>

<p class="post-caption">来源： <a href="http://incompleteideas.net/book/RLbook2020.pdf">强化学习：简介，Richard Sutton 和 Andrew G. BartoSource:</a></p>

现在，让我们想象一个智能体学习玩平台游戏。RL 过程如下所示：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit1/RL_process_game.jpg" alt="The RL process" />

- 我们的智能体从<strong>环境</strong>接收<strong>状态 $S_0$</strong> —这是我们接收我们游戏(环境)的第一帧。
- 基于那个<strong>状态 $S_0$，智能体采取</strong>动作 $A_0$ —我们的智能体将向右移动。
- 环境会变化进入<strong>新状态 $S_1$</strong> — 新一帧。
- 环境会给智能体一些<strong>奖励 $R_1$</strong>— 我们如果没有死*(正向奖励 +1)*。

这个 RL 循环输出一系列 <strong>状态、动作、奖励和下一个状态</strong>。智能体的目标是<strong>最大化预期的累积奖励</strong>。

学院将向我们的智能体<strong>发送命令并确保智能体的同步</strong>：

- 收集观察
- 使用你的策略选择你的动作
- 采取动作
- 如果你达到最大步数或完成，请重置。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit5/academy.png" alt="The MLAgents Academy" />

既然我们了解了 ML-Agents 的工作原理，<strong>我们就可以训练我们的智能体了</strong>。

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit5/how-mlagents-works.mdx)
