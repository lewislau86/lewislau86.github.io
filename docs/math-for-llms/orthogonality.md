---
title: "3.5 · 正交与标准正交"
description: "从点积读错坐标出发，手算格拉姆–施密特正交化与薄 QR，复核投影、能量守恒和反射。"
pageClass: math-book
outline: 2
---

# 3.5 · 正交与标准正交

[全书目录](./index.md) · [上一节](./linear-transformations.md) · [术语表](./glossary.md) · [下一节](./matrix-norms.md)

::: tip 本章学习目标
能解释何时点积就是坐标，手算薄 QR 分解，用正交投影和反射检查长度变化。

**前置：** [2.6 子空间投影](./subspaces.md#projection) · [3.4 换基](./linear-transformations.md#basis)。

**实践方式：** [orthogonality.ipynb](/math-for-llms/notebooks/orthogonality)（预览代码和输出） · <a href="/math-for-llms/code/orthogonality.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

给出两根轴 $a=(1,0,1)^\top$、$b=(0,1,1)^\top$，读数 $y=3a+b=(3,1,4)^\top$。如果用点积直接读坐标，得到 $a^\top y=7$、$b^\top y=5$。明明系数是 3 和 1，错在了哪里？

把第一项展开就看到了原因。$a^\top y=3a^\top a+a^\top b=3\times2+1$。自己的长度带来一个倍数，另一根轴又多贡献了一份。只把两根轴缩到单位长度，第二种影响还在。

## 1. 什么时候点积能直接读坐标？

两个向量的内积为零，称它们正交（orthogonal）。一组向量两两正交且各自长度为 1，就称为标准正交组（orthonormal set），也常写作单位正交组。对任意展开 $y=\sum_i c_iq_i$，如果这些轴标准正交，则

$$
q_j^\top y=\sum_i c_iq_j^\top q_i=c_j.
$$

若一个线性组合等于零，在每条轴上做一次点积就知道所有系数都为零。因此标准正交组一定线性无关。即使长度不同，只要两两正交且非零，也只需多除以各自的长度平方。

对任意非零 $a$，从 $b$ 中减去它沿 $a$ 的投影，剩余长度平方非负。展开得到

$$
0\le\left\lVert b-\frac{a^\top b}{a^\top a}a\right\rVert^2
=\lVert b\rVert^2-\frac{(a^\top b)^2}{\lVert a\rVert^2}.
$$

整理就是柯西–施瓦茨不等式（Cauchy–Schwarz inequality）。它保证非零向量的归一化点积落在 $[-1,1]$，因此可以用反余弦定义夹角。取等恰好意味着剩余为零。

## 2. 把两根斜轴变成直角 {#qr}

先固定第一根单位轴 $q_1=a/\sqrt2$。从第二根轴里减去 $ta$，怎样选 $t$ 才刚好？令剩余与 $a$ 点积为零，得 $1-2t=0$。此时

$$
v=b-\tfrac12a=(-1/2,1,1/2)^\top,\qquad
q_2=\frac{v}{\lVert v\rVert}=\frac{(-1,2,1)^\top}{\sqrt6}.
$$

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/orthogonality.py" download>完整实验脚本</a>。运行 `python orthogonality.py`，或在 [Notebook](./notebooks/orthogonality.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/orthogonality.py#sweep

<MathSteps lesson="orthogonality" title="逐渐扣除第一列的贡献">观察点积过零时的剩余长度。再多减四分之一列，方向和长度分别发生了什么变化？</MathSteps>

![第二列沿第一列的投影与剩余分量形成直角，投影长度约为 0.7071，剩余长度约为 1.2247。](/math-for-llms/figures/orthogonality.svg)

图中横轴沿 $q_1$，纵轴沿 $q_2$，两根轴都在三维读数平面内。橙色段长度是 $q_1^\top b=1/\sqrt2$。它与刚才的扣除系数 $1/2$ 数值不同，因为一个沿单位向量量，另一个沿长度为 $\sqrt2$ 的原列量。

## 3. 把刚才的系数排成上三角

格拉姆–施密特正交化（Gram–Schmidt orthogonalization）每处理一列，都减掉它在前面各单位轴上的投影，再将剩余归一化。记录每次用过的系数，本例得到

$$
A=[a\ b]=
\underbrace{[q_1\ q_2]}_{Q}
\underbrace{\begin{bmatrix}
\sqrt2&1/\sqrt2\\0&\sqrt{3/2}
\end{bmatrix}}_{R}.
$$

<<< @/public/math-for-llms/code/orthogonality.py#qr

```text
新轴点积绝对值 0.0
R [[1.41421, 0.70711], [0, 1.22474]]
```

这就是薄 QR 分解。第一列只用第一根轴，第二列能用前两根，推广到第 $j$ 列最多用前 $j$ 根，所以 $R$ 为上三角。若正交化途中剩余精确为零，该列已在旧列的张成空间里。本例满列秩，每个对角元都大于零。

现在回到 $y=3a+b$。先算 $Q^\top y=(7/\sqrt2,3/\sqrt6)^\top$，它给出的是新轴坐标。要回到原输入，再解 $Rx=Q^\top y$，第二行给 $x_2=1$，第一行给 $x_1=3$。

## 4. 两次乘法的顺序不能换

对任意二维 $x$，有 $\lVert Qx\rVert^2=x^\top Q^\top Qx=\lVert x\rVert^2$。因此 $Q$ 将二维平面等距嵌入三维。反过来，$QQ^\top$ 是三维空间中投向这个平面的正交投影矩阵，平面外的方向会被去掉。

把冲突记录 $z=(3,1,7)^\top$ 拆成 $p=QQ^\top z$ 和 $r=z-p$。因为 $Q^\top r=0$，两部分正交。Notebook 给出

```text
投影 (4.0, 2.0, 6.0)
总量 59 投影 56 残差 3
```

这条能量等式还告诉我们，任意标准正交组读出的坐标平方和至多为原向量长度平方，即贝塞尔不等式（Bessel's inequality）。当原向量属于这组轴的张成空间时取等。补齐成整组基后，对所有向量都取等。

## 5. 反射为什么适合消元？

取单位法向 $u$，把向量分成沿 $u$ 的部分和垂直部分。只将前者反号，就得到豪斯霍尔德反射（Householder reflection）

$$
Hx=x-2u(u^\top x),\qquad H=I-2uu^\top.
$$

算一遍 $H^\top H$，中间的 $uu^\top uu^\top=uu^\top$，余项抵消，结果是单位阵。这个方阵保持长度，反射两次回到原位。取 $u$ 沿 $a+\lVert a\rVert e_1$，第一列就能变成 $(-\sqrt2,0,0)^\top$。同一次反射还能作用在所有其他列和右端上。

若只想消掉一个位置，可在两个坐标之间做吉文斯旋转（Givens rotation）。对 $(s,t)$，用 $r=\sqrt{s^2+t^2}>0$，取旋转矩阵的两行为 $(s/r,t/r)$ 和 $(-t/r,s/r)$，相乘得到 $(r,0)$。旋转和反射都保持点积，后者还会翻转定向。

在模型里，[旋转位置编码](/tinyllm/position-encoding)也使用成对旋转。若查询和键都转过同一个角度，点积不变。两者转角不同，点积里会留下相对转角，这正是位置差能进入注意力分数的原因。

::: warning 常见误区
- 两根非零向量各自归一化后，夹角仍是原来的夹角。
- 薄 $Q$ 有正交单位列，$QQ^\top$ 的秩只有 2，无法等于三阶单位阵。
- 浮点数中，接近共线的列相减可能损失有效数字。可用改进的格拉姆–施密特法逐次更新剩余，或用反射构造 QR。
:::

## 本章结论

原来读到的 $(7,5)$ 是 $A^\top y$。正交化把问题分成两步，用 $Q^\top$ 读取不会互相干扰的新坐标，再用上三角矩阵把坐标换回原输入。

## 检查理解

<details><summary>1 · 两个非零向量正交时，夹角是多少？</summary>

归一化点积为零，对应 $\pi/2$。

</details>

<details><summary>2 · 只归一化原来的 a 和 b，点积是多少？</summary>

$a^\top b/(\lVert a\rVert\lVert b\rVert)=1/2$，夹角为 60 度。

</details>

<details><summary>3 · 扣除系数为什么恰好等于 1/2？</summary>

令 $a^\top(b-ta)=0$，得到 $t=(a^\top b)/(a^\top a)=1/2$。

</details>

<details><summary>4 · R 左下角的零来自哪里？</summary>

第二根轴与第一列垂直，所以 $q_2^\top a=0$。

</details>

<details><summary>5 · 在薄 QR 里，如何直接从 A 和 Q 得到 R？</summary>

等式 $A=QR$ 左乘 $Q^\top$，得到 $R=Q^\top A$。

</details>

<details><summary>6 · 把同一条冲突记录连续投影两次会怎样？</summary>

$QQ^\top QQ^\top=QQ^\top$，第一次已经落在目标平面上。

</details>

<details><summary>7 · 反射会保持一根向量的方向吗？</summary>

平行于反射面的向量不变，法向向量反号，一般向量会改变方向。长度始终保持。

</details>

<details><summary>8 · 若两根标准正交轴读到的坐标都是零，原向量一定为零吗？</summary>

在三维空间里还可能有非零法向分量。只有这些轴张成整个空间或已知向量在所张成的平面内，才可断定为零。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/05-Orthogonality-and-Orthonormality/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/05-Orthogonality-and-Orthonormality/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/05-Orthogonality-and-Orthonormality/exercises.ipynb)。
- 回看 [2.6 子空间与正交补](./subspaces.md) · [TinyLLM 的位置编码](/tinyllm/position-encoding)。

正交矩阵保持长度，一般矩阵最坏能把长度放大多少倍？[3.6 矩阵范数 →](./matrix-norms.md)
