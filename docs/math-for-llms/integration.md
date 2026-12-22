---
title: "4.3 · 积分"
description: "把一段权重变化拆成小步，用左右矩形、微积分基本定理和数值积分复算损失降幅，再估计随机权重的平均损失。"
pageClass: math-book
outline: 2
---

# 4.3 · 积分

[全书目录](./index.md) · [上一节](./derivatives.md) · [术语表](./glossary.md) · [下一节](./series-and-sequences.md)

::: tip 本章学习目标
能用黎曼和解释定积分，利用微积分基本定理和换元法求总变化，能按问题选择数值积分或随机采样。

**前置：** [4.2 导数与微分](./derivatives.md#slope) · [1.4 求和](./sums-and-products.md)。

**实践方式：** [integration.ipynb](/math-for-llms/notebooks/integration)（打开实验室可逐格运行） · <a href="/math-for-llms/code/integration.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

上节在 $w=1$ 处量到损失斜率约为 $-0.537883$。如果把权重从 0.5 一直移到 1.5，区间长度恰好是 1。用中间那一点的速度乘以全程，能算准损失降幅吗？

仍然让甲是正确词元，分差为 $2w-1$。损失在下降，为了把图画在横轴上方，记下降速率为 $r(w)=-L'(w)$。

$$
L(w)=\ln(1+e^{1-2w}),\qquad
r(w)=\frac{2}{1+e^{2w-1}}.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/integration.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/integration.py" download>下载完整脚本</a>后运行 `python integration.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/integration.py)。
:::

<<< @/public/math-for-llms/code/integration.py#rate

```text
起点 0.693147 终点 0.126928 降幅 0.566219
```

中点估计少算了约 0.028336。接下来先遮住终点的损失，看看只知道一路上的下降速率，能把这个答案找回到什么精度。实验脚本的直接指数写法只用于这里的有限区间。

## 1. 四个矩形能把答案夹到多窄？ {#rectangles}

把 $[a,b]=[0.5,1.5]$ 等分成四段，每段宽 $h=0.25$。第一段从 0.5 到 0.75，速率从 1 降到约 0.755081。整段都按起点速度计算，降幅是 0.25。整段都按终点速度计算，降幅约为 0.188770。真实降幅落在两者之间，这也可以用[中值定理](./derivatives.md#curvature)逐段证明。

![左边四个矩形覆盖整条曲线下方的区域，右边四个矩形都留在曲线下方。](/math-for-llms/figures/integration.svg)

每块矩形的宽度表示权重变化，高度表示单位权重带来的损失降幅。左图的橙色多出几块，右图的青色缺了几块。试着把两图的矩形高度对应相减，看看哪些项正好抵消。

<<< @/public/math-for-llms/code/integration.py#sums

```text
4 段 下界 0.474055 上界 0.664454 差 0.190399
8 段 下界 0.519376 上界 0.614575 差 0.095199
16 段 下界 0.542608 上界 0.590208 差 0.047600
```

<MathSteps lesson="integration" title="把每个区间一分为二">先看上下界之差，再观察两边各自如何靠近真实降幅。真实值始终由两端损失独立算出。</MathSteps>

令 $w_i=a+ih$，$h=(b-a)/n$。两组求和只错开一个位置，所有内部采样都抵消了。

$$
U_n-V_n=h\sum_{i=0}^{n-1}\big[r(w_i)-r(w_{i+1})\big]
=h\,[r(a)-r(b)].
$$

这解释了为什么每次加倍分段，差距就精确减半。本例有单调性，端点和能给出上下界。遇到区间内部有峰的函数，只看两个端点就可能漏掉整座峰。

## 2. 从求和到定积分 {#riemann}

如果每段宽度不同呢？取分点 $a=x_0<x_1<\cdots<x_n=b$，在每个小区间任取 $\xi_i$，令 $\Delta x_i=x_i-x_{i-1}$。将小块相加得到黎曼和（Riemann sum）。当最宽的一段也趋于零，若所有取样方式都趋向同一个数，就得到定积分（definite integral）。

$$
\int_a^b f(x)\,dx=
\lim_{\max_i \Delta x_i\to0}\sum_{i=1}^n f(\xi_i)\,\Delta x_i.
$$

闭区间上的连续函数满足这个条件。这里强调最大宽度，因为只在左半边不断加点，右半边仍然可能用一个矩形草草估计。

积分保留符号，$\int_{-1}^{1}x\,dx=0$，而几何面积 $\int_{-1}^{1}|x|\,dx=1$。交换积分上下限也会改变符号。回到损失，$\int_a^b L'(w)\,dw$ 为负，要得到正的降幅才用 $r=-L'$。

## 3. 为什么只算两个端点就够了？ {#ftc}

先把积分的右端变成变量，记累计量 $F(x)=\int_a^x f(t)\,dt$。当 $x$ 增加 $h$，多出的就是一条窄带。把这条窄带的面积除以宽度，得到区间内的平均高度。

$$
\frac{F(x+h)-F(x)}h=\frac1h\int_x^{x+h} f(t)\,dt.
$$

若 $f$ 连续，这个平均高度被小区间内的最小值和最大值夹住。两端一起趋向 $f(x)$，所以 $F'(x)=f(x)$。这是微积分基本定理（fundamental theorem of calculus）的第一部分。

第二部分从这里马上得到。若另有 $G'=f$，则 $(G-F)'=0$。由中值定理，二者相差常数。又因为 $F(a)=0$，所以

$$
\int_a^b f(x)\,dx=G(b)-G(a).
$$

这样的 $G$ 叫原函数（antiderivative），所有原函数写成不定积分 $\int f(x)\,dx=G(x)+C$。做端点相减时同一个常数会抵消。

本例中 $r$ 的原函数是 $-L$。也可以亲自换元，令 $u=e^{1-2w}$，则 $du=-2u\,dw$，且 $r=2u/(1+u)$。上下限随之从 $0.5,1.5$ 变成 $1,e^{-2}$。

$$
\int_{0.5}^{1.5} r(w)\,dw
=-\int_1^{e^{-2}}\frac{du}{1+u}
=\ln2-\ln(1+e^{-2})\approx0.566219.
$$

沿路相加和端点相减得到了同一个结果。前者只需速率，后者需要能写出一个原函数。

## 4. 找不到现成的原函数时 {#methods}

换元法倒过来使用链式法则。若看到的是两个函数相乘，还可以倒过来用乘积法则，把 $(uv)'=u'v+uv'$ 积分并移项，得到分部积分（integration by parts）。

$$
\int_a^b u\,v'\,dx=[uv]_a^b-\int_a^b u'v\,dx.
$$

例如等待时间 $X$ 在 $x\ge0$ 上的密度为 $e^{-x}$。想算平均等待时间，积分上限延伸到了无穷远。先在有限的 $[0,B]$ 上算，令 $u=x$，$v'=e^{-x}$，得到

$$
\int_0^B xe^{-x}\,dx=[-xe^{-x}]_0^B+\int_0^B e^{-x}\,dx
=1-(B+1)e^{-B}.
$$

让 $B\to\infty$，尾项趋向零，期望为 1。这类靠极限定义的积分叫反常积分（improper integral）。同样是趋向零的函数，$\int_1^B dx/x=\ln B$ 却发散。判断尾部时，衰减速度很重要。

另一个技巧是部分分式分解。比如 $1/[x(x+1)]=1/x-1/(x+1)$，于是从 1 积到 $B$ 得 $\ln2+\ln(B/(B+1))$，极限为 $\ln2$。要先在共同的有限上限上算出差，再取极限，避免两个发散积分直接相减。

## 5. 只有采样值时，怎样分配权重？ {#quadrature}

在前面的等距网格上，把左端和右端的矩形取平均，每段就得到连接端点的梯形。再多用一个点，辛普森法（Simpson’s rule）在连续两段上用一条抛物线近似曲线。宽度均为 $h$ 的两段对总面积的贡献是

$$
\frac h3\left[f(x_0)+4f(x_1)+f(x_2)\right].
$$

把这些小组拼在一起，首尾权重为 1，奇数位置为 4，内部偶数位置为 2。用同一组节点比较两种方法。

<<< @/public/math-for-llms/code/integration.py#simpson

```text
4 段 梯形 0.56925454 辛普森 0.56615842
8 段 梯形 0.56697530 辛普森 0.56621556
16 段 梯形 0.56640804 辛普森 0.56621895
```

等距复合梯形法在二阶导数连续时，绝对误差至多为 $(b-a)h^2\max|f''|/12$。等距复合辛普森法要求偶数段，四阶导数连续时对应的界是 $(b-a)h^4\max|f^{(4)}|/180$。这里的被积函数很光滑，所以后者很快接近端点差。若速率有折点，可以先在折点处分段，再选方法。

## 6. 同一条损失曲线，换一个问题 {#expectation}

现在权重在 $[0.5,1.5]$ 上均匀随机抽取。抽一次的平均损失是多少？要加起来的变成了损失本身，每个小区间按抽中的概率加权。

$$
\mathbb E[L(W)]=\int_a^b L(w)\rho(w)\,dw,\qquad
\rho(w)=\frac1{b-a}\quad(a\le w\le b).
$$

对这个问题，用 256 段辛普森法算出的参考值如下。损失曲线向上弯，左右对称取点的平均值高于中点函数值，两者不能互换。

```text
平均损失 0.345727 中点损失 0.313262
```

如果只能从分布采样，就直接对独立抽到的损失取平均。这叫蒙特卡洛积分（Monte Carlo integration）。下面固定随机种子，三个规模复用同一批样本的前缀。

<<< @/public/math-for-llms/code/integration.py#sampling

```text
256 次 均值 0.349605 估计标准误 0.010247
1024 次 均值 0.339372 估计标准误 0.005027
4096 次 均值 0.343592 估计标准误 0.002522
```

样本独立同分布且方差有限时，均值的标准差为 $\sigma/\sqrt n$，表里用样本标准差代替 $\sigma$。这是单次模拟，估计标准误不保证某次偏差一定落在其中。看前两行，样本数增加后，实际偏差反而增大了。

把随机变量换成训练样本，就得到期望损失。若允许交换求导和期望，例如附近的导数受可积函数控制，再用独立小批量平均单样本梯度，就得到总体梯度的无偏估计。本节随机抽的是权重，训练时通常固定当前权重、随机抽数据。

::: warning 常见误区
- 下降速率积分得到降幅，损失乘密度再积分得到期望。先确认纵轴的量和单位。
- 换元时要一并变换微分和上下限。反常积分先算有限区间，再检查极限。
- 数值积分的确定性误差界和采样的标准误回答不同问题。
:::

## 本章结论

下降速率在一路变化，用中点速度估计只得到约 0.537883。把全程切成越来越窄的区间，最终累积到约 0.566219，正好等于两个端点的损失之差。下一步要弄清楚，哪些有限和能够在项数不断增加时稳定到一个数。

## 检查理解

<details><summary>1 · 为什么左端矩形一定高估本例的降幅？</summary>

$r$ 在区间上严格递减，每一小段左端都取到该段最大高度。

</details>

<details><summary>2 · 等分成八段时，上下界差如何直接算？</summary>

用 $[r(0.5)-r(1.5)]/8$，约为 0.095199。

</details>

<details><summary>3 · 若把积分方向反过来，结果如何变化？</summary>

$\int_b^a r=-\int_a^b r$，本例反向约为 $-0.566219$。

</details>

<details><summary>4 · 积分上限是平方时，怎样求累计量的导数？</summary>

若 $f$ 连续，对 $\int_0^{x^2}f(t)\,dt$ 先用基本定理再用链式法则，得到 $2xf(x^2)$。

</details>

<details><summary>5 · 从 1 到无穷的幂函数积分何时收敛？</summary>

$\int_1^\infty x^{-p}\,dx$ 在 $p>1$ 时等于 $1/(p-1)$。若 $p=1$ 则对数发散，若 $p<1$ 则幂次项发散。

</details>

<details><summary>6 · 四个等长小区间用辛普森法，五个节点的权重依次是什么？</summary>

依次为 $1,4,2,4,1$，最后统一乘 $h/3$。

</details>

<details><summary>7 · 若权重均匀分布的区间长度改为 2，如何计算平均损失？</summary>

用新区间上的损失积分除以 2，因为概率密度变成了 $1/2$。

</details>

<details><summary>8 · 标准误想缩小到原来的三分之一，要抽多少样本？</summary>

在独立同分布、方差不变且有限的条件下，需要把样本数扩大到原来的 9 倍。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/03-Integration/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/03-Integration/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/03-Integration/exercises.ipynb)。
- 回看 [4.2 中值定理与曲率](./derivatives.md#curvature) · [1.4 平均损失](./sums-and-products.md)。

下一节从几何级数的尾和走到指数函数的近似误差。[4.4 级数与数列 →](./series-and-sequences.md)
