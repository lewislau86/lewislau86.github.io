---
title: "8.6 · 优化景观"
description: "同一个预测拆成两个标量层后，凸目标出现了鞍点和连续的等价解。用截面、特征值与连接路径判断损失图能说明什么。"
pageClass: math-book
outline: 2
---

# 8.6 · 优化景观

[全书目录](./index.md) · [上一节](./stochastic-optimization.md) · [术语表](./glossary.md) · [下一节](./adaptive-learning-rates.md)

::: tip 本章学习目标
能用两条斜线识别坐标轴看不出的鞍点，解释重参数化对曲率的影响，并检查两个低损失解之间的路径。

**前置：** [5.4 最优性条件](./optimality-conditions.md) · [8.3 二阶方法](./second-order-methods.md)。

**实践方式：** [optimization-landscape.ipynb](/math-for-llms/notebooks/optimization-landscape)（打开实验室可逐格运行） · <a href="/math-for-llms/code/optimization-landscape.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

一个只有一个参数的模型要输出 2，损失为 $(w-2)^2/2$。从 $w=0$ 出发，梯度为 $-2$，训练会立刻开始。现在把模型写成两层，第一层乘 $u$，第二层乘 $v$，输入固定为 1。若两层都从零开始，第一步会发生什么？

## 1. 同一个输出对应多少套参数？ {#factor}

用 $uv$ 替换 $w$，得到

$$
f(u,v)=\tfrac12(uv-2)^2,\qquad
\nabla f=(uv-2)\begin{pmatrix}v\\u\end{pmatrix}.
$$

乘积等于 2 就能做到零损失。另一个让两个偏导都为零的办法，是让两个因子都等于零。此时残差仍然很大，但每一层的梯度都要乘上另一层的权重。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/optimization-landscape.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/optimization-landscape.py" download>下载完整脚本</a>后运行 `python optimization-landscape.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/optimization-landscape.py)。
:::

<<< @/public/math-for-llms/code/optimization-landscape.py#model

```text
点 (0, 0)  损失 2  梯度范数 0
点 (1, 2)  损失 0  梯度范数 0
点 (2, 1)  损失 0  梯度范数 0
点 (-1, -2)  损失 0  梯度范数 0
```

只看最后一列，四组参数完全一样。要判断原点的性质，得问附近能取到哪些损失值。参数空间里这些高低变化通常称为损失景观（loss landscape）。

## 2. 为什么只试两个坐标轴会漏掉下降方向？ {#slices}

固定 $v=0$，不管 $u$ 多大，乘积始终为零。交换两层也一样。沿坐标轴试探，看到的是两条高度为 2 的水平线。换两条斜线，令 $u=t$，分别取 $v=t$ 和 $v=-t$，

$$
\begin{aligned}
f(t,t)&=2-2t^2+\tfrac12 t^4,\\
f(t,-t)&=2+2t^2+\tfrac12 t^4.
\end{aligned}
$$

两点离原点的欧氏距离都是 $\sqrt2\lvert t\rvert$。对任意充分小的非零 $t$，第一条比 2 低，第二条比 2 高。原点因此是鞍点（saddle point）。

<<< @/public/math-for-llms/code/optimization-landscape.py#slices

```text
t=0  同向 2.00000  反向 2.00000
t=0.5  同向 1.53125  反向 2.53125
t=1  同向 0.50000  反向 4.50000
```

![两条截面在原点具有同样的高度和水平切线，离开原点时一条下降，另一条上升。](/math-for-llms/figures/optimization-landscape.svg)

从横轴的零向左右两侧看。颜色指的是两个因子取同号还是异号，左右指的是 $t$ 的正负。蓝线最低处的精确位置为 $t=\pm\sqrt2$，图中的有限采样点没有恰好落在那里。

还可以直接看海森矩阵

$$
H(u,v)=\begin{pmatrix}v^2&2uv-2\\2uv-2&u^2\end{pmatrix},\qquad
H(0,0)=\begin{pmatrix}0&-2\\-2&0\end{pmatrix}.
$$

两个对角元素全为零。真正决定这里形状的是混合偏导。方向 $(1,1)$ 和 $(1,-1)$ 的特征值分别为 $-2$ 与 $2$。把方向单位化后，这两个数正好是对应的二阶方向导数。

[![先看坐标轴，再看两条斜线。坐标轴上损失不变，沿 v = u 可到零损失曲线，沿 v = −u 则损失增大。](/math-for-llms/figures/optimization-landscape-intuition.svg)](/math-for-llms/figures/optimization-landscape-intuition.svg)

先看坐标轴，再看两条斜线。坐标轴上损失不变，沿 v = u 可到零损失曲线，沿 v = −u 则损失增大。

## 3. 有负曲率，训练就能自动离开吗？ {#escape}

普通梯度下降若从精确原点开始，每一步都是原地不动。试着只改初值，从 $u_0=v_0=0.05$ 开始，两项始终相等。记共同取值为 $a_k$，学习率为 0.2，则

$$
a_{k+1}=a_k[1+0.2(2-a_k^2)].
$$

靠近零时，每次约放大到原来的 1.4 倍。乘积是这个量的平方，所以最初几步参数已有明显相对变化，损失看起来仍然接近 2。

```text
步 6  乘积 0.136039  损失 1.737175
步 8  乘积 0.466359  损失 1.176028
步 10  乘积 1.225882  损失 0.299630
步 12  乘积 1.882359  损失 0.006920
```

<MathSteps lesson="optimization-landscape" title="给鞍点一个同向的小偏移">播放器每两步记录一次。比较第 0 到 2 步和第 8 到 10 步的乘积变化，再看接近目标时梯度怎样回落。</MathSteps>

如果把初值改成 $(a,-a)$，更新仍会留在这条反向直线上，第一项变为 $a[1-0.2(2+a^2)]$，在零附近向原点收缩。扰动朝哪个方向也有关系。若每条训练记录在原点的梯度都为零，仅仅随机抽样同样无法解开这个局面。

## 4. 预测完全相同，为什么有的解更尖？ {#scale}

在 $uv=2$ 的任意一点，残差消失，海森矩阵化为一个外积

$$
H=\begin{pmatrix}v\\u\end{pmatrix}\begin{pmatrix}v&u\end{pmatrix}.
$$

沿 $(u,-v)$ 的曲率是零，另一个特征值为 $u^2+v^2$。前者是等损失曲线的切向，后者衡量在当前坐标单位下最敏感方向的局部弯曲程度。

```text
因子 (0.2500, 8.0000)  最大特征值 64.0625
因子 (1.0000, 2.0000)  最大特征值 5.0000
因子 (1.4142, 1.4142)  最大特征值 4.0000
因子 (2.0000, 1.0000)  最大特征值 5.0000
因子 (8.0000, 0.2500)  最大特征值 64.0625
```

让第一层乘一个非零常数 $c$，第二层除以它。整个线性模型对任意输入的预测都不变，最大特征值却变成 $c^2u^2+v^2/c^2$，甚至可以任意大。若只凭这一个数给模型的泛化能力排序，同一个函数会得到互相矛盾的评价。

在低秩更新 $\Delta W=BA$ 中也有类似的自由度。对可逆的中间变换 $R$，$(BR)(R^{-1}A)=BA$。分析参数扰动时，要说明比较的是哪个参数空间、每层尺度和扰动半径。

## 5. 插值曲线鼓起来，两个解就隔开了吗？ {#path}

连接 $(1,2)$ 和 $(2,1)$。线性插值为 $(1+t,2-t)$，乘积是 $2+t(1-t)$，中点产生额外误差。另一种走法让第一项照旧，第二项取 $2/(1+t)$。

```text
比例 0  直线 0.000000  曲线 0.000000
比例 0.25  直线 0.017578  曲线 0.000000
比例 0.5  直线 0.031250  曲线 0.000000
比例 0.75  直线 0.017578  曲线 0.000000
比例 1  直线 0.000000  曲线 0.000000
```

第二条路径说明两点在同一条零损失分支上。若改为连接 $(1,2)$ 与 $(-1,-2)$，任意连续路径中第一项都必须经过零，损失至少有一次达到 2。证明存在低损失路径只需构造一条，证明不存在则必须排除所有可能路径。

**动手检查。** 把第三格初值改成 $u=0.05,v=-0.05$，将末尾的相等断言换成两项互为相反数，并把输出中的“两个因子”改成“第一因子”。先预测乘积会靠近 2 还是 0，再用相同的十二步验证。

::: warning 常见误区
- 在几个方向上看不到变化，不能推出附近处处平坦。
- 零特征值只给出二阶信息。沿直线切向走远仍可能离开等损失曲线。
- 图中横轴是截面参数，播放器展示的是训练时间，两者不能逐点对齐。
:::

## 本章结论

把一个权重拆成两个因子，就会改变驻点、局部曲率和解之间的连接方式。读损失图前先写下参数化与观察方向，再判断图形支持什么结论。

## 检查理解

<details><summary>1 · 损失 f(u,v) = (uv − 2)² / 2 的梯度在哪些点为零？</summary>

所有 $uv=2$ 的点以及原点。若残差非零，两项偏导同时为零只可能是 $u=v=0$。

</details>

<details><summary>2 · f(u,v) = (uv − 2)² / 2 沿两条坐标轴都不变。原点的 Hessian 中，哪一项使同向移动时损失下降？</summary>

混合偏导为 $-2$，同时改变两个因子会出现单独改变一项时不存在的交叉项。

</details>

<details><summary>3 · 对 f(u,v) = (uv − 2)² / 2，用 (1,2) 和 (−1,−2) 的中点检验凸性，结论是什么？</summary>

取 $(1,2)$ 和 $(-1,-2)$，两端损失为零，中点损失为 2，违反弦上界。

</details>

<details><summary>4 · 梯度下降一步后，a 变成 a[1 + 0.2(2 − a²)]。当 a 接近零但不为零时，约放大几倍？</summary>

将 $a^2$ 忽略，更新因子约为 $1+0.2\times2=1.4$。

</details>

<details><summary>5 · 在 f(u,v) = (uv − 2)² / 2 的最优解曲线 uv = 2 上，为什么 Hessian 沿切向有零特征值？</summary>

沿切向的一阶乘积变化为零，残差也为零，所以损失的二阶方向导数为零。

</details>

<details><summary>6 · 约束 uv = 2 时，Hessian 的最大特征值为 u² + v²。它最小是多少，何时取到？</summary>

固定 $uv=2$，由 $u^2+v^2\ge2\lvert uv\rvert=4$，两项绝对值相等时取等。

</details>

<details><summary>7 · 计算 (1,2) 和 (2,1) 的直线中点处的损失 f(u,v) = (uv − 2)² / 2。</summary>

两项都为 1.5，乘积为 2.25，损失为 $0.25^2/2=0.03125$。

</details>

<details><summary>8 · 零损失要求 uv = 2。能否从 (1,2) 沿连续的零损失路径走到 (−1,−2)？</summary>

不能。任一连续连接都要让第一项经过零，此处乘积必为零。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/06-Optimization-Landscape/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/06-Optimization-Landscape/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/06-Optimization-Landscape/exercises.ipynb)。
- 站内延伸：[3.1 特征值与特征向量](./eigenvalues.md) · [8.1 凸优化](./convex-optimization.md)。

下一节：[8.7 自适应学习率](./adaptive-learning-rates.md)，用历史梯度估计不同参数的更新尺度。
