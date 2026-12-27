---
title: "第 14 章：明明能赢，为什么越练越悲观"
description: "有一步必胜说明最优价值是 1。当前棋手可能几乎从不选中这一步，估值需要根据实际采用的策略检验。"
pageClass: tinyzero-course
---

# 第 14 章：明明能赢，为什么越练越悲观

[全书目录](./index.md) · [第 13 章 · 输棋该怪哪一步](./credit-assignment.md) · [第 15 章 · 没有标准答案，梯度从哪来](./policy-gradient.md)

::: tip 本章学习目标
- 区分最优结果、某对棋手的平均成绩和网络估值。
- 锁定对手和随机数，测量指定第一手之后的回报。

**前置**　[第 13 章 · 输棋该怪哪一步](./credit-assignment.md)

**实践方式**　[policy-value.ipynb](./notebooks/policy-value.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

把 H6 指给黑棋看，它马上就赢。把同一个局面交给训练后的价值头，它却报出接近 −1 的数。先想想，价值头遇到过怎样的黑棋？

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/policy-value.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/policy-value.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/policy-value.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 对照用初始化种子 7、17、27，方括号前为均值，括号内为最小值和最大值。
:::

## 1. 给问题补上棋手的名字

用 $\pi$ 表示黑棋，$\mu$ 表示白棋。黑方按网络概率抽签，白方用[规则玩家](./players.md)，能赢先赢，其次才挡。我们关掉搜索，允许黑方犯错。

::: details 展开代码 · 固定局面和白方

<<< @/public/tinyzero/code/policy-value.py#step1

:::

```text
实战标签 -1 强制 H6 1
```

从某个局面出发，让双方照这套约定继续下，平均回报是 $V^{\pi,\mu}(s)$。若替黑方指定第一手，再把控制权交还给它，平均回报就叫 $Q^{\pi,\mu}(s,a)$。

## 2. 三个数可以同时成立

$$
V^{\pi,\mu}(s)=\sum_a\pi(a\mid s)Q^{\pi,\mu}(s,a),
\qquad V^*(s)=\max_\pi\min_\mu V^{\pi,\mu}(s).
$$

一个取加权平均，另一个考虑双方的最佳应对。第三个数 $v_\theta(s)$ 是网络用有限数据拟合的预测。先看种子 7 在[六盘训练](./training.md)前后的变化。

<<< @/public/tinyzero/code/policy-value.py#step2

```text
初始 估值 0.2068 胜点概率 2.103%
训练后 估值 -0.9786 胜点概率 0.167%
```

[![初始网络把约 95.9% 的概率给了让规则白棋下一手获胜的走法。](/tinyzero/figures/value-mass.svg)](/tinyzero/figures/value-mass.svg)

把顶部横条当成一次抽签。只有最左边两个窄段能避免立刻被白棋击败。即使把蓝段里的后续全算成黑胜，也很难抵消右侧整片橙色。

黑方确实在训练里看过这道题，而且输了。价值头沿着负标签学习，共享特征也在变。只凭训练前后两个数，还分不出是棋手真的变弱、估值变化，还是两者都发生了。

## 3. 先续弈，再检查估值 {#roll}

<<< @/public/tinyzero/code/policy-value.py#step3

```text
初始 估值 0.116 [0.047, 0.207]
初始 自由 -0.938 [-0.938, -0.938]
初始 H6 1.000 [1.000, 1.000]
初始 F5 -0.885 [-0.969, -0.812]
初始 B7 -1.000 [-1.000, -1.000]
训练后 估值 -0.166 [-0.979, 0.666]
训练后 自由 -1.000 [-1.000, -1.000]
训练后 H6 1.000 [1.000, 1.000]
训练后 F5 -0.823 [-0.938, -0.750]
训练后 B7 -1.000 [-1.000, -1.000]
```

[![训练前后强制黑走 H6 都得 1，走 B7 都得 −1，自由续弈的平均回报从 −0.9375 降至 −1。](/tinyzero/figures/policy-value.svg)](/tinyzero/figures/policy-value.svg)

每个模型每个条件都用相同的 32 组抽签种子。平均估值从正数变成负数，训练后自由续弈却全负。强制 H6 始终全胜。F5 的负均分只描述这两位棋手如何处理后续。

还可以手算一个上界。黑棋只要没抽中 H6 或 F5，就会被白方立即击败。即使把 F5 的后续全算胜，平均分最多也只有 $2[p(\mathrm{H6})+p(\mathrm{F5})]-1$。

## 动手实验

把白方换成 `RandomPlayer`，保持黑方抽签不变。重算 B7 的均分，检查白方错过 F5 后是否还能翻盘。先猜 H6 一列会不会变化。

::: warning 常见误区
续弈改用了规则白方和无搜索黑方，训练数据来自双方都有搜索的自弈。两者之间的误差同时包含策略变化和近似误差。
:::

## 本章结论

有一步必胜说明最优价值是 1。当前棋手可能几乎从不选中这一步，估值需要根据实际采用的策略检验。

## 检查理解

**价值为 −0.8 就表示胜率 10% 吗？**

<details><summary>参考答案</summary>

只有忽略和棋且估值准确时，才可以用胜率等于价值加一再除以二。

</details>

**为什么固定白方？**

<details><summary>参考答案</summary>

这样更换黑方后仍在回答同一个对手条件下的问题。

</details>

## 参考资料

- [深度强化学习 · 状态价值与动作价值](../deep-rl/tabular-two-types-value-based-methods.md)
- [数学底座 · 期望](../math-for-llms/expectation-and-moments.md#expectation)

[第 15 章 · 没有标准答案，梯度从哪来 →](./policy-gradient.md)
