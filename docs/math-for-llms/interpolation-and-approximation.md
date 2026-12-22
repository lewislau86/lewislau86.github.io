---
title: "10.4 · 插值与逼近"
description: "用十一处采样复现龙格现象，比较重心插值、切比雪夫节点与自然样条，再给峰顶加一点误差，检查拟合与插值各自保留了什么。"
pageClass: math-book
outline: 2
---

# 10.4 · 插值与逼近

[全书目录](./index.md) · [上一节](./numerical-optimization.md) · [术语表](./glossary.md) · [下一节](./numerical-integration.md)

::: tip 本章学习目标
能构造重心插值公式，解释端点振荡与采样位置的关系，推导三次样条的连接条件，并用独立于观测误差的标准比较近似结果。

**前置：** [1.3 函数与映射](./functions-and-mappings.md) · [7.6 回归分析](./regression-analysis.md) · [10.2 数值线性代数](./numerical-linear-algebra.md)。

**实践方式：** [interpolation-and-approximation.ipynb](/math-for-llms/notebooks/interpolation-and-approximation)（打开实验室可逐格运行） · <a href="/math-for-llms/code/interpolation-and-approximation.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="6" />

假设要把一段昂贵的非线性计算换成查表。预算只够保存十一组输入输出，查询位置却可能是区间里的任意实数。测试时，表里的十一条记录全部通过，靠近右端点的一次查询却把 0.0424 算成了 1.9236。

先用一条有解析答案的曲线重现这次故障。它在中心有个窄峰，离中心越远就越低，整个区间上都不会超过 1。

$$
f(x)=\frac{1}{1+25x^2},\qquad -1\le x\le1.
$$

## 1. 查询落在两条记录中间 {#linear}

先在区间里每隔 0.2 记一个数。查询 $t=0.1$ 时，左右两个读数分别是 $f(0)=1$ 和 $f(0.2)=0.5$。如果用直线连接，中点的预测就是两者的平均值。

```text
中点真值 0.800000  线性插值 0.750000
```

对一般相邻节点 $x_i,x_{i+1}$，记 $h=x_{i+1}-x_i$，$\theta=(t-x_i)/h$，得到分段线性插值

$$
L(t)=(1-\theta)y_i+\theta y_{i+1}.
$$

在这一小段内部，两个系数都非负且和为 1，所以预测不会跑出两端读数的范围。若函数二阶连续可导，误差可写成 $f''(\xi)(t-x_i)(t-x_{i+1})/2$。两个距离乘积的绝对值最大为 $h^2/4$，所以误差至多是 $h^2\max\lvert f''\rvert/8$。

这个界提示我们，弯曲剧烈的地方值得放更多点。另一种诱人的想法是保留现有表格，用全部十一条记录一起预测。多用九条信息，会不会更准？

## 2. 一条曲线穿过所有读数 {#barycentric}

给定 $n+1$ 个互不相同的节点，可以构造次数不超过 $n$ 的多项式，使它逐个满足 $P_n(x_i)=y_i$。拉格朗日基函数的设计很直接，要求第 $i$ 个基函数在自己的位置等于 1，在其他位置等于 0。

$$
\ell_i(t)=\prod_{j\ne i}\frac{t-x_j}{x_i-x_j},\qquad
P_n(t)=\sum_{i=0}^n y_i\ell_i(t).
$$

若有两个这样的多项式，它们的差次数最多为 $n$，却至少有 $n+1$ 个不同的根，只能恒为零。所以通过这些点的低次多项式唯一。

每次查询都把所有乘积重算一遍很费力。先把只依赖表格位置的部分存成权重 $w_i=1/\prod_{j\ne i}(x_i-x_j)$。再令 $\omega(t)=\prod_j(t-x_j)$，可得 $\ell_i(t)=\omega(t)w_i/(t-x_i)$。利用常数函数也能被准确插值，即 $\sum_i\ell_i(t)=1$，消掉公共因子，

$$
P_n(t)=\frac{\sum_i w_i y_i/(t-x_i)}
{\sum_i w_i/(t-x_i)}.
$$

这叫重心形式（barycentric form）。预先算好权重后，每次查询只需线性数量的运算。若刚好命中节点，就直接返回表值，避免除以零。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/interpolation-and-approximation.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/interpolation-and-approximation.py" download>下载完整脚本</a>后运行 `python interpolation-and-approximation.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/interpolation-and-approximation.py)。
:::

<<< @/public/math-for-llms/code/interpolation-and-approximation.py#bary

还有一种适合逐个增加节点的写法。牛顿形式从常数 $y_0$ 出发，依次加上 $c_1(t-x_0)$、$c_2(t-x_0)(t-x_1)$ 等项。新增项在旧节点上自动为零，只需令 $c_k=[y_k-P_{k-1}(x_k)]/\prod_{j<k}(x_k-x_j)$。换一种表达式可以改变计算成本和舍入行为，精确算术下仍然得到同一个多项式。

## 3. 两个端点之间怎么鼓出了更高的峰？ {#runge}

先保留十一处等距节点，随后改用十一处切比雪夫节点。两组都使用刚刚的求值函数，只有采样位置变化。

```text
等距  最左节点 -1.000000  在 0.95 处 1.923631
切比雪夫  最左节点 -0.989821  在 0.95 处 0.085535
真值 0.042440
```

![十一处等距节点全都命中，蓝线却在两端附近形成两个假峰，切比雪夫节点对应的曲线贴近真值。](/math-for-llms/figures/interpolation-and-approximation.svg)

先沿着蓝点检查表格，接着只看最右两个点之间。青色虚线一直下降，蓝线却先冲到接近 2 又折回来。全局多项式的基函数可能取负值，权重和为 1 已不足以保证结果落在读数范围里。

这种等距高次插值在区间边缘振荡、增加节点还可能使最大误差变大的现象，称为龙格现象（Runge phenomenon）。即使把系数算得非常准，多项式本身的形状也可能有问题。

对足够光滑的函数，插值余项把导数和节点的影响分开了

$$
f(t)-P_n(t)=\frac{f^{(n+1)}(\xi_t)}{(n+1)!}
\prod_{i=0}^n(t-x_i).
$$

我们无法任意选择高阶导数，却可以改变最后一项。切比雪夫多项式满足 $T_m(\cos\theta)=\cos(m\theta)$。取 $m=n+1$，把它的零点用作节点，

$$
x_i=\cos\left(\frac{(2i+1)\pi}{2(n+1)}\right),\qquad i=0,\ldots,n.
$$

实验把同一组节点从小到大排列。等角度位置投到横轴后自然靠近两端。$T_{n+1}$ 的首项系数是 $2^n$，所以相应的首一节点多项式为 $2^{-n}T_{n+1}$，最大绝对值为 $2^{-n}$。

这个界为什么已经最小？它在 $n+2$ 个极值点上正负交替。若另一个首一多项式的最大绝对值严格更小，两者相减后首项消失，差多项式次数至多为 $n$，却因交替变号而至少有 $n+1$ 个根，矛盾。这里最小化的是节点乘积的最坏值，具体函数的误差还受导数影响。

## 4. 插值多项式的次数翻倍，实测结果怎样？ {#grid}

在 $[-1,1]$ 上固定 2001 个等距检查点。每次比较都让两种方法使用相同数量的采样节点，在同一批位置比较绝对误差的最大值。检查网格包含部分采样节点，这里测量的是整段曲线的重建精度。

<<< @/public/math-for-llms/code/interpolation-and-approximation.py#scan

```text
次数 10  等距 1.91564  切比雪夫 0.10915
次数 12  等距 3.66326  切比雪夫 0.06922
次数 14  等距 7.19488  切比雪夫 0.04660
次数 16  等距 14.39385  切比雪夫 0.03261
次数 18  等距 29.18565  切比雪夫 0.02249
次数 20  等距 59.82231  切比雪夫 0.01533
```

<MathSteps lesson="interpolation-and-approximation" title="增加两个节点，观察两种误差往哪里走">先找到十一节点的那一帧，再走到二十一节点。把最后一列与等距误差相比，想想为什么命中所有表值仍不足以验收。</MathSteps>

如果第 $i$ 条观测误差为 $\delta_i$，插值结果会多出 $\sum_i\delta_i\ell_i(t)$，绝对值至多为 $\max_i\lvert\delta_i\rvert\sum_i\lvert\ell_i(t)\rvert$。最后这个绝对值之和描述了表值误差在当前位置能被放大多少，取全区间最大值就是勒贝格常数。它和上面的光滑函数插值余项衡量的是不同误差来源。

## 5. 已经采完的等距数据怎么办？ {#spline}

假设传感器已经撤走，无法改采样位置。可以让每一小段都用三次多项式，在节点处使函数值、一阶导数和二阶导数连续。自然三次样条（natural cubic spline）再要求两端的二阶导数为零。

在等距网格上记 $M_i=S''(x_i)$。每段三次函数的二阶导数是直线，连接 $M_i$ 与 $M_{i+1}$。积分两次，用两端函数值确定常数，再让相邻段的一阶导数在连接点相等，得到

$$
M_{i-1}+4M_i+M_{i+1}
=\frac{6}{h^2}(y_{i-1}-2y_i+y_{i+1}).
$$

两端取 $M_0=M_n=0$，只剩一个三对角系统。实验第四格先沿对角线消元再回代。求好系数后，每次查询只需找到所在小段。若已知端点斜率，可以把两端条件换成指定的一阶导数，得到夹持样条。

```text
自然样条  在 0.95 处 0.042911  网格误差 0.021974
```

同样是那十一处等距记录，这次在 0.95 处只差约 0.00047。自然边界条件是一种建模选择，若真实端点的曲率很大，还应单独检查边缘误差。

## 6. 峰顶的读数也可能不准 {#fit}

最后给峰顶读数加 0.1。仍用同一组十一条观测，一边强制穿过所有点，一边只拟合偶二次函数 $a+bx^2$。将 $x^2$ 减去样本均值后，它和常数列正交，两个系数可以分别用投影求出。

```text
插值  观测均方误差 0.000000  真值网格均方误差 0.589729
二次拟合  观测均方误差 0.050622  真值网格均方误差 0.038804
```

左列对带偏差的观测评分，右列对原函数评分。二次模型允许偏离表值，在这组检查点上反而更接近原曲线。这里同时改变了次数与拟合要求，不能把差异全部归给峰顶的那一笔误差。

换到模型工程，先问表格记录的是什么。激活函数查表可以按误差预算重新选点，学习到的位置向量通常只能在已有索引之间插值。若使用正弦、余弦基函数，延伸到区间外还会带入周期假设。若改用径向基函数，以每个节点为中心按距离赋权，核宽度又会影响局部性与线性系统的条件数。区间内的重建试验无法代替长上下文外推测试。

**动手检查。** 在最后一格去掉峰顶的 0.1，保留相同的节点与检查网格。先猜全局多项式的真值误差会不会归零，再与原输出比较。

::: warning 常见误区
- 十一个不同节点确定的是次数至多为十的多项式。
- 重心公式让求值更方便，等距节点导致的振荡仍可能存在。
- 有限网格最大误差只给出连续区间最大误差的下界，可能漏掉狭窄的尖峰。
:::

## 本章结论

能重新采样时，节点位置本身就是算法的一部分。只能使用已有数据时，可以调整每段的次数和连接条件。若读数有噪声，验收还要看表格之外的独立依据。

## 检查理解

<details><summary>1 · 线性插值为什么不会越过相邻读数的范围？</summary>

查询位于两点之间时，两个权重都非负且和为 1，结果是两端读数的凸组合。

</details>

<details><summary>2 · 十一点的插值多项式为什么唯一？</summary>

任意两个候选的差次数至多为十，却有十一个不同的根，因此只能是零多项式。

</details>

<details><summary>3 · 重心公式为什么需要命中节点的分支？</summary>

直接代入会遇到零分母。插值条件已经给出该处的函数值，可以直接返回。

</details>

<details><summary>4 · 全局基函数之和为 1，为什么还能出现假峰？</summary>

有些系数为负，其他系数就可以大于 1。绝对值之和也可能远大于 1。

</details>

<details><summary>5 · 切比雪夫零点与等距点的关键差别是什么？</summary>

它们在角度上均匀，在横轴上靠近端点，降低了首一节点多项式在区间上的最大绝对值。

</details>

<details><summary>6 · 自然三次样条的“自然”约束是什么？</summary>

两端二阶导数为零。若改为指定两端一阶导数，就需要更换边界方程。

</details>

<details><summary>7 · 为什么二次拟合只用了常数和平方项？</summary>

目标和本次峰顶扰动关于零对称，采样点也对称。线性奇函数列与这些数据正交。

</details>

<details><summary>8 · 右端点附近的表现能说明区间外也可靠吗？</summary>

不能。这里的检查网格只覆盖 $[-1,1]$，区间外的基函数可能迅速放大，必须另设外推测试。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/04-Interpolation-and-Approximation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/04-Interpolation-and-Approximation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/10-Numerical-Methods/04-Interpolation-and-Approximation/exercises.ipynb)。
- [NIST 数学函数数字图书馆 · 插值](https://dlmf.nist.gov/3.3) · [10.2 正交变换与最小二乘](./numerical-linear-algebra.md#qr)。

下一节：[10.5 数值积分](./numerical-integration.md)，保留这条窄峰曲线，把查询一个点改成估计整段面积。
