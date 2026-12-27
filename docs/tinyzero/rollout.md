---
title: "第 3 章：把一盘棋下到最后"
description: "从两种第九手出发，用随机续弈估计结果，再换一个对手解释估计为何会失效。"
pageClass: tinyzero-course
---

# 第 3 章：把一盘棋下到最后

[全书目录](./index.md) · [上一章 · 为什么它不堵四](./players.md) · [第 4 章 · 把时间花在哪一手](./mcts.md)

::: tip 本章学习目标
- 用固定随机数重放一盘模拟棋，并从双方视角计分。
- 把多盘胜和负换算成平均回报，指出它依赖哪种续弈策略。

**前置**　[第 2 章 · 为什么它不堵四](./players.md)

**实践方式**　[rollout.ipynb](./notebooks/rollout.md) 可在浏览器里逐格运行。
:::

黑棋走 D4，明明下一手就能输。可把两边都交给随机玩家，黑棋居然还有机会赢。这两件事可以同时成立。今天要查的是白方到底下了什么。

<TinyZeroMap active="search" />

::: info 实验代码
<a href="/tinyzero/standalone/rollout.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/rollout.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/rollout.py`（使用虚拟环境里的 Python）。本章只用标准库，输出来自 Python 3.13.5。
:::

## 1. 列好余下的走法

五子棋里落定的棋子不移动，棋盘也不会吃子。把剩余空位打乱，每次拿走一个，黑白轮流下。只要还没分出胜负，清单里剩下的每个位置都合法。这样只需要在开始时生成一次空位清单。

<<< @/public/tinyzero/tinyzero/search.py#rollout

这就是一次随机续弈（rollout）。它会直接改传入的棋盘。如果你想比较 D4 和 F5，给两次尝试各建一份棋盘，避免第二次从第一盘的终局开始。

<<< @/public/tinyzero/code/rollout.py#trial

```text
第十手 F2 总手数 42
黑方 -1 白方 1
```

这一次白棋走到了 F2，错过了 F5。想看完整过程，把实验中「棋谱」后面的坐标复制到 `trial.txt`，在实验包目录运行 `python . --load trial.txt --replay`。从第十手往后看，试着找出白棋最后取胜的那一条线。

## 2. 倒着查最后一手

<<< @/public/tinyzero/code/rollout.py#replay

```text
最后一手 E7 执子方 -1
连线 ['E4', 'E5', 'E6', 'E7', 'E8']
```

E7 把上下两段接了起来。白方赢了，裁判返回 −1。假设你在给白方的这一步打分，应该记几分？

裁判固定用黑方视角。换成某个行动方，只要把裁判结果乘上该方颜色。黑胜时黑方得到 1 × 1，白方得到 −1 × 1。白胜时白方得到 −1 × −1。和棋两方都得到 0。这条约定稍后会决定训练标签的正负。

### 当下得零分，为什么还要怪 D4？ {#return}

回到[第 0 章的两步记录](./setup.md#episode)。只改白棋的回答，让它直接走 F5。先固定黑方视角。$t$ 是已经下完的手数，$R_{t+1}$ 是下一手走完收到的奖励。沿一盘实际棋谱，把后面所有奖励加起来叫作回报 $G_t$。

$$
G_t=R_{t+1}+\gamma G_{t+1},\qquad G_T=0.
$$

这里 $T=10$。白棋刚走完就终局，后面再也收不到奖励。往前退一步，$G_9=R_{10}=-1$。再退一步，$G_8=R_9+\gamma G_9=0-\gamma$。这就是[奖励和折扣](../deep-rl/basics-rl-framework.md#奖励和折扣)里的下标。

<<< @/public/tinyzero/code/rollout.py#returns

```text
折扣 1.0 第九手前 -1.0 第十手前 -1
折扣 0.9 第九手前 -0.9 第十手前 -1
```

[![黑方走 D4 当时得零，终局负分向前折扣一步后，第九手前的回报为负。](/tinyzero/figures/return-path.svg)](/tinyzero/figures/return-path.svg)

上面沿棋谱向右走，下面从白棋行动前向左算。只把折扣从 1 改成 0.9，变化的是离终局更远的那一列。

如果第 $T$ 手才第一次给分，前面每多等一步就多乘一次 $\gamma$。取 0.9 会让较晚的失败显得没那么糟，也会让较晚的胜利打折。本书一局至多 81 手，关心最终输赢，后面统一取 $\gamma=1$。想试试折扣能否改变选择，可以做[终点奖励实验](../math-for-llms/reinforcement-learning.md#lab)。

## 3. 从一盘扩大到一组

<<< @/public/tinyzero/code/rollout.py#trials

```text
D4 黑胜/和/负 [21, 0, 43] 均分 -0.344
F5 黑胜/和/负 [29, 0, 35] 均分 -0.094
```

[![每个起点各随机续弈 64 盘，D4 起手黑赢 21 盘，F5 起手黑赢 29 盘。](/tinyzero/figures/rollout.svg)](/tinyzero/figures/rollout.svg)

横条都是以 64 盘为满格。用第一行手算，21 盘各得 1，43 盘各得 −1，平均是 (21 − 43) / 64 = −0.34375。换成 F5，平均是 −6 / 64。得分越高，对黑方越有利。

两个起点都用种子 0 到 63，打乱的是各自余下的落点。因为清单不同，即使种子一样，两个玩家也未必走到相同坐标。这里比较的是这批随机续弈的样本均值。

### 到底在估计 $Q$ 还是 $V$？ {#action-value}

对照[状态价值与动作价值](../deep-rl/tabular-two-types-value-based-methods.md)。我们指定第九手 $a$，从第十手起双方按约定的策略 $\pi$ 走。给定这个条件，黑方回报的[期望](../math-for-llms/expectation-and-moments.md#expectation)叫 $Q^\pi(s,a)$。一盘棋给一次回报，多盘取平均就是[蒙特卡洛估计](../deep-rl/tabular-mc-vs-td.md)。

若连第九手也交给策略选，先按每个落点算出均分，再用它被选中的概率加权，就得到这个局面的价值。

$$
V^\pi(s)=\sum_{a\in A(s)}\pi(a\mid s)Q^\pi(s,a).
$$

假设黑棋第九手只在 D4、F5 间抛硬币，之后双方均匀随机走。用上面的样本代入，估计值是 $(-22-6)/(2\times64)=-0.21875$。如果第一手也在全部 73 个空位里均匀抽，这两行数据就不够了。

## 动手实验 · 把第十手还给规则玩家

先把 `range(64)` 改成 `range(8)`，记录两组均分，恢复后再跑。然后打开[棋盘](./play.md)，选规则玩家，连续三次下 D4，每次都悔棋回到起点。

规则玩家面对 D4 只有一个立即取胜的点，每次都会选 F5。随机玩家在这时有 72 个候选点，只有 1/72 的概率刚好选中它。这就是为什么即使模拟次数非常多，随机续弈仍会高估 D4 对付规则玩家的机会。增加样本能减小抽样波动，改变不了对手的走法。

::: warning 常见误区
一次模拟得分为 1 只能说明这条棋谱以黑胜收场。要说黑棋能强制获胜，还得考虑白方所有可能的抵抗。
:::

## 本章结论

给定后续玩家怎么走，平均回报才有明确含义。现在我们有了一个昂贵但能工作的局面估值方法，下一步要决定把这些模拟花在哪里。

## 检查理解

**保持棋谱 D4、F5 不变，折扣取 0.9。为什么两个黑方回报都是负数？**

<details><summary>参考答案</summary>

这两个时间点问的都是黑方最终得到多少。折扣只改变大小。若第十手前改问白方，才会把黑方的 −1 改成白方的 +1。

</details>

**四盘里黑胜两盘、和一盘、输一盘，双方的平均回报分别是多少？**

<details><summary>参考答案</summary>

黑方为 (2 + 0 − 1) / 4 = 0.25，白方为 −0.25。黑方单纯的胜率是 50%，两种数字口径不同。

</details>

**为什么可以在开局时打乱所有空位？**

<details><summary>参考答案</summary>

在自由五子棋里，只要还没终局，除了已落子的点，其余位置始终合法。若改为带禁手的规则，每走一步就要重新检查。

</details>

## 参考资料

- [Hugging Face 深度强化学习 · 探索与利用](../deep-rl/basics-exp-exp-tradeoff.md)
- [AlphaZero_Gomoku · 纯搜索与随机模拟](https://github.com/junxiaosong/AlphaZero_Gomoku/blob/master/mcts_pure.py)

每个点都分 64 次，73 个点就要模拟 4,672 盘。能不能把后几次留给更值得查的点？ [第 4 章 · 把时间花在哪一手 →](./mcts.md)
