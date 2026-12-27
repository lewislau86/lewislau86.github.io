---
title: "5.2 · 雅可比矩阵与海森矩阵"
description: "从两个概率的联动推导雅可比矩阵，从梯度的变化推导海森矩阵，用方向乘积解释零曲率和二阶预测。"
pageClass: math-book
outline: 2
---

# 5.2 · 雅可比矩阵与海森矩阵

[全书目录](./index.md) · [上一节](./partial-derivatives.md) · [术语表](./glossary.md) · [下一节](./backpropagation.md)

::: tip 本章学习目标
能按输出行、输入列写出雅可比矩阵，核对 JVP 和 VJP，利用海森矩阵估计损失的二阶变化。

**前置：** [5.1 偏导数与梯度](./partial-derivatives.md) · [3.7 正定矩阵](./positive-definite.md)。

**实践方式：** [jacobian-and-hessian.ipynb](/math-for-llms/notebooks/jacobian-and-hessian)（打开实验室可逐格运行） · <a href="/math-for-llms/code/jacobian-and-hessian.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

如果你把权重加大一点，甲的概率增加了 0.01，乙的概率会增加多少？只有两个候选词元时，乙必须恰好减少 0.01。这个简单的守恒关系可以用来检查整张导数表。

仍取 $\theta=(w,b)^\top=(1,-1)^\top$，$g=2w+b$，$p=\sigma(g)=1/(1+e^{-g})$。接下来让程序返回两种不同的列向量。

- 第一种返回两个概率 $F(\theta)=(p,1-p)^\top$。
- 第二种返回甲的负对数损失 $L=-\ln p$ 对参数的梯度 $G(\theta)=\nabla L(\theta)$。

这两个函数都接收两个数，返回两个数，各自的一阶导数都能排成一个 $2\times2$ 矩阵。先猜哪一个矩阵的每一列加起来都是零，哪一个矩阵沿对角线对称。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/jacobian-and-hessian.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/jacobian-and-hessian.py" download>下载完整脚本</a>后运行 `python jacobian-and-hessian.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/jacobian-and-hessian.py)。
:::

<<< @/public/math-for-llms/code/jacobian-and-hessian.py#matrices

```text
J   0.393224   0.196612
J  -0.393224  -0.196612
H   0.786448   0.393224
H   0.393224   0.196612
```

![概率的雅可比矩阵两行互为相反数，损失的海森矩阵两侧的混合偏导数相同。](/math-for-llms/figures/jacobian-and-hessian.svg)

左边先竖着读，固定一个输入看两个概率怎样互相补偿。右边沿对角线把两个偏导交叉的位置配对。两边都出现了 0.393224，但左边说的是概率的斜率，右边说的是某个斜率本身怎样变。

## 1. 把每个输出的线性近似叠起来 {#jacobian}

若 $F:\mathbb R^n\to\mathbb R^m$ 在 $\theta$ 可微，那么存在一个线性映射，使得

$$
F(\theta+\Delta)=F(\theta)+J_F(\theta)\Delta+r(\Delta),
\qquad
\frac{\lVert r(\Delta)\rVert}{\lVert\Delta\rVert}\to0.
$$

将扰动依次放在各条坐标轴上，得到雅可比矩阵（Jacobian）的每一列。采用列向量约定，$(J_F)_{ij}=\partial F_i/\partial\theta_j$，共有 $m$ 行、$n$ 列。第 $i$ 行就是第 $i$ 个标量输出的梯度转置。标量损失的雅可比只有一行。

记 $q=p(1-p)$。从 $\sigma'(g)=q$ 和 $\nabla g=(2,1)^\top$ 得到

$$
J_F=\begin{bmatrix}2q&q\\-2q&-q\end{bmatrix}.
$$

列和为零来自 $F_1+F_2=1$。行之间线性相关，因此两个输出只能沿一个方向变化。再从输入看，$J_F(1,-2)^\top=0$，恰好是上一节找到的等高线方向。

换到真实的一层网络，仿射映射 $z=Wx+b$ 对输入的雅可比为 $W$，逐元素激活 $a_i=\phi(z_i)$ 的雅可比是以 $\phi'(z_i)$ 为对角元的对角矩阵。碰到 softmax 时，一个分数会改变所有位置的分母，矩阵就不再是对角的了。

## 2. 怎样避免写满整张导数表？ {#products}

若只想知道输入沿 $v$ 移动时输出的变化率，直接算 $J_Fv$，称为雅可比向量积（JVP）。比如 $v=(1,0)^\top$，取出的就是第一列。若下游传来一个列向量 $u$，描述每个输出对最终损失的影响，要算的则是 $J_F^\top u$。这就是向量雅可比积（VJP）写回成列向量的形式。

$$
u^\top(J_Fv)=(J_F^\top u)^\top v.
$$

等式左边先算概率如何变化，再看这些变化影响损失多少。右边先把影响传到参数，再代入同一个扰动。拿 $L=-\ln F_1$ 来试，$u=(-1/p,0)^\top$。第二个分量为零，因为损失公式只直接读取第一个概率。

<<< @/public/math-for-llms/code/jacobian-and-hessian.py#products

```text
Jv 0.393224 -0.393224
转置乘 u -0.537883 -0.268941
```

乘回来的两个数正好是 [5.1 的解析梯度](./partial-derivatives.md#partials)。当矩阵是方阵时，把转置漏掉仍能通过维度检查。用几组不同的 $u,v$ 验算上面的内积恒等式，往往比只打印形状更有用。

### 把词表换成任意大小

设分数为 $z$，概率 $s_i=e^{z_i}/\sum_j e^{z_j}$。对分子求导，只有 $i=j$ 会留下贡献。对分母求导，每一项都受到影响。两项合并得到

$$
\frac{\partial s_i}{\partial z_j}=s_i(\delta_{ij}-s_j),
\qquad J_s=\operatorname{diag}(s)-ss^\top .
$$

$\delta_{ij}$ 在下标相等时取 1，其他情况取 0。于是 $J_sv=s\odot(v-(s^\top v)\mathbf1)$，先做一次加权平均，再逐元素相乘。只需要与词表长度成正比的运算和存储。令 $v=\mathbf1$，结果全零，正好重现了 softmax 对整体平移的不变性。

这里 $J_s$ 对所有分数求导，开头的 $J_F$ 对两个参数求导。把 $z=(2w+b,0)^\top$ 的导数乘在 $J_s$ 右侧，才会得到 $J_F$。

## 3. 再对梯度求一次导 {#hessian}

在同一点记录梯度，往旁边挪一点再记录一次，两个梯度的差怎样预报？令 $H_L=J_{\nabla L}$，这张表就是海森矩阵（Hessian）。取 $a=(2,1)^\top$，

$$
\nabla L=(p-1)a,\qquad
H_L=q\,aa^\top=q\begin{bmatrix}4&2\\2&1\end{bmatrix}.
$$

其中 $H_{12}$ 说的是偏置改变时，权重梯度改变多快。$H_{21}$ 则把两个角色换过来。为什么数值相等？在一个小矩形上，取右上与左下两角之和，再减去另两角之和。先横着作差再竖着作差，与先竖再横会得到同一个数。把差值除以矩形面积，若二阶偏导在附近连续，分别用中值定理并缩小矩形，就得到两个相等的混合偏导。

```text
混合偏导  差分 0.393224  解析 0.393224
```

连续性条件有用。考虑原点取零、其他地方取 $f(x,y)=xy(x^2-y^2)/(x^2+y^2)$ 的函数。先算 $f_x(0,y)=-y$，再沿 $y$ 求导得到 $-1$。颠倒顺序，从 $f_y(x,0)=x$ 得到 $1$。在一点分别能算出混合偏导，并不足以任意换序。

## 4. 用一条直线读出曲率 {#taylor}

固定一小步 $\Delta$，把多元问题写成一条曲线 $\ell(t)=L(\theta+t\Delta)$。对 $t$ 连续求两次导，分别得到起点斜率 $\nabla L^\top\Delta$ 和起点曲率项 $\Delta^\top H_L\Delta$。在 $t=0$ 做泰勒展开，代入 $t=1$，

$$
L(\theta+\Delta)=L(\theta)+\nabla L^\top\Delta
+\tfrac12\Delta^\top H_L\Delta+R.
$$

若沿这段路径三阶连续可导，$R=\ell'''(\xi)/6$，其中 $0<\xi<1$。本例中 $\ell'''(t)=p_t(1-p_t)(1-2p_t)(a^\top\Delta)^3$，$p_t$ 表示路径上的概率。因为 $p_t(1-p_t)\le1/4$，可用 $\lvert a^\top\Delta\rvert^3/24$ 给余项定界。

<MathSteps lesson="jacobian-and-hessian" title="同一张导数表，逐次减半权重增量">固定展开点，只缩小步长。注意一阶和二阶误差各自缩小的比例。</MathSteps>

```text
h=0.2  真值 0.220417  一阶 0.205685  二阶 0.221414
h=0.1  真值 0.263282  一阶 0.259473  二阶 0.263406
h=0.05  真值 0.287335  一阶 0.286368  二阶 0.287351
```

取 $\Delta=(0.1,0)^\top$，补上的一项约为 $0.5\times0.786448\times0.1^2$，把原来偏低的预测拉回到了真值附近。再看表里第二行，二阶预测略高。因为这一段上 $p_t>1/2$，沿正方向的三阶导数为负。

## 5. 整张海森矩阵里有多少独立信息？ {#hvp}

任何方向 $v$ 上都有 $v^\top H_Lv=q(a^\top v)^2\ge0$。沿 $a$ 的特征值为 $5q$，垂直于它的方向特征值为零。海森矩阵半正定且秩为 1。只要求海森向量积（HVP）时，先算 $a^\top v$，再缩放 $a$。

<<< @/public/math-for-llms/code/jacobian-and-hessian.py#hvp

```text
方向 (1, -2)  Hv (0.000000, 0.000000)
方向 (2, 1)  Hv (1.966119, 0.983060)
方向 (1, 0)  Hv (0.786448, 0.393224)
```

若想用牛顿法最小化局部二次模型，就会遇到 $H_L\Delta=-\nabla L$。这里沿等高线的分量任意，方程没有唯一解。加上 $\lambda I$（$\lambda>0$）可以让这个局部系统变得可逆。原来的单样本损失是否有有限最小值，仍要另外判断。

**动手核对。** 把第二格的 $v$ 换成 $(1,-2)^\top$，预测 JVP 和损失变化率。再把 $u$ 改成 $(1,1)^\top$，看 VJP 是否会把两个分量一起消掉。两次为零，一次来自分差保持不变，另一次来自概率总和保持不变。

::: warning 常见误区
- 写 $J$ 之前标清函数的输入和输出。分数、概率和模型参数是三组不同的变量。
- $Hv$ 是向量，$v^\top Hv$ 才是沿指定路径的二阶导数。比较单位距离的曲率还要归一化方向。
- 正曲率描述弯曲方式，判断无约束内点的极小值还要先看梯度。
:::

[![两个截面都通过同一点，并以单位方向衡量距离。左边沿等高线，曲率为零；右边弯曲，实线偏离起点切线。](/math-for-llms/figures/jacobian-and-hessian-intuition.svg)](/math-for-llms/figures/jacobian-and-hessian-intuition.svg)

两个截面都通过同一点，并以单位方向衡量距离。左边沿等高线，曲率为零；右边弯曲，实线偏离起点切线。

## 本章结论

雅可比矩阵描述多个输出对输入的局部响应。把输出选成损失的梯度，就得到海森矩阵。许多训练问题只需要矩阵对一个向量的作用。沿着计算图逐层做这种乘法，就能把损失的变化追溯到每个参数。

## 检查理解

<details><summary>1 · 三个输入产生五个输出，雅可比矩阵有多大？</summary>

按输出行、输入列的约定为 $5\times3$。JVP 从三维到五维，VJP 从五维回到三维。

</details>

<details><summary>2 · 本例的概率雅可比为什么每列和为零？</summary>

对恒等式 $F_1+F_2=1$ 分别求偏导，每个输入分量对应的两项之和都为零。

</details>

<details><summary>3 · 甲和乙都加同一分数，概率怎样变？</summary>

归一化时共同的指数因子被约掉。对应的无穷小结论为 $J_s\mathbf1=0$。

</details>

<details><summary>4 · 把负对数损失对两个概率的梯度写成什么列向量？</summary>

以甲为目标且概率为正时为 $(-1/p,0)^\top$。概率之间的依赖在乘上 $J_F^\top$ 时体现。

</details>

<details><summary>5 · 为什么要用四个角估计混合偏导？</summary>

两条平行边各提供一次一阶差分，再沿另一方向作差。两边步长均为 $2h$ 时，分母为 $4h^2$。

</details>

<details><summary>6 · 海森矩阵的两个特征值是多少？</summary>

沿 $a$ 为 $q\lVert a\rVert^2=5q$，沿 $(1,-2)^\top$ 为零。两者相加等于迹。

</details>

<details><summary>7 · 若权重增加 0.1，同时偏置减少 0.2，二阶近似还会有误差吗？</summary>

这一步使 $a^\top\Delta=0$。分差和损失严格保持不变，所有正阶项都为零。

</details>

<details><summary>8 · 能否由海森矩阵半正定推出当前位置已经最优？</summary>

不能。本例在起点的梯度非零，沿负梯度仍能下降。单点半正定也不足以证明整个函数凸。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/02-Jacobians-and-Hessians/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/02-Jacobians-and-Hessians/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/02-Jacobians-and-Hessians/exercises.ipynb)。
- 回看 [特征值与特征向量](./eigenvalues.md) · [矩阵的秩](./matrix-rank.md) · [4.4 级数与数列](./series-and-sequences.md)。

下一节让两条损失共用同一个分差，看看梯度在分叉处怎样合并。[5.3 链式法则与反向传播 →](./backpropagation.md)
