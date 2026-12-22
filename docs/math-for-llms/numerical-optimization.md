---
title: "10.3 · 数值优化"
description: "从一个解析梯度为负十、数值梯度却为零的例子，推导差分间距、强 Wolfe 条件、割线更新和信赖域验收规则。"
pageClass: math-book
outline: 2
---

# 10.3 · 数值优化

[全书目录](./index.md) · [上一节](./numerical-linear-algebra.md) · [术语表](./glossary.md) · [下一节](./interpolation-and-approximation.md)

::: tip 本章学习目标
能在一组扰动上检查梯度，区分差分间距与训练步长，复核一次线搜索，并用实际下降量审查二次模型。

**前置：** [4.2 导数与微分](./derivatives.md) · [8.2 梯度下降](./gradient-descent.md) · [8.3 二阶方法](./second-order-methods.md)。

**实践方式：** [numerical-optimization.ipynb](/math-for-llms/notebooks/numerical-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/numerical-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="6" />

你为一个新算子写了反向传播，程序在原点返回梯度 $-10$。同事把参数往左、往右各挪一点，算出的导数却是 0。把扰动继续缩小，两边仍然对不上。应该先修反向传播，还是先检查用于验收的计算？

我们把这次排查缩到一个标量目标上。设 $r=x-2$，

$$
f(x)=8+\tfrac12r^2+\tfrac14r^4,\qquad
f'(x)=r+r^3,\qquad f''(x)=1+3r^2.
$$

最小值在 $x=2$。实验固定从 $x_0=0$ 出发，手里有一份完全可核对的答案。

```text
起点目标 14  梯度 -10  曲率 13
```

## 1. 差分间距缩小十倍，误差应该缩小多少？ {#difference}

前向差分只向右试探一次。中心差分则在两侧各求值一次。分别记为

$$
D_+(h)=\frac{f(x+h)-f(x)}{h},\qquad
D_0(h)=\frac{f(x+h)-f(x-h)}{2h}.
$$

在 $x=0$ 附近展开。因为这是四次多项式，下面两式在精确算术下没有省略项。

$$
\begin{aligned}
D_+(h)&=-10+6.5h-2h^2+\tfrac14h^3,\\
D_0(h)&=-10-2h^2.
\end{aligned}
$$

中心差分的分子里，左右相同的偶次项抵消了，因此除以 $2h$ 后第一项误差是二次的。先猜一猜，把 $h$ 从 0.1 缩到 0.001，中心误差会降到多少？如果一直缩到 $10^{-17}$ 呢？

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/numerical-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/numerical-optimization.py" download>下载完整脚本</a>后运行 `python numerical-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/numerical-optimization.py)。
:::

<<< @/public/math-for-llms/code/numerical-optimization.py#check

```text
k= 1  前向误差 0.6302  中心误差 0.02
k= 3  前向误差 0.006498  中心误差 2e-06
k= 5  前向误差 6.5e-05  中心误差 2.431e-10
k= 7  前向误差 6.47e-07  中心误差 1.637e-08
k=10  前向误差 8.274e-07  中心误差 8.274e-07
k=14  前向误差 0.0524  中心误差 0.1252
k=17  前向误差 10  中心误差 10
```

![误差随差分间距缩小先降后升，最小的两个间距让两种方法都丢掉了完整斜率。](/math-for-llms/figures/numerical-optimization.svg)

横轴 $k$ 每加一，间距 $h=10^{-k}$ 缩小十倍。纵轴是绝对误差的常用对数，读数越低越准。左侧橙线大约每格下降两个单位。到了谷底右侧，两个函数值的末位变化逐渐主导结果。最右边误差为 10，意味着两种差分都返回了零。

<MathSteps lesson="numerical-optimization" title="从可见的函数变化走到完全相同的读数">从头观察中心差分，注意中心误差何时开始回升。到最后两格，结合原点的解析导数判断，是梯度消失了，还是测量失灵了？</MathSteps>

## 2. 一个无关常数怎样改变检查结果？ {#scale}

解析求导时，目标函数加上多少常数都不影响结果。把第一项 8 分别换成 $10^8$ 和 $10^{16}$，扰动固定为 $10^{-5}$，只重测中心差分。

```text
常数 8  中心差分 -10.0000000
常数 1e+08  中心差分 -10.0001693
常数 1e+16  中心差分 0.0000000
```

在 $10^{16}$ 附近，双精度相邻数的间距是 2。两侧目标本应相差约 $2h\times10=0.0002$，远小于一个刻度。在这组输入上，两边真的写成了同一个浮点数。

设每次函数求值的绝对误差量级为 $Bu$，其中 $u$ 是[单位舍入误差](./floating-point-arithmetic.md#carry)，$B$ 包含函数值的尺度和计算过程的影响。两次求值相减再除以间距，会带来量级为 $Bu/h$ 的误差。与展开式中的截断误差合起来，得到估算模型

$$
E_+(h)\approx Ah+Bu/h,\qquad
E_0(h)\approx Ch^2+Bu/h.
$$

假定各系数为正，对 $h$ 求极小值，分别得到 $\sqrt{Bu/A}$ 和 $(Bu/(2C))^{1/3}$。这解释了为什么常见的起始建议分别与 $\sqrt u$、$u^{1/3}$ 同阶。真实目标的尺度、求值过程和局部导数都会移动谷底，最好实际扫一段间距。

换成百万维参数，可以先选单位方向 $v$，比较 $v^\top\nabla f(x)$ 和沿 $v$ 的中心差分。每个方向只多两次函数求值。固定输入、随机掩码和模型状态，多选几个方向。若差分跨过激活函数的折点，还应分别看左右导数。

## 3. 梯度对了，为什么一步反而走高？ {#wolfe}

现在我们信任原点的梯度，取下降方向 $p=-f'(0)=10$。若步长 $\alpha=1$，就从 0 一下走到 10。目标变成 1064，远高于起点的 14。

这里的 $\alpha$ 决定一次真实更新走多远。前面的 $h$ 只用来测量斜率。沿搜索方向定义 $\phi(\alpha)=f(x+\alpha p)$，有 $\phi'(0)=f'(x)p<0$。强 Wolfe 条件用两道检查筛选候选点，取 $0<c_1<c_2<1$。

$$
\begin{aligned}
\phi(\alpha)&\le\phi(0)+c_1\alpha\phi'(0),\\
\lvert\phi'(\alpha)\rvert&\le c_2\lvert\phi'(0)\rvert.
\end{aligned}
$$

第一条是 [Armijo 充分下降](./gradient-descent.md#search)。只要步子足够小，在光滑下降方向上通常就能通过。第二条还要求新点沿旧方向的斜率已经显著减小，既排除太保守的步子，也限制冲过谷底后过大的反向斜率。

<<< @/public/math-for-llms/code/numerical-optimization.py#search

```text
步长 1  目标 1064.000000  下降 False  曲率 False
步长 0.5  目标 32.750000  下降 False  曲率 False
步长 0.25  目标 8.140625  下降 True  曲率 True
```

第三次走到 $x_1=2.5$，越过了最优点。此时 $f'(2.5)=0.625$，沿原方向的斜率是 6.25，绝对值小于 $0.9\times100$，因此可以接受。若最初给的步长已经太小，继续减半很难通过第二条。这里的有限候选搜索只演示验收条件，通用线搜索还要能扩大步长、括住合适区间并在区间内细化。

## 4. 用两次梯度构造下一步 {#secant}

已经为检查曲率计算了新梯度，能否把这笔计算用在下一步？记 $s=x_1-x_0$，$y=g_1-g_0$。一维时，平均曲率可以用割线斜率 $y/s$ 近似。将当前梯度乘以它的倒数再取负号，

$$
p_1=-\frac{s}{y}g_1=-\frac{2.5}{10.625}\times0.625.
$$

```text
割线逆曲率 0.235294  新方向 -0.147059
```

为什么要检查 $s^\top y>0$？若 $s=\alpha p$，沿下降方向且满足 Wolfe 曲率条件，就有

$$
s^\top y=\alpha[\phi'(\alpha)-\phi'(0)]
\ge\alpha(c_2-1)\phi'(0)>0.
$$

这让正定的曲率近似有机会保持正定。多维时，拟牛顿法用割线关系 $H_{k+1}y_k=s_k$ 约束近似逆海森矩阵 $H_{k+1}$。L-BFGS 只留最近若干对向量。要算 $H_kg_k$，可以分两趟递推。

1. 从 $q=g_k$ 出发，由新到旧，记 $\rho_i=1/(y_i^\top s_i)$，保存 $a_i=\rho_i s_i^\top q$，再令 $q\leftarrow q-a_i y_i$。
2. 先取 $r=H_0q$，例如用正的标量倍单位阵作为初值。由旧到新，计算 $b_i=\rho_i y_i^\top r$，再令 $r\leftarrow r+s_i(a_i-b_i)$，最终方向为 $-r$。

若存 $m$ 对长度为 $n$ 的向量，所需存储量与 $mn$ 同阶。当 $s^\top y$ 太小，除法会放大误差，通常要跳过或修正这一对。若两次梯度来自不同批次，梯度差还可能主要来自数据变化。

## 5. 预测下降与实际下降能对上吗？ {#trust}

在原点用二次模型 $m(d)=14-10d+13d^2/2$，完整牛顿步为 $10/13$。模型预报的下降和真正测得的下降分别为

$$
P=m(0)-m(d),\qquad A=f(0)-f(d).
$$

只有 $P>0$ 时才把 $\rho=A/P$ 解释为模型兑现下降的比例。试试完整牛顿步，再试试最开始失败的位移 10。

```text
位移 0.769231  预测 3.846154  实际 4.668954
下降比 1.213928
位移 10.000000  预测 -550.000000  实际 -1050.000000
```

第一行实际降得更多，因为这段路上的曲率逐渐减小。第二个位移很有迷惑性，两项都为负，直接相除也能得到大于 1 的正数。实际上连局部模型都预报要上升，脚本拒绝为它计算下降比。

信赖域方法先限定 $\lVert d\rVert\le\Delta$，再在这个范围内寻找能降低模型的位移。如果预测很好、实际很差，就缩小半径。若二者吻合且步子触及边界，可以考虑扩大半径。对于有约束的问题，还应同时检查可行性与[投影残差](./constrained-optimization.md#stop)。

**动手检查。** 把第四格的候选序列改为从 $2^{-12}$ 开始继续减半，保持方向不动。观察哪一条条件持续失败。预期会触发脚本中的异常，恢复原值后再运行最后一格。

::: warning 常见误区
- 梯度检查应同时看绝对误差与尺度。两边都接近零时，单独看相对误差容易误判。
- 强 Wolfe 的曲率条件需要额外求导。只检查损失下降无法替代它。
- 相邻迭代的损失显示相同，可能是打印精度不足，也可能是参数根本没有移动。检查实际位移和梯度范数。
:::

## 本章结论

先用一段差分间距验证导数，再检查方向、实际下降与新斜率，最后用真实函数值审查局部模型。每一项都有独立的失败方式，留下这些中间量，比只记录最终损失更容易定位问题。

## 检查理解

<details><summary>1 · 中心差分为什么没有一阶截断误差？</summary>

展开 $f(x+h)$ 和 $f(x-h)$ 后相减，二次项相同而抵消，除以 $2h$ 后首先留下二次误差。

</details>

<details><summary>2 · 本例在间距 0.001 时，中心差分的解析误差是多少？</summary>

精确算术下为 $2h^2=2\times10^{-6}$。

</details>

<details><summary>3 · 目标加常数为什么能改变测出的梯度？</summary>

函数值的量级增大后，相邻浮点数间距也可能变大，两个本应不同的读数可能舍到同一个值。

</details>

<details><summary>4 · 为何一个方向检查通过仍不能证明梯度全部正确？</summary>

梯度误差可能恰好与该方向正交。需要更多独立方向或定位到可疑坐标再查。

</details>

<details><summary>5 · 步长 0.25 实际移动了多少？</summary>

方向为 10，所以位移是 $0.25\times10=2.5$。步长和位移只有在单位方向上数值才相同。

</details>

<details><summary>6 · 跨过最小点为什么仍能通过强 Wolfe 检查？</summary>

实际下降足够，而且新点沿原方向的斜率绝对值为 6.25，满足设定的上限 90。

</details>

<details><summary>7 · 割线更新为什么要关注内积的符号？</summary>

若 $H$ 正定且 $Hy=s$，则非零 $y$ 必有 $y^\top s=y^\top Hy>0$。非正内积与这个要求冲突。

</details>

<details><summary>8 · 实际下降和预测下降都为负时，为什么不能按正比值接受？</summary>

两项都表示上升。应先确保候选能够降低模型，再讨论真实目标实现了多少预期下降。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/03-Numerical-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/03-Numerical-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/03-Numerical-Optimization/exercises.ipynb)。
- 站内延伸：[5.5 自动微分](./automatic-differentiation.md) · [8.3 二阶方法](./second-order-methods.md) · [8.7 自适应学习率](./adaptive-learning-rates.md)。

下一节：[10.4 插值与逼近](./interpolation-and-approximation.md)，只知道十一处函数值，能从中间读出怎样的曲线？
