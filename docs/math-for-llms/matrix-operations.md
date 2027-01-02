---
title: "2.2 · 矩阵运算"
description: "用同一个三行两列的线性层比较行点积、列组合、批量乘法和外积，再检验转置、左逆与伪逆。"
pageClass: math-book
outline: 2
---

# 2.2 · 矩阵运算

[全书目录](./index.md) · [上一节](./vectors.md) · [术语表](./glossary.md) · [下一节](./linear-systems.md)

::: tip 本章学习目标
能根据输入和输出推断矩阵形状；能用行、列和外积三种方式复算乘积；能判断转置、逆与伪逆各解决什么问题。

**前置：** 读过 [2.1 向量与空间](./vectors.md)，会计算两个向量的点积。

**实践方式：** [matrix-operations.ipynb](/math-for-llms/notebooks/matrix-operations)（预览代码和输出） · <a href="/math-for-llms/code/matrix-operations.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

给上一节的向量装三个读数表。第一只表读第一个分量，第二只读第二个分量，第三只读两者之和。输入是 3 和 1，三个读数就是 3、1、4。

如果只拿到这三个读数，能找回原输入吗？很容易，抄下前两个即可。但如果有人把读数写成了 3、1、7 呢？这时，选择怎么读回来，直接决定了你信任哪两条记录。

## 1. 把三个问题写成三行

本节默认把单个输入写成列向量。每一行的系数决定相应读数怎样计算。把三行堆起来，就得到权重矩阵（matrix）$A$：

$$
A=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix},
\qquad
x=\begin{bmatrix}3\\1\end{bmatrix},
\qquad
Ax=\begin{bmatrix}3\\1\\4\end{bmatrix}.
$$

$A\in\mathbb R^{3\times2}$ 有 3 行、2 列。第 $i$ 行要和整个输入做点积，所以列数必须与输入分量数相同。做完三次点积，输出有三个分量。用[指标记号](./index-notation.md)写出来：

$$
y_i=\sum_{j=1}^2 A_{ij}x_j,\quad i=1,2,3.
$$

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/matrix-operations.py" download>完整实验脚本</a>。下载后运行 `python matrix-operations.py`，或在 [Notebook](./notebooks/matrix-operations.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/matrix-operations.py#forward

```text
逐行点积 [3, 1, 4]
```

点积里使用 `strict=True`，确保两个向量一样长。如果不检查，长度不同时普通的 `zip` 会提前结束，漏掉的乘积很可能藏在一个看起来合理的答案里。

## 2. 同一次乘法，换成按列读 {#columns}

把第一列记成 $a=(1,0,1)^\top$，第二列记成 $b=(0,1,1)^\top$。第一次只打开第一个输入，第二次只打开第二个输入，再把结果相加：

$$
Ax=3a+b
=\begin{bmatrix}3\\0\\3\end{bmatrix}
+\begin{bmatrix}0\\1\\1\end{bmatrix}.
$$

![第一列乘 3 和第二列乘 1 的各项贡献相加，依次得到 3、1、4。](/math-for-llms/figures/matrix-operations.svg)

横着读第三行，两个输入都参与了总和。竖着看第一列，第一个输入会同时影响第 1、3 个输出。行告诉我们「这个输出读了谁」，列告诉我们「改变这个输入会影响谁」。

<MathSteps lesson="matrix-operations" title="先放入第一列的贡献，再放入第二列">停在第二帧，预测哪一个读数接下来不会改变。</MathSteps>

让输入在整个平面上自由变化。任意输出都形如 $(u,v,u+v)^\top$，所以只能落在三维空间的一张平面上。第三个读数可以用来检查一致性，却没有引入独立的输入信息。

## 3. 一批样本为什么写成乘转置？ {#batch}

现在把三个样本按行放进 $X$。每一行是单样本列向量的转置（transpose）：

$$
X=\begin{bmatrix}3&1\\1&-1\\0&2\end{bmatrix}.
$$

对第一个样本，原式 $y=Ax$ 两侧同时转置，得到 $y^\top=x^\top A^\top$。所以批量结果是

$$
\underbrace{X}_{3\times2}
\underbrace{A^\top}_{2\times3}
=\underbrace{Y}_{3\times3}.
$$

左边的 3 代表样本数，右边的 3 代表每个样本的输出数。恰好相等很容易掩盖错误。只取前两个样本再算一次，输出应当变成两行三列。

<<< @/public/math-for-llms/code/matrix-operations.py#batch

```text
批量输出 [[3, 1, 4], [1, -1, 0], [0, 2, 2]]
```

### 第三种读法：外积累加

计算 $Y_{ik}=\sum_j X_{ij}A_{kj}$，如果先固定特征 $j$，每个样本的这个特征都要乘上每个输出对它的系数。两条列向量的所有配对组成一张表，叫外积（outer product）。

$$
Y=
\begin{bmatrix}3\\1\\0\end{bmatrix}
\begin{bmatrix}1&0&1\end{bmatrix}
+
\begin{bmatrix}1\\-1\\2\end{bmatrix}
\begin{bmatrix}0&1&1\end{bmatrix}.
$$

看第二行第三列：第一张表贡献 1，第二张表贡献 $-1$，总和为 0。沿收缩轴分块时可以先算每块的部分积再相加；沿样本轴分块时，结果则按行拼起来。分块方向决定了合并方式。

## 4. 先后顺序会改变结果吗？

取一个剪切矩阵 $S$ 和一个缩放矩阵 $D$。前者把第二个分量加给第一个，后者只把第一个分量放大两倍。

$$
S=\begin{bmatrix}1&1\\0&1\end{bmatrix},
\quad D=\begin{bmatrix}2&0\\0&1\end{bmatrix}.
$$

对列向量从右往左读。先剪切，$(3,1)$ 变成 $(4,1)$，再放大得到 $(8,1)$；先放大，得到 $(6,1)$，再剪切得到 $(7,1)$。所以 $DS\ne SD$。

矩阵乘法满足结合律。$A(DS)$ 和 $(AD)S$ 具有相同的变换顺序，只是提前合并了不同的两步。若两层之间夹了 ReLU，就不能把两张权重直接合并，原因见[函数复合](./functions-and-mappings.md)。

| 写法 | 条件 | 在做什么 |
| --- | --- | --- |
| $A+B$ | 形状相同 | 对应格子相加，例如叠加更新 |
| $cA$ | $c$ 为标量 | 所有格子乘同一个数 |
| $A\odot B$ | 此处取相同形状 | 逐元素乘法，例如门控 |
| $AB$ | 左列数等于右行数 | 沿公共维度累加乘积 |
| $\operatorname{tr}(G)$ | $G$ 为方阵 | 只加对角线元素 |

把批量输出整体加上一个长度为 3 的偏置，在数学上相当于给每行加同一个向量。代码里的广播（broadcasting）只是在描述这次重复。要检查它对不对，可以先问偏置是按样本给，还是按输出特征给。

## 5. 转置、左逆与伪逆 {#inverse}

回到原问题。$A^\top$ 的形状刚好能把三个数读成两个数。那它能撤销 $A$ 吗？先试着算：

$$
A^\top A=
\begin{bmatrix}2&1\\1&2\end{bmatrix}=G.
$$

对角线记录两列各自的长度平方，非对角线记录它们的点积。这张内积表叫格拉姆矩阵（Gram matrix）。它不是单位矩阵，$A^\top Ax=(7,5)^\top$，原输入没有回来。只有列向量两两正交且长度都为 1 时，转置才是左逆。

另选一张矩阵 $L$，专门取前两项。它满足 $LA=I_2$，可以撤销一次正常的写入。

<<< @/public/math-for-llms/code/matrix-operations.py#inverse

```text
先读再写 [3, 1, 4]
转置读回 [7, 5]
```

为什么 $AL$ 不能等于 $I_3$？任意经过 $A$ 的结果都满足第三项等于前两项之和。若 $AL$ 是单位矩阵，连 $(3,1,7)^\top$ 都该能原样写回，矛盾。

### 如果三个读数都值得相信

$L$ 完全忽略最后一项。另外一种读法要让重新写出的三个数与记录之间的**平方误差之和最小**。当 $A$ 的列线性无关时，摩尔–彭若斯伪逆（Moore–Penrose pseudoinverse）可以写成

$$
A^+=(A^\top A)^{-1}A^\top
=\frac13\begin{bmatrix}2&-1&1\\-1&2&1\end{bmatrix}.
$$

对准确记录，$A^+Ax=x$。对有冲突的记录，$A^+(3,1,7)^\top=(4,2)^\top$。再写回是 $(4,2,6)^\top$，每项只差 1。下一节会推导它为什么最优。在实际数值计算中，这个表达式用来理解结构，求解时可以直接做矩阵分解，不必先显式构造逆。

## 6. 回到语言模型的线性层

将输入的两个特征换成 $d$ 个，输出的三个读数换成 $m$ 个。把批与位置临时展成 $BT$ 行，就能写出 $Y=XW^\top$，其中权重 $W$ 有 $m$ 行、$d$ 列。每个位置使用同一张权重表。

如果目标是比较不同位置，就要让两个位置下标同时保留下来。注意力里的 $QK^\top$ 左右两边都来自样本表示，得到查询位置与键位置的配对分数。看上去都乘了转置，右边每行代表的对象却不同。

::: warning 常见误区
- 两个矩阵形状相同就能逐格相乘，常规矩阵乘法还要检查内部维度。
- 方阵也未必可逆。两列相同就足以让不同输入得到相同输出。
- 一侧可逆不能随意交换顺序。$LA$ 作用于输入空间，$AL$ 作用于输出空间。
:::

## 本章结论

一张矩阵可以按行解释读数，按列追踪输入的贡献，按外积理解批量计算。对准确记录，取前两项就能恢复输入。遇到矛盾记录，问题就从「能不能逆」变成了「应当按什么准则修正」。

## 检查理解

<details><summary>1 · 映射 (x,y) → (x,y,x+y) 的输入是 (−2,5)，三个输出中哪一项最大？</summary>

三个输出是 $(-2,5,3)$，第二项最大。第三项是和，有负数参与时不一定比两项都大。

</details>

<details><summary>2 · 在映射 (x,y) → (x,y,x+y) 中，只把 x 增加 0.1，三个输出各改变多少？</summary>

改变量是第一列乘 0.1，即 $(0.1,0,0.1)^\top$。这与原来的输入值无关。

</details>

<details><summary>3 · 输入 X 有 7 行、每行 2 个特征，权重 A 的形状是 3×2。应计算 XA 还是 XAᵀ？</summary>

$X$ 的形状为 $7\times2$，$A$ 为 $3\times2$，内部维度不同。$XA^\top$ 的形状为 $7\times3$。

</details>

<details><summary>4 · 怎样从点积公式看出乘积转置时要倒序？</summary>

$(AB)_{ji}=\sum_k A_{jk}B_{ki}=\sum_k (B^\top)_{ik}(A^\top)_{kj}$。这正是 $(B^\top A^\top)_{ij}$。

</details>

<details><summary>5 · 设 G = AᵀA，为什么 G 的迹等于 A 中所有元素的平方和？</summary>

$G=A^\top A$ 的对角线是每一列的平方和，相加恰好覆盖每个元素一次。本例是 $2+2=4$，也是 $A$ 的弗罗贝尼乌斯范数的平方。

</details>

<details><summary>6 · 映射 (x,y) → (x,y,x+y) 的输出为 (s,t,w)。只用 s 和 w，怎么还原 (x,y)？</summary>

取输出 $(s,t,w)$，返回 $(s,w-s)$。它对应的两行是 $(1,0,0)$ 和 $(-1,0,1)$。对合法记录总能恢复原输入，对冲突记录则可能与 $L$ 不同。

</details>

<details><summary>7 · 逐格乘单位矩阵与右乘单位矩阵有什么差别？</summary>

对方阵 $G$，$G\odot I$ 只留下对角线，而 $GI=G$ 保留整个矩阵。

</details>

<details><summary>8 · 原记录是 (3,1,7)。直接取前两项后写回 (3,1,4)，用伪逆则写回 (4,2,6)。两种结果与原记录的平方误差之和各是多少？</summary>

直接取前两项后写回 $(3,1,4)$，平方误差为 9。伪逆写回 $(4,2,6)$，平方误差是 $1+1+1=3$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/02-Matrix-Operations/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/02-Matrix-Operations/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/02-Matrix-Operations/exercises.ipynb)。
- 接着推导：[矩阵乘法的指标记号](./index-notation.md#einsum) · [左逆与右逆](./functions-and-mappings.md#inverse)。

怎样在不猜答案的前提下找到 $(4,2)$？下一节：[2.3 线性方程组 →](./linear-systems.md)。
