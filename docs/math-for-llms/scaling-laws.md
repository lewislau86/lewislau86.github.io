---
title: "15.8 · 规模定律"
description: "从一个可复算的幂律假设推导预算最优点，区分经验拟合、计算约束和部署成本。"
pageClass: math-book
outline: 2
---

# 15.8 · 规模定律

[全书目录](./index.md) · [上一节](./fine-tuning.md) · [术语表](./glossary.md) · [下一节](./efficient-inference.md)

::: tip 本章学习目标
从一个可复算的幂律假设推导预算最优点，区分经验拟合、计算约束和部署成本。

**前置：** [5.4 最优性条件](./optimality-conditions.md) · [15.6 大规模训练](./training-at-scale.md)。

**实践方式：** [scaling-laws.ipynb](/math-for-llms/notebooks/scaling-laws)（打开实验室可逐格运行） · <a href="/math-for-llms/code/scaling-laws.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

假设你买到一笔固定训练算力。方案甲用小模型把资料反复读，方案乙用更大的模型只读一部分。只看参数量无法判断哪一个验证损失更低。要做比较，至少需要一条预算约束和一份关于收益的假设。

## 1. 把不能消掉的损失单独写出来

记 $N$ 为模型参数规模，$D$ 为训练词元量，二者先按给定单位归一化。一个常用的经验形式是

$$
L(N,D)=E+A N^{-\alpha}+B D^{-\beta}.
$$

$E$ 是该拟合形式下的渐近项。其余两项分别描述参数有限和数据有限的代价。系数和指数都要由相同评测口径下的实验估计。若 $\alpha=1/2$，参数量扩大四倍只会让参数项减半，总损失还保留另外两项。

## 2. 固定一个乘积，问题变成一维

对同一类密集架构，在参数矩阵乘法占主要开销时，可用 $C\approx kND$ 作粗略计算预算。令 $P=C/k$，于是 $D=P/N$。本节人为设定 $P=64$、$E=1$、$A=2$、$B=1$、两个指数都取一半：

$$
L(N)=1+\frac{2}{\sqrt N}+\frac{\sqrt N}{8}.
$$

取 $N=8$ 时两项约为 0.707 和 0.354。取 $N=16$ 时，参数项降到 0.5，数据项升到 0.5。若再加倍至 32，两项交换了在 8 时的数值，损失又上升了。

[![沿横轴增加参数，参数项下降、数据项上升。总损失还加了固定下限 1；当前预算和玩具公式下，最低点在参数 16、数据 4。](/math-for-llms/figures/scaling-laws.svg)](/math-for-llms/figures/scaling-laws.svg)

沿横轴增加参数，参数项下降、数据项上升。总损失还加了固定下限 1；当前预算和玩具公式下，最低点在参数 16、数据 4。

## 动手实验 · 固定计算预算，交换参数和数据 {#lab}

每一行都满足参数单位乘数据单位等于 64。先找表中最优行，再用导数求出的连续最优值作独立核对。

<MathSteps lesson="scaling-laws" title="固定计算预算，交换参数和数据">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/scaling-laws.md)。</MathSteps>

<<< @/public/math-for-llms/code/scaling-laws.py#model

下面是脚本的实际输出，前四列依次为参数单位、数据单位、参数项、总损失。

```text
2  32  1.414  2.591
4  16  1.000  2.250
8  8  0.707  2.061
16  4  0.500  2.000
32  2  0.354  2.061
```

## 3. 最优点为什么落在这里

对 $\log N$ 求导相当于对 $N$ 求导再乘 $N$。在固定预算下，参数项随之下降，数据项上升。导数为零的条件是

$$
\alpha A N^{-\alpha}=\beta B D^{-\beta}.
$$

把 $D=P/N$ 代回，得到

$$
N_* = \left(\frac{\alpha A}{\beta B}\right)^{1/(\alpha+\beta)}
P^{\beta/(\alpha+\beta)},\qquad D_*=P/N_*.
$$

系数和指数均为正时，两项关于对数规模的二阶导数都为正，所以这是唯一连续极小点。代入本例得到 $N_*=16,D_*=4$。只有指数相同时，两项本身才需要相等。

## 4. 拿到真实曲线后如何复核

先固定词表、验证集和损失单位，再记录每次训练实际经过的词元数与计算量。应当在多个预算下改变参数和数据的比例。若每个实验总是按相同比例同时加大二者，很难区分收益分别来自哪里。

Kaplan 和 Chinchilla 两条研究路线都讨论资源分配，实验覆盖的模型、数据预算和拟合方案有所不同。把其中一个结论换成固定的“每个参数必须配多少词元”，会忽略这些前提。实际拟合时保留一组较大预算作外推检查，并报告不同初始化的离散程度。若 $E$ 未知，直接对总损失取对数再拟合直线还会引入曲率。

## 5. 为什么上线模型未必选训练最优点

若模型将被调用很多次，可用 $C_{\rm total}=C_{\rm train}+Q C_{\rm request}$ 作第一版总成本账。较小模型多训练一段时间，可能增加训练成本却降低每次请求成本。若更贵的训练方案多花 100 个成本单位，每次请求省 0.01 个单位，需一万次请求才能抵消差额。决策之前还要检查质量门槛和延迟限制。

::: warning 常见误区
这是自设函数的解析实验。表中没有训练真实模型，不能据此给出某类大模型的最优参数量或实测收敛规律。
:::

## 本章结论

固定预算时，应比较多分一点算力给参数和数据分别能带来多少边际收益。最优比例取决于拟合函数和部署目标。

## 检查理解

<details><summary>1 · 本例预算乘积提高到 256，连续最优点在哪里？</summary>

参数单位为 32，数据单位为 8。两项都随预算平方根增长。

</details>

<details><summary>2 · 把渐近项从 1 改成 2 会改变最优点吗？</summary>

不会。它在所有配置上加同一个常数。

</details>

<details><summary>3 · 重复阅读同一批数据能直接当成新增独立数据吗？</summary>

不能。处理词元数会增加，但重复程度会改变有效信息量和估计出来的数据收益。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/08-Scaling-Laws/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/08-Scaling-Laws/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/08-Scaling-Laws/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/scaling-laws.md) · [打开静态图](/math-for-llms/figures/scaling-laws.svg)。

[下一节 · 15.9 高效注意力与推理 →](./efficient-inference.md)
