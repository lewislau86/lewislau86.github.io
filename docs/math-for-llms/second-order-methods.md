---
title: "8.3 · 二阶方法"
description: "从牛顿方程推导曲率校正，用两次矩阵向量积找回完整步，比较加阻尼、缩短整步与遇到负曲率时的处理。"
pageClass: math-book
outline: 2
---

# 8.3 · 二阶方法

[全书目录](./index.md) · [上一节](./gradient-descent.md) · [术语表](./glossary.md) · [下一节](./constrained-optimization.md)

::: tip 本章学习目标
能建立局部二次模型，解释牛顿步的下降条件，手算阻尼影响，并说明共轭梯度如何省去显式海森矩阵。

**前置：** [5.2 雅可比矩阵与海森矩阵](./jacobian-and-hessian.md) · [8.2 梯度下降](./gradient-descent.md)。

**实践方式：** [second-order-methods.ipynb](/math-for-llms/notebooks/second-order-methods)（打开实验室可逐格运行） · <a href="/math-for-llms/code/second-order-methods.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

从原点调整两个读数，负梯度建议按 $2:9$ 的比例移动，正确位移却是 $(2,1)$。第二个读数对参数特别敏感，斜率和弯曲程度都很大。能否利用这两条信息，先把建议的位移校正过来？

## 1. 用二次模型估计走远的代价 {#model}

写 $g=\nabla f(z)$、$H=\nabla^2 f(z)$。在当前位置附近，用二阶泰勒多项式预测新损失

$$
m(d)=f(z)+g^\top d+\tfrac12 d^\top H d.
$$

沿用 $f(x,y)=((x-2)^2+9(y-1)^2)/2$，在原点 $g=(-2,-9)^\top$，$H=\operatorname{diag}(1,9)$。这里二阶展开恰好等于原函数。向纵轴走 1，线性项承诺下降 9，弯曲代价却要收回 4.5。

```text
位移 (1, 0)  线性项 -2  二次项 0.5
位移 (0, 1)  线性项 -9  二次项 4.5
位移 (2, 1)  线性项 -13  二次项 6.5
```

对位移求导，令 $g+Hd=0$，得到牛顿方程（Newton equation）

$$
Hd=-g.
$$

当 $H$ 正定时，模型有唯一最小点。将方程左乘 $d^\top$ 可见，只要 $d\ne0$，就有 $g^\top d=-d^\top Hd<0$。所以沿这个方向走足够短的一步，可以让真实目标下降。

在海森矩阵的特征基中，每个分量都是 $d_i=-g_i/\lambda_i$。起点的纵向分量除以 9，横向分量除以 1，两边恰好一起到达目标。

## 2. 一步到位需要什么条件？ {#decrement}

定义牛顿减量的平方 $\delta^2=g^\top H^{-1}g=-g^\top d$。代回模型得到预测下降 $m(0)-m(d)=\delta^2/2$。在本例，$\delta^2=13$，恰好抵消起始损失 6.5。已经求出 $d$ 后，只需一次内积就能得到这项预测。

对一般光滑函数，走出当前邻域后曲率可能改变。设极小点附近海森矩阵的特征值至少为 $\mu>0$，且海森矩阵以常数 $M$ 满足利普希茨条件。用 $e=z-z_*$ 表示当前误差，将梯度沿最优点到当前点的线段积分，

$$
e_{\rm new}=H(z)^{-1}\int_0^1
[H(z)-H(z_*+te)]e\,dt.
$$

括号中的矩阵范数至多为 $M(1-t)\lVert e\rVert$。因此完整牛顿步在足够近时满足 $\lVert e_{\rm new}\rVert\le M\lVert e\rVert^2/(2\mu)$。这叫局部二次收敛。若初值很远，右侧可能比原误差还大。

## 3. 两种保守走法会到同一个点吗？ {#damping}

第一种做法取完整方向的 $\alpha$ 倍，落点是 $(2\alpha,\alpha)$。第二种做法给模型加上 $r\lVert d\rVert^2/2$，再解

$$
(H+rI)d=-g,\qquad
d(r)=\left(\frac{2}{1+r},\frac{9}{9+r}\right)^\top.
$$

后一种称为对角阻尼（damping）。每个特征方向相对原步长保留 $\lambda_i/(\lambda_i+r)$。小曲率方向受影响更大，可以避免用很小的数作除数。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/second-order-methods.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/second-order-methods.py" download>下载完整脚本</a>后运行 `python second-order-methods.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/second-order-methods.py)。
:::

<<< @/public/math-for-llms/code/second-order-methods.py#solve

```text
阻尼 9  步 (0.2000, 0.5000)  损失 2.745000
阻尼 4  步 (0.4000, 0.6923)  损失 1.706036
阻尼 2  步 (0.6667, 0.8182)  损失 1.037649
阻尼 1  步 (1.0000, 0.9000)  损失 0.545000
阻尼 0.5  步 (1.3333, 0.9474)  损失 0.234688
阻尼 0  步 (2.0000, 1.0000)  损失 0.000000
```

![从同一个原点出发，降低阻尼时横向位移和纵向位移以不同的速度恢复。](/math-for-llms/figures/second-order-methods.svg)

横轴按试验顺序等距排列，每一列都重新从原点求解。看阻尼为 1 的一列，横向已经缩到整步的一半，纵向仍保留九成。如果直接把完整步减半，会到 $(1,0.5)$，对应损失 1.625。

<MathSteps lesson="second-order-methods" title="改变阻尼，比较两个方向保留的比例">先把纵向位移调到 0.5，记下横向位移。再找横向位移为 1 的那一帧，检查这两种减半是否同时发生。</MathSteps>

## 4. 海森矩阵放不下，怎么解方程？ {#cg}

若有 $n$ 个参数，稠密矩阵有 $n^2$ 个元素。即使只想解一次方程，显式求逆也会引入额外工作。共轭梯度法（conjugate gradient，CG）对对称正定系统只要求能够计算 $p\mapsto Hp$。

从 $d_0=0$ 开始，残差 $s_k=-g-Hd_k$ 衡量方程还差多少。初始搜索方向取 $p_0=s_0$。沿 $p_k$ 最小化二次模型，利用 $s_k^\top p_k=s_k^\top s_k$，可得

$$
a_k=\frac{s_k^\top s_k}{p_k^\top Hp_k},\qquad
s_{k+1}=s_k-a_kHp_k.
$$

下一次在新残差上加一部分旧方向，让相邻方向满足 $p_{k+1}^\top Hp_k=0$。这样在精确算术下，沿新方向修正不会破坏已经完成的方向最小化。

<<< @/public/math-for-llms/code/second-order-methods.py#cg

```text
迭代 1  残差范数 1.811207
迭代 2  残差范数 0.000000
```

第一步正好是[沿负梯度的精确线搜索](./gradient-descent.md#search)。第二步利用旧方向补足剩余误差。这里至多两次的原因是系统只有二维。高维中往往按残差容忍度提前终止，显示六位零也只能说明残差在当前显示精度下够小。

在自动微分框架里，固定 $p$，对标量 $\nabla f(z)^\top p$ 再求一次梯度即可得到海森矩阵向量积（HVP）。多次乘积应使用同一个局部模型，随意更换批次会改变线性系统。

## 5. 曲率为负时该相信谁？ {#trust}

最小化 $f(x)=-x^2$，从 1 出发，解 $-2d=2$ 得 $d=-1$。新点 0 是极大点，损失从 $-1$ 升到 0。方程仍有唯一解，但模型向两侧都没有下界。

信赖域方法把候选限制在 $\lVert d\rVert\le\Delta$ 内，比较实际下降与预测下降的比值。若预测为正而实际很差，就缩小半径重新求解。若检测到负曲率，可以沿相应方向检查边界。上面的教学代码检测到非正曲率会直接报错。

还有一条节约内存的路线。拟牛顿法用相邻两步的参数差 $s$ 和梯度差 $y$ 建立割线关系 $Bs=y$，近似曲率。L-BFGS 只保留最近若干对向量，通过递推得到方向。在小批量训练中，若两次梯度来自不同样本，$y$ 里也会混入数据本身的差异。

**动手检查。** 在阻尼列表里加上 3。先算出两项位移，再检查二者之比是否仍等于完整牛顿步的 $2:1$。把同样的问题换成统一缩步再试一次。

::: warning 常见误区
- 海森矩阵可逆只能保证方程有唯一解，方向是否下降还要看曲率。
- 给矩阵加常数和把整步乘一个比例通常产生不同方向。
- 共轭梯度的内层迭代在解同一个线性系统，不能当作多次训练更新。
:::

## 本章结论

牛顿法通过解方程按方向校正梯度。二次模型是否可信、矩阵能否高效地乘向量，以及内层求解值得花多少计算，决定了这条路线是否划算。

## 检查理解

<details><summary>1 · 为什么纵向梯度大，最终的牛顿步反而较小？</summary>

纵向梯度绝对值为 9，除以曲率 9 后只走 1。横向梯度绝对值为 2，曲率为 1。

</details>

<details><summary>2 · 如何在不求逆的情况下计算牛顿减量的平方？</summary>

解出 $d$ 后计算 $-g^\top d$，本例得到 13。

</details>

<details><summary>3 · 哪一项让本例一步命中答案？</summary>

原函数恰好等于正定二次模型，任意位置的展开都没有高阶余项。

</details>

<details><summary>4 · 阻尼为 1 时，横纵两边各保留多少？</summary>

分别保留 $1/2$ 和 $9/10$。

</details>

<details><summary>5 · 阻尼远大于所有特征值会怎样？</summary>

这时 $d\approx-g/r$，方向趋近负梯度，长度随 $r$ 增加而缩小。

</details>

<details><summary>6 · 如何检查共轭梯度解得够不够准？</summary>

监控 $\lVert -g-Hd\rVert$，也可除以初始残差得到相对残差。它度量的是方程误差。

</details>

<details><summary>7 · 负平方的驻点为什么不能用来最小化？</summary>

二阶导数为负，驻点是极大值，两边都有更低的值。

</details>

<details><summary>8 · HVP 中的向量为什么要固定？</summary>

若它也依赖参数，乘积求导会多出向量自身导数的贡献。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/03-Second-Order-Methods/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/03-Second-Order-Methods/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/03-Second-Order-Methods/exercises.ipynb)。
- 站内延伸：[3.7 正定矩阵](./positive-definite.md) · [5.5 自动微分](./automatic-differentiation.md)。

下一节：[8.4 约束优化](./constrained-optimization.md)，当两个参数共享一个预算，怎样判断已经走到最好？
