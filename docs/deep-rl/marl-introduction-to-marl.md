---
title: "多智能体 · 多智能体强化学习（MARL）介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit7/introduction-to-marl.mdx -->

# 多智能体 · 多智能体强化学习（MARL）介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-11) · [上一篇](./marl-introduction.md) · [下一篇](./marl-multi-agent-setting.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

## 从单智能体到多智能体

在第一个单元中，我们学习了如何在单智能体系统中训练智能体。在这种情况下，我们的智能体是独自存在于环境中的，<strong>它不与其他智能体进行合作或协作</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/patchwork.jpg" alt="Patchwork" />

<p class="post-caption">
你从本课程开始训练智能体以来训练的所有环境的拼贴。
</p>

当进行多智能体强化学习（MARL）时，我们处于这样一种情况：有多个智能体<strong>共享并相互作用于一个共同的环境</strong>。

例如，可以想象一个仓库，其中<strong>多个机器人需要在其中导航以装载和卸载包裹</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/warehouse.jpg" alt="Warehouse" />

<p class="post-caption"> <a href="https://www.freepik.com/free-vector/robots-warehouse-interior-automated-machines_32117680.htm" target="_blank" rel="noopener">Image by upklyak</a> on Freepik </p>

或者是一条道路上有<strong>多辆自动驾驶车辆</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/selfdrivingcar.jpg" alt="Self driving cars" />

<p class="post-caption">
<a href="https://www.freepik.com/free-vector/autonomous-smart-car-automatic-wireless-sensor-driving-road-around-car-autonomous-smart-car-goes-scans-roads-observe-distance-automatic-braking-system_26413332.htm" target="_blank" rel="noopener">Image by jcomp</a> on Freepik
</p>

在这些例子中，我们有<strong>多个智能体与环境和其他智能体进行交互</strong>。这意味着我们需要定义一个多智能体系统。但首先，让我们了解不同类型的多智能体环境。

## 不同类型的多智能体环境

在多智能体系统中，智能体与其他智能体进行交互，我们可以有不同类型的环境：

- *合作环境*：在这种环境中，你的智能体需要<strong>最大化共同的利益</strong>。

例如，在一个仓库中，<strong>机器人必须协作以尽可能高效地装卸货物（尽快）</strong>。

- *竞争/对抗环境*：在这种情况下，你的智能体希望通过<strong>最小化对手的利益来最大化自身的利益</strong>。

例如，在一场网球比赛中，<strong>每个智能体都想击败对手</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/tennis.png" alt="Tennis" />

- *既对抗又合作的混合环境*：就像在我们的 SoccerTwos 环境中一样，两个智能体是同一个团队的一部分（蓝色或紫色）：它们需要相互合作并击败对手团队。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/soccertwos.gif" alt="SoccerTwos" />

<p class="post-caption">环境由 <a href="https://github.com/Unity-Technologies/ml-agents">Unity MLAgents 团队创建</a></p>

那么现在我们可能会想知道：我们应该如何设计这些多智能体系统呢？换句话说，<strong>我们如何在多智能体环境中训练智能体呢？</strong>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit7/introduction-to-marl.mdx)
