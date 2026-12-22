---
title: "11.4 · 谱图理论"
description: "从七条边的平方差推到拉普拉斯矩阵的谱，手算六点图的第二特征向量，用切分、图傅里叶变换和热扩散解释两个主题的边界。"
pageClass: math-book
outline: 2
---

# 11.4 · 谱图理论

[全书目录](./index.md) · [上一节](./graph-algorithms.md) · [术语表](./glossary.md) · [下一节](./graph-neural-networks.md)

::: tip 本章学习目标
能把拉普拉斯二次型解释为边上的能量，证明零特征值与分量数的关系，手算 Fiedler 向量，并区分普通谱、归一化谱和扩散速度。

**前置：** [3.1 特征值与特征向量](./eigenvalues.md) · [3.7 正定矩阵](./positive-definite.md) · [11.2 图的表示](./graph-representations.md)。

**实践方式：** [spectral-graph-theory.ipynb](/math-for-llms/notebooks/spectral-graph-theory)（打开实验室可逐格运行） · <a href="/math-for-llms/code/spectral-graph-theory.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="6" />

把六篇文档的主题标签擦掉，只给你七条链接。能不能给每篇文章标一个数，让相互链接的文章尽量接近，同时又能把两组主题分开？

把所有文章都标成零当然最平滑，代价是看不出任何区别。我们给自己加两条限制，六个数的和要为零，平方和要为一。现在还有什么选择？

## 1. 把相邻文章的分歧加起来 {#energy}

记文档上的数为列向量 $x$，称为图信号。先用最直观的标准衡量它的起伏，每条边两端相减再平方，每条无向边只算一次。设 $A$ 是对称邻接矩阵，$D$ 为度矩阵，$L=D-A$。

$$
\begin{aligned}
x^\top Lx
&=\sum_i d_ix_i^2-\sum_{i,j}A_{ij}x_ix_j\\
&=\sum_{\{i,j\}\in E}(x_i^2+x_j^2-2x_ix_j)\\
&=\sum_{\{i,j\}\in E}(x_i-x_j)^2.
\end{aligned}
$$

中间那一行的二来自邻接矩阵同时保存两个方向。也可以直接用上一节的关联矩阵，$L=BB^\top$，所以 $x^\top Lx=\|B^\top x\|_2^2$。无论取什么实向量，能量都非负，$L$ 是半正定矩阵。

给左边三点标一，右边三点标负一。先别算整个矩阵，直接在图上找出唯一有贡献的边。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/spectral-graph-theory.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/spectral-graph-theory.py" download>下载完整脚本</a>后运行 `python spectral-graph-theory.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/spectral-graph-theory.py)。
:::

<<< @/public/math-for-llms/code/spectral-graph-theory.py#energy

```text
原图能量 4，撤桥后 0
分组向量的瑞利商 0.666667
```

桥 CD 两端相差二，平方就是四。这个试探向量的平方和为六，若缩放到单位长度，能量也随之除以六。**瑞利商**把缩放这一步放进了分母。

$$
R(x)=\frac{x^\top Lx}{x^\top x},\qquad x\ne0.
$$

### 零能量能有几种独立的写法

平方和为零，要求每条边两端的数都相同。沿着一条路径把相等关系传下去，同一个分量上的数必定相同。反过来，每个分量各填一个常数，显然满足 $Lx=0$。

所以每个分量的指示向量都提供一个独立的零方向，它们又能拼出所有零方向。既然实对称矩阵可以正交对角化，**零特征值的重数恰好等于连通分量数**。原图有一个零方向。撤掉 CD 后，左组和右组可以分别选常数，出现第二个零方向。

## 2. 从左右对称手算第二个特征值 {#fiedler}

把特征值从小到大排列成 $\lambda_1\le\cdots\le\lambda_6$。第一方向是常数向量，特征值为零。只要要求 $x$ 与常数向量正交，展开到剩余五个单位特征向量上，瑞利商就成了其余特征值的加权平均。因此

$$
\lambda_2=\min_{x\perp\mathbf1,\ x\ne0}R(x).
$$

$\lambda_2$ 叫代数连通度，对应的向量称为 Fiedler 向量。试探分组只给出上界 $2/3$。若允许桥两端往零靠近一点，桥上的差减小，组内的差略有增加，最后能不能更省？

利用 A、B 对称以及左右两组镜像，试一个两侧反号的向量 $(a,a,b,-b,-a,-a)$。逐行写出 $Lx=\lambda x$。对 A，邻居是 B、C；对 C，邻居是 A、B、D。

$$
\begin{aligned}
a-b&=\lambda a,\\
4b-2a&=\lambda b.
\end{aligned}
$$

第一行给 $b=(1-\lambda)a$。代入第二行得到 $\lambda^2-5\lambda+2=0$，两根是 $(5\pm\sqrt{17})/2$。这里找到了两个特征值，还缺四个方向来证明较小的根确实排第二。

一个方向是常数。另三个可以分别在 A 与 B 之间取反号，在 E 与 F 之间取反号，以及取 $(1,1,-2,-2,1,1)$。逐个乘上 $L$ 都会发现后面三个方向的特征值为三。加上刚才的两根，六维空间已经填满。

<<< @/public/math-for-llms/code/spectral-graph-theory.py#modes

```text
特征值 [0, 0.438447, 3, 3, 3, 4.561553]
第二方向 [0.464705, 0.464705, 0.260956, -0.260956, -0.464705, -0.464705]
```

![第二特征向量把 ABC 和 DEF 分在零线两侧，桥端 C 和 D 的绝对值比外围四点小。](/math-for-llms/figures/spectral-graph-theory.svg)

沿着零线读图。A、B 的高度相同，C 仍在正侧，但已经明显靠近零。另一端恰好反过来。若另一个求解器给出一整列相反的符号，它只是交换了两组名字。特征值三出现三次，连特定的三个基向量也未必一样，此时要比较它们张成的子空间。

## 3. 用正负号把连续值变回两组 {#cut}

按第二方向的正负号分开，得到 $S=\{A,B,C\}$ 和 $T=\{D,E,F\}$。记跨组边权总和为 $\operatorname{cut}(S,T)$。简单追求跨组边少可能只切出一个小角落，可以把组的大小也纳入目标。

若 $S$ 中都填 $1/|S|$，$T$ 中都填 $-1/|T|$，向量和为零。只有跨组边贡献能量，除以向量平方和后得到

$$
\operatorname{RatioCut}
=\operatorname{cut}(S,T)\left(\frac1{|S|}+\frac1{|T|}\right).
$$

本例为 $2/3$。若取消“向量只能取两个值”的限制，就得到上面求 $\lambda_2$ 的连续问题。这个放松后的最小值会小一些。一般图上按零切分未必给出最优离散解，还可以将特征向量排序后逐个试切点。

若更关心每组承担的连接总量，就把点数换成体积 $\operatorname{vol}(S)=\sum_{i\in S}d_i$。这样得到归一化割（NCut）。实验第三格按边的两个端点分别计数。

```text
正半组 ABC
跨组 1，体积 7 和 7，归一化割 0.285714
```

用度加权的内积替代普通内积，相应的连续问题就变成最小化 $x^\top Lx/(x^\top Dx)$，要求 $x^\top D\mathbf1=0$。令 $u=D^{1/2}x$，得到对称归一化拉普拉斯。另一种常见形式来自随机游走。

$$
\begin{aligned}
L_{\mathrm{sym}}&=I-D^{-1/2}AD^{-1/2},\\
L_{\mathrm{rw}}&=I-D^{-1}A.
\end{aligned}
$$

无孤立点时，两者通过对角矩阵相似，有相同的特征值。它们的第二特征值一般不同于刚才算出的 $0.438447$。构造谱嵌入时，要记下用的是哪个算子、是否去掉平凡方向，以及是否对每个顶点的坐标再归一化。

### 窄桥会怎样限制混合

考虑无孤立点的无向连通图，定义一刀的导通率为跨组边权除以两边较小的体积，所有非平凡切分中最小的值为 $h$。Cheeger 不等式给出

$$
h^2/2\le\lambda_2(L_{\mathrm{sym}})\le2h.
$$

我们的切分给出 $h\le1/7$。总度为十四，较小一边的体积至多七；图又连通，每一刀至少跨一条边，所以这里还可以确定 $h=1/7$。从一侧出发的随机游走只能借助 CD 到另一侧。讨论收敛速度时，还要留意周期性，常用一半概率停在原地的惰性游走来消除来回振荡。

## 4. 图上的低频和高频在哪里 {#heat}

一排采样点可以按时间排列，图的顶点却没有天然先后。这里用**沿边变化得快不快**来定义频率。把六个标准正交特征向量排成矩阵 $U$，有 $L=U\Lambda U^\top$。图傅里叶变换就是把信号投到这组方向上。

$$
\hat x=U^\top x,\qquad x=U\hat x,\qquad
x^\top Lx=\sum_i\lambda_i\hat x_i^2.
$$

原来的正负一信号在常数方向上投影为零。它主要沿第二方向变化，另外还需要一点高频来补回桥端的跳变。

```text
频率系数 [0, 2.380733, 0, 0, 0, -0.576288]
```

现在让每篇文章的数值沿链接扩散。设变化率为 $dx/dt=-Lx$，在特征基下，六个坐标互不干扰，第 $i$ 项只需乘 $e^{-t\lambda_i}$。特征值越大，衰减得越快。

<<< @/public/math-for-llms/code/spectral-graph-theory.py#heat

<MathSteps lesson="spectral-graph-theory" title="桥端先改变，外围随后跟上">只比较 A 和 C。初始时两者相同，C 先收到另一组的影响。继续播放，看全图能量怎样变化。</MathSteps>

初始时 A 的邻居都与它相同，变化率为零。C 却有一个负一的邻居，变化率为负二。到时间一，A 约为 $0.713$，C 约为 $0.405$。总和因 $\mathbf1^\top L=0$ 保持不变，连通图最终只留下常数分量，本例平均值为零。

## 5. 为每篇文章添一个位置坐标

把几个小的非零特征值对应方向排成列，每个顶点取自己所在行，就得到一组拉普拉斯位置坐标。能量最小化让相邻点倾向于靠近，正交与尺度约束防止所有点挤在一起。谱聚类可以再在这些坐标上做聚类。用作图 Transformer 的位置输入时，还要处理符号翻转和重根下的基变化。

若只想平滑一次，没有必要先求完整的特征分解。把谱滤波函数近似成一阶多项式 $g(\lambda)=a+b\lambda$，就有 $Ug(\Lambda)U^\top x=ax+bLx$。乘一次 $L$ 只访问自身和一跳邻居。多项式次数提高到 $k$，最多需要 $k$ 跳信息。这就把谱运算带回了上一节的邻接表。

有向引用图则要重新选算子。以行随机转移矩阵 $P$ 为例，PageRank 的概率列向量满足 $r=\alpha P^\top r+(1-\alpha)v$。这里要事先处理没有出边的行，$v$ 为重启分布，$0<\alpha<1$。此时关注的是带重启游走的平稳概率，前面依靠实对称矩阵的正交分解不能直接照搬。

::: warning 常见误区
- 只有在每条无向边计一次时，平方差求和前面才无需乘二分之一。
- 普通拉普拉斯和归一化拉普拉斯对应不同的切分标准。使用 Cheeger 不等式前要选对矩阵。
- 按特征向量符号分组是一种从连续解回到离散划分的方法，一般图上仍需检查切分质量。
:::

## 本章结论

局部只算边差，合起来就能看见全图的连通性。零特征值数出分量，第二方向揭示连接最薄弱的分组趋势，特征值决定扩散速度。这张六点图中，桥端 C、D 的坐标更接近零，也最先感受到另一组的影响。

## 检查理解

<details><summary>1 · 为什么撤掉 CD 后正负一信号的能量为零？</summary>

两侧各自为常数，唯一跨组的边消失了，每条保留边的差都为零。

</details>

<details><summary>2 · 零特征值出现三次意味着什么？</summary>

对无向非负加权图按正权边判断连通性，共有三个分量，孤立点也算一个分量。

</details>

<details><summary>3 · 试探向量给出三分之二，为何第二特征值更小？</summary>

试探向量只是允许集合中的一个选择，放开桥端幅度后还可以进一步降低瑞利商。

</details>

<details><summary>4 · 为什么 C 所在行给出四倍的桥端振幅？</summary>

C 的度为三，邻居里有一个值为 $-b$ 的 D，因此 $3b-(a+a-b)=4b-2a$。

</details>

<details><summary>5 · 把第二向量整体乘负一会改变切分吗？</summary>

只会交换正组和负组。相同顶点仍然在一起。

</details>

<details><summary>6 · 每一侧只有三点，为什么体积等于七？</summary>

体积按度求和。内部三条边贡献六，跨界边在这一侧贡献一。

</details>

<details><summary>7 · 扩散时哪个频率保持不变？</summary>

零特征值对应方向的因子始终为一。连通图中这就是常数方向。

</details>

<details><summary>8 · 本例能把 0.438447 直接代入归一化 Cheeger 界吗？</summary>

不能。这个值来自 $D-A$，该界要求的是对称归一化拉普拉斯的第二特征值。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/11-Graph-Theory/04-Spectral-Graph-Theory/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/11-Graph-Theory/04-Spectral-Graph-Theory/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/11-Graph-Theory/04-Spectral-Graph-Theory/exercises.ipynb)。
- 站内延伸：[6.7 马尔可夫链](./markov-chains.md) · [3.5 正交与标准正交](./orthogonality.md)。

下一节读 [11.5 图神经网络](./graph-neural-networks.md)，只让 A 发出信号，看传播几层以后 F 才会收到。
