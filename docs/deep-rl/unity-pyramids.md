---
title: "Unity ML-Agents · Pyramids 环境"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit5/pyramids.mdx -->

# Unity ML-Agents · Pyramids 环境

[知识库首页](../index.md) · [全书目录](./index.md#part-9) · [上一篇](./unity-snowball-target.md) · [下一篇](./unity-curiosity.md)

在这种环境下我们的目标是训练我们的智能体<strong>获得金字塔顶端的金砖。为此，它需要按下一个按钮来生成金字塔，导航到金字塔，将其推倒，然后移动到顶部的金砖。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids.png" alt="Pyramids Environment" />

## 奖励函数：

奖励函数如下：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids-reward.png" alt="Pyramids Environment" />

在代码方面，他看起来像这样

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids-reward-code.png" alt="Pyramids Reward" />

为了训练这个新的智能体去寻找那个按钮并且之后去摧毁金字塔，我们结合了以下两种奖励机制：

- 环境所给的*外在条件*(上述描述的)。
- 但是同样结合*内部*称之为<strong>好奇心</strong>的机制。这个第二种机制将会<strong>让你的智能体变得更好奇，换句话说，这将会帮助你更好探索环境</strong>。

如果你想对好奇心机制了解更多，下一部分(选修)将会解释其基本原理。

## 观测空间

在观测方面，我们<strong>使用了 148 个光线投射，每个光线投射都可以检测物体</strong>(开关，砖块，金砖和墙壁)。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids_raycasts.png" alt="课程配图" />

我们还使用一个<strong>布尔变量来指示开关状态</strong>（我们是打开还是关闭开关来生成金字塔）和一个<strong>包含智能体速度的向量。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids-obs-code.png" alt="Pyramids obs code" />

## 动作空间

动作空间是<strong>离散的</strong>，有以下四种可能动作：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids-action.png" alt="Pyramids Environment" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit5/pyramids.mdx)
