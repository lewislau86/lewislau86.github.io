---
title: "第 16 章：和棋也值得鼓励吗"
description: "基线可以让相同的和棋产生不同的更新方向。它保持期望梯度的条件和降低方差的条件需要分别检查。"
pageClass: tinyzero-course
---

# 第 16 章：和棋也值得鼓励吗

[全书目录](./index.md) · [第 15 章 · 没有标准答案，梯度从哪来](./policy-gradient.md) · [第 17 章 · 为什么搜索还在教它走 B7](./learning-signals.md)

::: tip 本章学习目标
- 计算同一回报相对不同预期的优势。
- 用精确枚举和同批抽样比较梯度均值与方差。

**前置**　[第 15 章 · 没有标准答案，梯度从哪来](./policy-gradient.md)

**实践方式**　[advantage.ipynb](./notebooks/advantage.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

残局里守住了一盘几乎输定的棋。下一盘你握有两个胜点，却也下成了和棋。两次都得零分，应该同样对待吗？

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/advantage.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/advantage.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/advantage.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 和棋比预期好多少？

把落子前的预期记作 $b(s)$。这一步收到的优势估计是 $\hat A=G-b(s)$。将两个和棋代入。

<<< @/public/tinyzero/code/advantage.py#step1

```text
和棋，估值 -0.6，优势 +0.6
和棋，估值 +0.6，优势 -0.6
```

[![同样的和棋，从负估值到零产生正优势，从正估值到零产生负优势。](/tinyzero/figures/baseline.svg)](/tinyzero/figures/baseline.svg)

从两行的黑点各走到和棋的零线。终点相同，移动方向却相反。

正优势会推高采到的动作，负优势会压低它。这个比较针对当时的预期。单次超出预期，也可能只是对手意外失误。

## 2. 减掉一个数，平均方向为什么还在？

对固定状态，基线不看这次抽中了什么。于是

$$
\mathbb E[b(s)\nabla\log p(a\mid s)]
=b(s)\nabla\sum_a p(a\mid s)=0.
$$

在策略损失里要把优势当常数。若估值也由神经网络给出，通常要对这条路径用 `detach()`，另给价值头计算自己的误差。

现在把胜点概率改成 $1/4$，两个动作回报仍为 $+1,-1$。真实状态价值 $-0.5$。先猜用它做基线，梯度方差会不会最小。

<<< @/public/tinyzero/code/advantage.py#step2

```text
基线 +0.0 均值 0.37500 方差 0.04688
基线 -0.5 均值 0.37500 方差 0.18750
基线 +0.5 均值 0.37500 方差 0.00000
```

[![在这道两动作题里，状态价值基线下的梯度方差是无基线时的四倍，常数 0.5 让方差降为零。](/tinyzero/figures/advantage.svg)](/tinyzero/figures/advantage.svg)

只看胜点分数，抽中胜点时对数概率导数是 $0.75$，另一个动作是 $-0.25$。取基线 $+0.5$，两种乘积分别是 $0.5\times0.75$ 和 $(-1.5)\times(-0.25)$，恰好都为 0.375。真实价值基线却把两个乘积拉得更开了。

## 3. 再抽 4,096 次

<<< @/public/tinyzero/code/advantage.py#step3

```text
抽样 +0.0 均值 0.37280 方差 0.04632
抽样 -0.5 均值 0.37061 方差 0.18528
抽样 +0.5 均值 0.37500 方差 0.00000
```

三组复用同一串动作。精确均值相同，有限样本的均值仍有差距。只有方差为零那组，每一次都等于期望。

## 动手实验

把胜点概率调到 0.5。用纸笔先算两个动作对胜点分数的导数，再看哪种基线会让两条梯度相等。

::: warning 常见误区
最适合预测回报的常数与最能降低某一维梯度方差的常数可能不同。本章的零方差来自特定两动作结构。
:::

## 本章结论

基线可以让相同的和棋产生不同的更新方向。它保持期望梯度的条件和降低方差的条件需要分别检查。

## 检查理解

**能把这一手的实际回报直接当基线吗？**

<details><summary>参考答案</summary>

这样优势恒为零，还让基线依赖了采样结果，前面的推导失效。

</details>

**为什么要共用同一批抽签？**

<details><summary>参考答案</summary>

可以把动作出现频率的偶然差异从基线比较中拿掉。

</details>

## 参考资料

- [深度强化学习 · Advantage Actor-Critic](../deep-rl/actor-critic-advantage-actor-critic.md)
- [数学底座 · 期望与矩](../math-for-llms/expectation-and-moments.md)

[第 17 章 · 为什么搜索还在教它走 B7 →](./learning-signals.md)
