---
title: "5.1 · 偏导数与梯度"
description: "把固定偏置改成可训练参数，用两次坐标差分找出最陡方向，再用等高线和反例检查可微性。"
pageClass: math-book
outline: 2
---

# 5.1 · 偏导数与梯度

[全书目录](./index.md) · [上一节](./series-and-sequences.md) · [术语表](./glossary.md) · [下一节](./jacobian-and-hessian.md)

::: tip 本章学习目标
能从偏导数写出梯度，用方向导数比较同样长的更新，并判断什么时候可以用一个平面近似损失。

**前置：** [4.2 导数与微分](./derivatives.md) · [2.1 向量与空间](./vectors.md)。

**实践方式：** [partial-derivatives.ipynb](/math-for-llms/notebooks/partial-derivatives)（打开实验室可逐格运行） · <a href="/math-for-llms/code/partial-derivatives.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

甲是正确的下一个词元。还记得[第 4 章的实验](./derivatives.md#slope)吗？把权重从 1 加到 1.1，损失从 0.313262 降到了 0.263282。现在允许同事同时改偏置。你改完权重，他也改完偏置，屏幕上却还是 0.313262。你能猜到他改了多少吗？

把固定的 $-1$ 改写成参数 $b$。输入仍是 2，温度仍是 1，乙的得分取零，甲比乙多得 $g$ 分。用自然对数记损失，起点为 $(w,b)=(1,-1)$。

$$
g=2w+b,\qquad p=\frac{1}{1+e^{-g}},\qquad L(w,b)=-\ln p.
$$

权重增加 0.1 让分差增加 0.2。只要偏置减少 0.2，模型看到的分差就完全一样。先检查这个猜想，再试试单独改变两个参数。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/partial-derivatives.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/partial-derivatives.py" download>下载完整脚本</a>后运行 `python partial-derivatives.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/partial-derivatives.py)。
:::

<<< @/public/math-for-llms/code/partial-derivatives.py#loss

```text
改动 (0, 0)  损失 0.313262
改动 (0.1, 0)  损失 0.263282
改动 (0, 0.1)  损失 0.287335
改动 (0.1, -0.2)  损失 0.313262
```

四次计算都用同一个函数。现在把手头的问题换一下。若只能走长度为 0.1 的一步，该把这一步全给权重，还是分一部分给偏置？

## 1. 从两条切线读出梯度 {#partials}

把 $b$ 固定在 $-1$，沿 $w$ 轴切一刀，得到的正是上一章那条曲线。在另一张纸上固定 $w=1$，沿 $b$ 轴切一刀。两张纸上各有一个斜率，叫作偏导数（partial derivative）。例如第一张纸上算的是

$$
\frac{\partial L}{\partial w}(w,b)
=\lim_{h\to0}\frac{L(w+h,b)-L(w,b)}{h}.
$$

关键在于两个函数值用的是同一个 $b$。如果实验规定 $b=-w$，改变 $w$ 时程序会顺带改变 $b$，此时测到的是沿路径的导数。

先对分差求一次导数，再分别乘上分差对两个参数的变化率。

$$
\frac{dL}{dg}=\frac{-e^{-g}}{1+e^{-g}}=p-1,\qquad
\frac{\partial g}{\partial w}=2,\quad
\frac{\partial g}{\partial b}=1.
$$

把两个偏导数按参数顺序排成一列，得到梯度（gradient）。约定 $\theta=(w,b)^\top$，那么

$$
\nabla_\theta L=
\begin{bmatrix}\partial_w L\\ \partial_b L\end{bmatrix}
=(p-1)\begin{bmatrix}2\\1\end{bmatrix}.
$$

两个分量都是负数。把任一参数稍微调大，甲就更有优势。权重那一项恰好大一倍，来自输入 2。要是把输入换成零，这条记录就不再提供关于权重的梯度。

<<< @/public/math-for-llms/code/partial-derivatives.py#partials

```text
解析梯度 (-0.537883, -0.268941)
h=0.1  差分 (-0.539091, -0.269093)
h=0.01  差分 (-0.537895, -0.268943)
h=1e-05  差分 (-0.537883, -0.268941)
```

这里 `diff(1, 0)` 与 `diff(0, 1)` 各做两次前向计算。解析式直接算 $-(1-p)$，分支中只对非正数取指数，避免 $p$ 先舍入成 1 再做减法。差分把步长取得太小时，还会遇到[相近数相减的消去误差](./limits-and-continuity.md#stable)。

## 2. 两条切线能拼成一个平面吗？ {#plane}

要把两位同事的改动放到一起预测，我们需要一个比偏导存在更强的条件。记改动为 $\Delta=(\Delta w,\Delta b)^\top$。函数在起点可微（differentiable），指有一个线性近似满足

$$
L(\theta+\Delta)=L(\theta)+\nabla L(\theta)^\top\Delta
+o(\lVert\Delta\rVert_2).
$$

最后一项表示把预测误差除以步长，商随步长趋零而趋零。无论从哪条路径靠近起点，都要成立。沿两条坐标轴代入，平面的两个系数就只能是刚算出的两个偏导数。

为什么这个实验可以放心使用平面？先沿权重方向走，再沿偏置方向走。对每一段使用一元中值定理，真实变化可写成

$$
\partial_w L(\xi,b)\,\Delta w+
\partial_b L(w+\Delta w,\eta)\,\Delta b,
$$

其中 $\xi,\eta$ 分别夹在新旧坐标之间。两个偏导在起点附近连续，就能把中间点的斜率换回起点斜率，付出的误差除以步长后趋于零。我们的指数、对数和仿射运算在这里都满足条件。

反过来试一个例子。规定 $f(0,0)=0$，其余地方 $f(x,y)=xy/(x^2+y^2)$。两条轴上的函数值始终为零，两个偏导也都是零。沿 $x=y=t\ne0$ 走，函数值始终是 $1/2$。它在原点连连续都做不到。实验最后一格专门把这三条路径排在了一起。

## 3. 同样长的一步，朝哪儿走？ {#direction}

让 $\Delta=hu$，其中 $\lVert u\rVert_2=1$。把上式两边减去起点损失，除以 $h$ 再取极限，得到方向导数（directional derivative）。

$$
D_u L=\nabla L^\top u
=\lVert\nabla L\rVert_2\cos\alpha .
$$

$\alpha$ 是方向与非零梯度的夹角。由柯西–施瓦茨不等式，点积最小只能到 $-\lVert\nabla L\rVert_2$，此时方向与梯度相反。起点的最陡下降方向就是 $(2,1)^\top/\sqrt5$。把预算按这个比例分掉，在两个坐标上的增量约为 0.08944 和 0.04472。

![同样走 0.1，沿负梯度走得到最低损失，沿等高线走回到原损失。](/math-for-llms/figures/partial-derivatives.svg)

读图时先找起点对应的竖线，再看哪一个圆点落在最左边。所有点的步长都相同。若直接用 $(2,1)$ 和 $(1,0)$ 比较，前者多走了一段，方向和距离的影响就混在一起了。

<MathSteps lesson="partial-derivatives" title="固定步长，换五个方向">先猜沿等高线走会落在哪个值，再比较只动权重和最陡下降两帧。</MathSteps>

```text
只动偏置  方向导数 -0.268941  新损失 0.287335
只动权重  方向导数 -0.537883  新损失 0.263282
沿等高线  方向导数 0.000000  新损失 0.313262
最陡上升  方向导数 0.601371  新损失 0.378479
最陡下降  方向导数 -0.601371  新损失 0.257867
```

最陡下降方向预报损失下降约 $0.1\times0.601371$，实际下降约 0.055395。差额来自曲率。这里还有一条额外保证，$L$ 对 $g$ 严格递减，分差又是参数的仿射函数，所以固定任意长度，最大化分差也会最小化损失。一般非线性网络只能从梯度读出局部的一阶结论。

[![所有箭头代表同样长度的参数步。沿等高线走损失不变，垂直于等高线的负梯度方向给出本例最小的新损失。](/math-for-llms/figures/partial-derivatives-intuition.svg)](/math-for-llms/figures/partial-derivatives-intuition.svg)

所有箭头代表同样长度的参数步。沿等高线走损失不变，垂直于等高线的负梯度方向给出本例最小的新损失。

## 4. 为什么横着走可以一分不差？ {#level}

等高集（level set）收集所有损失相同的点。设一条光滑路径 $\gamma(t)$ 完全落在其中，沿路径对常数求导，

$$
0=\frac{d}{dt}L(\gamma(t))=\nabla L(\gamma(t))^\top\gamma'(t).
$$

在梯度非零处，梯度垂直于等高线的切向量。本例的等高线恰好是直线 $2w+b=C$，所以沿 $(1,-2)$ 走多远都保持损失不变。换成 $f(x,y)=x^2+y^2$，从 $(1,0)$ 沿切线走到 $(1,h)$，函数值会增加 $h^2$。切向量只能保证一阶变化为零。

还有一个容易忽略的前提。我们把两个参数的一个单位看得同样长。如果预算改成每个坐标最多动 0.1，允许的区域就从圆盘变成正方形。现在两个偏导都为负，线性预测会选右上角 $(0.1,0.1)$。写下“最陡”之前，先说清楚距离怎么量。

## 5. 从两个参数推广到一层模型 {#linear}

将输入 2 和常数 1 排成向量 $a$，于是 $g=a^\top\theta$。对于任意长度的向量，扰动引起的分差变化都是 $a^\top\Delta$，因此 $\nabla g=a$。把一个输入换成一批按行排列的输入 $A$，记预测误差 $r=A\theta-y$，展开平方就能读出梯度。

$$
\begin{aligned}
\lVert r+A\Delta\rVert_2^2
&=\lVert r\rVert_2^2+2r^\top A\Delta+\lVert A\Delta\rVert_2^2,\\
\nabla_\theta\lVert A\theta-y\rVert_2^2&=2A^\top r.
\end{aligned}
$$

这里误差采用预测减目标。若训练目标取批均值，要再除以样本数。类似地，展开 $\theta^\top B\theta$ 会出现两项，梯度为 $(B+B^\top)\theta$。只有在 $B$ 对称时才能直接写成 $2B\theta$。

**动手试一次。** 在实验第三格增加一个方向 $(1,1)$，先归一化。它和最陡方向都增加两个参数，为什么效果仍有差别？再把第四格步长连续减半，观察一阶预测的误差。

```text
步长 0.1  一阶误差 0.0047429
步长 0.05  一阶误差 0.0012074
步长 0.025  一阶误差 0.0003045
```

误差大致缩到四分之一。下一节会从二阶导数算出其中的系数。

::: warning 常见误区
- 坐标差分要冻结其余参数、输入和随机状态。两次前向用了不同样本，差商就混进了样本变化。
- 比较每单位距离的变化率，要先把方向归一化。梯度为零时无法用归一化梯度挑方向。
- 同一条记录上分差相同，换一个输入就可能分开。这里的等高线结论针对固定输入 2。
:::

## 本章结论

梯度把多个坐标上的斜率组织成一个线性预测。把它与实际改动点乘，可以估计损失变化。把改动限制在单位球面上，可以比较方向。要判断沿切线走远一点还会不会留在原高度，就要看函数的结构或更高阶信息。

## 检查理解

<details><summary>1 · 只把偏置从 −1 改为 −0.8，等效于怎样单独改权重？</summary>

分差都要增加 0.2。权重乘在输入 2 上，所以把权重增加 0.1 即可。

</details>

<details><summary>2 · 若偏置始终等于权重的相反数，沿这条路径的导数是多少？</summary>

此时 $g=w$，路径导数为 $p-1$。也可以算 $\partial_w L-\partial_b L$，两种算法相同。

</details>

<details><summary>3 · 只知道两个偏导都存在，能直接使用方向导数的点积公式吗？</summary>

还需检查可微性。文中的 $xy/(x^2+y^2)$ 在两条轴上都给出零偏导，沿对角线却不连续。

</details>

<details><summary>4 · 沿方向 (1, 1) 每单位长度的变化率怎么算？</summary>

先除以 $\sqrt2$，再点乘，结果是 $3(p-1)/\sqrt2$。因为 $3/\sqrt2<\sqrt5$，下降速度比最陡方向小。

</details>

<details><summary>5 · 本例沿切线走任意远都不变，关键条件是什么？</summary>

损失只依赖仿射组合 $2w+b$，而这条直线上的分差恒定。一般曲线的切线会离开等高集。

</details>

<details><summary>6 · 把输入从 2 改为 3，原来的等高线方向还合适吗？</summary>

用 $(1,-2)$ 得到的分差变化率为 $3-2=1$。现在可以改用 $(1,-3)$。

</details>

<details><summary>7 · 批量平方误差为什么会出现转置？</summary>

一阶项 $2r^\top A\Delta$ 要写成梯度与扰动的点积，系数列就是 $2A^\top r$。

</details>

<details><summary>8 · 若两个参数的改动预算分别限制在绝对值 0.1 以内，该怎么走？</summary>

两个偏导都为负，所以两个坐标都增加 0.1 会让线性预测最小。这一步的欧氏长度为 $0.1\sqrt2$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/01-Partial-Derivatives-and-Gradients/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/01-Partial-Derivatives-and-Gradients/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/01-Partial-Derivatives-and-Gradients/exercises.ipynb)。
- 回看 [向量与空间](./vectors.md) · [正交与标准正交](./orthogonality.md) · [一元局部预测](./derivatives.md#curvature)。

下一节让模型一次返回两个概率，再追踪梯度自己怎样变化。[5.2 雅可比矩阵与海森矩阵 →](./jacobian-and-hessian.md)
