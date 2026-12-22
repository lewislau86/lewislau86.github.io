---
title: "5.4 · 最优性条件"
description: "从没有有限最优解、整条直线最优到唯一最优解，再用一个分差下界推导 KKT 条件和乘子的含义。"
pageClass: math-book
outline: 2
---

# 5.4 · 最优性条件

[全书目录](./index.md) · [上一节](./backpropagation.md) · [术语表](./glossary.md) · [下一节](./automatic-differentiation.md)

::: tip 本章学习目标
能区分驻点、局部极小与全局极小，利用曲率和凸性判断解的性质，并逐项核对带约束问题的最优性。

**前置：** [5.3 链式法则与反向传播](./backpropagation.md) · [3.7 正定矩阵](./positive-definite.md)。

**实践方式：** [optimality-conditions.ipynb](/math-for-llms/notebooks/optimality-conditions)（打开实验室可逐格运行） · <a href="/math-for-llms/code/optimality-conditions.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

假设训练日志连续几轮都显示梯度接近零。现在能宣布找到了最好的参数吗？先来看看同一张小模型换三个训练目标，最优解的数量会从零变到无穷多，最后又变成一个。

沿用输入 2、分差 $g=2w+b$、甲的概率 $p=\sigma(g)$。先只看目标为甲的损失 $L_A$，再看甲乙各出现一次的平均损失 $M$。

$$
L_A(g)=\ln(1+e^{-g}),\qquad
M(g)=\tfrac12\left[L_A(g)+L_A(-g)\right].
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/optimality-conditions.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/optimality-conditions.py" download>下载完整脚本</a>后运行 `python optimality-conditions.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/optimality-conditions.py)。
:::

```text
分差  -2  只看甲 2.126928  均值 1.126928
分差   0  只看甲 0.693147  均值 0.693147
分差   1  只看甲 0.313262  均值 0.813262
分差   2  只看甲 0.126928  均值 1.126928
分差  10  只看甲 0.000045  均值 5.000045
```

只看甲时，$L_A'(g)=p-1<0$ 对每个有限分差都成立。继续增加分差总能再好一点。零是下确界（infimum），任何有限参数都取不到它。这就解释了一种梯度很小的情形，参数沿着一个方向越走越远，损失曲线越来越平。

## 1. 梯度为零能证明什么？ {#stationary}

换到两条记录的均值，[上一节](./backpropagation.md#branches)算出 $M'(g)=p-1/2$。当 $g<0$ 时它为负，当 $g>0$ 时它为正。所以分差的全局最小点是 $g=0$。翻译回参数空间，$(0,0)$、$(1,-2)$ 和所有满足 $b=-2w$ 的点都给出同一个最小值 $\ln2$。

一般地，若某点在一个足够小的邻域内不比其他可行点差，称为局部极小点。若对整个可行域都成立，称为全局极小点。若附近其他可行点的值都更大，则是严格局部极小点。上面的直线上，每一点都是全局极小点，沿着直线挪一点还会得到相同的值，所以没有一个是严格的。

设 $f$ 在无约束内点 $x_*$ 可微。若 $x_*$ 是局部极小点，沿任意方向 $v$ 考察 $\phi(t)=f(x_*+tv)$，一元函数 $\phi$ 在零处有局部极小值。因此

$$
0=\phi'(0)=\nabla f(x_*)^\top v
\quad\text{对所有 }v\text{ 成立}.
$$

于是 $\nabla f(x_*)=0$。这是一阶必要条件。反过来，梯度为零的点叫驻点（stationary point），还可能是极大点或鞍点。

## 2. 在驻点附近看二阶项 {#second}

假设 $f$ 在附近二阶连续可导。继续求 $\phi''(0)=v^\top H_f(x_*)v$。若它在某个方向为负，沿这个方向走足够短的一步就能下降。因而局部极小点的海森矩阵必须半正定。再从[二阶泰勒公式](./jacobian-and-hessian.md#taylor)看，若驻点处最小特征值严格为正，二次项在所有方向都有统一的正下界 $\lambda_{\min}\lVert\Delta\rVert^2/2$，足以压住更高阶余项。

| 原点附近的函数 | 海森矩阵特征值 | 原点的性质 |
| --- | --- | --- |
| $x^2+y^2$ | $2,2$ | 严格极小 |
| $-x^2-y^2$ | $-2,-2$ | 严格极大 |
| $x^2-y^2$ | $2,-2$ | 鞍点 |
| $x^2+y^4$ | $2,0$ | 严格极小 |
| $x^2-y^4$ | $2,0$ | 鞍点 |

最后两行有完全相同的梯度和海森矩阵。沿 $y$ 轴走一步，决定方向的是四次项。所以遇到零特征值时，先找出对应方向，再回原函数检查。

## 3. 用二次代价挑出一个解 {#regularize}

如果希望同一分差下优先选择范数小的参数，可以给两个参数都加上二次代价。记 $\theta=(w,b)^\top$，$a=(2,1)^\top$。

$$
F(\theta)=M(a^\top\theta)+\tfrac12\lVert\theta\rVert_2^2.
$$

<<< @/public/math-for-llms/code/optimality-conditions.py#ridge

```text
参数 (-1, 2)  均值 0.693147  加罚后 3.193147
参数 (0, 0)  均值 0.693147  加罚后 0.693147
参数 (0.5, -1)  均值 0.693147  加罚后 1.318147
参数 (1, -2)  均值 0.693147  加罚后 3.193147
```

现在原点同时让均值最小、二次代价为零，其他点至少要多付正的二次代价，因此原点是唯一全局最优解。这里为了看清几何关系，同时惩罚权重和偏置，系数固定为 1。

还可以从曲率读出更一般的结论。凸集上的可微凸函数满足

$$
f(y)\ge f(x)+\nabla f(x)^\top(y-x).
$$

每一个切平面都托在整张曲面下方。若 $\nabla f(x)=0$，它给出的就是全局下界。二阶连续可导函数在整个欧氏空间上海森矩阵处处半正定，即可沿任意线段证明这条不等式。若右侧还能统一加上 $m\lVert y-x\rVert^2/2$，其中 $m>0$，就称为 $m$ 强凸。

本例 $H_F=I+p(1-p)aa^\top$，特征值为 $1$ 和 $1+5p(1-p)$，全部落在 $[1,9/4]$ 中。下界说明强凸，上界说明梯度的变化速度有界，即梯度满足 $9/4$ 的利普希茨条件。两个常数分别描述最低曲率和最高曲率。

## 4. 若必须让甲领先呢？ {#constraint}

现在加一条人为的要求，分差至少为 $c$。当 $c=1$ 时，刚找到的原点不能用了。先不碰不等式，把分差固定为某个 $g$，想想哪一对参数最省代价。

将 $\theta$ 正交分解成沿 $a$ 的部分和垂直部分。垂直部分不改变分差，却会增加范数，故最省的选择为

$$
\theta_g=\frac{g}{a^\top a}a
=\begin{bmatrix}2g/5\\g/5\end{bmatrix},
\qquad F(\theta_g)=M(g)+g^2/10.
$$

也可以用拉格朗日乘子（Lagrange multiplier）推一次。固定分差后只需最小化范数代价，写成 $\lVert\theta\rVert^2/2+\lambda(g-a^\top\theta)$，对 $\theta$ 求导得 $\theta=\lambda a$，套回等式得 $\lambda=g/5$。等式约束的乘子没有符号限制。

剩下的一元目标在零处最小，在正半轴严格递增。放回 $g\ge c$ 后，最优分差就是 $g_*=\max(0,c)$。

![下界小于零时最优值保持不变，下界为正后最优值上升，切线的斜率就是乘子。](/math-for-llms/figures/optimality-conditions.svg)

横轴是允许的最低分差，纵轴是每次重新求解后的最小目标值。沿左半段移动时，原点始终可行。看右侧标出的切线，斜率回答了把限制再收紧一点要多付多少代价。

<<< @/public/math-for-llms/code/optimality-conditions.py#solution

```text
下界 -1  解 (0, 0)  乘子 0.000000  目标 0.693147
下界 0  解 (0, 0)  乘子 0.000000  目标 0.693147
下界 0.5  解 (0.2, 0.1)  乘子 0.222459  目标 0.749077
下界 1  解 (0.4, 0.2)  乘子 0.431059  目标 0.913262
下界 1.5  解 (0.6, 0.3)  乘子 0.617574  目标 1.176413
```

<MathSteps lesson="optimality-conditions" title="收紧分差下界，追踪最优点">对照下界为负、刚好为零和大于零的三种情形。约束刚好取等号时，乘子一定大于零吗？</MathSteps>

## 5. 用四条条件验算边界解 {#kkt}

把约束统一写成 $h(\theta)=c-a^\top\theta\le0$，拉格朗日函数为 $\mathcal L=F+\mu h$。对于这个可微凸问题，约束仿射，且可以取 $g>c$ 得到严格可行点。最优解与相应的乘子满足以下 Karush–Kuhn–Tucker 条件，简称 KKT 条件。

| 条件 | 本例要检查什么 |
| --- | --- |
| 原始可行 | $c-g\le0$ |
| 对偶可行 | $\mu\ge0$ |
| 互补松弛 | $\mu(c-g)=0$ |
| 驻点条件 | $\nabla F-\mu a=0$ |

下界为 1 时，$\theta_*=(0.4,0.2)^\top$，$\nabla F=(p-1/2+1/5)a$，从而 $\mu=0.431059$（取六位小数）。目标梯度并不为零。向负梯度走会立刻违反下界。所有可行的微小位移都满足 $a^\top\Delta\ge0$，因此 $\nabla F^\top\Delta\ge0$。

为什么这四条在这里足够？固定这样的 $\mu$，$\mathcal L$ 对 $\theta$ 凸，驻点就是它的全局最小点。对任一可行 $\theta$ 有

$$
F(\theta)\ge\mathcal L(\theta,\mu)
\ge\mathcal L(\theta_*,\mu)=F(\theta_*).
$$

第一步用可行性和乘子的符号，最后一步用互补松弛。取 $\inf_\theta\mathcal L(\theta,\mu)$ 就得到一个对偶下界，这里它恰好达到原问题的最优值。一般非凸问题中，满足 KKT 未必全局最优，主张必要性也要检查约束资格条件。

**动手核对。** 最后一格把下界 1 分别增减 $10^{-5}$，每次重新求解，再对两个最优值作中心差分。

```text
最优值斜率 0.431059  乘子 0.431059
```

在 $c>0$ 时，最优值为 $V(c)=M(c)+c^2/10$，求导恰好得到 $p(c)-1/2+c/5$。这里的乘子度量收紧限制的边际代价。若把约束的单位换掉，乘子的数值也会随之改变。

::: warning 常见误区
- 小梯度可能出现在趋向无穷远的序列上。先检查下确界能否取到。
- 在一个点看到半正定，不能据此宣布函数在整个定义域上凸。
- 约束有余量时乘子必须为零。反过来，乘子为零也可能正好卡在边界，例如 $c=0$。
:::

## 本章结论

解题时先写清目标和可行域，再决定用哪一种最优性条件。无约束可微内点看梯度与曲率，凸性把局部信息扩展到全局，遇到边界就要把约束的方向也算进去。

## 检查理解

<details><summary>1 · 只看甲时，分差为 10 已经很大，为什么仍不是最优解？</summary>

继续增加分差还能严格降低损失。零只是下确界，没有有限分差能取到它。

</details>

<details><summary>2 · 均值的最优分差唯一，参数为什么不唯一？</summary>

所有满足 $2w+b=0$ 的参数都产生这个分差。单个输入无法区分沿等高线的参数。

</details>

<details><summary>3 · 海森矩阵有零特征值，能排除严格极小点吗？</summary>

不能。$x^2+y^4$ 在原点严格极小，沿 $y$ 轴的二阶导数却为零。

</details>

<details><summary>4 · 二次代价让两个特征值怎样变化？</summary>

海森矩阵加上单位阵，两个特征值各增加 1。原来平坦的方向也有了正曲率。

</details>

<details><summary>5 · 下界为 1 时，为什么不直接选权重 0.5、偏置 0？</summary>

它也能给出分差 1，但二次代价为 0.125，最小范数解的代价只有 0.1。

</details>

<details><summary>6 · 下界刚好为零，哪条约束取等号，乘子多大？</summary>

原点让分差等于下界。原目标梯度也为零，所以乘子为零。

</details>

<details><summary>7 · 若将约束改写为两倍的原式，乘子如何换算？</summary>

为保持拉格朗日项和驻点条件不变，乘子要除以 2。

</details>

<details><summary>8 · 把下界从 1 提到 1.01，怎么快速估计代价？</summary>

用局部线性近似，最优值约增加 $0.431059\times0.01\approx0.00431$。精确值需代入新的下界重新算。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/04-Optimality-Conditions/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/04-Optimality-Conditions/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/04-Optimality-Conditions/exercises.ipynb)。
- 回看 [正交分解](./orthogonality.md) · [正定矩阵](./positive-definite.md) · [海森矩阵与方向曲率](./jacobian-and-hessian.md#hvp)。

下一节用同一个程序算出损失、梯度与方向曲率。[5.5 自动微分 →](./automatic-differentiation.md)
