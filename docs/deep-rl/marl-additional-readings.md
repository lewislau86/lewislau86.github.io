---
title: "多智能体 · 补充阅读"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit7/additional-readings.mdx -->

# 多智能体 · 补充阅读

[知识库首页](../index.md) · [全书目录](./index.md#part-11) · [上一篇](./marl-conclusion.md) · [下一篇](./ppo-introduction.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

## 多智能体介绍

- [多智能体强化学习概述](https://www.dcsc.tudelft.nl/~bdeschutter/pub/rep/10_003.pdf)
- [多智能体强化学习，Marc Lanctot](https://rlss.inria.fr/files/2019/07/RLSS_Multiagent.pdf)
- [多智能体环境示例](https://www.mathworks.com/help/reinforcement-learning/ug/train-3-agents-for-area-coverage.html?s_eid=PSM_15028)
- [不同多智能体环境的列表](https://agents.inf.ed.ac.uk/blog/multiagent-learning-environments/)
- [多智能体强化学习：独立 vs. 合作智能体](https://bit.ly/3nVK7My)
- [处理多智能体深度强化学习中的非稳定性](https://bit.ly/3v7LxaT)

## 自我对弈和 MA-POCA

- [MLAgents 中的自我对弈理论](https://blog.unity.com/technology/training-intelligent-adversaries-using-self-play-with-ml-agents)
- [使用 MLAgents 训练复杂行为](https://blog.unity.com/technology/ml-agents-v20-release-now-supports-training-complex-cooperative-behaviors)
- [MLAgents 玩躲避球](https://blog.unity.com/technology/ml-agents-plays-dodgeball)
- [关于多智能体强化学习中吸收状态的使用与误用（MA-POCA）](https://arxiv.org/pdf/2111.05992.pdf)

## 检查理解

每轮都换对手，能直接用胜率变化判断自己进步了吗？

<details><summary>参考答案</summary>

对手水平也在变化。可以保留一组固定对手，在相同条件下比较不同版本。

</details>

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit7/additional-readings.mdx)
