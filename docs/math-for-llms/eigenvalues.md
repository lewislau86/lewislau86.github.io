---
title: "3.1 · 特征值与特征向量"
description: "从两次读数得到一个方阵，沿和与差两个方向算出特征值，解释幂迭代何时有效、重根为何会带来意外增长。"
pageClass: math-book
outline: 2
---

# 3.1 · 特征值与特征向量

[全书目录](./index.md) · [上一节](./subspaces.md) · [术语表](./glossary.md) · [下一节](./svd.md)

::: tip 本章学习目标
能手算二阶方阵的特征对，用特征基计算矩阵幂，并判断幂迭代的结果是否可信。

**前置：** 复习 [2.4 行列式](./determinants.md) 和 [2.6 零空间与正交补](./subspaces.md#four)。

**实践方式：** [eigenvalues.ipynb](/math-for-llms/notebooks/eigenvalues)（预览代码和输出） · <a href="/math-for-llms/code/eigenvalues.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

把输入 $(3,1)^\top$ 送进上一章的仪器，读数是 $(3,1,4)^\top$。现在每个输入通道都把自己参与过的读数加起来，第一个得到 $3+4=7$，第二个得到 $1+4=5$。

再重复一次，$(7,5)$ 变成 $(19,17)$。两个分量都大了许多，差却一直是 2。能不能跳过中间步骤，直接写出第 100 次的结果？

## 1. 为什么要先回到二维？

仪器的矩阵 $A$ 有三行两列。它把二维输入变成三维输出，不能直接把结果再送进同一个 $A$。按原路汇总用的是转置，整个过程由一个方阵描述。

$$
A=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix},
\quad G=A^\top A=\begin{bmatrix}2&1\\1&2\end{bmatrix}.
$$

$G$ 的每个元素都是 $A$ 的两列之间的点积，这种矩阵叫格拉姆矩阵（Gram matrix）。沿 $(1,1)$ 试一次，两路都变成了 3。沿 $(1,-1)$ 试一次，第三个读数为零，两路原样返回。

![沿和方向的向量伸长三倍，沿差方向的向量保持原长度。](/math-for-llms/figures/eigenvalues.svg)

蓝段是输入，绿色标出变换后的线段和终点。右边两段完全重合。两图中，向量都留在原来那条过原点的直线上。

## 2. 从不变直线到特征方程

对方阵 $G$，若非零向量 $v$ 和标量 $\lambda$ 满足

$$
Gv=\lambda v,
$$

就称 $v$ 为特征向量（eigenvector），$\lambda$ 为对应的特征值（eigenvalue）。负值会使箭头反向，零值会把整条直线压到原点。把 $v$ 乘以任意非零常数，仍是同一个特征值的特征向量。

怎样不靠猜找到它们？把等式移项得到 $(\lambda I-G)v=0$。要有非零解，系数矩阵必须不可逆。利用上一章的行列式判据，

$$
\det(\lambda I-G)
=(\lambda-2)^2-1=(\lambda-3)(\lambda-1).
$$

先取 $\lambda=3$，第一行给出 $v_1-v_2=0$。取 $\lambda=1$，得到 $v_1+v_2=0$。每个根对应的零空间叫特征空间（eigenspace），它还包括零向量。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/eigenvalues.py" download>完整实验脚本</a>。运行 `python eigenvalues.py`，或在 [Notebook](./notebooks/eigenvalues.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/eigenvalues.py#roots

```text
特征值 3.0 输入 (1, 1) 输出 (3, 3)
特征值 1.0 输入 (1, -1) 输出 (1, -1)
```

有两道便宜的验算。对角元素之和叫迹（trace），这里是 $4=3+1$。行列式是 $3=3\times1$。一般方阵的特征值按代数重数计入，和等于迹，积等于行列式，必要时在复数域计数。

## 3. 把一百次乘法改成两个数的幂

记 $v_+=(1,1)^\top$、$v_-=(1,-1)^\top$。它们线性无关，任意二维向量都能展开成这两项。起点恰好是 $2v_++v_-$，所以

$$
G^kx=2\cdot3^kv_++1^kv_-.
$$

第 100 次两个读数便是 $2\cdot3^{100}+1$ 和 $2\cdot3^{100}-1$。第一项同时加到两边，差只由第二项决定。若用浮点数存储这样大的读数，末尾的 1 可能已经无法分辨，见[第 1 章的舍入实验](./number-systems.md#rounding)。

把特征向量依次放进 $V$ 的列，把对应特征值放进对角阵 $\Lambda$，两条特征方程合在一起就是 $GV=V\Lambda$。只要列向量构成基，就有

$$
G=V\Lambda V^{-1},\qquad G^k=V\Lambda^kV^{-1}.
$$

这叫对角化（diagonalization）。右端先换坐标，在每条轴上分别缩放，再换回来。中间相邻的 $V^{-1}V$ 全部抵消。

### 对称性带来的好处

若实对称矩阵有两个不同特征值 $\lambda,\mu$，对应向量为 $v,w$，则

$$
\lambda v^\top w=(Gv)^\top w=v^\top Gw=\mu v^\top w.
$$

因此 $v^\top w=0$。实对称矩阵的谱定理（spectral theorem）进一步保证，所有特征值都是实数，即便有重根，也能在每个特征空间内选出单位正交基。于是可以取 $V=Q$，用 $Q^\top$ 代替求逆。

## 4. 只关心最强方向时怎么办？ {#power}

假设矩阵很大，只能反复调用一次矩阵乘向量。每次乘完把向量除以长度，可以避免坐标快速膨胀。这叫幂迭代（power iteration）。本例中，只要初值含有和方向分量，差方向与和方向的系数比每轮缩小到原来的三分之一。

怎么知道接近了目标？给定非零候选 $x$，选一个倍数 $\rho$ 让 $\lVert Gx-\rho x\rVert_2$ 尽可能小。这正是[沿直线投影](./vectors.md#projection)，所以

$$
\rho(x)=\frac{x^\top Gx}{x^\top x}.
$$

这个数叫瑞利商（Rayleigh quotient）。再量一次残差长度，能看出「只差一个倍数」近似得如何。

<<< @/public/math-for-llms/code/eigenvalues.py#power

<MathSteps lesson="eigenvalues" title="从第一根坐标轴出发做幂迭代">从头播放，比较瑞利商与残差的变化。将初值改为差方向再运行 Notebook。</MathSteps>

第五次归一化后，瑞利商约为 2.99997，残差长度仍约为 0.00823。若恰好从单位差方向起步，残差一开始就是零，得到的却是较小的特征值。对实对称矩阵，最大模特征值唯一且初值在该方向投影非零时，归一化迭代才有这里的主方向保证。负的主特征值还会让符号来回翻转。

## 5. 两个相同的根，能找到两条轴吗？

看一个只改动单位阵右上角的例子。

$$
J=\begin{bmatrix}1&1\\0&1\end{bmatrix},
\quad J^k=\begin{bmatrix}1&k\\0&1\end{bmatrix}.
$$

特征多项式为 $(\lambda-1)^2$，根出现两次，称代数重数为 2。但 $(J-I)v=0$ 要求第二个分量为零，特征空间维数即几何重数只有 1。找不到两条独立特征向量，因而不能对角化。这是一个二阶若尔当块（Jordan block）。

让它反复作用在 $(0,1)$ 上，每一步都把第二个分量加到第一个上，结果是 $(k,1)$。所以判断固定线性递推 $h_{k+1}=Bh_k$ 的稳定性时要格外注意边界。谱半径 $\max_i|\lambda_i|$ 小于 1 时所有初值都趋向零，等于 1 时还要检查单位圆上的若尔当块。逐层使用不同权重的网络还需分析实际矩阵乘积。

::: warning 常见误区
- 零向量对任意倍数都满足等式，所以定义要求特征向量非零。
- 特征值相同的两个矩阵可以有不同的幂。对比单位阵和本节的 $J$。
- 对非对称矩阵，最大特征值的模通常不能直接给出一次乘法的最大长度放大倍数。
:::

## 本章结论

构造 $G=A^\top A$ 后，读数的和与差分开演化。可对角化时，每根特征轴只需要算一次标量幂。观察幂迭代时，瑞利商给出候选值，残差检验该候选方向。

## 检查理解

<details><summary>1 · 为什么不能直接给三行两列的 A 写特征方程？</summary>

$Av$ 有三个分量，$\lambda v$ 只有两个。要先构成同一个空间上的算子。

</details>

<details><summary>2 · 向量 (−2, 2) 对应哪个特征值？</summary>

它是差方向的 $-2$ 倍。代入得到原向量，特征值为 1。

</details>

<details><summary>3 · 已知二阶矩阵的迹为 4，一个特征值为 3，另一个是多少？</summary>

另一个为 $4-3=1$，行列式应为 3。

</details>

<details><summary>4 · 输入 (3, 1) 做两次汇总得到什么？</summary>

$2\cdot 3^2v_++v_-=(19,17)^\top$。

</details>

<details><summary>5 · 为什么可以把归一化后的特征向量矩阵转置当逆用？</summary>

本例对称，两个不同特征值的方向正交。归一化后 $Q^\top Q=I$，而且 $Q$ 是方阵。

</details>

<details><summary>6 · 从差方向出发，能靠增加迭代次数找到和方向吗？</summary>

精确运算下不能。差方向在每一步都留在自己的特征空间内。

</details>

<details><summary>7 · 二维单位阵的特征值 1 有几条独立特征向量？</summary>

有两条线性无关的特征向量可作基。整个平面都是它的特征空间。

</details>

<details><summary>8 · 平面转过 90 度有实特征方向吗？</summary>

没有。任何非零实向量都会与原向量垂直。其特征方程为 $\lambda^2+1=0$，在复数域有根 $\pm i$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/01-Eigenvalues-and-Eigenvectors/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/01-Eigenvalues-and-Eigenvectors/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/01-Eigenvalues-and-Eigenvectors/exercises.ipynb)。
- 回看 [2.4 行列式与条件数](./determinants.md#conditioning) · [2.5 矩阵的秩](./matrix-rank.md)。

下一节回到长方形的 $A$，看看为什么伸长倍数是 $\sqrt3$ 而非 3。[3.2 奇异值分解 →](./svd.md)
