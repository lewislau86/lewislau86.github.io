---
title: "14.6 · 强化学习"
description: "从折扣回报推导贝尔曼更新，比较动态规划、时序差分与策略梯度的监督信号。"
pageClass: math-book
outline: 2
---

# 14.6 · 强化学习

[全书目录](./index.md) · [上一节](./transformer-architecture.md) · [术语表](./glossary.md) · [下一节](./generative-models.md)

::: tip 本章学习目标
从折扣回报推导贝尔曼更新，比较动态规划、时序差分与策略梯度的监督信号。

**前置：** [6.7 马尔可夫链](./markov-chains.md) · [6.4 期望与矩](./expectation-and-moments.md)。

**实践方式：** [reinforcement-learning.ipynb](/math-for-llms/notebooks/reinforcement-learning)（打开实验室可逐格运行） · <a href="/math-for-llms/code/reinforcement-learning.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

站在起点，可以收下两分并结束，也可以免费走到中间站，再免费走到终点前，最后一步收下三分。两条路线都确定成功。选哪一条取决于一件容易漏写的事：每多等一步，还把未来的一分看成几分？

## 1. 把时间标在奖励上

马尔可夫决策过程（MDP）规定状态、动作、转移和奖励分布，以及折扣因子 $\gamma$。策略 $\pi(a\mid s)$ 给出状态下选择各动作的概率。若状态足以描述未来，给定当前状态与动作，就不必再读取更早的全部历史。

从时刻 $t$ 开始，回报为

$$
G_t=R_{t+1}+\gamma R_{t+2}+\gamma^2R_{t+3}+\cdots.
$$

立即领取得到 2。继续走得到 $0+\gamma\cdot0+\gamma^2\cdot3$。分界在 $\gamma=\sqrt{2/3}$。取 0.9 时延迟方案值 2.43，取 0.8 时只值 1.92。第三步的奖励打两次折，因为第一步奖励的折扣指数从零开始。

## 2. 先评价一个选择，再比较所有选择

定义 $V^\pi(s)=E_\pi[G_t\mid S_t=s]$。把第一步拆出来，得到

$$
Q^\pi(s,a)=E[R_{t+1}+\gamma V^\pi(S_{t+1})\mid s,a],\qquad
V^\pi(s)=\sum_a\pi(a\mid s)Q^\pi(s,a).
$$

若起点一半概率立即领取，另一半继续，折扣 0.9 时策略价值为 2.215。最优控制把策略加权平均改为取最大值。终止后的价值固定为零，领取动作的奖励已经记过一次。

## 3. 为什么要更新三轮

从全零价值开始。第一轮起点只看得到立即领取的两分，终点前看得到三分。第二轮中间站读到上一轮的三分，变成 2.7。第三轮起点才发现继续走能得到 2.43。每一轮的右侧必须同时读取旧表，才能得到这条逐站传播的轨迹。

[![先沿上排向右读奖励，再沿下排向左读价值回传。终点前先得到 3，起点到第三轮才得到 2.43，超过立即结束的 2。](/math-for-llms/figures/reinforcement-learning.svg)](/math-for-llms/figures/reinforcement-learning.svg)

先沿上排向右读奖励，再沿下排向左读价值回传。终点前先得到 3，起点到第三轮才得到 2.43，超过立即结束的 2。

## 动手实验 · 把终点奖励逐步传回起点 {#lab}

播放时先遮住起点列，凭上一帧的中间站价值预测下一帧。再把折扣改为 0.8，观察第三轮是否还会换动作。

<MathSteps lesson="reinforcement-learning" title="把终点奖励逐步传回起点">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/reinforcement-learning.md)。</MathSteps>

<<< @/public/math-for-llms/code/reinforcement-learning.py#model

下面是脚本的实际输出，前四列依次为迭代、起点、中间站、终点前。

```text
0  0.00  0.00  0.00
1  2.00  0.00  3.00
2  2.00  2.70  3.00
3  2.43  2.70  3.00
折扣分界 0.8165
```

## 4. 如果只能观察走过的路线

知道转移概率时可以对下一状态求期望。只能采样时，蒙特卡洛法等到一段经历结束，用实得回报作目标。时序差分（TD）先用一步奖励和当前估值构造误差：

$$
\delta_t=r+\gamma V(s')-V(s),\qquad V(s)\leftarrow V(s)+\alpha\delta_t.
$$

若中间站当前估值为 1，下一站估值为 3，步长 0.5，更新后得到 $1+0.5(2.7-1)=1.85$。这个目标依赖自己的旧估计，初期可能有偏。SARSA 用实际选到的下一动作估值，Q 学习则取下一状态可选动作的最大估值。二者在探索时可能明显不同。

## 5. 动作很多时直接学习策略

用神经网络近似价值时，相邻样本相关、目标随估计变化。经验回放和延迟更新的目标网络可以缓和这种耦合。策略梯度走另一条路，用 $\nabla_\theta\log\pi_\theta(a\mid s)$ 乘以优势估计。优势表示一次动作相对状态基线好多少。只依赖状态的基线在按策略取期望时不会改变期望梯度，因为各动作概率之和恒为一。

演员负责给动作分配概率，评论家估计价值。PPO 的裁剪目标限制某些样本继续提高概率比带来的收益，不能保证整个策略的 KL 距离严格有界。在语言模型中，前缀可作状态，下一个词元是动作，偏好奖励来自估计模型。应另行检查生成质量，避免把奖励分数的上升直接解释为用户满意度。

::: warning 常见误区
终止和时间上限截断要分开处理。真正终止后没有未来价值，单纯截断的持续任务可能仍要保留下一状态估计。
:::

## 本章结论

折扣和奖励的到达时刻共同决定最优动作。同步价值迭代每轮把已知价值向前传一个转移。

## 检查理解

<details><summary>1 · 若在中间站直接发三分，折扣指数变成几？</summary>

从起点出发第二次转移收到奖励，指数为一。

</details>

<details><summary>2 · 原地倒序更新能更快吗？</summary>

本例可以。先算终点前，再算中间站和起点，一轮就能读到更新值。

</details>

<details><summary>3 · 把最大值换成固定策略的加权平均，会求到什么？</summary>

求的是给定策略的价值，未必是可达到的最大价值。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/06-Reinforcement-Learning/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/06-Reinforcement-Learning/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/06-Reinforcement-Learning/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/reinforcement-learning.md) · [打开静态图](/math-for-llms/figures/reinforcement-learning.svg)。

[下一节 · 14.7 生成模型 →](./generative-models.md)
