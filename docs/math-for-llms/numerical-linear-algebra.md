---
title: "10.2 · 数值线性代数"
description: "从一次换行救回错误的解，再用固定残差拆解条件数、后向误差、正规方程丢秩与迭代改进，判断何时该换算法。"
pageClass: math-book
outline: 2
---

# 10.2 · 数值线性代数

[全书目录](./index.md) · [上一节](./floating-point-arithmetic.md) · [术语表](./glossary.md) · [下一节](./numerical-optimization.md)

::: tip 本章学习目标
能分辨问题敏感与求解过程不稳定，手算带选主元的消元，解释 QR、迭代改进和矩阵向量积各自解决的问题。

**前置：** [2.3 线性方程组](./linear-systems.md) · [3.6 矩阵范数](./matrix-norms.md) · [10.1 浮点运算](./floating-point-arithmetic.md)。

**实践方式：** [numerical-linear-algebra.ipynb](/math-for-llms/notebooks/numerical-linear-algebra)（打开实验室可逐格运行） · <a href="/math-for-llms/code/numerical-linear-algebra.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="6" />

两个传感器要分辨信号 $x$ 和 $y$。第一台报出总和，第二台也报总和，只多算了一点 $y$。两台读数都能对到小数点后五位，能放心相信拆出来的两项吗？

先把仪器的事放一放。我们得先排除另一种可能，方程本来很好解，消元顺序却把答案弄丢了。

## 1. 一次换行为什么能救回一个坐标？ {#pivot}

取 $\varepsilon=2^{-60}$，解下面这组方程。

$$
\begin{pmatrix}\varepsilon&1\\1&1\end{pmatrix}
\begin{pmatrix}x\\y\end{pmatrix}=
\begin{pmatrix}1\\2\end{pmatrix}.
$$

两行相减得 $x=1/(1-\varepsilon)$，再代回得到 $y=2-x$。两者都非常接近 1。若按原顺序消元，第一行要乘 $1/\varepsilon=2^{60}$ 才能消掉第二行的 $x$，剩下

$$
(1-2^{60})y=2-2^{60}.
$$

在二进制双精度里，等号两边的系数都舍到 $-2^{60}$。回代得到 $y=1$，再算 $(1-y)/\varepsilon$，第一个坐标竟变成了 0。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/numerical-linear-algebra.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/numerical-linear-algebra.py" download>下载完整脚本</a>后运行 `python numerical-linear-algebra.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/numerical-linear-algebra.py)。
:::

<<< @/public/math-for-llms/code/numerical-linear-algebra.py#pivot

```text
换行 False  解 (0, 1)  第二行残差 1
换行 True  解 (1, 1)  第二行残差 0
```

换行后用 1 做主元，乘子变成 $\varepsilon$。回代时可以直接算 $x=2-y$。这里用的部分选主元（partial pivoting）每轮在当前列尚未处理的行里挑绝对值最大的元素，把它交换到主元位置。只要该列有非零候选，消元乘子的绝对值就不超过 1。

对更大的矩阵，将换行记入置换矩阵 $P$，将消元乘子保存在单位下三角矩阵 $L$，消元结果记为上三角矩阵 $U$，得到 $PA=LU$。多组右端项可以复用同一份分解。限制乘子大小有助于控制误差，但后续元素仍可能增长，因此解完还要复查。

## 2. 把仪器读数只改动一点点 {#condition}

回到两台传感器。第一台读 $x+y$，第二台读 $x+(1+d)y$。取 $d>0$，原始读数来自 $x=y=1$。

$$
A_d=\begin{pmatrix}1&1\\1&1+d\end{pmatrix},
\qquad b=\begin{pmatrix}2\\2+d\end{pmatrix}.
$$

现在只让第二台的读数增加 $\delta=2^{-20}$。两式相减，直接得到 $d\hat y=d+\delta$，即

$$
\hat y=1+\delta/d,\qquad \hat x=1-\delta/d.
$$

即便精确求解，输入误差也会沿 $( -1,1 )$ 的方向放大。把这组解代回**未改动的方程**，残差 $r=b-A_d\hat z$ 的最大绝对分量一直是 $\delta$，解误差却是 $\delta/d$。这里和下文都使用无穷范数。

<<< @/public/math-for-llms/code/numerical-linear-algebra.py#condition

```text
k= 4  条件数 68.06  残差 9.5367e-07  解误差 1.52588e-05
k= 8  条件数 1028  残差 9.5367e-07  解误差 0.000244141
k=12  条件数 1.639e+04  残差 9.5367e-07  解误差 0.00390625
k=16  条件数 2.621e+05  残差 9.5367e-07  解误差 0.0625
k=20  条件数 4.194e+06  残差 9.5367e-07  解误差 1
k=24  条件数 6.711e+07  残差 9.5367e-07  解误差 16
```

![两行越接近，原方程残差保持不变，解的误差却从二的负十六次方升到十六。](/math-for-llms/figures/numerical-linear-algebra.svg)

横轴 $k$ 表示 $d=2^{-k}$，纵轴取二进制对数。蓝线在 $-20$，橙线是 $k-20$。当橙线穿过零，解已经偏离了整整一个单位，机器给出的残差依旧很小。

<MathSteps lesson="numerical-linear-algebra" title="让两台传感器渐渐失去区分能力">停在 k 等于 20 的位置，此时第一项刚好为零。再向前走一格，看看哪一项变负，为什么两项之和始终等于 2。</MathSteps>

## 3. 前向误差、后向误差和条件数 {#error}

前向误差问的是算出的 $\hat z$ 离真实解 $z$ 有多远。后向误差反过来问，要把输入改动多少，才能让 $\hat z$ 成为准确答案？若固定 $A$，只允许改变右端项，所需改动就是 $-r$，相对后向误差为 $\lVert r\rVert/\lVert b\rVert$。

利用 $z-\hat z=A^{-1}r$ 以及 $\lVert b\rVert\le\lVert A\rVert\lVert z\rVert$，当 $A$ 可逆、$b\ne0$ 时有

$$
\frac{\lVert z-\hat z\rVert}{\lVert z\rVert}
\le\underbrace{\lVert A\rVert\lVert A^{-1}\rVert}_{\kappa(A)}
\frac{\lVert r\rVert}{\lVert b\rVert}.
$$

矩阵无穷范数取最大绝对行和。这里

$$
A_d^{-1}=\frac1d
\begin{pmatrix}1+d&-1\\-1&1\end{pmatrix},
\qquad \kappa_\infty(A_d)=\frac{(2+d)^2}{d}.
$$

这解释了实验里条件数那一列。它衡量最坏方向的相对放大能力。若两个传感器都同时多报同样的量，相减以后扰动正好抵消，$y$ 仍然准确。看到很大的条件数应先检查扰动方向，不能据此断言每个结果固定损失几位。

如果允许同时改动矩阵和读数，常用范数型后向误差的分母会改成 $\lVert A\rVert\lVert\hat z\rVert+\lVert b\rVert$。报告“残差很小”时，最好直接写出用的公式。

## 4. 多一行数据，为什么正规方程反而解不出来？ {#qr}

把传感器换成三个。第一台仍报总和，后两台各报微弱的第二项。令 $d=2^{-28}$，

$$
B=\begin{pmatrix}1&1\\0&d\\0&d\end{pmatrix},
\qquad c=(2,d,d)^\top.
$$

两列线性无关，最小二乘解显然为 $(1,1)$。形成正规方程后，$B^\top B$ 右下角是 $1+2d^2=1+2^{-55}$。这笔小增量在双精度下消失，矩阵四个元素全变成了 1。

对最后两行做正交变换，分别取和与差再除以 $\sqrt2$。右端项也做相同变换。于是第二行保留下来的是 $\sqrt2d\,y=\sqrt2d$，第三行成为 $0=0$。

<<< @/public/math-for-llms/code/numerical-linear-algebra.py#qr

```text
正规方程末主元 0  QR 末主元 5.26836e-09
正交消元解 (1.000000, 1.000000)
```

这个小例子直接写出了旋转后的有效行。一般矩阵可以用 Householder 反射 $I-2vv^\top/(v^\top v)$ 把一列对角线以下的部分同时消成零。所有变换保持向量二范数，所以可在变换后的三角系统上解最小二乘。

对满列秩矩阵，$B^\top B$ 的特征值是 $B$ 的奇异值平方，因此 $\kappa_2(B^\top B)=\kappa_2(B)^2$。这解释了在拟合相似特征时直接做 QR 的好处。若确实缺秩，需要用带列选主元的分解或 [SVD](./svd.md) 判断还剩几个可辨认方向。

## 5. 已经有一份低精度分解，还能补救吗？ {#refine}

考虑 $3x+y=1,\ x+2y=1$。脚本以单精度保存乘子、第二主元和三角求解的结果，用 Python 浮点精度计算残差和更新。给定近似解 $z_k$，重复执行

$$
r_k=b-Az_k,\qquad A\Delta z_k=r_k,\qquad
z_{k+1}=z_k+\Delta z_k.
$$

中间一步复用原有近似因子，这叫迭代改进（iterative refinement）。如果修正还用原来的低精度近似逆 $M$，忽略额外舍入，误差会乘上 $I-MA$。当它的范数小于 1，误差就会收缩。

```text
修正 0 次  最大残差 1.49e-08
修正 1 次  最大残差 2.22e-16
修正 2 次  最大残差 0
```

最后的零是当前算术算出的残差。原解 $1/5,2/5$ 在二进制中都没有有限表示。这次演示依赖于低精度因子仍然可用，前面已经丢掉末主元的正规方程不能直接这样修。

## 6. 如果只能算矩阵乘向量 {#iteration}

当矩阵太大或只以算子的形式出现，可以换一种提问方式。求对称正定系统的解时，[共轭梯度](./second-order-methods.md#cg)只要求能计算 $Ap$。预条件器用一个容易求解、又接近 $A$ 的正定矩阵改善变换后的谱分布。若只关心最大特征方向，还可以反复乘矩阵并归一化。

最后一格从 $(1,1)$ 出发，对 $\operatorname{diag}(4,\lambda_2)$ 做八次幂迭代。每次归一化都不改变分量比，次方向相对主方向的比例正好是 $(\lambda_2/4)^8$。

```text
次特征值 1  分量比 0.000015  瑞利商 4.000000
次特征值 3.9  分量比 0.816652  瑞利商 3.959991
```

第二行的瑞利商已经接近 4，向量却仍含很大的次方向分量。估计模型某层权重的主方向时，可以对 $W^\top(Wv)$ 重复这一过程，不必显式存下整张乘积矩阵。要估计谱范数，最后还要对最大特征值开根。

**动手检查。** 把第二格的扰动改成 $2^{-18}$，保留行差不动。预测橙线过零的位置，重新运行这一格，核对哪个 $k$ 首次让第一项变负。

::: warning 常见误区
- 小主元有时能靠换行避免。两行本来就几乎重合时，交换顺序不会创造新的观测信息。
- 残差要标明代回的是原始输入还是受扰动输入。
- QR 能避免显式形成正规方程造成的精度损失，原始数据的不确定性仍然存在。
:::

## 本章结论

先检查算出的解是否准确对应附近的输入，再问附近输入的解是否相近。前者审查算法，后者审查条件数。两项都清楚，才知道应该换消元方式、提高精度，还是补一条真正不同的观测。

## 检查理解

<details><summary>1 · 第一组方程为什么选第二行做首行？</summary>

第一列里 1 的绝对值远大于 $2^{-60}$，交换后消元乘子从 $2^{60}$ 变成 $2^{-60}$。

</details>

<details><summary>2 · 两台传感器的行差缩小一半，解误差如何变化？</summary>

固定第二项读数扰动 $\delta$，解误差为 $\delta/d$，所以翻倍。

</details>

<details><summary>3 · 行差和读数扰动相等时，两个分量是多少？</summary>

此时 $\delta/d=1$，得到 $(0,2)$，两项之和依然为 2。

</details>

<details><summary>4 · 若两条读数都增加同一个量，第二项会变吗？</summary>

两行相减会抵消公共扰动，第二项不变，第一项吸收全部增量。

</details>

<details><summary>5 · 为什么题中的相对后向误差只用读数做分母？</summary>

这里约定矩阵固定，只能改变右端项。不同扰动模型下应使用相应的归一化。

</details>

<details><summary>6 · 正规方程在实验里丢掉了多少？</summary>

右下角本应比 1 多 $2^{-55}$，舍入后这个差为零，第二个主元也变成零。

</details>

<details><summary>7 · 迭代改进为什么值得用更高精度算残差？</summary>

残差是两个接近量的差，决定下一次修正。若这一步提前丢掉差异，修正方向也随之丢失。

</details>

<details><summary>8 · 幂迭代若从第二个坐标轴出发会怎样？</summary>

对实验中的对角矩阵，第一分量始终是零，无法产生主方向分量。起点必须在目标特征方向上有非零投影。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/02-Numerical-Linear-Algebra/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/02-Numerical-Linear-Algebra/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/02-Numerical-Linear-Algebra/exercises.ipynb)。
- 站内延伸：[3.8 矩阵分解](./matrix-decompositions.md) · [3.6 矩阵范数](./matrix-norms.md) · [7.6 回归分析](./regression-analysis.md)。

下一节：[10.3 数值优化](./numerical-optimization.md)，当梯度检查告诉你“导数为零”，怎样验证它说的是真话？
