---
title: "4.1 · 极限与连续性"
description: "从两个候选词元的分差出发，理解极限、连续性、低温下的并列和浮点消去误差。"
pageClass: math-book
outline: 2
---

# 4.1 · 极限与连续性

[全书目录](./index.md) · [上一节](./matrix-decompositions.md) · [术语表](./glossary.md) · [下一节](./derivatives.md)

::: tip 本章学习目标
能用误差要求解释极限，区分左右极限和函数值，能算出固定得分下 softmax 的低温、高温极限。

**前置：** [1.1 舍入](./number-systems.md#rounding) · [1.3 函数与映射](./functions-and-mappings.md)。

**实践方式：** [limits-and-continuity.ipynb](/math-for-llms/notebooks/limits-and-continuity)（打开实验室可逐格运行） · <a href="/math-for-llms/code/limits-and-continuity.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

上一章从带误差的记录里找到了最合适的输入。现在把模型的输出换成两个候选词元的得分。甲得 3 分，乙得 2 分。有人说“把温度调到零，甲就会被选中”。试着把零代进公式，第一步就要除以零。

先把两个分数同时减去乙的得分。甲相对乙的分差记为 $g$，温度记为 $T>0$。将两个指数权重除以它们的和，得到甲的概率

$$
p_T(g)=\frac{e^{g/T}}{e^{g/T}+1}=\frac{1}{1+e^{-g/T}}.
$$

这就是两个候选时的 softmax。我们想知道，当 $T$ 从正数一侧越来越接近零时，概率能靠近哪个数？如果两个词元同分，答案会改变吗？

## 1. 先挖掉一个点 {#limit}

考虑 $f(x)=(x^2-1)/(x-1)$。只要 $x\ne1$，约去因子就得到 $x+1$。让 $x$ 从 1 的两侧靠近，分别填入三个不同的中心值。运行 [Notebook 第一格](./notebooks/limits-and-continuity.md) 会看到

```text
左、中、右 [1.875, 0, 2.125]
左、中、右 [1.875, 2, 2.125]
左、中、右 [1.875, 9, 2.125]
```

把左右两个采样点再向内移一半，它们离 2 的距离也减半。无论中间填什么，附近的趋势都一样。这就是 $\lim_{x\to1}f(x)=2$。要说服一个要求任意精度的读者，我们需要说明如何从允许的输出误差反推输入范围。

对定义域的聚点 $a$，**极限**（limit）$\lim_{x\to a}f(x)=L$ 的意思是，对每个 $\varepsilon>0$，都存在 $\delta>0$，使定义域内所有满足下式左侧条件的 $x$ 都满足右侧结论。

$$
0<|x-a|<\delta\quad\Longrightarrow\quad |f(x)-L|<\varepsilon.
$$

本例中 $|f(x)-2|=|x-1|$，选 $\delta=\varepsilon$ 就够了。换成 $f(x)=x^2$、$a=1$ 呢？先限制 $|x-1|<1$，于是 $|x+1|<3$。再把 $\delta$ 取成 $\min(1,\varepsilon/3)$，便有 $|x^2-1|<3\delta\le\varepsilon$。这一步同时控制了两个因子。

## 2. 左右两边能否接上？ {#continuous}

从左边靠近得到左极限 $f(a^-)$，从右边靠近得到右极限 $f(a^+)$。内点的双侧极限存在，当且仅当两个单侧极限存在且相等。进一步，若 $f(a)$ 有定义且等于该极限，就说函数在这里连续（continuous）。在闭区间端点，只检查区间内侧。

| 在零附近观察什么 | 左侧 | 右侧 | 零点的情况 |
| --- | --- | --- | --- |
| $\sin x/x$，角度用弧度 | 1 | 1 | 补上 1 可消去间断 |
| 指示函数 $\mathbf 1_{x>0}$ | 0 | 1 | 跳跃，怎么补都接不上 |
| $\max(0,x)$ | 0 | 0 | 取值为 0，连续但有尖角 |
| $\sin(1/x)$ | 振荡 | 振荡 | 两侧都没有极限 |

最后一行可用两列正数检验。取 $x_n=1/(2n\pi+\pi/2)$ 和 $y_n=1/(2n\pi+3\pi/2)$，两列都趋向零，函数值却分别恒为 1 和 $-1$。要推翻一个极限，两条这样的路径就足够。

### 遇见零除以零怎么办？

和、积可以分别取有限极限，商还要求分母的极限非零。碰到 $0/0$ 这样的未定式，先看能否像第一个例子那样约分。若表达式里有振荡，可以试夹逼定理（squeeze theorem）。当 $u\le f\le v$ 且两端都趋向 $L$，取两端各自允许的 $\delta$ 中较小者，就能让 $f$ 也落进同一个误差区间。

例如 $0<x<\pi/2$ 时，在单位圆上比较内接三角形、扇形和外切三角形的面积，得到 $\sin x\le x\le\tan x$。于是 $\cos x\le\sin x/x\le1$，左侧极限由偶对称得到。这就解释了表格第一行。

另一个工具是洛必达法则（L’Hôpital’s rule）。对 $0/0$ 或无穷比无穷，若分子分母在去心区间可导、分母导数非零，且导数之比有极限，就可以用该极限求原商的极限。学完[下一节](./derivatives.md)再回来看这个例子。令 $u=1/x$，则

$$
\lim_{x\to0^+}x\ln x=-\lim_{u\to\infty}\frac{\ln u}{u}
=-\lim_{u\to\infty}\frac1u=0.
$$

这也是计算熵时可以按连续延拓约定 $0\ln0=0$ 的原因。单独的 $-\ln x$ 在这里仍然发散。

## 3. 固定分差，把温度慢慢调低 {#temperature}

回到甲和乙。$g>0$ 时，$T\to0^+$ 使 $e^{-g/T}\to0$，甲的概率趋向 1。$g<0$ 时，可以用同样的方法算乙。若 $g=0$，两个指数一直相等。

$$
\lim_{T\to0^+}p_T(g)=
\begin{cases}0 & g<0,\\ 1/2 & g=0,\\ 1 & g>0.\end{cases}
\qquad
\lim_{T\to\infty}p_T(g)=\frac12.
$$

![三条温度曲线在平局处交于二分之一，低温曲线在零附近变化更快。](/math-for-llms/figures/limits-and-continuity.svg)

先沿横轴找到 $g=1$，竖着比较三条线，温度越低，甲的概率越高。再把手指移到 $g=0$，三条线穿过同一个点。图中每条有限正温度曲线都连续，逐点取低温极限后，得到的函数却在零点跳跃。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/limits-and-continuity.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/limits-and-continuity.py" download>下载完整脚本</a>后运行 `python limits-and-continuity.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/limits-and-continuity.py)。
:::

<<< @/public/math-for-llms/code/limits-and-continuity.py#temp

```text
T=1 [0.268941, 0.5, 0.731059]
T=0.5 [0.119203, 0.5, 0.880797]
T=0.25 [0.017986, 0.5, 0.982014]
```

<MathSteps lesson="limits-and-continuity" title="固定三种分差，一次只改温度">从高温开始，比较分差互为相反数的两格。它们相加为什么总是 1？</MathSteps>

甲领先 1 分时，想让错误概率小于 $0.01$，可以直接解不等式 $1/(1+e^{1/T})<0.01$，得到 $0<T<1/\ln99$。对任意固定的正分差，右边变成 $g/\ln99$。分差越小，允许的温度也越小。

现在让 $g=T$ 一起趋向零。比值 $g/T$ 恒为 1，甲的概率始终约为 0.731059。这说明你找不到一个正温度阈值，让所有正分差都同时满足上面的精度要求。推广到多个词元，先减去最高分，固定得分中若有 $k$ 个并列最高，它们在低温极限下各分到 $1/k$。

## 4. 连续性怎样帮你找回分数？ {#bisect}

固定 $T=1$，希望甲的概率恰好是 0.8。$p_1(0)=0.5$，$p_1(2)\approx0.880797$。介值定理（intermediate value theorem）保证连续函数在闭区间上会经过两个端点值之间的每一个数。这里概率还严格递增，因此解唯一。

<<< @/public/math-for-llms/code/limits-and-continuity.py#bisect

```text
得分差 1.386294 区间宽度 4.66e-10
```

每次按中点的概率丢掉一半区间，32 次后宽度是 $2/2^{32}$。直接解 $e^g=4$ 得到 $\ln4$，落在保留区间内。换成没有显式反函数的连续单调模型，也能沿用二分法。

闭区间上还有最值定理（extreme value theorem）。连续函数一定能取到最大值和最小值。若允许分差取遍整个实数轴，$p_1(g)$ 可以任意接近 1，却没有有限分差能使它等于 1。

## 5. 数学上靠得更近，计算结果却离得更远 {#stable}

回想第 1 章的浮点舍入。实数里 $(e^h-1)/h$ 在零点的极限是 1。当 $h$ 很小时，先把 $e^h$ 舍入到 1，再减去 1，有效信息就消失了。试一试专门计算 $e^h-1$ 的 `expm1` 和计算 $\ln(1+h)$ 的 `log1p`。

<<< @/public/math-for-llms/code/limits-and-continuity.py#stable

```text
h=0.0001 直接 1.000050 稳定 1.000050
h=1e-12 直接 1.000089 稳定 1.000000
h=1e-17 直接 0.000000 稳定 1.000000
对数 0.0 1.0
```

概率函数也有同类问题。代码只对非正数取指数，然后按分差符号安排分子。若最终需要的是负对数概率，可以直接算 $\max(-g,0)+\ln(1+e^{-|g|})$（温度为 1），避免先把很小的概率舍入为零。

::: warning 常见误区
- $T=0$ 时原式没有定义。推理程序若直接取最高分，还要另外约定并列时怎样选。
- 有限个采样点能帮助猜测极限。要保证任意精度，还需要不等式或极限定理。
- 连续只约束函数值能否接上。尖角两边的斜率可能不同。
:::

## 本章结论

取极限前先写下谁在变、谁保持固定。固定分差回答低温时谁占优势，固定温度则能追问分差变化一点会带来多少概率和损失的变化。后一个问题需要把变化量相除，再取极限。

## 检查理解

<details><summary>1 · 分式在 1 处填 9，会改变极限吗？</summary>

不会。去掉中心之后仍有 $f(x)=x+1$，极限是 2。填 9 会使函数在该点间断。

</details>

<details><summary>2 · 线性函数的斜率为 2 时，如何让输出变化小于 0.01？</summary>

对 $f(x)=2x+b$，取 $|x-a|<0.005$，便有 $|f(x)-f(a)|=2|x-a|<0.01$。

</details>

<details><summary>3 · 怎样求 x 乘 sin(1/x) 在零点的极限？</summary>

绝对值至多为 $|x|$，由夹逼定理可得极限为零。

</details>

<details><summary>4 · 三个得分为 3、3、1，低温极限是什么？</summary>

同时减 3，权重为 $1,1,e^{-2/T}$，归一化后趋向 $(1/2,1/2,0)$。

</details>

<details><summary>5 · 让分差等于两倍温度，再降温会怎样？</summary>

$g/T=2$，甲的概率恒为 $1/(1+e^{-2})$，约为 0.880797。

</details>

<details><summary>6 · 介值定理能保证解唯一吗？</summary>

只能保证存在。例如 $x^2$ 在 $[-2,2]$ 内有两个点取值 1。这里的唯一性来自严格单调。

</details>

<details><summary>7 · 为什么用二分法找 0.9 时需要放大区间？</summary>

原右端点概率约为 0.881，达不到目标。解为 $\ln9$，可把右端点改成 3。

</details>

<details><summary>8 · 用更小的 h 就一定能更接近极限吗？</summary>

在有限精度下，$1+h$ 可能已经舍入为 1。要同时考虑数学上的逼近和计算过程的舍入。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/01-Limits-and-Continuity/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/01-Limits-and-Continuity/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/04-Calculus-Fundamentals/01-Limits-and-Continuity/exercises.ipynb)。
- 回看 [1.1 浮点舍入](./number-systems.md#rounding) · [15.3 注意力权重](./attention.md)。

下一节把温度固定，沿计算图追踪一个权重的变化。[4.2 导数与微分 →](./derivatives.md)
