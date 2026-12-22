---
title: "3.7 · 正定矩阵"
description: "沿两条特征方向观察二次型从正定经过奇异到不定，手算舒尔补、乔列斯基因子、对数行列式与白化。"
pageClass: math-book
outline: 2
---

# 3.7 · 正定矩阵

[全书目录](./index.md) · [上一节](./matrix-norms.md) · [术语表](./glossary.md) · [下一节](./matrix-decompositions.md)

::: tip 本章学习目标
能用二次型、特征值和顺序主子式判断正定性，解释乔列斯基分解为什么能做，以及对角平移的代价。

**前置：** [3.1 谱定理](./eigenvalues.md) · [3.6 条件数](./matrix-norms.md#condition)。

**实践方式：** [positive-definite.ipynb](/math-for-llms/notebooks/positive-definite)（预览代码和输出） · <a href="/math-for-llms/code/positive-definite.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

把仪器的两列都换成 $(1,0,1)^\top$。每列单独测，长度平方都是 2，读数看起来很正常。可是沿 $(1,-1)^\top$ 输入，两路会完全抵消。怎样从一张两行两列的表中看出这样的盲区？

## 1. 用一个标量检查整条方向

本节讨论实对称矩阵。给定 $G$，函数 $q(x)=x^\top Gx$ 叫二次型（quadratic form）。只考虑非零输入，可以按它的符号分类。

| 条件 | 名称 | 记号 |
| --- | --- | --- |
| 每个方向都严格为正 | 正定（positive definite） | $G\succ0$ |
| 每个方向都非负 | 半正定（positive semidefinite） | $G\succeq0$ |
| 每个方向都严格为负 | 负定（negative definite） | $G\prec0$ |
| 有正方向也有负方向 | 不定（indefinite） | 无统一的正负次序 |

正定包含在半正定内。若至少一条非零方向给出零值，且没有负值，就称为奇异半正定。若所有值都非正，则称为半负定。

拿上一节的原仪器 $A$，令 $G=A^\top A$。把括号换一下就得到

$$
x^\top Gx=(Ax)^\top(Ax)=\lVert Ax\rVert_2^2.
$$

所以格拉姆矩阵总是半正定。又因为原仪器的前两项能直接读出输入，$Ax=0$ 只能意味着 $x=0$。这就证明原来的 $G$ 正定。换成开头两列完全相同的仪器，满列秩条件消失，格拉姆矩阵只剩半正定。

## 2. 对角不变，交叉项能有多大？ {#boundary}

让非对角元从 0 开始增长：

$$
G_t=\begin{bmatrix}2&t\\t&2\end{bmatrix},
\qquad q_t(x,y)=2x^2+2txy+2y^2.
$$

从正交的和、差方向看，两个特征值是 $2+t$ 和 $2-t$。沿单位差方向，交叉项是负的。它最终会压过两项平方。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/positive-definite.py" download>完整实验脚本</a>。运行 `python positive-definite.py`，或在 [Notebook](./notebooks/positive-definite.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/positive-definite.py#family

![非对角元从一增至三，差方向的二次型从正值降为零，再变为负值。](/math-for-llms/figures/positive-definite.svg)

每组柱子都是沿两根单位特征向量的测量。横线对应零。中间的橙点落到线上，意味着整条差方向已经没有代价。右边橙点落到线下，说明这张矩阵已经不可能写成实矩阵的 $A^\top A$。

<MathSteps lesson="positive-definite" title="增大两列之间的交叉项">找出行列式变成零的那一帧，再看下一帧的最小特征值。</MathSteps>

允许 $t$ 取负数时，两根轴的角色可以交换。正定的完整范围是 $-2<t<2$。这还解释了协方差表的限制，若两项方差都是 2，协方差的绝对值就不能超过 2。

## 3. 不求所有特征值也能判断吗？

实对称矩阵写成 $G=Q\Lambda Q^\top$，令 $c=Q^\top x$，二次型就变成 $\sum_i\lambda_i c_i^2$。所以正定当且仅当全部特征值为正。另一条路线是直接配方。对 $a>0$，

$$
ax^2+2bxy+dy^2
=a\left(x+\frac ba y\right)^2
+\left(d-\frac{b^2}{a}\right)y^2.
$$

第二项的系数是消去第一个变量后留下的舒尔补（Schur complement）。它等于行列式除以 $a$。因此二阶实对称矩阵的正定条件为 $a>0$ 且 $ad-b^2>0$。若第二项为负，取 $x=-by/a$ 就能当场给出反例。

多维时沿左上角依次扩大子矩阵，每一级行列式叫顺序主子式（leading principal minor）。西尔维斯特判据（Sylvester's criterion）要求它们全部严格为正。直观上，每次配方得到的主元，正是相邻两级顺序主子式的比值，第零级约定为 1。

这个判据若直接把严格大于改为大于等于，就可能出错。对角阵 $\operatorname{diag}(0,-1)$ 的两个顺序主子式都是零，第二个坐标方向却为负。用主子式判断半正定时，需要检查所有主子式非负。

## 4. 把配方写成三角矩阵 {#chol}

正定还等价于存在对角严格为正的下三角矩阵 $L$，使 $G=LL^\top$。这叫乔列斯基分解（Cholesky factorization）。对角取正使这个因子唯一。反过来，$L$ 可逆时，$\lVert L^\top x\rVert^2$ 对非零 $x$ 恒正。

把 $t=1$ 代回去，比较矩阵乘积的三个位置，依次得到

$$
l_{11}=\sqrt2,\qquad l_{21}=1/\sqrt2,\qquad
l_{22}=\sqrt{2-l_{21}^2}=\sqrt{3/2}.
$$

<<< @/public/math-for-llms/code/positive-definite.py#chol

```text
下三角 [[1.41421, 0], [0.70711, 1.22474]]
对数行列式 1.098612
```

最后一个根号里正是刚才的舒尔补。若把平方根留在对角阵上，还可以写成 $G=L_0DL_0^\top$，其中 $L_0$ 的对角都是 1，本例 $D=\operatorname{diag}(2,3/2)$。对称不定问题可考虑带主元交换的分块形式，$D$ 可能包含二阶块。

再对照 [3.5 中的上三角矩阵](./orthogonality.md#qr)。因为 $A=QR$，所以 $A^\top A=R^\top R$。在 $R$ 对角取正的约定下，$L=R^\top$。两次推导算到同一组数字有了原因。

## 5. 三个可以复用因子的地方

**求解。** 要解 $Gx=b$，先解 $Ly=b$，再解 $L^\top x=y$。两次都能按行代入，同一个因子可以给多个右端复用。

**算对数行列式。** 三角阵的行列式是对角元之积。于是 $\log\det G=2\sum_i\log L_{ii}$。本例等于 $\log 3$，无需先形成可能上溢或下溢的长乘积。

**白化。** 设零均值向量 $z$ 的协方差为 $G$。解 $Ly=z$，新协方差就是 $L^{-1}GL^{-\top}=I$。这和 [PCA 白化](./pca.md)都能得到单位协方差，但坐标方向可以不同。Notebook 用同一个三角求解函数逐列复核这个等式。

## 6. 对角加一点数会改变什么？

开头重复列产生的格拉姆矩阵有两个特征值 4 和 0。加上 $\alpha I$ 后，每个特征值都增加 $\alpha$，特征方向不变。取 $\alpha=0.01$ 时，最小特征值为 0.01，条件数为 401。改成 1，条件数降为 5。

这种操作也会改变答案。在最小二乘里，解 $(A^\top A+\alpha I)x=A^\top z$ 等价于最小化 $\lVert Ax-z\rVert^2+\alpha\lVert x\rVert^2$，即岭回归（ridge regression）的目标。它对较大的输入系数额外收费。若原矩阵已有负特征值，平移量还必须超过最负特征值的绝对值才能正定。

::: warning 常见误区
- 对角元素全正只检查了坐标轴，每个斜方向仍要受到约束。
- 一般矩阵的左右因子不可随意交换。分解 $G=LL^\top$ 时，用于白化的是解 $Ly=z$。
- 本节小程序按浮点主元的符号分支。接近奇异时，舍入可能使符号变化，应结合尺度、残差和条件数分析。
:::

## 本章结论

对实对称矩阵，二次型恒正、全部特征值为正、顺序主子式全正、存在正对角乔列斯基因子，是同一件事的四种检查办法。对格拉姆矩阵，先问原矩阵有没有非零的零空间，往往最直接。

## 检查理解

<details><summary>1 · 零向量的二次型总是零，为什么还能叫正定？</summary>

正定只要求对每一个非零向量严格为正。

</details>

<details><summary>2 · 原仪器输入 (3, 1) 的二次型是多少？</summary>

输出 $(3,1,4)$ 的长度平方为 $9+1+16=26$。

</details>

<details><summary>3 · 当 t 等于 −2 时，哪个方向代价为零？</summary>

和方向的特征值是 $2+t=0$，所以 $(1,1)$ 及其倍数的二次型为零。

</details>

<details><summary>4 · 当 t 等于 3，怎样给出一个负值？</summary>

取 $(1,-1)$，得到 $2-6+2=-2$。沿对应的单位向量取值为 $-1$。

</details>

<details><summary>5 · 原矩阵的第二个舒尔补是多少？</summary>

$2-1^2/2=3/2$，正好是 $l_{22}$ 的平方。

</details>

<details><summary>6 · 行列式为正的实对称矩阵一定正定吗？</summary>

不一定。$-I_2$ 的行列式为 1，两个特征值却都是负数。

</details>

<details><summary>7 · 对奇异半正定矩阵加任意正数倍的单位阵会怎样？</summary>

所有特征值一起增大，最小值从零变成该正数，矩阵变为正定。

</details>

<details><summary>8 · 若已知 L 的对角是 2 和 3，原矩阵行列式是多少？</summary>

$\det(LL^\top)=(2\times3)^2=36$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/07-Positive-Definite-Matrices/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/07-Positive-Definite-Matrices/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/07-Positive-Definite-Matrices/exercises.ipynb)。
- 对照 [2.4 对数行列式](./determinants.md) · [3.5 薄 QR](./orthogonality.md#qr)。

下一节把这些因子真正用到求解里，比较三条计算路线。[3.8 矩阵分解 →](./matrix-decompositions.md)
