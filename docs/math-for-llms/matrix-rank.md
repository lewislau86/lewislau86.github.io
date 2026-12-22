---
title: "2.5 · 矩阵的秩"
description: "给线性层加一列，比较形状和实际秩。手算主元、秩分解与截断误差，再解释 LoRA 的秩限制究竟约束了谁。"
pageClass: math-book
outline: 2
---

# 2.5 · 矩阵的秩

[全书目录](./index.md) · [上一节](./determinants.md) · [术语表](./glossary.md) · [下一节](./subspaces.md)

::: tip 本章学习目标
能通过消元确定一组独立列；能把矩阵拆成基与系数；能区分精确秩、数值秩和低秩更新的宽度。

**前置：** 熟悉 [2.2 按列读矩阵](./matrix-operations.md#columns) 和 [2.3 主元与自由变量](./linear-systems.md#eliminate)。

**实践方式：** [matrix-rank.ipynb](/math-for-llms/notebooks/matrix-rank)（预览代码和输出） · <a href="/math-for-llms/code/matrix-rank.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

原来的线性层接收两个输入 $u,v$，写出 $(u,v,u+v)$。现在给它加一个旋钮 $w$：转动一格，让前两个读数各增加 1，第三个读数增加 2。

面板从两个旋钮变成三个，读数也有三个。是不是终于能写出任意一组三维读数了？先试着让前两个读数都为零，同时让第三个读数等于 1。

## 1. 三列里有几个独立方向？ {#factor}

把新旋钮的影响添在原矩阵右边：

$$
M=\begin{bmatrix}
1&0&1\\
0&1&1\\
1&1&2
\end{bmatrix}
=\begin{bmatrix}a&b&c\end{bmatrix}.
$$

$c=a+b$。对任意输入，输出为

$$
M\begin{bmatrix}u\\v\\w\end{bmatrix}
=(u+w)a+(v+w)b.
$$

把第三个旋钮造成的变化分摊给前两个，就能完全复现。输出第三项始终是前两项之和，所以 $(0,0,1)^\top$ 依然无法到达。

![第三列逐个分量等于前两列之和，三列只有两个线性无关的方向。](/math-for-llms/figures/matrix-rank.svg)

先遮住橙色列，只凭前两列就能生成所有原有输出。再试着遮住第二列，只留下第一列，第二个分量就永远是 0。两列足够，一列不够。

矩阵的秩（rank）是列空间的维数，也就是最多能从列里选出多少条线性无关的向量。$a,b$ 的前两项分别是 $(1,0)$ 与 $(0,1)$，没有一种非零系数组合能让它们相消。所以 $\operatorname{rank}(M)=2$。

## 2. 看不出依赖关系时，用消元找

把第三行减去第一行，再减去第二行：

$$
M\ \longrightarrow\
R=\begin{bmatrix}1&0&1\\0&1&1\\0&0&0\end{bmatrix}.
$$

第 1、2 列各有一个主元。为什么可以在化简后认出它们？每次初等行变换都等价于左乘一个可逆矩阵 $E$。若几列的线性组合为零，变换后仍为零；若变换后为零，乘回 $E^{-1}$ 就能还原。**列之间的依赖关系保留下来了，列向量本身却已经变了。**

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/matrix-rank.py" download>完整实验脚本</a>。下载后运行 `python matrix-rank.py`，或在 [Notebook](./notebooks/matrix-rank.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/matrix-rank.py#pivots

```text
主元列（从 1 开始） [1, 2]
1 0 1
0 1 1
0 0 0
```

因此，找原矩阵的列空间基要回到原矩阵取第 1、2 列。若直接取 $R$ 的前两列，它们的第三项都为零，张成的是另一张平面。

### 把主元和系数分开存

选原矩阵中两条独立列组成 $B$，再把每列在这组基下的坐标排成 $C$：

$$
M=BC=
\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix}
\begin{bmatrix}1&0&1\\0&1&1\end{bmatrix}.
$$

$C$ 的第三列是 $(1,1)^\top$，告诉我们 $c=a+b$。计算 $Mx$ 时也可以先算 $Cx$，把三个输入汇成两个坐标，再用 $B$ 写回三维。这叫秩分解（rank factorization）。

<<< @/public/math-for-llms/code/matrix-rank.py#factor

原矩阵只需 9 个数，拆成两个因子反而要存 12 个数。这次分解揭示了结构；是否更省空间，还要看矩阵的规模与秩的比例。

## 3. 多出的输入去了哪里？

用第三列减去前两列得到零，写成矩阵形式是

$$
M\begin{bmatrix}-1\\-1\\1\end{bmatrix}=0.
$$

沿 $(-1,-1,1)$ 走，第三个旋钮增加多少，前两个就各退多少，最终输出完全不动。所有会被送到零的输入构成零空间（null space）。

$R$ 的前两行要求 $u+w=0$、$v+w=0$，所以只剩一个自由参数 $w$。对 $m\times n$ 的矩阵，若有 $r$ 个主元，就有 $n-r$ 个自由变量。由此得到秩–零化度定理：

$$
\operatorname{rank}(M)+\dim\ker M=n.
$$

本例是 $2+1=3$。行秩也等于列秩：在阶梯形里，每个非零行都有一个新的主元位置，因此独立行数也等于主元数。初等行变换没有改变行空间。

## 4. 改动万亿分之一，秩会变吗？ {#numerical}

只把右下角的 2 改成 $2+\varepsilon$。重复同样的两次行消元，最后一行变成 $(0,0,\varepsilon)$。任何非零 $\varepsilon$ 都会给出新主元。

```text
扰动 0 精确秩 2
扰动 1/1000 精确秩 3
扰动 1/1000000000000 精确秩 3
```

这里用整数构造分数，再用分数消元。若读数只准到小数点后三位，第三个方向即便在精确算术中存在，也未必能可靠分辨。需要说明什么尺度以下的变化允许忽略。

把矩阵沿互相垂直的方向分解，各方向的非负伸缩率称为奇异值（singular values）。现在换一张正对角矩阵，伸缩率可以直接读出来：$100,10,1,0.01$。相对阈值为 $\tau$ 时，本节把大于 $\tau\sigma_1$ 的奇异值个数称作数值秩（numerical rank），其中 $\sigma_1$ 是最大奇异值。

<<< @/public/math-for-llms/code/matrix-rank.py#threshold

<MathSteps lesson="matrix-rank" title="提高阈值，观察哪些方向被丢掉">比较相对阈值 0.0001 与 0.001。阈值变了，数值秩为什么没变？</MathSteps>

### 保留两个方向要付出多大误差？

若只保留 100 和 10，差矩阵只剩两个非零对角元。用弗罗贝尼乌斯范数（Frobenius norm，即所有元素平方和的平方根）度量误差：

$$
\lVert D-D_2\rVert_F=\sqrt{1^2+0.01^2}\approx1.00005.
$$

对一般实矩阵，截断奇异值分解能在所有秩不超过 $k$ 的矩阵中达到最小的弗罗贝尼乌斯误差，误差平方是被舍弃奇异值的平方和。这里的代码只验证了能直接读出奇异值的对角例子。矩阵重建误差小，也还需要单独测量模型任务的变化。

另一个连续的指标是稳定秩（stable rank）。对非零矩阵，它等于 $\sum_i\sigma_i^2/\sigma_1^2$。这张对角矩阵的精确秩为 4，稳定秩却只有约 1.0101，因为最大的方向贡献了绝大部分平方和。

## 5. LoRA 的秩限制落在哪里？ {#lora}

设已有权重 $W$ 是 $m\times n$ 的矩阵。低秩适配（LoRA）用两个因子生成更新，先忽略缩放系数：

$$
W'=W+BA,\qquad
B\in\mathbb R^{m\times r},\quad
A\in\mathbb R^{r\times n}.
$$

任意输入经过 $BA$，输出必在 $B$ 的列空间里。那里最多有 $r$ 个独立方向，所以 $\operatorname{rank}(BA)\le r$。若因子本身有相关列或相关行，实际秩还可以更低。

这个限制只施加在更新上。脚本以三阶单位阵作为底座，给它加一个外积：

$$
\Delta W=\begin{bmatrix}1\\2\\3\end{bmatrix}
\begin{bmatrix}1&0&0\end{bmatrix}.
$$

更新只有一条非零列，秩为 1。合并结果是对角线为 $2,1,1$ 的下三角矩阵，仍然满秩。

```text
更新秩 1 合并后秩 3
全矩阵 16777216 两因子 65536 参数量比 256
```

最后一行另算了一张 $4096\times4096$ 的权重表，取 $r=8$。两因子共有 $8(4096+4096)$ 个参数。256 倍比较的是这一个投影层的全量可训练参数与两个新增因子的参数量，未计算冻结的底座、激活、梯度或优化器状态。

## 6. 注意力分数的秩能约束权重吗？

乘积的秩不超过任一因子的秩。以单头未加掩码的 $QK^\top$ 为例，若键的特征宽度为 $d_k$，每列都是 $Q$ 的列的线性组合，所以秩不超过 $d_k$。

但逐行 softmax 是非线性变换。举个二阶例子，分数表两行分别为 $(0,0)$ 和 $(0,1)$，秩为 1。归一化后第一行是 $(1/2,1/2)$，第二行是 $(1/(1+e),e/(1+e))$。两行都和为 1，又不相等，因此不能互为倍数，新的秩是 2。不能把分数表的秩界直接套在注意力权重上。

::: warning 常见误区
- 行列式为零只能说明方阵不满秩，还要数主元才能确定剩下多少方向。
- 数值秩依赖阈值、尺度和数据精度。报告数值秩时要把判据一起写出来。
- 低秩分解未必节省存储。仅比较稠密参数个数时，必须满足 $r(m+n)<mn$ 才有优势。
:::

## 本章结论

秩数的是独立方向。原来的两个旋钮足以产生所有合法输出；第三个旋钮提供了另一种写法，同时引入一个看不见的输入方向。近似计算时还要回答，允许舍弃的方向有多大。

## 检查理解

<details><summary>1 · 为什么不能只凭第三列等于前两列之和，就断言秩为 2？</summary>

它只给出秩至多为 2。还得证明前两列独立。若前两列也互为倍数，秩就可能只有 1。

</details>

<details><summary>2 · 把矩阵 M 的第三列删掉，秩和零空间维数怎样变化？</summary>

前两列独立，秩仍为 2。输入维度从 3 降为 2，零空间维数从 1 降为 0。

</details>

<details><summary>3 · 原矩阵右下角加 ε 后，行列式是多少？</summary>

用第三行减去前两行得到对角线为 $1,1,\varepsilon$ 的上三角阵。两次行加法都不改变行列式，结果是 $\varepsilon$。

</details>

<details><summary>4 · 相对阈值为 0.01 时，奇异值 1 会被保留吗？</summary>

不会。绝对阈值为 $100\times0.01=1$，本节采用严格大于，保留 100 和 10。

</details>

<details><summary>5 · 把所有奇异值同时放大 10 倍，相对阈值法给出的数值秩会变吗？</summary>

在精确算术下不变。每个奇异值与绝对阈值同时乘 10，比较结果相同。若固定绝对阈值，答案可能改变。

</details>

<details><summary>6 · 一个 8 行 8 列的矩阵用中间宽度 4 分解，能节省多少参数？</summary>

两因子共有 $4(8+8)=64$ 个参数，与原来一样多。还没有计入其他元数据。

</details>

<details><summary>7 · 两个秩为 1 的矩阵相加，秩一定为 2 吗？</summary>

不一定。互为相反数时和为零；两者相同时和仍为秩 1。分别只在二阶方阵左上角与右下角放 1，相加得到秩 2。

</details>

<details><summary>8 · 为什么低秩更新能改变每一个权重？</summary>

两条各分量都非零的向量做外积，每个格子都是非零数，整个矩阵却只有一个独立列方向。低秩与稀疏是不同约束。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/05-Matrix-Rank/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/05-Matrix-Rank/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/05-Matrix-Rank/exercises.ipynb)。
- 对照阅读：[矩阵的两种读法](./matrix-operations.md#columns) · [缩放点积注意力](./attention.md)。

知道独立方向的个数后，还可以具体指出它们分别位于输入还是输出空间。下一节：[2.6 向量空间与子空间 →](./subspaces.md)。
