---
title: "3.4 · 线性变换"
description: "用两次测量恢复一张矩阵，沿和与差换基，推导转置如何传递读出权重，再看偏置和非线性改变了什么。"
pageClass: math-book
outline: 2
---

# 3.4 · 线性变换

[全书目录](./index.md) · [上一节](./pca.md) · [术语表](./glossary.md) · [下一节](./orthogonality.md)

::: tip 本章学习目标
能从基向量的像写出矩阵，分清变换和坐标表示，解释前向乘矩阵与反向乘转置的关系。

**前置：** [2.2 矩阵的列](./matrix-operations.md#columns) · [3.3 主轴与坐标](./pca.md#scores)。

**实践方式：** [linear-transformations.ipynb](/math-for-llms/notebooks/linear-transformations)（预览代码和输出） · <a href="/math-for-llms/code/linear-transformations.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

手里有一台只能试两次的仪器。每次输入两个实数，返回三个读数。有人提议先试 $(1,1)$，再试 $(2,2)$，看看输出是否翻倍。这确实能检验一个性质，但即使事先知道仪器是线性的，两次机会也浪费了一次。为什么？

## 1. 两次测量该选什么？

线性变换（linear transformation）$T$ 保持加法和数乘。合起来，对任意标量 $a,b$ 与向量 $u,v$，有

$$
T(au+bv)=aT(u)+bT(v).
$$

取系数全为零，立即得到 $T(0)=0$。再把输入写成 $x=x_1e_1+x_2e_2$，其中 $e_1,e_2$ 是标准基。知道 $T(e_1)$ 和 $T(e_2)$ 就知道了所有输出。上一章仪器给出两列

$$
a=(1,0,1)^\top,\qquad b=(0,1,1)^\top.
$$

所以标准坐标下的矩阵是 $A=[a\ b]$。这解释了为什么矩阵的每一列都有明确的物理含义。也可以选两条别的独立输入。开头那两条共线，只能确定一条直线上的行为。

反过来，有限次试验不足以证明一台未知仪器处处线性。可以构造一个在所有试验点取零、在别处非零的非线性修正项。这里的恢复依赖于事先给定的线性假设。

## 2. 换坐标以后矩阵要跟着变 {#basis}

选取第 3.1 节的两条特征向量 $p_1=(1,1)^\top$、$p_2=(1,-1)^\top$。有意保留它们的原长度，方便心算。把两根轴放成列，令

$$
P=\begin{bmatrix}1&1\\1&-1\end{bmatrix},\qquad
x=Pc,\quad c=P^{-1}x.
$$

$P$ 的方向很重要。给定新坐标 $c$，乘 $P$ 就把两个系数分配回原坐标。因为 $P^2=2I$，反向换算要乘 $P/2$。原输入 $(3,1)$ 在新基下是 $(2,1)$。送入仪器得到

$$
y=A(Pc)=(AP)c,\quad
AP=\begin{bmatrix}1&1\\1&-1\\2&0\end{bmatrix}.
$$

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/linear-transformations.py" download>完整实验脚本</a>。运行 `python linear-transformations.py`，或在 [Notebook](./notebooks/linear-transformations.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/linear-transformations.py#basis

```text
新坐标 (2.0, 1.0)
新矩阵 ((1, 1), (1, -1), (2, 0)) 读数 (3.0, 1.0, 4.0)
```

![原坐标与新坐标分别配上 A 和 AP，沿两条路径得到同一组三维读数。](/math-for-llms/figures/linear-transformations.svg)

先遮住右侧的结果，分别算上、下两路。下路矩阵最后一行的第二项为零，新坐标的第二个分量可以随意变化而不影响第三项。

<MathSteps lesson="linear-transformations" title="固定和方向，只动差方向">先看第三项，再看前两项。想一想每帧的输入差为什么改变了 2。</MathSteps>

若输出侧的基也变了，用 $S$ 把新输出坐标还原为原输出。等式成为 $Sd=APc$，从而新矩阵为 $S^{-1}AP$。当 $T$ 从一个空间映回自身，且两侧共用同一套新基，才写成 $P^{-1}AP$，这叫相似变换（similarity transformation）。对角化就是把新基选成特征向量。

[![蓝、绿箭头分别是矩阵的两列。右图把标准基与网格一起变换，格点的新位置由两列的线性组合确定。](/math-for-llms/figures/linear-transformations-intuition.svg)](/math-for-llms/figures/linear-transformations-intuition.svg)

蓝、绿箭头分别是矩阵的两列。右图把标准基与网格一起变换，格点的新位置由两列的线性组合确定。

<MathLens lesson="linear-transformations" figure="linear-transformations-intuition" />

## 3. 一个方向能否恢复？

变换的核（kernel）由所有满足 $T(x)=0$ 的输入组成。像（image）由所有能达到的输出组成。这就是矩阵语言里的零空间和列空间。有限维情形有

$$
\dim\ker T+\dim\operatorname{im}T=\dim V,
$$

其中 $V$ 是输入空间。把核的一组基扩充为输入空间的基，新增那部分的像恰好构成输出像空间的基。它们能张成所有输出，因为核分量消失了。若这些像还有非平凡线性关系，原来的新增向量就能组合出核中的向量，这与扩充后的基线性无关这一事实矛盾。

本例核只有零向量，因此不同输入总能区分。可达输出却必须满足 $y_3=y_1+y_2$。取前两项的矩阵 $B$ 满足 $BA=I_2$，而 $AB$ 会把任意读数改成 $(y_1,y_2,y_1+y_2)$。它是一个投影，却未必是最近点投影。对冲突记录 $(3,1,7)$，它给出 $(3,1,4)$，与[正交投影](./subspaces.md#projection)的 $(4,2,6)$ 不同。

## 4. 为什么反向会遇到转置？ {#dual}

现在只想知道读数的加权和。用 $w=(2,-1,3)^\top$ 定义标量函数 $\ell(y)=w^\top y$。这种把向量线性送到标量的函数称线性泛函（linear functional），所有这样的函数组成对偶空间（dual space）。

把仪器接在前面，复合得到输入上的泛函：

$$
\ell(Ax)=w^\top Ax=(A^\top w)^\top x.
$$

输出的第三个读数同时用了两路输入，权重 3 就会同时加到两个输入权重上，得到 $(5,2)^\top$。于是先测量再加权和直接在输入侧算 $5x_1+2x_2$ 完全等价。

<<< @/public/math-for-llms/code/linear-transformations.py#dual

```text
输入侧权重 (5, 2)
先测后加权 17 先移权重 17
```

对标量损失 $L$，用列向量表示欧氏梯度。很小的输入变化 $\Delta x$ 引起的损失变化，一阶近似为 $(\nabla_y L)^\top A\Delta x$。把刚才的 $w$ 换成 $\nabla_y L$，就得到 $\nabla_x L=A^\top\nabla_y L$。这一推导适用于长方形矩阵，也不要求反函数存在。

## 5. 偏置与局部线性化

若第三个读数始终多 1，函数为 $f(x)=Ax+b$，其中 $b=(0,0,1)^\top$。零输入已不返回零，这是仿射变换（affine transformation）。两条记录相减时偏置抵消，故 $f(x+h)-f(x)=Ah$ 对任意 $h$ 精确成立。

在可微的非线性层附近，只能保证局部展开

$$
f(x+h)=f(x)+J_f(x)h+o(\lVert h\rVert).
$$

雅可比矩阵 $J_f(x)$ 把微小位移映到输出位移，余项与位移长度之比趋于零。对两层复合，前向位移先乘第一层的雅可比，再乘第二层的。把乘积转置，作用次序反过来，这正是反向传播沿计算路径倒走的原因。

::: warning 常见误区
- 过原点是线性变换的必要条件。函数 $t\mapsto t^2$ 也过原点，但不保持数乘。
- 换基时要同时更新坐标和矩阵。只把 $(3,1)$ 换成 $(2,1)$ 再沿用 $A$，读数一定不同。
- 转置把读出权重送回输入侧。要从读数恢复输入，还需检查可达性和唯一性。
:::

## 本章结论

选定基后，线性变换由基向量的像完全决定。换基可以让某些关系变得显眼，例如本例中差方向不影响第三项。转置则告诉我们，每个读数的权重怎样分配回输入。

## 检查理解

<details><summary>1 · 输入 (1, 1) 与 (1, −1) 能否完成两次测量？</summary>

可以。两列组成的矩阵行列式为 $-2$，它们构成一组基。

</details>

<details><summary>2 · 给定新坐标 (2, −1)，原输入是多少？</summary>

计算 $2p_1-p_2=(1,3)^\top$。

</details>

<details><summary>3 · 为什么 AP 的第二列第三项为零？</summary>

第二根基是 $(1,-1)$，两个分量相加抵消。

</details>

<details><summary>4 · 输出也换基，为什么左边用逆矩阵？</summary>

$S$ 把新坐标变成旧坐标。$APc$ 已经是旧输出坐标，要用 $S^{-1}$ 取回新坐标。

</details>

<details><summary>5 · 本例的变换是一一对应到整个三维空间吗？</summary>

它是单射，但像只有二维。限制陪域为合法读数平面后才是一一对应。

</details>

<details><summary>6 · 只给第三项权重 1，输入侧权重是多少？</summary>

$A^\top(0,0,1)^\top=(1,1)^\top$。两路各贡献一次。

</details>

<details><summary>7 · 仿射层的偏置会怎样影响它对输入的雅可比？</summary>

固定偏置对输入的导数为零，所以该层的雅可比仍是 $A$。偏置会改变下游非线性层接收的值。

</details>

<details><summary>8 · 先作用 A 再作用 B，转置后怎样传权重？</summary>

$(BA)^\top w=A^\top(B^\top w)$。先把权重传过 $B$，再传过 $A$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/04-Linear-Transformations/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/04-Linear-Transformations/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/04-Linear-Transformations/exercises.ipynb)。
- 回看 [1.3 函数复合与逆映射](./functions-and-mappings.md) · [2.6 输入与输出空间](./subspaces.md#four)。

下一节给坐标轴加上单位长度和相互垂直的条件，看看能省去哪些计算。[3.5 正交与标准正交 →](./orthogonality.md)
