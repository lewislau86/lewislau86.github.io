---
title: "多智能体 · 介绍"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit7/introduction.mdx -->

# 多智能体 · 介绍

[知识库首页](../index.md) · [全书目录](./index.md#part-11) · [上一篇](./actor-critic-additional-readings.md) · [下一篇](./marl-introduction-to-marl.md)

::: tip 本单元学习目标
跟着两支球队理解多智能体训练，分清合作、竞争与自我对弈。
:::

<PostTrainingMap />

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit0/thumbnail.png" alt="Thumbnail" />

自从课程开始以来，我们学习了在一个*单智能体系统*中训练智能体，其中我们的智能体在其环境中是独自存在的：它<strong>不与其他智能体合作或协作</strong>。

这种方法非常有效，并且单智能体系统在许多应用中非常有用。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/patchwork.jpg" alt="Patchwork" />

<p class="post-caption">
自从课程开始以来，你训练智能体的所有环境的集合如下：
</p>

但是，作为人类，<strong>我们生活在一个多智能体的世界中</strong>。我们的智能来自与其他智能体的互动。因此，<strong>我们的目标是创建可以与其他人类和智能体互动的智能体</strong>。

因此，我们必须研究如何在*多智能体系统*中训练深度强化学习智能体，以构建能够适应、合作或竞争的强大智能体。

因此，今天我们将学习这个<strong>引人入胜的多智能体强化学习（MARL）的基础知识</strong>。

最令人兴奋的部分是，在本单元期间，你将在多智能体系统中训练你的第一个智能体：<strong>一个需要击败对方团队的2对2足球队</strong>。

并且您将参与 <strong>AI 对 AI 的挑战</strong>，在这个挑战中，你训练的智能体将每天与其他同学的智能体进行竞争，并在一个新的排行榜上排名：[新的排行榜](https://huggingface.co/spaces/huggingface-projects/AIvsAI-SoccerTwos)。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit10/soccertwos.gif" alt="SoccerTwos" />

<p class="post-caption">这个环境由 <a href="https://github.com/Unity-Technologies/ml-agents">Unity MLAgents 团队创建</a></p>

让我们开始吧!

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit7/introduction.mdx)
