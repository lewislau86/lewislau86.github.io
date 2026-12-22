---
title: "2.1 · 向量与空间"
description: "从两条检索结果的排名分歧出发，手算范数、点积、余弦和正交投影，解释向量的长度与方向各保留了什么。"
pageClass: math-book
outline: 2
---

# 2.1 · 向量与空间

[全书目录](./index.md) · [上一章](./proof-techniques.md) · [术语表](./glossary.md) · [下一节](./matrix-operations.md)

::: tip 本章学习目标
能为同一组坐标选择合适的距离；能解释点积和余弦排序为何不同；能推导直线上的最近点并核对残差。

**前置：** 会用[求和记号](./sums-and-products.md)，知道平方与平方根。向量运算从头展开。

**实践方式：** [vectors.ipynb](/math-for-llms/notebooks/vectors)（预览代码和输出） · <a href="/math-for-llms/code/vectors.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

给检索器一个查询 $x=(3,1)$。候选甲的向量恰好也是 $(3,1)$，候选乙是 $(4,4)$。只看数字，谁应该排在前面？

如果检索器按点积排序，乙胜出。如果先把每个向量缩到单位长度，甲胜出。两次计算都正确。分歧出在一个选择上：**向量更长，要不要额外加分？**

## 1. 两个数怎样变成一个向量

把 $x$ 看作从原点出发的一支箭头，先向右走 3，再向上走 1。也可以把它看作一个词元在两条特征轴上的取值。本章用手工构造的小向量，坐标没有预先指定的语义。

平面上的两条标准基向量是 $e_1=(1,0)$、$e_2=(0,1)$。把每条箭头分别伸缩，再首尾相接，就能得到任意位置：

$$
x=3e_1+e_2=(3,0)+(0,1)=(3,1).
$$

这种「各自乘一个数，再相加」的形式叫线性组合（linear combination）。允许系数取任意实数，所有能得到的结果构成这组向量的张成空间（span）。单独用 $(1,1)$ 只能走到直线 $y=x$ 上；再给一条不平行的方向，就能走遍平面。

同一支箭头也可以换一组基来描述。令 $u=(1,1)$、$v=(1,-1)$，则

$$
2u+v=(2,2)+(1,-1)=(3,1).
$$

在新基下坐标是 $(2,1)$。变的是记录方式。把两个系数代回对应的基，原来的向量就回来了。后面提到长度时，除非特别说明，都使用原来的标准正交坐标。

## 2. 长度和距离取决于度量

范数（norm）给每个向量分配一个非负长度。长度为零的只有零向量，乘以标量后长度按其绝对值缩放，两段路的总长至少等于直接到达的长度。这三条要求容许多种选择。

| 度量 | 定义 | $x=(3,1)$ |
| --- | --- | --- |
| $L_1$ 范数 | $\sum_i\lvert x_i\rvert$ | 沿网格走，共 4 |
| $L_2$ 范数 | $\sqrt{\sum_i x_i^2}$ | 直线长 $\sqrt{10}$ |
| $L_\infty$ 范数 | $\max_i\lvert x_i\rvert$ | 最大单项偏移 3 |

两点的距离可以用差向量的长度定义：$d(x,y)=\lVert x-y\rVert$。例如 $x$ 与乙的差是 $(-1,-3)$，欧氏距离为 $\sqrt{10}$。甲就在查询点上，欧氏距离为 0。

在模型里，若关心误差最严重的一个分量，可以看无穷范数；若关心一整批误差合起来有多大，常用平方和。把各项直接相加可能发生正负抵消，这恰好是几种范数都要避免的事。

## 3. 排名为什么反过来了？ {#similarity}

两个实向量的标准内积（inner product），也叫点积（dot product），把对应分量相乘再相加。对非零向量，它有一个几何解释：

$$
x^\top k=\sum_i x_i k_i
=\lVert x\rVert_2\lVert k\rVert_2\cos\theta.
$$

查询固定时，点积同时受候选的长度和方向影响。把它除以两边的长度，得到余弦相似度（cosine similarity）。先手算开头的两项：

- 甲的点积是 $3^2+1^2=10$，余弦为 1。
- 乙的点积是 $3\cdot4+1\cdot4=16$，余弦为 $16/\sqrt{320}\approx0.89443$。

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/vectors.py" download>完整实验脚本</a>。下载后运行 `python vectors.py`，或在 [Notebook](./notebooks/vectors.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/vectors.py#scores

```text
(3, 1) 点积 10 余弦 1.0
(4, 4) 点积 16 余弦 0.89443
(-3, -1) 点积 -10 余弦 -1.0
```

第三个候选与查询长度相同、方向相反。余弦等于 $-1$，说明它们在同一条直线上，指向不同端。零向量与所有向量的点积都是零，但没有方向，所以实验在计算它的余弦时明确报错。

### 归一化以后，距离和余弦给出相同顺序

对两个单位向量 $a,b$，展开平方：

$$
\lVert a-b\rVert_2^2
=a^\top a+b^\top b-2a^\top b
=2-2\cos\theta.
$$

余弦越大，平方距离越小。比较同一批单位向量时，这两种排序等价。若只把查询归一化，所有点积都除以同一个正数，原始点积的顺序依旧不变。

## 4. 哪个点离输入最近？ {#projection}

现在只保留一个方向 $u=(1,1)$。如果只能用 $tu$ 近似 $x=(3,1)$，系数 $t$ 应该取多少？先试 1 和 3，分别得到 $(1,1)$ 和 $(3,3)$，两点离输入都是 2。往中间走会怎样？

$$
\begin{aligned}
\lVert x-tu\rVert_2^2
&=(3-t)^2+(1-t)^2\\
&=2(t-2)^2+2.
\end{aligned}
$$

因为平方项最小是 0，最近点是 $p=2u=(2,2)$。这个点叫 $x$ 到该直线的正交投影（orthogonal projection）。还没解释掉的部分叫残差（residual），这里 $r=x-p=(1,-1)$。

![绿色直线上的投影点为 (2, 2)，它与蓝色输入终点之间的橙色虚线垂直于绿色直线。](/math-for-llms/figures/vectors.svg)

沿蓝线一次走到输入；也可以先沿绿线走到投影，再沿橙色虚线走完残差。直角告诉我们 $r^\top u=0$。这条关系能直接推广到高维，不必逐个分量配方。

<MathSteps lesson="vectors" title="沿着同一条直线移动候选点">从头播放，观察残差点积从正变负时，距离平方在哪一帧最小。</MathSteps>

## 5. 为什么点积能找出投影？

设 $u\ne0$，要求残差垂直于 $u$，得到

$$
u^\top(x-\alpha u)=0
\quad\Longrightarrow\quad
\alpha=\frac{u^\top x}{u^\top u}.
$$

<<< @/public/math-for-llms/code/vectors.py#projection

```text
投影 (2.0, 2.0) 残差 (1.0, -1.0) 正交检查 0.0
```

还差一步：为什么垂直就意味着最近？把任意另一个候选 $tu$ 与输入的差拆开，两部分正交，所以交叉项为零：

$$
\lVert x-tu\rVert_2^2
=\lVert r\rVert_2^2+(\alpha-t)^2\lVert u\rVert_2^2.
$$

右边第二项只在 $t=\alpha$ 时等于零。这同时证明了最优性和唯一性。令 $t=0$，就得到 $\lVert x\rVert_2^2=\lVert p\rVert_2^2+\lVert r\rVert_2^2$，本例为 $10=8+2$。

再看投影的长度：$\lVert p\rVert_2=|u^\top x|/\lVert u\rVert_2$。它最多与原向量一样长，于是得到柯西–施瓦茨不等式 $|u^\top x|\le\lVert u\rVert_2\lVert x\rVert_2$。这解释了余弦为什么一定落在 $[-1,1]$。

## 6. 从平面走到嵌入空间

换成上千个分量，加法、点积和投影的公式原样适用。有一件事却容易被二维直觉误导：在高维空间里，随机方向之间的点积往往很小。

做一个可算的假设。两个向量的每个分量各自独立、等概率取 $\pm1/\sqrt d$。每个向量的长度恰好为 1。点积是 $d$ 个独立的 $\pm1/d$ 之和，均值为 0，方差为 $d/d^2=1/d$。当 $d=100$ 时标准差是 0.1，$d=10000$ 时是 0.01。

这是一个随机方向的参照。训练过的词向量可能朝某些方向聚集。评估检索结果时，先确认训练用的相似度、是否归一化和候选集的分布，再解释一个余弦分数的高低。

::: warning 常见误区
- 投影系数 $\alpha$ 是坐标，投影向量是 $\alpha u$。只有 $u$ 为单位向量时，系数才直接等于点积。
- 给方向乘一个正数不会改变余弦，却会改变原始点积。注意力中除以固定的 $\sqrt{d_k}$ 也没有消掉每个键各自的长度。
- 非正交基下，直接对坐标做平方和开根号，通常得不到原空间的欧氏长度。
:::

## 本章结论

开头的两个排名采用了不同标准。点积保留候选长度，余弦只比较方向。若还想保留某一方向上的具体分量，就求正交投影，用残差和方向的点积检查答案。

## 检查理解

<details><summary>1 · 把乙改成 (2, 2)，两个指标分别怎样变化？</summary>

原来的乙缩短了一半。点积从 16 变成 8，余弦仍约为 0.89443。这时甲在两个指标下都排在前面。

</details>

<details><summary>2 · 用向量 (2, 2) 表示同一条直线，投影系数是多少？</summary>

分子是 $3\cdot2+1\cdot2=8$，分母也是 8，系数为 1。投影点依然是 $(2,2)$。

</details>

<details><summary>3 · 把 x 写成 u 和 v 的线性组合，为什么系数只有一组？</summary>

联立 $a+b=3$、$a-b=1$，得到 $a=2,b=1$。两个方向不平行，不能用其中一个抵消另一个的非零倍数。

</details>

<details><summary>4 · 给出与 (3, 1) 正交的非零向量。</summary>

例如 $(1,-3)$。点积为 $3-3=0$，它的任意非零倍数也可以。

</details>

<details><summary>5 · 点积为 0 能说明两个随机变量相互独立吗？</summary>

不能。点积是向量的几何关系。即便把数据中心化后解释为零相关，也需要额外的分布条件才能推出独立。

</details>

<details><summary>6 · 单位向量的余弦为 0.5，它们之间的欧氏距离是多少？</summary>

平方距离为 $2-2\times0.5=1$，因此距离为 1。

</details>

<details><summary>7 · 向量 (1, −1) 的三种范数分别是多少？</summary>

绝对值之和是 2，欧氏长度为 $\sqrt 2$，最大绝对值为 1。两项的代数和为零，不能当作长度。

</details>

<details><summary>8 · 两个候选向量做加权平均，结果可能离开它们张成的空间吗？</summary>

不会。加权平均是线性组合。若权重非负且和为 1，结果还被限制在线段上。这个额外约束在注意力的加权读值里会再次出现。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/01-Vectors-and-Spaces/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/01-Vectors-and-Spaces/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/02-Linear-Algebra-Basics/01-Vectors-and-Spaces/exercises.ipynb)。
- 对照阅读：[函数与嵌入表](./functions-and-mappings.md) · [注意力的点积与缩放](./attention.md)。

下一节让三条不同的方向同时去读 $(3,1)$。把三个点积排在一起，就得到 [2.2 矩阵运算 →](./matrix-operations.md)。
