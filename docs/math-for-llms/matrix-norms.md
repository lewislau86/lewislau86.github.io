---
title: "3.6 · 矩阵范数"
description: "旋转单位输入找最大放大倍数，对比矩阵的谱范数、F 范数和核范数，再用逆问题拆开误差与条件数。"
pageClass: math-book
outline: 2
---

# 3.6 · 矩阵范数

[全书目录](./index.md) · [上一节](./orthogonality.md) · [术语表](./glossary.md) · [下一节](./positive-definite.md)

::: tip 本章学习目标
能根据误差口径选矩阵范数，推导最大放大倍数，说明条件数与多层上界的适用范围。

**前置：** [3.2 奇异值分解](./svd.md) · [3.5 正交与标准正交](./orthogonality.md)。

**实践方式：** [matrix-norms.ipynb](/math-for-llms/notebooks/matrix-norms)（预览代码和输出） · <a href="/math-for-llms/code/matrix-norms.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

仪器的输入会有一点误差，长度不超过 0.01。有人把矩阵中所有元素的平方加起来再开根号，报出输出误差最多 0.02。另一人说最多只有 $0.01\sqrt3$，约为 0.01732。这两个说法能同时成立吗？

仍用 $A(x_1,x_2)^\top=(x_1,x_2,x_1+x_2)^\top$。先限定误差的长度按欧氏距离算，矩阵和仪器本身都没有变化。因此只需研究 $A\Delta x$。

## 1. 同一个矩阵，可以有几种大小？

范数（norm）把矩阵映到非负实数。只有零矩阵的范数为零，整体乘以标量 $c$ 后大小乘以 $|c|$，两个矩阵相加还满足三角不等式 $\lVert A+B\rVert\le\lVert A\rVert+\lVert B\rVert$。这些性质保证我们可以分开估算多项误差，再把上界加起来。

把元素摊成一条长向量再算欧氏长度，得到弗罗贝尼乌斯范数（Frobenius norm），简称 F 范数。

$$
\lVert A\rVert_F^2=\sum_{ij}a_{ij}^2
=\operatorname{tr}(A^\top A)=\sum_i\sigma_i^2.
$$

本例一共有四个 1，所以 F 范数为 2。它也等于把每个标准基分别送入仪器，记录输出长度平方并求和后开根号。

若想限制输入误差如何传到输出，就要指定输入输出如何量长度。对两侧都使用 $p$ 范数的情形，诱导范数（induced norm）定义为

$$
\lVert A\rVert_p=\max_{x\ne0}\frac{\lVert Ax\rVert_p}{\lVert x\rVert_p}
=\max_{\lVert x\rVert_p=1}\lVert Ax\rVert_p.
$$

第二个等号依赖线性性。把任意非零输入除以自己的长度，放大倍数保持不变。

## 2. 按列看，还是按行看？

在一范数下，$Ax$ 是各列乘以对应分量再加起来。对这个和应用三角不等式，得到

$$
\lVert Ax\rVert_1\le \sum_j |x_j|\sum_i |a_{ij}|
\le \left(\max_j\sum_i |a_{ij}|\right)\lVert x\rVert_1.
$$

挑中绝对列和最大的那一列，输入对应的标准基就能取等。因此矩阵一范数等于最大绝对列和。无穷范数下，每个输入分量的绝对值至多为 1。让它们的符号与绝对行和最大的一行逐个对齐，就得到最大绝对行和。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/matrix-norms.py" download>完整实验脚本</a>。运行 `python matrix-norms.py`，或在 [Notebook](./notebooks/matrix-norms.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/matrix-norms.py#norms

```text
列和最大值 2 行和最大值 2 F 范数 2.0
```

三个数这次碰巧相同。把最后一行改成 $(2,2)$ 试试，最大绝对列和变为 3，最大绝对行和为 4，F 范数变为 $\sqrt{10}$。

## 3. 旋转单位输入，找最坏方向 {#gain}

对单位向量 $x=(\cos\theta,\sin\theta)^\top$，输出长度平方可以直接展开。

$$
\lVert Ax\rVert_2^2=1+(\cos\theta+\sin\theta)^2
=2+\sin(2\theta).
$$

在 $45^\circ$ 时达到最大值 3。这个最大长度 $\sqrt3$ 就是本例的谱范数（spectral norm），也叫诱导二范数。

<<< @/public/math-for-llms/code/matrix-norms.py#gain

![沿半圈每隔十五度测量一次，输出长度在四十五度达到根号三，在两端降至一。](/math-for-llms/figures/matrix-norms.svg)

每根柱子对应一次测量。只看有限个方向得到的是最大值的下界。本例还写出了角度公式，能确认峰值刚好被采到。

<MathSteps lesson="matrix-norms" title="让长度为 1 的误差转过半圈">找出使第三项恰好为零的方向，再找三个读数一起增加的方向。</MathSteps>

一般矩阵也能得到精确结论。把单位输入写成右奇异向量的线性组合，系数为 $c_i$，用完整的右轴补足零空间。各输出轴正交，因此

$$
\lVert Ax\rVert_2^2=\sum_i\sigma_i^2c_i^2
\le\sigma_1^2\sum_i c_i^2=\sigma_1^2.
$$

沿第一根右奇异向量取等。开头问题的精确上限就是 $0.01\sqrt3$。用 F 范数给出的 0.02 也成立，只是它把其他方向的贡献也算了进来。

## 4. 把奇异值看作一条向量

用不同方式汇总奇异值，得到了沙滕范数（Schatten norm）家族。对 $p\ge1$，取奇异值向量的 $p$ 范数。左右乘正交方阵只换坐标，不改奇异值，因此这些范数也不变。

| 奇异值的汇总方法 | 矩阵范数 | 本例 |
| --- | --- | --- |
| 取最大值 | 谱范数 | $\sqrt3$ |
| 平方和开根号 | F 范数 | $2$ |
| 全部相加 | 核范数（nuclear norm） | $\sqrt3+1$ |

这里有个容易误读的下标。奇异值的一范数叫核范数，矩阵的诱导一范数却是最大绝对列和。正则化中对核范数施加惩罚可以鼓励奇异值收缩，是否真的得到低秩解还要看目标函数和惩罚强度。

## 5. 两层都能放大三倍，合起来呢？

逐层应用诱导范数的定义，就有

$$
\lVert BAx\rVert\le\lVert B\rVert\lVert Ax\rVert
\le\lVert B\rVert\lVert A\rVert\lVert x\rVert.
$$

把 $A$ 暂换成 $\operatorname{diag}(3,1)$，第二层取 $B=\operatorname{diag}(1,3)$。两层各自的最大放大倍数都是 3。乘起来却是 $3I$，最大放大倍数只有 3。第二层如果也沿第一轴放大，才会得到 9。

这就是次乘性（submultiplicativity）在网络里的意义。各层的上界可以连乘，达到上界还要求层与层之间的方向配合。若中间含非线性，还要考虑相应的利普希茨常数或局部雅可比。

## 6. 反过来解方程，最小奇异值也重要 {#condition}

对可逆方阵 $D$，二范数条件数为 $\kappa_2(D)=\lVert D\rVert_2\lVert D^{-1}\rVert_2=\sigma_{\max}/\sigma_{\min}$。固定 $D$，只改变非零右端 $b$，由 $\Delta x=D^{-1}\Delta b$ 和 $\lVert b\rVert\le\lVert D\rVert\lVert x\rVert$ 可得

$$
\frac{\lVert\Delta x\rVert}{\lVert x\rVert}
\le\kappa_2(D)\frac{\lVert\Delta b\rVert}{\lVert b\rVert}.
$$

令 $D=\operatorname{diag}(1,0.001)$，右端从 $(1,0)$ 变为 $(1,0.001)$。原解是 $(1,0)$，新解是 $(1,1)$。相对输入误差 0.1% 带来了 100% 的相对解误差。此时正向最大放大倍数仍只有 1。看一个网络能把输入拉多长，与能否从输出稳定地还原输入，是两个不同的问题。

::: warning 常见误区
- 把矩阵元素全部平方求和再开方，得到 F 范数。谱范数只取最大的奇异值。
- 用最大特征值的模代替谱范数需要额外条件。矩阵第一行是 $(0,1)$、第二行全零时，特征值全零，谱范数却为 1。
- 条件数给出最坏相对变化界。若扰动避开敏感方向，实际变化可以很小。
:::

## 本章结论

本例的 F 范数是 2，谱范数是 $\sqrt3$。衡量总体重建误差时可以累计每个位置的平方，担心最坏输入时要看最大奇异值，担心逆问题时还得看最小奇异值。

## 检查理解

<details><summary>1 · 本例输入误差长度恰好为 0.01，最小输出误差长度是多少？</summary>

最小奇异值为 1，因此最小长度是 0.01，沿差方向取得。

</details>

<details><summary>2 · 二阶单位阵的谱范数和 F 范数分别是多少？</summary>

两个奇异值均为 1，所以谱范数是 1，F 范数为 $\sqrt2$。

</details>

<details><summary>3 · 一范数为什么可以只试标准基？</summary>

三角不等式给出最大绝对列和上界，取对应标准基就能达到该界。

</details>

<details><summary>4 · 矩阵的每个元素乘以 −2，核范数怎样变化？</summary>

每个奇异值变为原来的两倍，因此核范数也翻倍。

</details>

<details><summary>5 · 秩为 r 时，F 范数至多为谱范数的几倍？</summary>

非零奇异值有 $r$ 个，每个至多为 $\sigma_1$，所以至多为 $\sqrt r$ 倍。

</details>

<details><summary>6 · 两层谱范数均为 3，乘积的谱范数可以是零吗？</summary>

可以。取 $\operatorname{diag}(3,0)$ 与 $\operatorname{diag}(0,3)$，第一层的输出正好落进第二层的零空间。

</details>

<details><summary>7 · 把可逆矩阵乘以 100，二范数条件数会变吗？</summary>

最大的和最小的奇异值都乘以 100，比值不变。

</details>

<details><summary>8 · 仅知道行列式为 1，能判断求解稳定吗？</summary>

不能。$\operatorname{diag}(100,0.01)$ 的行列式为 1，二范数条件数却为 10000。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/06-Matrix-Norms/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/06-Matrix-Norms/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/06-Matrix-Norms/exercises.ipynb)。
- 回看 [2.4 面积与误差](./determinants.md#conditioning) · [3.2 截断 SVD](./svd.md#truncate)。

如何确认一张对称矩阵在所有非零方向上都给出正的二次型？[3.7 正定矩阵 →](./positive-definite.md)
