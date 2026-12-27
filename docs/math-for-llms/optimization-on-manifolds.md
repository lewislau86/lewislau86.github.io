---
title: "25.4 · 流形上的优化"
description: "推导球面梯度与回缩更新，复核一次下降的角度和损失，并把同一思路推广到正交矩阵与子空间。"
pageClass: math-book
outline: 2
---

# 25.4 · 流形上的优化

[全书目录](./index.md) · [上一节](./geodesics.md) · [术语表](./glossary.md) · [回到章首](./index.md#chapter-25)

::: tip 本章学习目标
推导球面梯度与回缩更新，复核一次下降的角度和损失，并把同一思路推广到正交矩阵与子空间。

**前置：** [8.2 梯度下降](./gradient-descent.md) · [25.3 测地线](./geodesics.md)。

**实践方式：** [optimization-on-manifolds.ipynb](/math-for-llms/notebooks/optimization-on-manifolds)（打开实验室可逐格运行） · <a href="/math-for-llms/code/optimization-on-manifolds.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

一个检索系统用单位向量 $x$ 表示查询，用单位向量 $a$ 表示目标文档。我们想让两者的余弦相似度尽量大，又希望训练过程中查询向量始终保持单位长度。把任务写成

$$
\min_{x^\top x=1} f(x)=1-a^\top x.
$$

这道题的最优解肉眼可见，$x=a$ 时损失为零。正因为知道答案，才可以逐步检查优化器在做什么。

## 1. 先把无法利用的梯度分量去掉

把同一表达式延伸到整个欧氏空间，得到普通梯度 $-a$。在球面上，可行速度满足 $x^\top v=0$。将任意向量 $w$ 分解为法向和切向两部分：

$$
w=x(x^\top w)+(I-xx^\top)w.
$$

第一项与所有可行速度的内积都为零，去掉它不会改变沿任何可行方向的导数。因此在欧氏诱导度量下，

$$
g=\operatorname{grad} f(x)=-a+(a^\top x)x,\qquad df_x(-g)=-\|g\|^2.
$$

只要 $g$ 非零，负梯度就是下降方向。若两向量夹角为 $\theta$，展开平方可得 $\|g\|^2=1-\cos^2\theta$。平行和反平行时梯度都为零，其中一个是最小值，另一个是最大值。

## 2. 沿切向走，再回到球面

取 $v=-\eta g$。因为 $x^\top v=0$，直接相加会把长度变成 $\sqrt{1+\|v\|^2}$。用归一化定义回缩：

$$
R_x(v)=\frac{x+v}{\sqrt{1+\|v\|^2}}.
$$

回缩要满足 $R_x(0)=x$，并且 $R_x(tv)$ 在零点的导数为 $v$。这里分母在零点取 1，导数为 0，所以两条都满足。它让优化器保留想要的初速度，同时保证新点可行。

上一节的大圆公式还给出了另一种更新。令 $r=\|v\|>0$，指数映射为

$$
\operatorname{Exp}_x(v)=x\cos r+\frac{v}{r}\sin r.
$$

零向量的指数映射约定为原点 $x$。两种更新沿同一方向出发，指数映射走过 $r$ 弧度，归一化回缩只转 $\arctan r$。步子小时二者接近，步子大时区别就会显现。

## 3. 手算第一步

从 $x_0=(0,1)$ 出发，目标为 $a=(1,0)$，固定步长 $\eta=0.5$。初始内积为零，切梯度为 $(-1,0)$。先走到 $(0.5,1)$，再除以长度，得到

$$
x_1=(1,2)/\sqrt5,\qquad f(x_1)=1-1/\sqrt5\approx0.552786.
$$

向目标转过的角度为 $\arctan(0.5)\approx26.565°$，剩余约 63.435°。后续每一步都要在新点重新计算投影。

[![左图先沿切线到 (0.5, 1)，再沿半径归一化。右图把下一步的普通下降方向分成切向与法向，只保留绿色切向部分。](/math-for-llms/figures/optimization-on-manifolds.svg)](/math-for-llms/figures/optimization-on-manifolds.svg)

左图先沿切线到 (0.5, 1)，再沿半径归一化。右图把下一步的普通下降方向分成切向与法向，只保留绿色切向部分。

## 动手实验 · 在单位圆上逐步对齐目标向量 {#lab}

先核对第二行是否与手算一致，再看梯度模长如何随夹角缩小。最后试着把初始点换成目标的反方向，并预判哪条断言会失败。

<MathSteps lesson="optimization-on-manifolds" title="在单位圆上逐步对齐目标向量">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/optimization-on-manifolds.md)。</MathSteps>

<<< @/public/math-for-llms/code/optimization-on-manifolds.py#model

下面是脚本的实际输出，前四列依次为轮次、方向误差、损失、切梯度模长。

```text
0  90.000  1.000000  1.00000
1  63.435  0.552786  0.89443
2  39.340  0.226603  0.63392
3  21.754  0.071213  0.37061
4  11.255  0.019233  0.19518
5  5.681  0.004912  0.09900
6  2.848  0.001235  0.04968
六次更新后的损失 0.0012349
```

第零行是初始状态。六次更新后，方向误差约为 2.848°，损失约为 0.001235。脚本分别检查了切向正交性、更新后的长度和每一步的损失。这些数值对应一个确定的二维目标，没有训练数据，也不代表检索模型的泛化效果。

## 4. 怎样决定走多远

设候选点为 $R_x(-\eta g)$。对一般光滑目标，负方向导数只保证足够小的步长能下降。可以选 $0<c<1$，检查充分下降条件

$$
f(R_x(-\eta g))\le f(x)-c\eta\|g\|^2.
$$

若不满足，就按固定比例缩小步长再试。这是回溯线搜索。信赖域方法则在切空间的有限半径内求解局部近似模型，根据实际下降和预测下降的比值调整半径。

若使用动量，旧速度还在上一个切空间中。可以先沿路径平行移动，也可以把旧速度投影到新切空间作为一种向量传输。后一种做法可能缩短向量，因此要明确优化器采用哪一种。

## 5. 从一根单位向量到一组正交列

若权重矩阵 $X\in\mathbb R^{n\times k}$ 满足 $X^\top X=I_k$，它位于 Stiefel 流形。逐列归一化只能保证每列长度为 1，两列仍可能完全相同。对约束求导得到

$$
X^\top V+V^\top X=0.
$$

这给出 $k(k+1)/2$ 个独立标量约束。在 Frobenius 内积下，令 $\operatorname{sym}(B)=(B+B^\top)/2$，环境梯度 $H$ 的切向投影为

$$
P_X(H)=H-X\operatorname{sym}(X^\top H).
$$

将它代回约束，两个对称部分正好抵消。更新后可用薄 QR 分解取正交因子，并固定上三角因子对角线为正，使局部符号选择连续。令 $k=1$，就回到了前面的单位球面。

## 6. 究竟要学一组基，还是一个子空间

在[主成分分析](./pca.md)里，设协方差矩阵为 $C$，希望最大化 $\operatorname{tr}(X^\top CX)$。把 $X$ 换成 $XQ$，其中 $Q$ 是正交矩阵，利用迹的循环性质，目标不变。连投影矩阵也满足 $(XQ)(XQ)^\top=XX^\top$。这些不同的基表示同一个子空间，合并后得到 Grassmann 流形上的一个点。

若学的是正定协方差矩阵 $A$，约束又变了。对称更新可能让最小特征值变成负数。对称切向量 $V$ 可通过仿射不变度量下的指数映射更新为

$$
A^{1/2}\exp(A^{-1/2}VA^{-1/2})A^{1/2}.
$$

中间的对称矩阵经矩阵指数后，特征值全部为正。两侧再做可逆合同变换，仍然正定。这里的指数是矩阵函数，不能逐元素计算。

## 7. 回到全书开头的向量

再看最初的检索问题。只关心方向时，长度是冗余自由度。只关心投影子空间时，基的旋转也成为冗余。为一个新模型选择优化方法前，可以依次写下三个问题：

1. 哪些参数变化会让模型表示的对象保持不变？
2. 在当前位置，哪些速度满足约束，怎样衡量一步的大小？
3. 更新后用什么量复核可行性，又用什么任务指标检验效果？

第一问回到线性代数，第二问用到微积分和度量，第三问连接优化与评估。这也是从本章返回[嵌入空间](./embedding-space.md)、[梯度下降](./gradient-descent.md)和[检索增强生成](./retrieval-and-rag.md)时可以带走的一组检查方法。

::: warning 常见误区
梯度为零只能说明一阶驻点。恰好从反方向出发，投影梯度为零，损失却达到最大值 2。此时继续缩小步长也不会移动。
:::

## 本章结论

约束给出切空间，度量确定下降方向，回缩把有限步更新送回可行集合。先明确模型真正表示的对象，才能选择合适的参数空间。

## 检查理解

<details><summary>1 · 把目标换成 (0,1)，仍从 (0,1) 出发会怎样？</summary>

初始损失与切梯度都为零，已经达到最小值，不应再要求严格下降。

</details>

<details><summary>2 · 单位切向量走一步，回缩和指数映射各转多少？</summary>

回缩转 π/4，指数映射转 1 弧度。两者都保持单位长度。

</details>

<details><summary>3 · 一个三行两列的正交列矩阵有几个自由度？</summary>

六个变量扣掉两条单位长度约束和一条正交约束，还剩三个自由度。

</details>

<details><summary>4 · 为什么比较两个 PCA 结果时可以比较投影矩阵？</summary>

同一子空间内的正交换基不改变投影矩阵。直接逐列比较会把符号翻转或基的旋转也算成差异。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/04-Optimization-on-Manifolds/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/04-Optimization-on-Manifolds/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/04-Optimization-on-Manifolds/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/optimization-on-manifolds.md) · [打开静态图](/math-for-llms/figures/optimization-on-manifolds.svg)。

[全书完 · 返回目录](./index.md)
