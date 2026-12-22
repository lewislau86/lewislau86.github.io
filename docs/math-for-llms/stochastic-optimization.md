---
title: "8.5 · 随机优化"
description: "只用两条记录枚举全部抽样路径，分清梯度无偏、批量方差和最终风险，算出常数学习率留下的噪声水平。"
pageClass: math-book
outline: 2
---

# 8.5 · 随机优化

[全书目录](./index.md) · [上一节](./constrained-optimization.md) · [术语表](./glossary.md) · [下一节](./optimization-landscape.md)

::: tip 本章学习目标
能写出小批量梯度的条件期望，说明方差按批量反比缩小的前提，并推导常数与递减步长的平均超额风险。

**前置：** [6.4 期望与矩](./expectation-and-moments.md) · [8.2 梯度下降](./gradient-descent.md)。

**实践方式：** [stochastic-optimization.ipynb](/math-for-llms/notebooks/stochastic-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/stochastic-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

假如一个传感器只留下两条训练记录，读数分别是 1 和 3。你已经把参数调到了它们的平均值 2，下一次随机抽一条继续训练，参数一定会离开 2。既然每次都会离开，为什么还说随机梯度给出的方向平均是对的？

## 1. 先说清楚对什么取平均 {#risk}

沿用横向校准任务，把一次读数记作 $A$，两种取值等概率。单条损失为 $\ell(x,A)=(x-A)^2/2$。完整训练集的经验风险为

$$
F(x)=\frac{(x-1)^2+(x-3)^2}{4}
=\frac12+\frac12(x-2)^2.
$$

最优值是 $1/2$，两条记录有分歧，任何单个参数都无法同时命中。后面记录的**超额风险**为 $F(x)-F(2)$，扣掉这部分不可消除的残差后，剩下的量只衡量离经验最优点有多远。

```text
x=0  风险 2.50  单条梯度 [-1, -3]  均值 -2
x=2  风险 0.50  单条梯度 [1, -1]  均值 0
x=3  风险 1.00  单条梯度 [2, 0]  均值 1
```

若第 $k$ 步之前的历史为 $\mathcal F_k$，当前参数 $x_k$ 已由历史决定。独立地重新均匀抽取 $A_{k+1}$，则

$$
\mathbb E[x_k-A_{k+1}\mid\mathcal F_k]=x_k-2=F'(x_k).
$$

这就是随机梯度下降（SGD）用到的条件无偏性。固定历史再取平均很重要，因为后续参数本身也带有前面抽样的影响。若更频繁地抽到读数 3，又不做权重校正，训练目标的中心就会偏移。

## 2. 批量翻倍，噪声小多少？ {#batch}

固定 $x$，独立有放回地抽取 $B$ 次，使用批内平均梯度 $\bar g=x-\bar A$。单条梯度的方差为 1。独立性使交叉协方差消失，于是

$$
\operatorname{Var}(\bar g)=\frac{1}{B^2}\sum_{i=1}^B\operatorname{Var}(x-A_i)=\frac1B.
$$

每条有序路径的概率都是 $2^{-B}$。把所有路径列出来就能算出精确方差，连随机种子都不需要。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/stochastic-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/stochastic-optimization.py" download>下载完整脚本</a>后运行 `python stochastic-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/stochastic-optimization.py)。
:::

<<< @/public/math-for-llms/code/stochastic-optimization.py#batch

```text
批量 1  路径 2  梯度方差 1.000
批量 2  路径 4  梯度方差 0.500
批量 4  路径 16  梯度方差 0.250
批量 8  路径 256  梯度方差 0.125
不放回方差 0  有放回方差 0.5
```

最后一行把批量固定为 2。若每条只能用一次，顺序虽有两种，平均读数却总是 2。有放回时还会抽到 $(1,1)$ 和 $(3,3)$。只报告批量大小，读者无法判断梯度到底有多稳。

实际处理长文本时，相邻 token 的梯度往往相关。若各项方差相同且两两相关系数为 $\rho$，把协方差加回来就得到 $\sigma^2[1+(B-1)\rho]/B$。完全重复同一项不会降低方差。

## 3. 平均参数能到达，单条轨迹呢？ {#noise}

从 $x_0=0$ 开始，每步独立抽一条，用常数学习率 $\eta$ 更新。记 $e_k=x_k-2$ 和 $\xi_{k+1}=A_{k+1}-2$，得到

$$
e_{k+1}=(1-\eta)e_k+\eta\xi_{k+1}.
$$

噪声均值为零，方差为 1。一次取期望得到平均误差按 $1-\eta$ 收缩。再把等式平方，交叉项因为条件均值为零而消失，得到

$$
\mathbb E[e_{k+1}^2]=(1-\eta)^2\mathbb E[e_k^2]+\eta^2.
$$

右边最后一项每步都出现。取 $\eta=1/2$，由等比求和可算出 $\mathbb E[e_k^2]=4(1/4)^k+[1-(1/4)^k]/3$。乘上 $1/2$ 才得到平均超额风险，极限为 $1/6$。

<<< @/public/math-for-llms/code/stochastic-optimization.py#paths

```text
步 6  平均参数 1.96875  平均超额风险 0.167114
步 7  平均参数 1.98438  平均超额风险 0.166779
步 8  平均参数 1.99219  平均超额风险 0.166695
```

![常数步长下，平均超额风险在前几步迅速下降，随后靠近六分之一。](/math-for-llms/figures/stochastic-optimization.svg)

横轴每往右一格，路径数就翻倍。曲线上的点对该时刻的全部可能路径取平均。水平线是递推式给出的长期极限，图中靠近水平线的部分仍在下降。

<MathSteps lesson="stochastic-optimization" title="把每条路径再分成两条">先看第 1 步的两种结果，再去第 8 步。平均参数越来越接近 2，图注里的参数方差是否也趋近于零？</MathSteps>

注意区分 $\mathbb E[F(x_k)]$ 与 $F(\mathbb E[x_k])$。本例二者之差正好是 $\operatorname{Var}(x_k)/2$。把 256 次训练的参数先平均，再汇报这一个模型的损失，会改变评估对象。

## 4. 让后来的样本少推一点 {#decay}

从第 1 次更新起取 $\eta_k=1/k$，递推变为

$$
x_k=\frac{k-1}{k}x_{k-1}+\frac1k A_k
=\frac1k\sum_{j=1}^k A_j.
$$

第一步完全覆盖初值。以后每个新读数虽然只占 $1/k$，旧读数也同时重新分配权重，最终每条等权。估计量无偏，方差为 $1/k$，所以第八步的期望超额风险为 $1/16$。

对两种算法使用完全相同的 256 条八步计划。每条计划恰好看八次读数，范围取全部终点的最小值和最大值。

```text
常数  平均 0.166695  范围 [0.000008, 0.503914]
递减  平均 0.062500  范围 [0.000000, 0.500000]
```

这给出了固定任务和预算下的精确比较。若要追踪一个持续变化的目标，近期读数可能更重要，均匀保留全部历史就有代价。即使目标不变，平均更低也不意味着每条抽样路径都更好。

## 5. 把一个大批次拆开时 {#accumulation}

当显存放不下整批序列时，可以固定模型参数，分多次累积梯度，最后更新一次。若第 $i$ 个微批含 $n_i$ 个有效预测位置，返回的是这些位置的平均梯度 $g_i$，全批平均应为

$$
g=\frac{\sum_i n_i g_i}{\sum_i n_i}.
$$

简单地对微批平均只在等权条件下合适。每个微批都更新一次参数、分别裁剪梯度，或让依赖批统计的运算发生变化，也都会破坏与一次大批更新的等价性。

**动手检查。** 在最后一格增加一种步长 $2/(k+1)$，仍遍历相同的 256 条计划。将新方案放在递减方案之前，保留末行对 $1/k$ 的核验。比较平均值和范围，看看它更偏向早期还是后期读数。

::: warning 常见误区
- 无偏描述的是抽样平均。最优点处单条梯度仍可非零。
- 方差按 $1/B$ 缩小，对应的标准差按 $1/\sqrt B$ 缩小。
- 本节所有风险都以两条训练记录为评价对象，没有测量样本外泛化。
:::

## 本章结论

抽样噪声的一阶均值可以消失，平方影响仍会累积。把平均参数、参数方差和平均损失分开记录，才能判断训练后段究竟还有多少改进空间。

## 检查理解

<details><summary>1 · 经验风险的最小值为什么大于零？</summary>

参数只能给出一个预测，两个读数不同。在 2 处两条记录的平方误差均为 1，损失均为 0.5。

</details>

<details><summary>2 · 在最优点抽到 3，步长为 0.5，会走到哪里？</summary>

梯度为 $-1$，新参数为 $2.5$，超额风险为 $0.125$。

</details>

<details><summary>3 · 有放回抽两次得到平均梯度为零的概率是多少？</summary>

在 $x=2$ 时，四种等概率路径中恰有两种包含不同读数，概率为一半。

</details>

<details><summary>4 · 为什么使用总体方差而非样本方差？</summary>

实验枚举了全部等概率结果，直接按真实概率加权，无需估计未知总体。

</details>

<details><summary>5 · 独立条件下把标准差减半要多少倍批量？</summary>

需要四倍，标准差与批量平方根成反比。

</details>

<details><summary>6 · 常数步长的一般极限是多少？</summary>

对 $0<\eta<2$，令二阶矩递推达到固定点，得到 $\eta/(2-\eta)$。平均超额风险还需除以 2。

</details>

<details><summary>7 · 递减步长为什么能消除初值？</summary>

第一步学习率为 1，旧参数的系数为零。从第二步起递推就是运行平均。

</details>

<details><summary>8 · 两个微批分别有 10 和 30 个有效位置，怎样合并？</summary>

若各自返回位置平均梯度，就给前者 $1/4$、后者 $3/4$ 的权重。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/05-Stochastic-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/05-Stochastic-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/05-Stochastic-Optimization/exercises.ipynb)。
- 站内延伸：[6.3 联合分布](./joint-distributions.md) · [6.6 随机过程](./stochastic-processes.md)。

下一节：[8.6 优化景观](./optimization-landscape.md)，将一个参数拆成两个因子，观察新出现的驻点。
