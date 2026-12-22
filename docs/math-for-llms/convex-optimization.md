---
title: "8.1 · 凸优化"
description: "从两个读数的平方误差出发，用弦、切平面和海森矩阵辨认凸性，再把梯度范数换算成最优差距的上下界。"
pageClass: math-book
outline: 2
---

# 8.1 · 凸优化

[全书目录](./index.md) · [上一节](./regression-analysis.md) · [术语表](./glossary.md) · [下一节](./gradient-descent.md)

::: tip 本章学习目标
能区分凸集、凸函数、强凸性与光滑性，用一阶下界证明全局最优，并解释梯度多小时才值得停。

**前置：** [5.4 最优性条件](./optimality-conditions.md) · [3.7 正定矩阵](./positive-definite.md)。

**实践方式：** [convex-optimization.ipynb](/math-for-llms/notebooks/convex-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/convex-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

假设你正在校准两个读数。第一个通道直接显示参数 $x$，目标是 2。第二个通道把参数 $y$ 放大三倍，目标是 3。如果两边的参数都差一个单位，调错哪边更贵？

把两条残差平方后相加，按惯例乘上 $1/2$，得到本章反复使用的训练目标。写 $z=(x,y)^\top$，从原点开始。

$$
f(z)=\frac12\big[(x-2)^2+9(y-1)^2\big].
$$

这个例子刻意把答案放在眼前。两个读数同时命中时，$z_*=(2,1)^\top$，损失为零。接下来可以拿这个已知答案检验每一个判断，包括当我们假装不知道答案时，靠梯度能判断多少。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/convex-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/convex-optimization.py" download>下载完整脚本</a>后运行 `python convex-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/convex-optimization.py)。
:::

<<< @/public/math-for-llms/code/convex-optimization.py#objective

```text
点 (0, 0)  损失 6.50  梯度 (-2, -9)
点 (1, 1)  损失 0.50  梯度 (-1, 0)
点 (2, 0)  损失 4.50  梯度 (0, -9)
点 (2, 1)  损失 0.00  梯度 (0, 0)
```

两个中间点离最优点都是 1。纵向偏差的损失却是横向的九倍。这种方向差异将决定下一节允许用多大的学习率。

## 1. 连接两组参数，先看能不能走 {#set}

假设两位同事交来参数 $a,b$，想试试折中方案 $z_t=(1-t)a+tb$，其中 $0\le t\le1$。这里的权重非负且和为 1，这种组合叫凸组合（convex combination）。

若集合 $C$ 中任意两点之间的整条线段都在 $C$ 内，称 $C$ 为凸集（convex set）。两个参数可以任取实数时，可行域为整个平面。若要求 $x,y\ge0$ 且 $x+y=1$，折中后仍然满足这三条要求，得到的是一条闭线段。若只允许从 $(1,0)$、$(0,1)$ 中二选一，中点就违反规则。

再看范数约束。若 $\lVert a\rVert,\lVert b\rVert\le R$，三角不等式给出

$$
\lVert(1-t)a+tb\rVert\le(1-t)\lVert a\rVert+t\lVert b\rVert\le R.
$$

所以整个闭球是凸的。只留下外壳 $\lVert z\rVert=R>0$ 时，取一对相反点就能构造反例。判断凸性时，约束里的等号和不等号值得逐字检查。

## 2. 折中的损失最多有多大？ {#chord}

在凸域上，如果所有 $a,b,t$ 都满足

$$
f((1-t)a+tb)\le (1-t)f(a)+tf(b),
$$

就称 $f$ 为凸函数（convex function）。左边先混合参数再评价，右边先评价两组参数再平均。图形上，沿任一线段截出的曲线都不会高于连接两端的弦。

取 $a=(0,0)$、$b=(2,1)$。沿这条线段，两个残差都乘上 $1-t$，所以曲线是 $6.5(1-t)^2$，弦高是 $6.5(1-t)$。走到一半会得到多少？

<<< @/public/math-for-llms/code/convex-optimization.py#chord

```text
t=0  函数 6.5000  弦 6.5000  差 0.0000
t=0.25  函数 3.6562  弦 4.8750  差 1.2188
t=0.5  函数 1.6250  弦 3.2500  差 1.6250
t=0.75  函数 0.4062  弦 1.6250  差 1.2188
t=1  函数 0.0000  弦 0.0000  差 0.0000
```

![从原点走向最优点时，损失曲线始终在弦下方，两者在中点相差 1.625。](/math-for-llms/figures/convex-optimization.svg)

沿横轴找到一半的位置。弦给出了随机挑一套端点参数、各取一半概率时的期望损失。曲线给出直接采用中间那组参数时的损失。两种操作在这里差了一倍。

<MathSteps lesson="convex-optimization" title="沿线段移动，检查弦与曲线之间的距离">先猜差值最大的地方。再把进度从中点移到另一个端点，观察差值如何回到零。</MathSteps>

一条线段上的数值检查只能验证这个例子。要覆盖任意方向，记 $H=\operatorname{diag}(1,9)$，把两边的平方展开，得到

$$
(1-t)f(a)+tf(b)-f(z_t)
=\tfrac12 t(1-t)(a-b)^\top H(a-b).
$$

当 $a\ne b$ 且 $0<t<1$，右侧严格为正，所以目标严格凸。若有两个不同的最优点，它们的中点就会更好，产生矛盾。这说明一旦最小值能取到，解至多一个。

## 3. 为什么在一个点就能证明全局最优？ {#support}

把凸性不等式移项，除以 $t>0$，再从右侧令 $t$ 趋于零。对可微函数，左边趋于从 $a$ 朝 $b$ 的变化率，得到切平面下界

$$
f(b)\ge f(a)+\nabla f(a)^\top(b-a).
$$

若 $\nabla f(a)=0$，所有可行点的值都至少为 $f(a)$。有约束时还可以再放宽一些，只要每个可行点都满足 $\nabla f(a)^\top(b-a)\ge0$ 就够了。这个判据在 [8.4](./constrained-optimization.md) 会用来检查一组梯度仍然很大的解。

凸性还排除了“在附近最优，远处却有更好解”的情形。假如远处的 $b$ 更好，沿这条线只走任意小的正比例，弦高就已经比起点低，曲线还在弦下方。局部极小的假设因此被推翻。

## 4. 两个曲率常数分别管什么？ {#curvature}

记位移为 $d$。二次函数的[二阶展开](./jacobian-and-hessian.md#taylor)没有余项，扣掉切平面后恰好剩下

$$
R=f(z+d)-f(z)-\nabla f(z)^\top d
=\tfrac12(d_x^2+9d_y^2).
$$

横向走最平，纵向走最陡。对任何非零位移，$2R/\lVert d\rVert^2$ 都是 1 和 9 的加权平均，权重来自两个坐标的平方。

```text
方向 (1, 0)  归一化曲率 1.00
方向 (0, 1)  归一化曲率 9.00
方向 (2, 1)  归一化曲率 2.60
```

一般地，若 $R\ge\mu\lVert d\rVert^2/2$ 且 $\mu>0$，称函数 $\mu$ 强凸（strongly convex）。若梯度满足 $\lVert\nabla f(a)-\nabla f(b)\rVert\le L\lVert a-b\rVert$，称函数 $L$ 光滑（smooth），沿线积分可得 $R\le L\lVert d\rVert^2/2$。

本例可以取 $\mu=1,L=9$，条件数 $\kappa=L/\mu=9$。对二阶连续可导函数，若整个空间的海森矩阵都满足 $\mu I\preceq H(z)\preceq LI$，对每条直线积分两次即可得到这两个界。只在起点测一次曲率，通常无法保证走远后还满足同一上界。

## 5. 梯度多小才算接近最优？ {#gap}

设目标定义在整个欧氏空间，记 $g=\nabla f(z)$。将强凸下界对 $d$ 最小化，配方得到最小值 $f(z)-\lVert g\rVert^2/(2\mu)$。真实最小值至少有这么大。再把 $d=-g/L$ 代入光滑上界，得到一组实际可以到达的候选点。两个方向合起来，

$$
\frac{\lVert g\rVert^2}{2L}\le f(z)-f_*
\le\frac{\lVert g\rVert^2}{2\mu}.
$$

```text
下界 4.722222  真值 6.500000  上界 42.500000
```

原点处 $\lVert g\rVert^2=85$，区间很宽。若只要求损失差不超过 0.005，在这个问题上把梯度范数降到 0.1 以内就足够。换一个强凸常数更小的目标，同一阈值能保证的精度会变差。

## 6. 模型训练里哪些部分仍然凸？ {#model}

固定特征，只训练线性分类头。单条记录的二分类负对数损失是 $\ln(1+e^{-a^\top z})$，其海森矩阵为 $p(1-p)aa^\top$，半正定。非负加权求和仍然凸。若所有参数都加上 $\lambda\lVert z\rVert^2/2$，其中 $\lambda>0$，海森矩阵就有了统一的正下界。

最后一格只看一个可被无限推大的正确分差。分差从 0 增到 8，单条损失从 0.693147 降到 0.000335，任意有限分差仍给出正损失。严格凸可以排除两个不同的最小点，却不能保证存在有限解。

**动手检查。** 将第二通道的放大倍数改为 1，同时把目标读数改为 1，让最优参数保持不动。重新推导梯度和曲率界，预测上下界能否重合，再调整脚本中相应的解析断言。

::: warning 常见误区
- 凸优化要求可行域和最小化目标都满足相应的凸性条件。只查其中一项会漏掉问题。
- 严格凸与强凸的区别在于有没有统一的正二次下界。$x^4$ 严格凸，在原点却没有这样的下界。
- 线性头对固定特征的结论无法直接推广到同时训练全部层的网络。
:::

## 本章结论

弦给出折中参数的损失上界，切平面给出全局下界。强凸性和光滑性进一步把梯度变成可检验的误差范围。下一步用同一组常数决定一次更新可以走多远。

## 检查理解

<details><summary>1 · 第二个读数放大三倍，为什么平方项系数是 9？</summary>

残差为 $3(y-1)$，平方后放大九倍。

</details>

<details><summary>2 · 非负且和为 1 的权重为何构成凸集？</summary>

非负向量的凸组合仍非负，坐标和也保持为 1。

</details>

<details><summary>3 · 走到线段中点，弦高和函数值各是多少？</summary>

弦高为 3.25，实际函数值为 1.625。

</details>

<details><summary>4 · 一条线段上的检查能证明整个函数凸吗？</summary>

不能。定义要求所有线段成立，正文用任意两点之差的二次型补足了证明。

</details>

<details><summary>5 · 两个不同点都达到最小值时，凸函数在线段上怎样变化？</summary>

弦高等于最小值，函数既不能高于弦也不能低于最小值，因此整段都最优。

</details>

<details><summary>6 · 若目标整体乘以 10，条件数会变吗？</summary>

两个曲率常数都乘以 10，比值保持为 9。允许的固定学习率会随之变化。

</details>

<details><summary>7 · 当梯度范数为 0.1 时，本例能保证什么？</summary>

代入强凸上界，当前损失与最小值之差至多为 $0.1^2/2=0.005$。

</details>

<details><summary>8 · 去掉第二个通道，最优点还唯一吗？</summary>

任意满足 $x=2$ 的点都达到零损失。纵向变平，强凸下界消失。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/01-Convex-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/01-Convex-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/01-Convex-Optimization/exercises.ipynb)。
- 回看 [正定矩阵](./positive-definite.md) · [最优性条件](./optimality-conditions.md) · [詹森不等式](./expectation-and-moments.md#jensen)。

沿负梯度走，步子过大时哪一个坐标先失控？[8.2 梯度下降 →](./gradient-descent.md)
