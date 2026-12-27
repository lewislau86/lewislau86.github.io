---
title: Hugging Face 深度强化学习
description: 从走迷宫和月球着陆器理解奖励、价值与策略，学习深度 Q 网络、策略梯度、机器人控制、多智能体和 PPO。Hugging Face 中文社区译本。
pageClass: deep-rl-book
---

# Hugging Face 深度强化学习

[知识库首页](../index.md) · [从课程介绍开始 →](./setup-introduction.md) · [直接读强化学习入门](./basics-what-is-rl.md)

小老鼠在迷宫里走了五步，最后一步才吃到奶酪。下次回到起点，它凭什么知道第一步该往哪走？

先看[小老鼠的 Q 表](./tabular-q-learning-example.md)。每走一步，找出表里哪一格变了。等迷宫大到一张表装不下，再看[深度 Q 网络](./dqn-deep-q-network.md)怎样从游戏画面估计每个动作的价值。

想用一个项目把这些概念串起来，可以从 [TinyZero 五子棋实战](../tinyzero/index.md) 的第一道防守题开始。

<PostTrainingMap />

## 从迷宫到机器人控制

| 想弄清的问题 | 先读 | 动手试试 |
| --- | --- | --- |
| 智能体每走一步，能得到什么信息？ | [状态、动作与奖励](./basics-rl-framework.md) | [训练月球着陆器](./basics-hands-on.md) |
| 怎样让下一步的收益影响上一步的选择？ | [贝尔曼方程](./tabular-bellman-equation.md) | [在冰湖上更新 Q 表](./tabular-hands-on.md) |
| 能直接学会选择动作吗？ | [策略梯度](./policy-policy-gradient.md) | [实现 REINFORCE](./policy-hands-on.md) |
| 为什么一次更新不能迈太大步？ | [PPO 的直觉](./ppo-intuition-behind-ppo.md) | [用 CleanRL 实现 PPO](./ppo-hands-on-cleanrl.md) |
| 机械臂怎样判断这一步比预期好多少？ | [优势与价值估计](./actor-critic-advantage-actor-critic.md) | [控制机械臂](./actor-critic-hands-on.md) |
| 如果对手也在学习，训练会发生什么变化？ | [自我对弈](./marl-self-play.md) | [训练足球队](./marl-hands-on.md) |

想了解强化学习在语言模型中的应用，可以选读[人类反馈](./advanced-rlhf.md)，再到[后训练专栏](../post-training/index.md)继续学习奖励建模与偏好优化。

::: info 关于这个版本
本站收录 [Hugging Face 中文社区译本](https://github.com/huggingface-cn/deep-rl-class-zh-CN/tree/98e99e1021913ffecf261519155e6cd518726592)，对应 2023 年的课程。9 份 Notebook 保留原版英文说明，可在站内预览和下载。图片和视频由原站提供，需要联网访问。

[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)已注明排行榜和第 7 单元在线对战停用。旧版实验依赖、报名和证书流程可能已变化，本站未重跑训练。
:::

<!-- toc -->

## 第 0 单元 · 课程与环境 {#part-1}

- [欢迎来到课程 🤗](./setup-introduction.md)
- [配置学习环境](./setup.md)
- [Discord 入门](./setup-discord.md)

## 第 1 单元 · 强化学习入门 {#part-2}

- [介绍](./basics-introduction.md)
- [什么是强化学习？](./basics-what-is-rl.md)
- [强化学习框架](./basics-rl-framework.md)
- [任务类型](./basics-tasks.md)
- [探索与利用的权衡](./basics-exp-exp-tradeoff.md)
- [解决强化学习问题的两种主要方法](./basics-two-methods.md)
- [深度强化学习中的 "Deep"](./basics-deep-rl.md)
- [总结](./basics-summary.md)
- [术语表](./basics-glossary.md)
- [训练月球着陆器](./basics-hands-on.md) · [Notebook](./notebooks/basics-hands-on.md)
- [测验](./basics-quiz.md)
- [结论](./basics-conclusion.md)
- [补充阅读](./basics-additional-readings.md)

## 加餐一 · 机器狗 Huggy {#part-3}

- [介绍](./huggy-introduction.md)
- [Huggy 是如何工作的？](./huggy-how-huggy-works.md)
- [训练机器狗 Huggy](./huggy-train.md) · [Notebook](./notebooks/huggy-train.md)
- [与 Huggy 一起玩耍](./huggy-play.md)
- [结论](./huggy-conclusion.md)

## 直播 · 课程答疑 {#part-4}

- [课程答疑与 Huggy 演示](./live.md)

## 第 2 单元 · Q 学习 {#part-5}

- [介绍](./tabular-introduction.md)
- [什么是强化学习？简要回顾](./tabular-what-is-rl.md)
- [两种基于值的方法](./tabular-two-types-value-based-methods.md)
- [贝尔曼方程，简化我们的值估计](./tabular-bellman-equation.md)
- [蒙特卡洛与时序差分学习](./tabular-mc-vs-td.md)
- [中途回顾](./tabular-mid-way-recap.md)
- [中途测验](./tabular-mid-way-quiz.md)
- [引入 Q 学习](./tabular-q-learning.md)
- [一个 Q 学习示例](./tabular-q-learning-example.md)
- [Q 学习回顾](./tabular-q-learning-recap.md)
- [术语表](./tabular-glossary.md)
- [用 Q 表走冰湖和开出租车](./tabular-hands-on.md) · [Notebook](./notebooks/tabular-hands-on.md)
- [Q 学习测验](./tabular-quiz.md)
- [结论](./tabular-conclusion.md)
- [补充阅读](./tabular-additional-readings.md)

## 第 3 单元 · 深度 Q 学习 {#part-6}

- [介绍](./dqn-introduction.md)
- [从 Q 学习到深度 Q 学习](./dqn-from-q-to-dqn.md)
- [深度 Q 网络（DQN）](./dqn-deep-q-network.md)
- [深度 Q 算法](./dqn-deep-q-algorithm.md)
- [术语表](./dqn-glossary.md)
- [用 DQN 玩 Atari](./dqn-hands-on.md) · [Notebook](./notebooks/dqn-hands-on.md)
- [测验](./dqn-quiz.md)
- [结论](./dqn-conclusion.md)
- [补充阅读](./dqn-additional-readings.md)

## 加餐二 · 超参数调优 {#part-7}

- [介绍](./optuna-introduction.md)
- [Optuna](./optuna.md)
- [动手实践](./optuna-hands-on.md)

## 第 4 单元 · 策略梯度 {#part-8}

- [介绍](./policy-introduction.md)
- [什么是基于策略的方法？](./policy-what-are-policy-based-methods.md)
- [策略梯度方法的优缺点](./policy-advantages-disadvantages.md)
- [深入理解策略梯度](./policy-policy-gradient.md)
- [（可选）策略梯度定理](./policy-pg-theorem.md)
- [用 PyTorch 实现 REINFORCE](./policy-hands-on.md) · [Notebook](./notebooks/policy-hands-on.md)
- [测验](./policy-quiz.md)
- [结论](./policy-conclusion.md)
- [补充阅读](./policy-additional-readings.md)

## 第 5 单元 · Unity ML-Agents {#part-9}

- [介绍](./unity-introduction.md)
- [ML-Agents 的工作原理？](./unity-how-mlagents-works.md)
- [SnowballTarget 环境](./unity-snowball-target.md)
- [Pyramids 环境](./unity-pyramids.md)
- [（可选）深度强化学习中的好奇心是什么？](./unity-curiosity.md)
- [在 Unity 环境中训练智能体](./unity-hands-on.md) · [Notebook](./notebooks/unity-hands-on.md)
- [在 Unity 中创建自己的环境](./unity-bonus.md)
- [结论](./unity-conclusion.md)

## 第 6 单元 · Actor-Critic {#part-10}

- [介绍](./actor-critic-introduction.md)
- [Reinforce 中的方差问题](./actor-critic-variance-problem.md)
- [优势演员-评论员算法（A2C）](./actor-critic-advantage-actor-critic.md)
- [用 A2C 控制机械臂](./actor-critic-hands-on.md) · [Notebook](./notebooks/actor-critic-hands-on.md)
- [结论](./actor-critic-conclusion.md)
- [补充阅读](./actor-critic-additional-readings.md)

## 第 7 单元 · 多智能体 {#part-11}

- [介绍](./marl-introduction.md)
- [多智能体强化学习（MARL）介绍](./marl-introduction-to-marl.md)
- [设计多智能体系统](./marl-multi-agent-setting.md)
- [自我对弈](./marl-self-play.md)
- [训练一支足球队](./marl-hands-on.md)
- [结论](./marl-conclusion.md)
- [补充阅读](./marl-additional-readings.md)

## 第 8 单元（上） · 近端策略优化 {#part-12}

- [介绍](./ppo-introduction.md)
- [PPO 的直觉](./ppo-intuition-behind-ppo.md)
- [裁剪代理目标函数](./ppo-clipped-surrogate-objective.md)
- [可视化裁剪代理目标函数](./ppo-visualize.md)
- [用 CleanRL 实现 PPO](./ppo-hands-on-cleanrl.md) · [Notebook](./notebooks/ppo-hands-on-cleanrl.md)
- [结论](./ppo-conclusion.md)
- [补充阅读](./ppo-additional-readings.md)

## 第 8 单元（下） · PPO 与 Doom {#part-13}

- [介绍](./doom-introduction-sf.md)
- [用 Sample Factory 训练 Doom 智能体](./doom-hands-on-sf.md) · [Notebook](./notebooks/doom-hands-on-sf.md)
- [结论](./doom-conclusion-sf.md)

## 加餐三 · 强化学习前沿 {#part-14}

- [介绍](./advanced-introduction.md)
- [基于模型的强化学习](./advanced-model-based.md)
- [离线与在线强化学习](./advanced-offline-online.md)
- [基于人类反馈的强化学习（RLHF）](./advanced-rlhf.md)
- [决策 Transformer 与离线强化学习](./advanced-decision-transformers.md)
- [强化学习中的语言模型](./advanced-language-models.md)
- [（自动）课程学习在强化学习中的应用](./advanced-curriculum-learning.md)
- [值得尝试的有趣环境](./advanced-envs-to-try.md)
- [Godot RL 介绍](./advanced-godotrl.md)
- [强化学习文档的简要介绍](./advanced-rl-documentation.md)

## 结课 · 证书与回顾 {#part-15}

- [祝贺](./closing-conclusion.md)
- [课程证书](./closing-certification.md)
