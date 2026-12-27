---
title: "2.3 · 线性方程组"
description: "从两行消元走到三条互相冲突的记录，推导最小二乘、正规方程和岭回归，用残差正交验证最优性。"
pageClass: math-book
outline: 2
---

# 2.3 · 线性方程组

[全书目录](./index.md) · [上一节](./matrix-operations.md) · [术语表](./glossary.md) · [下一节](./determinants.md)

::: tip 本章学习目标
能用消元区分唯一解、无解与无穷多解；能为冲突读数建立最小二乘问题；能通过残差判断解是否最优。

**前置：** 读过 [2.2 矩阵运算](./matrix-operations.md)，知道矩阵的列怎样组合成输出。

**实践方式：** [linear-systems.ipynb](/math-for-llms/notebooks/linear-systems)（预览代码和输出） · <a href="/math-for-llms/code/linear-systems.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

三只表记录了两个输入和它们的和。现在读数是 $3,1,7$。一位同学认为前两个数字最可靠，把 7 改成 4。另一位同学各改一个单位，把记录调成 $4,2,6$。

两种方法改动的绝对值之和都是 3。若代价是误差的平方和，第一种付 9，第二种只付 3。有没有第三种办法，付得比 3 更少？在回答之前，先看看精确解是如何消失的。

## 1. 从两条刚好够用的记录开始 {#eliminate}

假定仪器暂时改为报告「和」与「差」。两个未知数记作 $u,v$，观测为 4 和 2。我们可以把同一组条件写成方程、矩阵或增广矩阵：

$$
\begin{cases}
u+v=4,\\
u-v=2
\end{cases}
\quad\Longleftrightarrow\quad
\begin{bmatrix}1&1\\1&-1\end{bmatrix}
\begin{bmatrix}u\\v\end{bmatrix}
=\begin{bmatrix}4\\2\end{bmatrix}.
$$

把右端接在系数后面，第二行减去第一行：

$$
\left[\begin{array}{rr|r}1&1&4\\1&-1&2\end{array}\right]
\longrightarrow
\left[\begin{array}{rr|r}1&1&4\\0&-2&-2\end{array}\right].
$$

最后一行只剩一个未知数，得到 $v=1$。回到第一行，$u=3$。前半段叫高斯消元（Gaussian elimination），后半段叫回代（back substitution）。每一步都能撤销，所以解集没有变。

允许的初等行变换有三种：交换两行、一行乘非零数、把另一行的倍数加到这一行。对增广矩阵操作时，右端也必须一起变。

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/linear-systems.py" download>完整实验脚本</a>。下载后运行 `python linear-systems.py`，或在 [Notebook](./notebooks/linear-systems.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/linear-systems.py#eliminate

代码用标准库的分数类型做精确运算。每列选来消去其他项的非零数叫主元（pivot）。第一行的首项如果是 0，先换行。这个二元小工具只处理两行方程，第一列全零时直接报告无法唯一求解；一般情形还需要继续查看后面的列。

## 2. 最后一行决定了什么？

保持第一条 $u+v=4$，把第二条改成 $2u+2v=c$。第二行减去第一行的两倍，剩下 $0=c-8$。

| 消元后最后一行 | 读法 | 解集 |
| --- | --- | --- |
| $-2v=-2$ | 出现第二个主元 | 起初的和差问题有唯一解 |
| $0=0$ | 第二条重复第一条 | $c=8$ 时有整条直线的解 |
| $0=1$ | 两条约束矛盾 | $c=9$ 时无解 |

把所有主元下方的元素消成零，得到行阶梯形（REF）。再把主元变成 1，同时消去同一列上方的元素，得到简化行阶梯形（RREF）。没有主元的未知量是自由变量。

若 $c=8$，可以任选 $v=t$，于是

$$
\begin{bmatrix}u\\v\end{bmatrix}
=\begin{bmatrix}4\\0\end{bmatrix}
+t\begin{bmatrix}-1\\1\end{bmatrix}.
$$

第一项是满足右端要求的一个特解，第二项是齐次方程 $Ax=0$ 的解。任意两个特解之差都被 $A$ 送到零，所以「一个特解加全部齐次解」恰好覆盖整个非空解集。

### 看主元，不靠方程条数猜

把系数矩阵中的主元数记作秩 $r$，未知数个数记为 $n$。如果右端加入后产生额外主元，就会有一行左边全零、右边非零。否则至少有一个解。

- $\operatorname{rank}(A)<\operatorname{rank}([A\mid b])$，无解。
- 两个秩都等于 $n$，每个未知量都有主元，解唯一。
- 两个秩相等且小于 $n$，有 $n-r$ 个自由变量，在实数域上有无穷多解。

三条方程也能恰好描述两个未知数。只要第三条是前两条的一致组合，就不会引入矛盾。

## 3. 三只表的冲突怎样分担？ {#fit}

恢复上一节的仪器，记 $x=(u,v)^\top$。对目标 $b$ 和预测 $Ax$，约定残差方向是「记录减预测」：

$$
A=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix},
\quad b=\begin{bmatrix}3\\1\\7\end{bmatrix},
\quad r=b-Ax.
$$

三行一起做消元，第三行减去前两行，出现 $0=3$。精确解不存在。若相信每只表都有同等机会出错，先用等权平方损失，得到最小二乘（least squares）问题：

$$
\min_{u,v}\ (3-u)^2+(1-v)^2+(7-u-v)^2.
$$

先沿一条容易算的路径走。让 $u=3+t$、$v=1+t$，三个残差变为 $-t,-t,3-2t$。

$$
2t^2+(3-2t)^2=3+6(t-1)^2.
$$

<MathSteps lesson="linear-systems" title="同时改动两项，第三条记录能靠近多少？">比较增量为 1 和 1.5 的两帧。精确满足第三条时，总损失反而更高。</MathSteps>

沿这条路径，$t=1$ 最好。可我们只让两个参数同步移动，是否漏掉了「一个多改一点、另一个少改一点」的更好答案？

## 4. 证明没有其他方向能继续改进

设候选解 $x_*=(4,2)^\top$。它的预测是 $(4,2,6)^\top$，残差 $r_*=(-1,-1,1)^\top$。用它与 $A$ 的两列分别做点积，结果都是零。

![三条记录依次为 3、1、7，预测为 4、2、6，残差为负 1、负 1、1。](/math-for-llms/figures/linear-systems.svg)

图中前两行各多预测了 1，最后一行少预测了 1。如果增加第一个参数，第一和第三个读数会一起增加，它们的误差一正一负，恰好抵消一阶变化。第二个参数也一样。

取任意改变量 $h$。由于 $Ah$ 是两列的线性组合，它与残差正交。再用一次[投影的勾股关系](./vectors.md#projection)：

$$
\begin{aligned}
\lVert b-A(x_*+h)\rVert_2^2
&=\lVert r_*-Ah\rVert_2^2\\
&=\lVert r_*\rVert_2^2+\lVert Ah\rVert_2^2\\
&\ge 3.
\end{aligned}
$$

本例 $Ah$ 的前两项就是 $h$ 的两个分量。只要 $h\ne0$，平方和严格增加。因此刚才的答案还是唯一最优解。

[![蓝色平面表示所有可达预测，垂足是最小二乘预测。绿色残差垂直于平面，故沿任何可达方向移动都无法继续减小误差平方。](/math-for-llms/figures/linear-systems-intuition.svg)](/math-for-llms/figures/linear-systems-intuition.svg)

蓝色平面表示所有可达预测，垂足是最小二乘预测。绿色残差垂直于平面，故沿任何可达方向移动都无法继续减小误差平方。

## 5. 不知道答案时，怎样算出它？ {#normal}

把「残差与每一列垂直」写成 $A^\top(b-Ax_*)=0$，整理得到正规方程（normal equations）：

$$
A^\top A x_*=A^\top b
\quad\Longrightarrow\quad
\begin{bmatrix}2&1\\1&2\end{bmatrix}x_*
=\begin{bmatrix}10\\8\end{bmatrix}.
$$

第一式乘 2 减去第二式，得到 $3u=12$。回代得 $v=2$。刚才用来证明的候选解，这次从方程里自己出现了。

<<< @/public/math-for-llms/code/linear-systems.py#fit

```text
拟合参数 4 2 残差 -1 -1 1 平方和 3
```

为什么要求垂直也是必要条件？如果残差与某一列 $a$ 的点积非零，只改变对应参数一个量 $s$，损失变化为 $s^2\lVert a\rVert^2-2s\,a^\top r$。取与点积同号、绝对值足够小的 $s$ 就能降低损失。因此最优时所有列的点积必须为零。

## 6. 换一个问题，答案会怎么变？

**仪器精度不同。** 假设第三只表可靠得多，把第三项的平方误差权重从 1 提到 4。此时目标变为 $2t^2+4(3-2t)^2$，最优共同增量是 $4/3$。前两项的权重仍相等，对给定的增量之和，均分能让这两项的平方和最小。第三项误差缩小到 $1/3$。

**希望参数别太大。** 岭回归（ridge regression）在原目标上加 $\lambda\lVert x\rVert_2^2$，相应方程变成 $(A^\top A+\lambda I)x=A^\top b$。Notebook 里 $\lambda=1$ 时解是 $(11/4,7/4)$，数据误差平方和上升到 $55/8$。参数更短，但对原始记录的拟合变差了。

**矩阵大到不能照抄手算。** 对满列秩矩阵，构造 $A^\top A$ 会让二范数条件数变成原来的平方。实际求最小二乘可以用 QR 分解先取正交坐标，再解三角方程。接近秩亏时，奇异值分解能帮助判断哪些方向可靠。超大稀疏问题还可以选只调用矩阵向量乘法的迭代方法，并检查停止时的残差。

::: warning 常见误区
- 没有精确解仍然可以有唯一的最小二乘解。要分清正在问哪一个问题。
- 有一行 $0=0$ 只说明这行冗余。是否有自由变量还得检查所有未知数列。
- 残差小不保证参数误差小。若矩阵沿某个方向把输入变化压得很小，读数可能不足以分辨它。
:::

## 本章结论

先用消元检查记录是否相容；若不相容，明确每种误差的代价，再求最近的合法预测。开头的平方误差下界就是 3。证明这一点靠的是残差与全部可达变化正交。

## 检查理解

<details><summary>1 · 只给出和为 4，可以确定两个输入吗？</summary>

任取 $t$，$(4-t,t)$ 都满足条件。缺的是另一个独立约束。

</details>

<details><summary>2 · 两式分别为 u+v=4、2u+2v=10，矛盾在哪里？</summary>

第二式减去第一式的两倍，得到 0 等于 2。右端列出现新主元。

</details>

<details><summary>3 · 三条方程、两个未知数，能有唯一精确解吗？</summary>

可以。把本例右端换成 $(3,1,4)^\top$，前两行唯一确定两个未知数，第三行恰好验证它们的和。

</details>

<details><summary>4 · 若把残差定义成预测减记录，解会改变吗？</summary>

不会。残差整体变号，平方和不变，$A^\top r=0$ 也仍然成立。

</details>

<details><summary>5 · 只对第三个读数负责，能选出唯一解吗？</summary>

不能。只要 $u+v=7$，第三个残差就为零。前两项的权重同时变为零后，准则不再区分这条直线上的点。

</details>

<details><summary>6 · 为什么在增量 1.5 处损失不是零？</summary>

第三项完全拟合，但前两项各差 1.5，平方和是 $2\times1.5^2=4.5$。

</details>

<details><summary>7 · 若 A 有一个非零向量 h 满足 Ah=0，最小二乘解会唯一吗？</summary>

不会。给任一最小二乘解加上 $th$，预测不变，损失也不变。所有解却共享同一个最近预测。

</details>

<details><summary>8 · 为什么正的岭惩罚能让正规方程拥有唯一解？</summary>

对任意非零 $z$，$z^\top(A^\top A+\lambda I)z=\lVert Az\rVert^2+\lambda\lVert z\rVert^2>0$。因此方阵没有非零零空间向量，可逆。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/03-Systems-of-Equations/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/03-Systems-of-Equations/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/03-Systems-of-Equations/exercises.ipynb)。
- 对照阅读：[直线上的最近点](./vectors.md#projection) · [伪逆如何读回输入](./matrix-operations.md#inverse)。

正规方程左边的方阵把平面变成了什么形状？下一节：[2.4 行列式 →](./determinants.md)。
