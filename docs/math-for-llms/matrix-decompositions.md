---
title: "3.8 · 矩阵分解"
description: "从零主元和三条冲突记录出发，手算带选主元的 LU、反射 QR 和乔列斯基求解，用残差决定如何验算。"
pageClass: math-book
outline: 2
---

# 3.8 · 矩阵分解

[全书目录](./index.md) · [上一节](./positive-definite.md) · [术语表](./glossary.md) · [下一篇译编](./attention.md)

::: tip 本章学习目标
会对方阵选主元和回代，会用两次反射解最小二乘，能按结构、秩与误差要求选择分解方法。

**前置：** [2.3 最小二乘](./linear-systems.md#fit) · [3.5 正交反射](./orthogonality.md) · [3.7 乔列斯基分解](./positive-definite.md#chol)。

**实践方式：** [matrix-decompositions.ipynb](/math-for-llms/notebooks/matrix-decompositions)（预览代码和输出） · <a href="/math-for-llms/code/matrix-decompositions.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

第 2 章留下三条互相冲突的记录，两个输入各自记为 3 和 1，它们的和却记为 7。我们已经知道最近的合法读数为 $(4,2,6)$。如果下一秒又来一组三条读数，仪器没有变化，还要把前面的计算全部重做吗？

矩阵分解（matrix factorization）把只依赖系数矩阵的工作提前做完。等新的右端到达，剩下的是几次变换和三角方程求解。先从两条完全相容的记录开始。

## 1. 第一个主元为零，方程仍然有解 {#pivot}

假设读到第二项为 1，另一个通道读到第一项的两倍加第二项为 7。系数矩阵和右端为

$$
B=\begin{bmatrix}0&1\\2&1\end{bmatrix},
\qquad b=\begin{bmatrix}1\\7\end{bmatrix}.
$$

第一步若直接用左上角做除数就会失败。交换两行，先用第二行消元，这个例子甚至直接变成了上三角。右端也要从 $(1,7)$ 换成 $(7,1)$。先解出 $x_2=1$，再得 $x_1=(7-1)/2=3$。

一般的部分选主元（partial pivoting）在当前列尚未处理的行中，选绝对值最大的元素作为主元。用 $P$ 记录置换，$L$ 存放消元乘数，$U$ 保存消元后的上三角矩阵。本文采用的顺序是 $PB=LU$。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/matrix-decompositions.py" download>完整实验脚本</a>。运行 `python matrix-decompositions.py`，或在 [Notebook](./notebooks/matrix-decompositions.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/matrix-decompositions.py#lu

```text
行号 [1, 0] 上三角 ((2, 1), (0, 1.0))
```

这里行号从 0 开始，$L=I$。再试一个需要消元的矩阵，把换行前第一行改成 $(1,1)$。换行后乘数为 $1/2$，第二行减去半个第一行，留下 $(0,1/2)$。因此

$$
\begin{bmatrix}2&1\\1&1\end{bmatrix}=
\begin{bmatrix}1&0\\1/2&1\end{bmatrix}
\begin{bmatrix}2&1\\0&1/2\end{bmatrix}.
$$

部分选主元在精确运算中能把消元乘数的绝对值控制在 1 以内。不过消元过程中 $U$ 的元素仍可能增长，不能仅凭做过换行就保证问题良态。完全选主元会在剩余子矩阵里同时找行与列，还要记录列置换并恢复变量顺序。

## 2. 右端变化时，哪些工作可以省掉？

把 $PBx=Pb$ 拆成 $Ly=Pb$ 和 $Ux=y$。下三角阵从上往下做前代（forward substitution），上三角阵从下往上做回代（back substitution）。每行都只剩一个新未知数。对角元素必须非零。

<<< @/public/math-for-llms/code/matrix-decompositions.py#triangular

```text
右端 (1, 7) 解 (3.0, 1.0)
右端 (2, 10) 解 (4.0, 2.0)
```

对稠密 $n$ 阶方阵，分解一次的工作量是 $O(n^3)$，一次前代加回代是 $O(n^2)$。多组右端可以放成多列同时处理。实际的大矩阵实现还会把若干消元步骤合并为分块更新，让主要计算落在矩阵乘法上。这解释了为什么一份二阶教学代码能展示算法，却不能代表高性能库的吞吐量。

## 3. 三条冲突记录不能照搬方阵求解 {#solve}

回到本章的仪器和观测：

$$
A=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix},\qquad
z=\begin{bmatrix}3\\1\\7\end{bmatrix}.
$$

要找的是使 $\lVert Ax-z\rVert_2^2$ 最小的输入。若将 $A$ 和 $z$ 同时左乘一个正交方阵 $H$，对于每个候选输入都有

$$
\lVert HAx-Hz\rVert_2=\lVert H(Ax-z)\rVert_2=\lVert Ax-z\rVert_2.
$$

于是可以放心地把增广矩阵 $[A\mid z]$ 逐列变成三角形。关键在于右端也要跟着反射。

### 第一次反射

取第一列 $a=(1,0,1)^\top$，令 $u=a+\sqrt2e_1$，用 $H=I-2uu^\top/(u^\top u)$。第一列变为 $(-\sqrt2,0,0)^\top$，第二列下方剩下 $(1,1/\sqrt2)^\top$。它的长度为 $\sqrt{3/2}$。

一般取 $u=a+\operatorname{sign}(a_1)\lVert a\rVert e_1$，约定首项为零时取正号。这样首项由两个同号数相加，能避免相近数相减丢掉有效数字。实现时对各列做一次点积和向量更新，无需显式形成整个 $H$。

### 第二次反射

只在最后两行构造反射，将第二列剩余部分压到一个位置。第一列在这两行已经是零，因而不会被改坏。下图每个位置显示两位小数，求解时使用未舍入的值。

![两次同步反射把系数矩阵变成上三角，最后一行的两个系数为零，右端仍约为一点七三。](/math-for-llms/figures/matrix-decompositions.svg)

先看绿色位置，它们是被消掉的系数。再看最后一行的橙色格子，两个系数已经归零，无论如何选输入，这个格子的值都无法匹配。它的平方就是无法消去的那部分误差。

<<< @/public/math-for-llms/code/matrix-decompositions.py#house

```text
QR 解 (4.0, 2.0)
末项平方 3.0
```

<MathSteps lesson="matrix-decompositions" title="对增广矩阵做两次反射">播放器只比较末行各项的绝对值，带符号的数值见上图。注意两列系数依次归零的顺序。</MathSteps>

把两次反射的乘积记作 $Q^\top$。完整 QR 使 $Q^\top A$ 的前两行为上三角 $R$，末行为零。写 $Q^\top z=(c_1,c_2,d)^\top$，那么

$$
\lVert Ax-z\rVert_2^2=
\lVert Rx-c\rVert_2^2+d^2.
$$

这里 $c=(c_1,c_2)^\top$。$A$ 满列秩，令 $Rx=c$ 就能消去第一项。反射的符号约定使这次的 $R$ 对角为负，与第 3.5 节的正对角约定不同。右端同步换号，解保持不变。

## 4. 换一条路线复算

正规方程要求残差与每一列正交。将条件 $A^\top(Ax-z)=0$ 展开：

$$
\begin{bmatrix}2&1\\1&2\end{bmatrix}x
=\begin{bmatrix}10\\8\end{bmatrix}.
$$

左边正是第 3.7 节的正定矩阵，沿用 $G=LL^\top$。先解 $Ly=(10,8)^\top$，得到 $y=(5\sqrt2,\sqrt6)^\top$。再解 $L^\top x=y$，第二行给出 2，第一行给出 4。

```text
正规方程解 (4.0, 2.0)
回代 (4.0, 2.0, 6.0)
```

回到原问题验算。残差 $r=z-Ax=(-1,-1,1)^\top$，满足 $A^\top r=0$，且 $\lVert r\rVert^2=3$。这与反射后的末项平方和第 2 章的几何投影一致。

对本例，$\kappa_2(A)=\sqrt3$，$\kappa_2(A^\top A)=3$。两种方法都容易算准。但如果满列秩矩阵的条件数为 $10^8$，形成正规方程后就变成 $10^{16}$，浮点舍入可能淹没小方向的信息。反射 QR 直接处理原矩阵，可以避开这个额外的平方。

## 5. 给新问题选择路线 {#choice}

| 眼前的问题 | 优先考虑 | 先检查什么 |
| --- | --- | --- |
| 一般可逆方阵，多组右端 | 带选主元的 LU | 换行、主元大小和回代残差 |
| 已有实对称正定方阵 | 乔列斯基分解 | 对称性和正主元 |
| 高而窄、满列秩的最小二乘 | 反射 QR | 三角对角元和残差正交性 |
| 秩不明确、需要最小范数解 | SVD | 奇异值尺度、截断阈值和丢弃分量 |

对方程 $Bx=b$，可以用 $\lVert b-B\hat x\rVert/(\lVert B\rVert\lVert\hat x\rVert+\lVert b\rVert)$ 衡量相对于问题尺度的残差，前提是分母非零。小残差说明代回去吻合，若条件数很大，解本身依旧可能偏离。对不相容的最小二乘，还要检查 $A^\top r$，把记录自身的冲突与计算误差分开。

对反复到达的读数，可以缓存反射向量和 $R$，让每个新右端依次经历相同的反射，再回代。若矩阵系数也改了，旧分解通常需要更新或重新计算。

::: warning 常见误区
- 行置换要作用在右端。若用的是另一种置换约定，先写出分解等式再决定乘 $P$ 还是 $P^\top$。
- 残差非零不意味着最小二乘求解失败。本例最优残差长度就有 $\sqrt3$。
- 本节的 QR 演示针对满列秩小矩阵，未实现数值秩判定。列近乎相关时要结合尺度选择容差和算法。
:::

## 本章结论

第 3 章从 $A^\top A$ 的两条特征方向出发，沿奇异值看到了 $A$ 的伸长倍数，用 PCA 选择样本投影，再用正交性和正定性构造了两种求解路线。现在可以解释同一个答案的两个部分了。输入 $(4,2)$ 来自三角方程，最小残差平方 3 来自输出平面之外的那一维。

## 检查理解

<details><summary>1 · 左上角为零就能断定矩阵奇异吗？</summary>

不能。本例 $B$ 的行列式为 $-2$，交换两行就能继续。

</details>

<details><summary>2 · 为什么第一次求解后可以复用 L、U 和 P？</summary>

它们只取决于系数矩阵。只改变右端时，使用相同的置换和三角代入即可。

</details>

<details><summary>3 · 本例把 (1, 7) 换行后，先求出哪一个未知数？</summary>

第二行变成 $x_2=1$，先求第二个未知数。

</details>

<details><summary>4 · 为什么第二次反射只处理下面两行？</summary>

第一列在这两行都为零。限制更新范围可以保持已完成的消元结果。

</details>

<details><summary>5 · 若右端改成 (3, 1, 4)，反射后的末项是多少？</summary>

它已经在列空间中，精确运算下末项为零，原方程有精确解。

</details>

<details><summary>6 · 最优残差平方为 3 时，如何检查解确实达到最优？</summary>

回代得到 $r=(-1,-1,1)^\top$，与两列点积都为零。任意额外的列空间位移都只会增加或保持误差平方。

</details>

<details><summary>7 · 为什么正规方程把二范数条件数平方？</summary>

满列秩时 $A^\top A$ 的特征值是 $A$ 的奇异值平方。最大与最小之比相应平方。

</details>

<details><summary>8 · 若再加一列且恰好等于前两列之和，怎样选出最短解？</summary>

新增列使矩阵秩亏，直接唯一回代的条件消失。用 SVD 伪逆保留非零奇异方向，得到第 2 章的 $(2,0,2)^\top$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/08-Matrix-Decompositions/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/08-Matrix-Decompositions/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/08-Matrix-Decompositions/exercises.ipynb)。
- 回看 [2.6 最短解](./subspaces.md#null) · [3.2 伪逆](./svd.md) · [3.6 条件数](./matrix-norms.md#condition)。

第 3 章到这里结束。[第 4 章目录](./index.md#chapter-4)从极限与连续性开始。也可以先用点积和矩阵乘法读 [15.3 注意力机制的数学原理 →](./attention.md)
