---
title: "23.2 · 极小极大定理"
description: "用收益上下界证明一个矩阵博弈的值，写出原始与对偶线性规划，并用可利用度检查近似解。"
pageClass: math-book
outline: 2
---

# 23.2 · 极小极大定理

[全书目录](./index.md) · [上一节](./nash-equilibria.md) · [术语表](./glossary.md) · [下一节](./multi-agent-systems.md)

::: tip 本章学习目标
用收益上下界证明一个矩阵博弈的值，写出原始与对偶线性规划，并用可利用度检查近似解。

**前置：** [23.1 纳什均衡](./nash-equilibria.md) · [8.4 约束优化](./constrained-optimization.md)。

**实践方式：** [minimax-theorem.ipynb](/math-for-llms/notebooks/minimax-theorem)（打开实验室可逐格运行） · <a href="/math-for-llms/code/minimax-theorem.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

换一场图书馆里的盲测。助手要事先决定采用哪种复核流程，考官选择日期题或来源题。每次只有一道题。助手获得的积分恰好是考官扣掉的积分。考官知道助手怎样随机选择，但看不到本轮抽签的结果。

| 助手的流程 | 日期题 | 来源题 |
| --- | --- | --- |
| 流程一 | 4 | 0 |
| 流程二 | 1 | 3 |

现在格子里只写助手的收益。助手想让它尽量大，考官想让它尽量小。若助手总用流程二，考官只出日期题，助手只能保证 1 分。允许助手随机选流程，保底分能提高吗？

## 1. 两种先后顺序给出一道缝隙

把表记为 $A$。若行方先公开自己的纯动作，列方逐行挑较小值，两个行最小值分别是 0、1。若列方先公开题型，行方逐列挑较大值，两个列最大值分别是 4、3。因此

$$
\max_i\min_j A_{ij}=1,\qquad
\min_j\max_i A_{ij}=3.
$$

两边不相等，表中就没有一个格子能同时是所在行的最小值和所在列的最大值。这样的格子称为纯策略鞍点。这里要把选择范围从单个动作扩大到整个概率分布。

## 2. 先构造下界

令 $p$ 为行方选择流程一的概率。遇到日期题，期望得分为 $4p+1(1-p)=1+3p$。遇到来源题，期望得分为 $3(1-p)=3-3p$。面对任意题型分布，行方至少能拿到

$$
L(p)=\min\{1+3p,\ 3-3p\}.
$$

第一条直线递增，第二条递减。在它们的交点之前，下界跟着第一条上升，之后跟着第二条下降。交点是 $p=1/3$，两列都给 2 分。列方即使随机混合两种题，也只能形成这两个数的加权平均。

[![细线分别是对方选两列时的收益，绿色粗线逐点取较低者。保底收益最高处在 p = 1/3，两列都给出 2。](/math-for-llms/figures/minimax-theorem.svg)](/math-for-llms/figures/minimax-theorem.svg)

细线分别是对方选两列时的收益，绿色粗线逐点取较低者。保底收益最高处在 p = 1/3，两列都给出 2。

## 动手实验 · 逐个概率比较两列的保底收益 {#lab}

六帧只扫描行方的首行概率，分别列出遇到两类题的期望分。最后再用列方的固定分布验证上界。所有运算使用有理数，便于核对交点。

<MathSteps lesson="minimax-theorem" title="逐个概率比较两列的保底收益">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/minimax-theorem.md)。</MathSteps>

<<< @/public/math-for-llms/code/minimax-theorem.py#model

下面是脚本的实际输出，前四列依次为首行概率、第一列、第二列、保底值。

```text
0  1  3  1
1/6  3/2  5/2  3/2
1/3  2  2  2
1/2  5/2  3/2  3/2
2/3  3  1  1
1  4  0  0
列方给出的上界 2 上下界差 0
```

## 3. 再把上界压到同一位置

设考官出日期题的概率为 $q$。流程一的期望是 $4q$，流程二是 $q+3(1-q)=3-2q$。行方再会选也拿不到超过

$$
U(q)=\max\{4q,\ 3-2q\}
$$

的期望分。令 $q=1/2$，两行期望刚好都是 2。对任意行分布 $x$ 和列分布 $y$，都有

$$
\min_j(x^\top A)_j\le x^\top Ay\le\max_i(Ay)_i.
$$

左端是固定行分布后能保证的值，右端是固定列分布后能压住的值。我们各找到一个分布，使两端同为 2。这个相等关系排除了所有更好的单方改法，也排除了采样表格中没试到的概率可能带来更高保底分。

## 4. 极小极大定理与线性规划

记 $\Delta_m=\{x\in\mathbb R^m:x\ge0,\ \mathbf1^\top x=1\}$。有限双人零和博弈的极小极大定理给出

$$
\max_{x\in\Delta_m}\min_{y\in\Delta_n}x^\top Ay
=\min_{y\in\Delta_n}\max_{x\in\Delta_m}x^\top Ay=v.
$$

对固定的 $x$，目标对 $y$ 是线性的。要找最低分，只需找最差的一列。因此行方可引入一个自由标量 $v_r$，把问题改写为

$$
\max_{x,v_r}v_r\quad
\text{subject to}\quad A^\top x\ge v_r\mathbf1,\quad x\in\Delta_m.
$$

对偶问题给每个列约束分配非负权重 $y_j$，用自由标量 $v_c$ 控制所有行：

$$
\min_{y,v_c}v_c\quad
\text{subject to}\quad Ay\le v_c\mathbf1,\quad y\in\Delta_n.
$$

把行方的每列约束乘以 $y_j$ 再相加，就得到 $v_r\le x^\top Ay$。对另一侧也这样做，得到 $v_r\le v_c$。两问题可行且最优值有限，由线性规划强对偶可知最优上下界相等。这说明为什么上一节的一般和收益表不能直接用同一个数概括双方利益。

## 5. 还差多少才算解好

取候选 $p=1/2,q=1/2$。两人当前期望分为 2，碰巧已经等于博弈值。但 $L(1/2)=1.5$，$U(1/2)=2$，考官改成只出来源题就能少给半分。只报对局均分会漏掉这个问题。

上下界差 $U(q)-L(p)$ 等于双方各自最佳单方改进量之和。有的文献把一半的差称为可利用度，报告结果时应写明采用总和还是均值。若差不超过 $\varepsilon$，则任何一方单独改进都不超过 $\varepsilon$。

## 6. 反复对局能找到这个值吗

设第 $t$ 轮双方使用 $x_t,y_t$。行方的累积外部遗憾是事后最佳固定行对所有 $y_t$ 的收益，减去逐轮实际期望收益。列方反向定义。把两项相加，逐轮收益抵消，除以轮数后恰好得到平均策略 $\bar x,\bar y$ 的上下界差。

因此双方平均外部遗憾都趋于零时，平均策略逼近均衡集合。乘法权重更新是一类可用于有界收益的做法。这个结论针对平均分布，最后一次动作仍然可能循环。连续动作或非凸神经网络目标还需单独检查定理条件。

::: warning 常见误区
随机化要在对方知道分布却看不到本轮抽签结果时才有这里的保证。若考官可以先看本轮具体流程再选题，只能逐行取最小值。
:::

## 本章结论

行方以 1/3 的概率选流程一，列方以 1/2 的概率出日期题。两边分别给出 2 分的下界和上界，共同证明最优性。

## 检查理解

<details><summary>1 · 为什么考官最优的 1/2 与助手最优的 1/3 不相等？</summary>

两人分别让对方的两个动作无差异，解的是两条不同的方程。

</details>

<details><summary>2 · 行方首行概率为 1/6，最坏会遇到哪一列？</summary>

第一列给 3/2，第二列给 5/2，考官会选第一列。

</details>

<details><summary>3 · 把每格收益都加 5，策略会改变吗？</summary>

行方每个期望都增加 5，排序和交点不变。考官仍取相反收益时，新博弈值为 7。

</details>

<details><summary>4 · 为什么不能只扫描六个点就宣称找到了全局最优？</summary>

离散网格可能漏掉中间概率。这里还有独立的列方上界，与行方取得的下界相等。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/23-Game-Theory/02-Minimax-Theorem/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/23-Game-Theory/02-Minimax-Theorem/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/23-Game-Theory/02-Minimax-Theorem/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/minimax-theorem.md) · [打开静态图](/math-for-llms/figures/minimax-theorem.svg)。

[下一节 · 23.3 多智能体系统 →](./multi-agent-systems.md)
