---
title: "3.2 · 奇异值分解"
description: "从三行两列的矩阵手算奇异值分解，用秩一近似检查能量损失，再用伪逆找回最小二乘解。"
pageClass: math-book
outline: 2
---

# 3.2 · 奇异值分解

[全书目录](./index.md) · [上一节](./eigenvalues.md) · [术语表](./glossary.md) · [下一节](./pca.md)

::: tip 本章学习目标
能从对称矩阵的特征对构造奇异向量，区分薄分解与截断分解，并用具体输入解释近似误差。

**前置：** [3.1 特征值与特征向量](./eigenvalues.md) · [2.5 低秩分解](./matrix-rank.md#factor)。

**实践方式：** [svd.ipynb](/math-for-llms/notebooks/svd)（预览代码和输出） · <a href="/math-for-llms/code/svd.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

只给你一个数的存储空间，要把两个输入传给上一章的仪器。存第一个、第二个，还是存两者的和？先约定压缩和还原都用线性运算。这样「存一个数」就等价于把矩阵的秩限制在 1 以内。

该存什么还取决于怎样算误差。我们先让两个标准基输入各试一次，把六个输出位置的误差平方加起来。稍后再检查一个特殊输入。

## 1. 沿两条轴，把长度和方向分开

记 $A(x_1,x_2)^\top=(x_1,x_2,x_1+x_2)^\top$。上一节已经求出 $A^\top A$ 的单位特征向量

$$
v_1=\frac1{\sqrt2}(1,1)^\top,\qquad
v_2=\frac1{\sqrt2}(1,-1)^\top,
$$

对应特征值为 3 和 1。把它们分别送入 $A$，得到 $(1,1,2)^\top/\sqrt2$ 和 $(1,-1,0)^\top/\sqrt2$。两条输出依旧互相垂直，因为

$$
(Av_i)^\top Av_j=v_i^\top(A^\top A)v_j
=\lambda_jv_i^\top v_j.
$$

令 $i=j$，右边变成 $\lambda_i$。它给出的是输出长度的**平方**。因此伸长倍数即奇异值（singular value）是 $\sigma_i=\sqrt{\lambda_i}$。有了非零的伸长倍数，就能把输出除回单位长度，得到左奇异向量 $u_i=Av_i/\sigma_i$。输入侧的 $v_i$ 叫右奇异向量。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/svd.py" download>完整实验脚本</a>。运行 `python svd.py`，或在 [Notebook](./notebooks/svd.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/svd.py#axes

```text
奇异值 1.73205 输出轴 (0.4082, 0.4082, 0.8165)
奇异值 1.0 输出轴 (0.7071, -0.7071, 0.0)
```

![输入单位圆在三维输出平面内变成椭圆，长半轴为根号三，短半轴为一。](/math-for-llms/figures/svd.svg)

图中右侧沿输出平面的法向看下去，横轴取 $u_1$，纵轴取 $u_2$。注意横向与纵向的比例。即使只给出一个圆，也能从椭圆读出哪条方向最敏感。

## 2. 三个矩阵分别做什么？

把任意输入展开为 $x=\sum_i(v_i^\top x)v_i$，逐项作用 $A$，就得到奇异值分解（singular value decomposition，SVD）。

$$
Ax=\sum_i \sigma_i u_i(v_i^\top x),
\qquad A=U\Sigma V^\top.
$$

按从右到左的顺序看，$V^\top$ 读出坐标，$\Sigma$ 沿各轴缩放，$U$ 把缩放后的坐标放回输出空间。本例只要两条输出轴就足够。若要补齐第三条，可取上一章的单位法向 $(-1,-1,1)^\top/\sqrt3$。它与所有输出都垂直。

设 $A$ 有 $m$ 行、$n$ 列，$p=\min(m,n)$，秩为 $r$。下面采用这组命名约定。

| 写法 | $U$ 的列数 | 中间矩阵 | $V$ 的列数 |
| --- | --- | --- | --- |
| 完整 SVD | $m$ | $m\times n$ | $n$ |
| 薄 SVD | $p$ | $p\times p$ | $p$ |
| 紧致 SVD | $r$ | $r\times r$ | $r$ |
| 截断到 $k$ 项，$k<r$ | $k$ | $k\times k$ | $k$ |

前三种都能精确重建。完整分解中，前 $r$ 根左、右轴分别张成列空间和行空间，剩余左、右轴分别张成左零空间和零空间。零奇异值对应的轴可以正交补齐，不能用除法求出。

## 3. 存一个数会丢掉什么？ {#truncate}

把乘法拆成外积（outer product），每项都是一个秩一矩阵。对本例直接算出第一项

$$
A_1=\sigma_1u_1v_1^\top=
\begin{bmatrix}
1/2&1/2\\1/2&1/2\\1&1
\end{bmatrix}.
$$

这就给出了开头的存法。存下 $s=x_1+x_2$，还原为 $(s/2,s/2,s)$。第三项完全准确，前两项被平均。减去 $A_1$ 后剩余四个非零元素，绝对值均为 $1/2$，误差平方和是 1。

<<< @/public/math-for-llms/code/svd.py#truncate

```text
秩 0 误差平方 4 保留 0%
秩 1 误差平方 1.0 保留 75%
秩 2 误差平方 0.0 保留 100%
```

<MathSteps lesson="svd" title="逐项叠加两个秩一矩阵">停在中间一帧，检查第一行和第三行。哪一行还需要第二个外积？</MathSteps>

### 为什么没有更好的秩一矩阵？

任取三行两列、秩至多为 1 的 $B$，它至少抹掉一个单位输入 $w$，即 $Bw=0$。沿这个方向，误差长度为 $\lVert Aw\rVert_2$，至少等于短半轴 1。任意单位输入的误差长度又不会超过矩阵所有元素的平方和开根号，逐行应用柯西–施瓦茨不等式即可证明。因此误差平方和至少为 1，而 $A_1$ 达到了下界。

一般情形由埃卡特–杨–米尔斯基定理（Eckart–Young–Mirsky theorem）给出。奇异值降序排列时，截断 SVD 在以下两种度量下都最优：

$$
\lVert A-A_k\rVert_F^2=\sum_{i>k}\sigma_i^2,
\qquad \lVert A-A_k\rVert_2=\sigma_{k+1}.
$$

这里前者累计全部遗漏的能量，后者只看最坏单位输入。两者的区别在 [3.6 矩阵范数](./matrix-norms.md) 会继续展开。

## 4. 保留四分之三仍可能完全失手

输入 $(3,1)$ 时，输出从 $(3,1,4)$ 变成 $(2,2,4)$。换成 $(1,-1)$，存下的和恰好为零，恢复结果也是零，原来的非零输出整个消失。

若要压缩模型中的一层，先问隐藏表示经常落在哪些方向上。权重的截断误差衡量矩阵本身，实际样本的输出误差还取决于输入分布。假如所有样本都沿差方向，保留第二项反而能完全重建这批样本。下一节就从数据来选择方向。

还有一笔空间账。把 $m\times n$ 权重写成两块并把奇异值吸收到其中一块，需存 $k(m+n)$ 个数。本例 $k=1$ 时要存 5 个而非 6 个。能省多少取决于形状与目标秩，运行延迟还得实测。

[![右图只保留长轴，短轴被压到零。橙点跟踪输入 (1, −1)：完整映射仍有非零输出，秩一近似却把它完全消去。](/math-for-llms/figures/svd-intuition.svg)](/math-for-llms/figures/svd-intuition.svg)

右图只保留长轴，短轴被压到零。橙点跟踪输入 (1, −1)：完整映射仍有非零输出，秩一近似却把它完全消去。

<MathLens lesson="svd" figure="svd-intuition" />

## 5. 反着走一遍，得到伪逆

遇到冲突读数 $z=(3,1,7)^\top$，先算 $u_i^\top z$，自然忽略垂直于输出平面的分量。沿保留的方向除以奇异值，再用右轴重建。

$$
A^+z=\sum_{\sigma_i>0}v_i\frac{u_i^\top z}{\sigma_i}.
$$

第一项是 $(3,3)^\top$，第二项是 $(1,-1)^\top$，合计 $(4,2)^\top$。回代得到 $(4,2,6)^\top$，正好回到[第 2 章的投影](./subspaces.md#projection)。当某个奇异值很小时，除法也会放大该方向的噪声。主动丢弃小奇异值能限制放大，同时改变求解目标。

::: warning 常见误区
- 奇异值总是非负。左右轴可以成对改号，单改一侧会改变对应的外积。
- 薄 SVD 仍可能含有零奇异值。只保留非零项时才一定有 $r$ 项。
- 从 $A^\top A$ 手算便于理解。数值计算中构造它会将满列秩矩阵的二范数条件数平方，求小奇异值时应格外谨慎。
:::

## 本章结论

右轴指出用哪种方式读输入，左轴指出怎样写输出，奇异值连接两者。截断第一项可以完美保留两数之和，同时完全丢掉两数之差。

## 检查理解

<details><summary>1 · 为什么矩阵有三行却只有两个奇异值？</summary>

按常用列表长度，只列 $\min(3,2)=2$ 个。输出平面之外还有一根左零空间的轴。

</details>

<details><summary>2 · 怎样从右奇异向量得到左奇异向量？</summary>

当 $\sigma_i>0$ 时，算 $Av_i$ 并除以 $\sigma_i$ 即可。

</details>

<details><summary>3 · 第一项为什么能保留第三行？</summary>

第三行只取两数之和。差方向对它的贡献为零。

</details>

<details><summary>4 · 本例秩一近似的相对 F 范数误差是多少？</summary>

总能量为 4，丢失能量为 1。范数之比为 $\sqrt{1/4}=1/2$。

</details>

<details><summary>5 · 保留能量 75% 等于准确率 75% 吗？</summary>

能量比衡量矩阵元素平方和的保留程度。它没有用到任务标签或预测结果。

</details>

<details><summary>6 · 奇异值重复时，主轴一定唯一吗？</summary>

在相同正奇异值的子空间内，左右轴可以同时做相同的正交换基，外积之和保持不变。

</details>

<details><summary>7 · 给读数加上 (−1, −1, 1) 会改变伪逆解吗？</summary>

不会。这个方向与两根左奇异向量都垂直，在读取坐标时已被消去。

</details>

<details><summary>8 · 一个 100 行 80 列矩阵用两个秩 10 因子要存多少数？</summary>

$100\times10+10\times80=1800$ 个，原来是 8000 个。这里假设因子稠密且使用相同的数值格式。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/02-Singular-Value-Decomposition/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/02-Singular-Value-Decomposition/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/02-Singular-Value-Decomposition/exercises.ipynb)。
- 对照 [2.6 四个基本子空间](./subspaces.md#four) · [3.6 矩阵范数](./matrix-norms.md)。

下一节把矩阵换成一批观测值，看看「保留最多」该怎样定义。[3.3 主成分分析 →](./pca.md)
