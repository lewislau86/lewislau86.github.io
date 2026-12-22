---
title: "4.2 · 导数与微分"
description: "沿着一个权重、两个候选词元和一次负对数损失，手算链式法则，再用中心差分检查导数。"
pageClass: math-book
outline: 2
---

# 4.2 · 导数与微分

[全书目录](./index.md) · [上一节](./limits-and-continuity.md) · [术语表](./glossary.md) · [下一节](./integration.md)

::: tip 本章学习目标
能从差商推出导数，沿计算图逐层求导，用微分预估更新效果，并区分差分误差、浮点舍入和不可导点。

**前置：** [4.1 极限与连续性](./limits-and-continuity.md) · [1.3 函数复合](./functions-and-mappings.md)。

**实践方式：** [derivatives.ipynb](/math-for-llms/notebooks/derivatives)（打开实验室可逐格运行） · <a href="/math-for-llms/code/derivatives.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

甲是正确词元。把温度固定在 1，假设模型读入数值 2，经一个权重 $w$ 和偏置 $-1$，生成甲相对乙的分差。先把权重放在 1，再把它改成 1.1。你预计损失能降多少？

$$
g=2w-1,\qquad p=\frac{1}{1+e^{-g}},\qquad L=-\ln p.
$$

第一步可以先只看方向。权重增加，分差增大，甲的概率上升，损失下降。至于幅度，我们可以先用两次前向计算测出来，再想办法只在起点计算。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/derivatives.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/derivatives.py" download>下载完整脚本</a>后运行 `python derivatives.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/derivatives.py)。
:::

<<< @/public/math-for-llms/code/derivatives.py#forward

```text
分差 1 概率 0.731059 损失 0.313262
```

这里用上一节的稳定写法算 $L=\ln(1+e^{-g})$。把 $g$ 设成很大的负数时，直接对 $-g$ 取指数可能上溢，提取大项后只需计算 $e^{-|g|}$。

## 1. 两个点之间的坡度，怎样变成一点的斜率？ {#slope}

权重从 $w$ 变到 $w+h$，平均变化率为 $(L(w+h)-L(w))/h$。连接曲线上的两点得到割线（secant）。让第二个点从左右分别靠近，若割线斜率趋向相同的有限值，这个值就叫导数（derivative）。

$$
L'(w)=\lim_{h\to0}\frac{L(w+h)-L(w)}{h}.
$$

先在 $f(w)=w^2$ 上走一遍。展开分子得到 $2wh+h^2$。由于取极限时 $h\ne0$，可以先约掉 $h$，留下 $2w+h$，最后让 $h\to0$ 得到 $2w$。把过程反过来读，真实增量由一个正比于步长的部分和一个更小的部分组成。

$$
f(w+h)-f(w)=f'(w)h+o(h).
$$

这里 $o(h)$ 表示除以 $h$ 后趋向零的余量。令 $dw=h$，线性部分 $df=f'(w)\,dw$ 叫微分（differential）。它是切线给出的增量。这个式子也说明可导必连续，因为右边两项都趋向零。

![损失随权重下降，右侧割线比起点处的切线平缓，延长切线会高估下降幅度。](/math-for-llms/figures/derivatives.svg)

看权重为 1 的黑点。青色切线与蓝色曲线在这里贴合，橙色虚线连接它和右侧黑点。沿切线走到 1.5，预计的损失比真实值低，说明这段路上下降速度放慢了。

## 2. 拆开一条求导路径 {#chain}

先准备几个局部规则。以下等式都在相应函数有定义、可导处使用。

| 表达式 | 导数 | 使用时注意 |
| --- | --- | --- |
| $au+bv$ | $au'+bv'$ | $a,b$ 为常数 |
| $uv$ | $u'v+uv'$ | 两个因子都可能变化 |
| $u/v$ | $(u'v-uv')/v^2$ | $v\ne0$ |
| $x^n,\ e^x,\ \ln x$ | $nx^{n-1},\ e^x,\ 1/x$ | 此处 $n$ 是正整数，对数要求 $x>0$ |
| $\sin x,\ \cos x$ | $\cos x,\ -\sin x$ | 弧度制 |

乘积法则可以从增量看出来。把 $(u+\Delta u)(v+\Delta v)-uv$ 展开，得到 $v\Delta u+u\Delta v+\Delta u\Delta v$。除以 $h$ 后，最后一项是 $(\Delta u/h)\Delta v$，极限为零。前两项各自贡献一条变化路径。

对复合函数 $f(u(w))$，内层先给出 $\Delta u=u'(w)h+o(h)$，外层再把这个变化乘以 $f'(u)$，外层余项也比 $h$ 更快趋零。因此

$$
\frac{d}{dw}f(u(w))=f'(u(w))u'(w).
$$

这叫链式法则（chain rule）。用增量推导还有一个好处，内层导数为零时也不必除以 $\Delta u$。

回到模型。先从损失往回看，$dL/dp=-1/p$。再对 $p=(1+e^{-g})^{-1}$ 求导，外面的负号与指数中的负号抵消。

$$
\frac{dp}{dg}=\frac{e^{-g}}{(1+e^{-g})^2}=p(1-p).
$$

最后 $dg/dw=2$。把三项相乘，中间的 $p$ 约去，得到

$$
\frac{dL}{dw}=\frac{-1}{p}\,p(1-p)\,2=2(p-1).
$$

<<< @/public/math-for-llms/code/derivatives.py#chain

```text
斜率 -0.537883 二阶导数 0.786448
```

若只算出 $p-1$，你得到的是损失对**分差**的导数。输入 2 决定了同样的权重变化能把分差放大多少。若同一个权重被两条分支复用，先沿每条路径相乘，再把对这个权重的贡献相加。

### 反过来求导也能复核

把 $p$ 和 $g$ 写成隐式关系 $p(1+e^{-g})=1$，对 $g$ 求导得 $p'(1+e^{-g})-pe^{-g}=0$。解出 $p'=p(1-p)$。若 $0<p<1$，反函数是 $g=\ln(p/(1-p))$，它的导数 $1/[p(1-p)]$ 恰好是原导数的倒数。在接近饱和的区域，一点概率误差可能对应很大的分差误差。

## 3. 一阶导数给方向，二阶导数解释弯曲 {#curvature}

对 $2(p-1)$ 再求一次导数，得到 $L''(w)=4p(1-p)>0$。这是严格凸的损失曲线。斜率一直为负，却逐渐向零靠近。它在整条实数轴上没有有限的最小点，因为任何有限权重都还能再往右走。这是单个正确样本、没有正则项的结果。

用 $h=0.1$ 验证开头的预测。只看切线时，预计损失变化约为 $-0.053788$。再加上 $\tfrac12L''(w)h^2$，就把切线过于乐观的部分补回了一些。

```text
步长 0.1 实际变化 -0.049979 一阶 -0.053788 二阶 -0.049856
步长 0.05 实际变化 -0.025926 一阶 -0.026894 二阶 -0.025911
```

为什么这段路上一定有一点的瞬时变化率等于全程平均变化率？若函数在 $[a,b]$ 上连续、在内部可导，从曲线上减去连接两端的直线，新函数两端都是零。它若不恒为零，就在内部某点取得正的最大值或负的最小值，该处导数为零。把直线加回去，就得到中值定理（mean value theorem）

$$
f(b)-f(a)=f'(c)(b-a),\qquad a<c<b.
$$

本例斜率随 $w$ 增大而上升，因此右侧割线斜率介于两端的切线斜率之间。一般地，要找闭区间上的最值，应比较端点、导数为零的驻点和内部不可导点。在驻点处，二阶导数为正给出严格局部极小，为负给出严格局部极大。若二阶导数为零，$x^4$ 和 $x^3$ 在原点就给出了不同结局。

## 4. 用另一种算法检查梯度 {#check}

先把损失当作只能输入权重、返回数值的函数。前向差分用当前点和右侧点。中心差分（central difference）则在左右各走 $h$，两端相隔 $2h$。

<<< @/public/math-for-llms/code/derivatives.py#check

```text
h=0.125 前向误差 0.0472220 中心误差 0.0018849
h=0.0625 前向误差 0.0240980 中心误差 0.0004727
h=0.03125 前向误差 0.0121693 中心误差 0.0001183
```

<MathSteps lesson="derivatives" title="步长减半，两种误差各缩小几倍？">先观察前向误差，再观察中心误差。两种办法调用同一个损失函数，比较基准是手算导数。</MathSteps>

在三阶导数连续的邻域写出左右两边的展开。$O(h^3)$ 表示绝对值能被某个常数乘 $|h|^3$ 控制。

$$
L(w\pm h)=L(w)\pm hL'(w)+\tfrac12h^2L''(w)+O(h^3).
$$

前向差分除以 $h$ 后，二次项留下 $O(h)$ 误差。左右相减会消去相同的二次项，再除以 $2h$，只剩 $O(h^2)$ 误差。这解释了上表中约两倍和四倍的差距。第 4.4 节会给出控制余项的条件。

验证程序时，固定同一批数据、参数和随机状态，换几个步长，找差分结果稳定的区间。用 $h=10^{-18}$ 再试，双精度下 $1+h$ 和 $1-h$ 都舍入为 1，两个估计值一起变成零。

## 5. 激活函数会在哪一步截住变化？ {#activation}

| 函数 | 局部导数 | 反向传播时会发生什么 |
| --- | --- | --- |
| sigmoid，记作 $\sigma$ | $\sigma(1-\sigma)$ | 最大为 $1/4$，两端趋零 |
| $\tanh x$ | $1-\tanh^2 x$ | 原点斜率为 1，两端趋零 |
| ReLU | 负半轴为 0，正半轴为 1 | 负半轴阻断通过该节点的梯度 |
| 精确 GELU，$x\Phi(x)$ | $\Phi(x)+x\phi(x)$ | $\Phi$ 是标准正态分布函数，$\phi$ 是它的密度 |

假设连续四层只有 sigmoid 串联，那么四个局部导数的乘积至多为 $1/256$。若层间还有矩阵乘法或残差相加，还要计入这些路径上的变换。我们的例子也给了一个提醒，当 $p$ 很小时，损失对概率的导数很大，合并后的 $dL/dg=p-1$ 反而接近 $-1$。

最后在 ReLU 的零点做一次检查。

```text
极小步长 True (0.0, 0.0)
ReLU 左、中心、右 0.0 0.5 1.0
```

中心差分稳定地给出 0.5，但左导数与右导数不同。程序可以约定反传值，数学上的双侧导数仍然不存在。

::: warning 常见误区
- 写梯度时带上变量。对概率、分差和权重求导，三个结果对应不同的问题。
- 差分要避开尖角，步长也要大到足以在浮点数里移动输入。
- 一阶预测只描述局部。实际更新的效果还取决于步长与曲率。
:::

## 本章结论

从权重出发做一次前向计算，再沿依赖关系反向相乘，得到 $L'(1)\approx-0.537883$。用它预估很短的一步有效。要准确计算跨越整段区间的变化，必须把一路上不同的斜率都算进去。

## 检查理解

<details><summary>1 · 把输入 2 改成 3，分差仍保持为 1，权重导数是多少？</summary>

调整偏置使分差保持不变，概率也不变。新导数为 $3(p-1)\approx-0.806824$。

</details>

<details><summary>2 · 若正确词元换成乙，斜率怎样变化？</summary>

损失变为 $-\ln(1-p)$，乘上 $dp/dg$ 和 $dg/dw$，得 $2p$，方向反转。

</details>

<details><summary>3 · 同一个权重参与平方运算，两个乘法输入分别贡献多少？</summary>

把 $w^2$ 看成 $w\cdot w$，对每个输入的局部导数都是另一个输入。两条路径合计 $2w$。

</details>

<details><summary>4 · 分差为零时，本例的二阶导数是多少？</summary>

此时 $p=1/2$，有 $4p(1-p)=1$。

</details>

<details><summary>5 · 为什么二阶导数始终为正，仍找不到有限最小点？</summary>

它说明斜率严格增加。这里斜率始终小于零，损失向右不断下降，只在极限中趋近零。

</details>

<details><summary>6 · 中心差分为什么要除以两倍步长？</summary>

两个取值点分别位于 $w-h$ 和 $w+h$，横向距离为 $2h$。

</details>

<details><summary>7 · 绝对值函数在原点的中心差分是多少？</summary>

左右两点函数值相等，中心差分为零。但左右导数分别为 $-1$ 和 1，原点不可导。

</details>

<details><summary>8 · 如何用中值定理限制概率变化？</summary>

温度为 1 时，对分差求导有 $p(1-p)\le1/4$，因此分差变动 0.2，概率变化的绝对值最多为 0.05。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/02-Derivatives-and-Differentiation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/02-Derivatives-and-Differentiation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/02-Derivatives-and-Differentiation/exercises.ipynb)。
- 回看 [4.1 浮点消去](./limits-and-continuity.md#stable) · [TinyLLM 的张量与自动求导](/tinyllm/tensors-and-autograd)。

下一节把权重从 0.5 移到 1.5，算出整段的损失降幅。[4.3 积分 →](./integration.md)
