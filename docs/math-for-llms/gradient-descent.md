---
title: "8.2 · 梯度下降"
description: "为什么第一步占优的学习率到第八步却落后？沿两个主方向拆解误差，推导稳定区间，比较精确线搜索与回溯。"
pageClass: math-book
outline: 2
---

# 8.2 · 梯度下降

[全书目录](./index.md) · [上一节](./convex-optimization.md) · [术语表](./glossary.md) · [下一节](./second-order-methods.md)

::: tip 本章学习目标
能从负梯度推出更新式，读懂损失下降时参数仍在振荡的原因，并按曲率和计算预算选择步长。

**前置：** [8.1 凸优化](./convex-optimization.md) · [5.1 偏导数](./partial-derivatives.md)。

**实践方式：** [gradient-descent.ipynb](/math-for-llms/notebooks/gradient-descent)（打开实验室可逐格运行） · <a href="/math-for-llms/code/gradient-descent.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

你有八次更新机会。两套方案都从损失 6.5 出发，第一套一步降到 1.58，第二套只降到 4.16。现在淘汰第二套，会错过什么？

沿用两个读数的校准问题，设参数为 $z=(x,y)^\top$，目标为

$$
f(z)=\tfrac12[(x-2)^2+9(y-1)^2],\qquad
g=\nabla f(z)=(x-2,9(y-1))^\top.
$$

训练时常常只能拿到当前位置的损失和梯度。先用这两样信息决定往哪里走，再利用这个例子的解析解检查每一步。

## 1. 给定位移预算，朝哪边走？ {#direction}

沿单位方向 $u$ 移动一小段 $h$，损失的一阶变化为 $h g^\top u$。由柯西–施瓦茨不等式，$g^\top u\ge-\lVert g\rVert_2$。当 $g\ne0$，取 $u=-g/\lVert g\rVert_2$ 达到下界。

如果允许位移随斜率一起缩小，可以给较大的位移加上代价，最小化局部模型

$$
g^\top d+\frac{1}{2\eta}\lVert d\rVert_2^2.
$$

对 $d$ 求导得 $g+d/\eta=0$，所以梯度下降（gradient descent，GD）的更新是 $z_{k+1}=z_k-\eta g_k$。学习率 $\eta$ 把梯度换成位移，实际走过的距离为 $\eta\lVert g_k\rVert_2$。这里用的是欧氏距离，改动位移的计价方式，最陡方向也会跟着变。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/gradient-descent.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/gradient-descent.py" download>下载完整脚本</a>后运行 `python gradient-descent.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/gradient-descent.py)。
:::

<<< @/public/math-for-llms/code/gradient-descent.py#step

从原点出发，更新给出 $(2\eta,9\eta)$。若想一次命中 $x=2$，需要 $\eta=1$。若想一次命中 $y=1$，需要 $\eta=1/9$。只用一个数控制两边就得取舍。

## 2. 振荡和发散的分界在哪里？ {#stability}

把两个坐标都改写成与答案的差 $e_x=x-2$、$e_y=y-1$。每走一步，

$$
e_{x,k+1}=(1-\eta)e_{x,k},\qquad
e_{y,k+1}=(1-9\eta)e_{y,k}.
$$

在曲率为 $\lambda$ 的方向上，误差反复乘同一个因子。因子为负说明越过了目标，绝对值决定偏差是否变大。要让任何初值都收敛，需要两个因子绝对值都小于 1，交集是 $0<\eta<2/9$。

| 学习率 | 纵向因子 | 纵坐标的行为 |
| --- | --- | --- |
| $1/9$ | $0$ | 一步到位 |
| $0.2$ | $-0.8$ | 每次换边，距离缩小两成 |
| $2/9$ | $-1$ | 在两个位置间来回 |
| $0.25$ | $-1.25$ | 每次换边，距离增加四分之一 |

在实验第二格固定起点和更新次数，只改变学习率。这里没有抽样噪声。

```text
步长 0.111111  一步 1.580247  八步 0.303801
步长 0.200000  一步 4.160000  八步 0.182959
步长 0.222222  一步 5.709877  八步 4.535869
步长 0.250000  一步 8.156250  八步 159.892161
```

![两种稳定步长从相同损失出发，九分之一先领先，0.2 在第八步前反超。](/math-for-llms/figures/gradient-descent.svg)

纵轴取损失的常用对数，便于看清两条线在低损失区域的交点。先看第一步。九分之一立刻消去了代价更高的纵向误差，之后只剩横向误差，每次保留 $8/9$。再看另一条线，两个方向的误差绝对值都只保留 $0.8$，所以总损失每次恰好乘 $0.64$。前者的起步优势逐渐用完。

<MathSteps lesson="gradient-descent" title="逐步看纵向误差换边">把进度退到第 1 步，再连续走两步。先只看纵向误差的符号，再对照最右边的损失。</MathSteps>

[![从左下方的共同起点沿折线追踪。右图虽反复越过目标，误差幅度仍递减；两幅图保持相同坐标尺度。](/math-for-llms/figures/gradient-descent-intuition.svg)](/math-for-llms/figures/gradient-descent-intuition.svg)

从左下方的共同起点沿折线追踪。右图虽反复越过目标，误差幅度仍递减；两幅图保持相同坐标尺度。

<MathLens lesson="gradient-descent" figure="gradient-descent-intuition" />

## 3. 不知道最优点时怎样保证下降？ {#descent}

如果梯度是 $L$-利普希茨连续的，沿位移积分可得[光滑性上界](./convex-optimization.md#curvature)。代入 $d=-\eta g$ 得到下降引理的直接推论

$$
f(z-\eta g)\le f(z)-\eta(1-L\eta/2)\lVert g\rVert_2^2.
$$

只要梯度非零，$0<\eta<2/L$ 就保证下降。这个界对一般光滑目标给出充分条件，对本例沿最陡的坐标轴还能取到等号。若再有 $\mu$-强凸性，取 $\eta=1/L$ 并使用 $\lVert g\rVert^2\ge2\mu(f-f_*)$，得到

$$
f(z_k)-f_*\le(1-\mu/L)^k(f(z_0)-f_*).
$$

条件数 $\kappa=L/\mu$ 越大，这个上界缩小得越慢。本例 $\kappa=9$。对正定二次型还可以直接最小化最坏方向的误差倍率。让两端的因子大小相等、符号相反，解 $1-\eta\mu=-(1-\eta L)$，得 $\eta=2/(L+\mu)=0.2$。

这里优化的是每步最坏方向的收缩率。如果只在乎眼前这一步，并且知道当前梯度主要落在哪个方向，答案会不同。

## 4. 愿意多算几次损失，能换来什么？ {#search}

把 $\phi(\eta)=f(z-\eta g)$ 当作一元函数。对海森矩阵固定为 $H$ 的正定二次型，有 $\phi'(\eta)=-g^\top g+\eta g^\top Hg$。令它为零，在起点得到

$$
\eta_{\rm exact}=\frac{g^\top g}{g^\top Hg}=\frac{85}{733}.
$$

此时新梯度与旧梯度正交。每次都沿当前直线做到最低，仍可能在狭长谷底两侧折返。一般目标也未必能显式算出这个比值。

Armijo 回溯从一个候选学习率开始，要求实际下降至少达到线性模型预测下降的一部分 $c$，即 $f(z-\eta g)\le f(z)-c\eta\lVert g\rVert^2$。不够就把候选减半。

<<< @/public/math-for-llms/code/gradient-descent.py#search

```text
精确步长 0.115962  一步损失 1.571623
回溯接受 0.125  试算 4 次  损失 1.601562
```

这里试了 $1,1/2,1/4,1/8$。实现为便于阅读重复计算了起点值，实际可缓存。比较算法时，还要把四个候选点的前向计算计入成本。

## 5. 换成神经网络后，哪些结论还能用？ {#momentum}

大模型训练中的梯度通常来自一个小批量。若每次试算都换一批文本，目标的改变会混入步长的效果。多次前向也很贵，实践中常按更新次数[调度学习率](./learning-rate-schedules.md)，同时保留过去的方向。

例如动量法的一种约定是 $v_{k+1}=\beta v_k+g_k$，$z_{k+1}=z_k-\eta v_{k+1}$，初始 $v_0=0$。连续同向的分量会累积，交替反向的分量会部分抵消。若把新梯度再乘 $1-\beta$，速度的尺度也变了，比较学习率前先对齐约定。引入速度后要跟踪两项状态，前面的单因子稳定界不能直接套用。

**动手检查。** 把实验第二格的更新次数从 8 增加到 16，保留相同起点。先预测哪两组会逼近零，再核对边界步长的损失是否向 4.5 靠近。打印末步结果时记得同步改掉“八步”这个标签。

::: warning 常见误区
- 参数越过目标也可能越来越接近它。要看误差倍率的绝对值。
- 损失连续下降几步不能证明收敛。学习率 $2/9$ 的纵向损失会一直停在 4.5。
- 强凸条件下的全局速度保证不能直接用来估计 Transformer 需要多少步。
:::

## 本章结论

学习率决定各个曲率方向如何收缩。单步下降、长期收缩和每次更新花掉的计算量是三种不同的选择依据。下一节允许两个方向分别利用自己的曲率。

## 检查理解

<details><summary>1 · 梯度为零时，单位负梯度方向如何定义？</summary>

分母为零，无法归一化。普通梯度步给出零位移，还需结合凸性或局部曲率判断驻点。

</details>

<details><summary>2 · 为什么 0.2 会越过纵向目标？</summary>

$9\eta=1.8$，纵向误差乘以 $-0.8$，下一步符号翻转。

</details>

<details><summary>3 · 学习率等于 2/9 时，从原点出发损失趋于多少？</summary>

横向误差趋零，纵向误差绝对值一直为 1，所以极限是 $9/2$。

</details>

<details><summary>4 · 若起点纵坐标恰好为 1，学习率 0.25 会怎样？</summary>

在精确算术下纵向误差一直为零，横向误差乘 $0.75$，这条特殊轨迹可以收敛。

</details>

<details><summary>5 · 如何从两个极端曲率得到 0.2？</summary>

平衡 $1-\eta$ 和 $9\eta-1$，得 $10\eta=2$。中间曲率对应的绝对倍率不会更大。

</details>

<details><summary>6 · 精确线搜索为什么得到正交梯度？</summary>

沿旧方向的一元导数为 $-g_{\rm new}^\top g_{\rm old}$，内部极小点处它等于零。

</details>

<details><summary>7 · 把回溯条件里的 c 调大有什么效果？</summary>

同一候选步需要实现更多预测下降，接受条件变严，可能需要更多次缩步。

</details>

<details><summary>8 · 八次更新的结果能说明验证集性能吗？</summary>

这里只在同一个确定性训练目标上比较，未使用独立验证样本。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/02-Gradient-Descent/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/02-Gradient-Descent/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/02-Gradient-Descent/exercises.ipynb)。
- 站内延伸：[5.4 最优性条件](./optimality-conditions.md) · [8.5 随机优化](./stochastic-optimization.md)。

下一节：[8.3 二阶方法](./second-order-methods.md)，用曲率把两个方向的尺度分别校准。
