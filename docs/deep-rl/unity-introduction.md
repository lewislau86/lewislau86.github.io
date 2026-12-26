---
title: "Unity ML-Agents · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit5/introduction.mdx -->

# Unity ML-Agents · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-9) · [上一篇](./policy-additional-readings.md) · [下一篇](./unity-how-mlagents-works.md)

::: tip 本单元学习目标
在 Unity 场景中定位观测、动作和奖励，比较外部任务奖励与好奇心奖励。
:::

<PostTrainingMap />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/thumbnail.png" alt="thumbnail" />

强化学习中最具有挑战的事情之一就是 <strong>创建环境</strong>。幸运的是，我们可以用游戏引擎去构建他。在这些引擎中，像 [Unity](https://unity.com/)， [Godot](https://godotengine.org/) 和 [Unreal 引擎](https://www.unrealengine.com/)，都是用来创建一些视频游戏的项目。它们很适合创建强化学习环境：它们提供物理引擎，2D/3D 渲染以及更多相关功能与技术。

[Unity](https://unity.com/) 作为这些引擎之一，创建了一个 [Unity ML-Agents 工具包](https://github.com/Unity-Technologies/ml-agents)。这个工具包是一个基于游戏引擎的插件，并且该插件允许人们 <strong>使用 Unity 游戏引擎构建强化学习环境来训练智能体</strong>。在第一个附加单元中，这个就是我们用来训练 Huggy 狗抓棍子环境所用到的引擎。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit5/example-envs.png" alt="MLAgents environments" />

<p class="post-caption">Source: <a href="https://github.com/Unity-Technologies/ml-agents">ML-Agents documentation</a></p>

Unity ML-Agents 工具包提供许多额外的预置环境，像踢足球，学习走路，跳高墙等环境。

在本单元，我们会学习使用 ML-Agents ，但<strong>别担心，如果你不知怎么用 Unity 游戏引擎</strong>：你可以不用他来训练你的智能体。

所以，今天，我们将要训练以下两个智能体：
- 第一个智能体将会学习<strong>像生成目标射击雪球</strong>。在第一个附加单元中，这个就是我们用来训练
- 第二个需要<strong>按下一个按钮生成一个金字塔，然后导航到金字塔，将其推倒并移动到顶部的金砖</strong>。为了实现这一目标，它将需要探索环境，这将通过一种称为好奇心的技术实现。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/envs.png" alt="Environments" />

训练完后，<strong>你可以将训练好的智能体上传到 Hugging Face Hub</strong>，并且你可以<strong>在没有 Unity 编辑器下直接在浏览器可视化播放你的智能体</strong>。

完成这单元将会<strong>为下一个挑战做准备：AI vs. AI，你将会在多智能体环境下训练智能体并和同伴的智能体进行对抗</strong>。

听起来不错？那让我们开始吧！

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit5/introduction.mdx)
