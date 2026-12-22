---
title: "7.6 · 回归分析"
description: "用十次请求推导最小二乘回归，从投影、杠杆值和留一残差解释慢请求的影响，再比较均值区间、预测区间与岭回归。"
pageClass: math-book
outline: 2
---

# 7.6 · 回归分析

[全书目录](./index.md) · [上一节](./time-series.md) · [术语表](./glossary.md) · [下一节](./convex-optimization.md)

::: tip 本章学习目标
能从残差正交推导最小二乘，区分高杠杆与高影响，计算两种区间，并解释岭回归为什么会让斜率变小。

**前置：** [7.1 描述统计](./descriptive-statistics.md) · [2.3 线性方程组](./linear-systems.md) · [3.5 正交与标准正交](./orthogonality.md)。

**实践方式：** [regression-analysis.ipynb](/math-for-llms/notebooks/regression-analysis)（打开实验室可逐格运行） · <a href="/math-for-llms/code/regression-analysis.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

回到本章开头的十次请求。输入每增加 100 个词元，首词元平均要多等多久？只看前九条，拟合出的斜率不到 1 毫秒。把最后一条加回来，斜率却接近 5 毫秒。最后一个点为什么有这么大的影响？

这里的输入长度 $x$ 以 100 个词元为一个单位，响应 $y$ 是毫秒数。每个长度只测一次，数据为教学构造。先让直线 $\widehat y=a+bx$ 尽可能贴近观测，再决定怎样解释这条直线。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/regression-analysis.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/regression-analysis.py" download>下载完整脚本</a>后运行 `python regression-analysis.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/regression-analysis.py)。
:::

<<< @/public/math-for-llms/code/regression-analysis.py#fit

```text
前九条  截距 40.25000  斜率 0.95000
全部    截距 26.20000  斜率 4.78182
```

![同一批请求中加入第十条慢请求后，最小二乘直线围绕数据中部明显转动，短输入端的预测也被拉低。](/math-for-llms/figures/regression-analysis.svg)

沿横轴找到第十次请求。把前九条拟合出的直线延长到这个位置，预测只有 49.75 毫秒，实际是 120。再看图的左端，加入这条记录后，短请求的预测反而变小。下面我们算清楚这次转动的来源。

## 1. 先把一条直线穿过样本中心 {#ols}

回归（regression）关心给定输入时，响应如何分布。若用平方损失预测，理想的输出是条件均值 $E[Y\mid X=x]$。限定预测函数必须是一条直线，普通最小二乘（OLS）要最小化的是

$$
S(a,b)=\sum_i(y_i-a-bx_i)^2.
$$

把第 $i$ 条的残差记作 $e_i=y_i-a-bx_i$。分别对截距和斜率求导，令导数为零，就得到 $\sum_i e_i=0$ 与 $\sum_i x_i e_i=0$。第一条说明 $a=\bar y-b\bar x$，直线必过样本中心。代入第二条，得到

$$
S_{xx}=\sum_i(x_i-\bar x)^2,\qquad
\widehat b=\frac{\sum_i(x_i-\bar x)(y_i-\bar y)}{S_{xx}}.
$$

这也解释了为什么所有输入都相同就无法分开估计斜率和截距。对十条数据，$\bar x=5.5$，$\bar y=52.5$，$S_{xx}=82.5$。把这些量代回去，可以核对开头的两个系数。

把分子分母各除以 $n-1$，斜率就是样本协方差除以输入方差，等价于 $r s_y/s_x$。若把长度单位从一百个词元改成一个词元，相关系数保持不变，数值斜率要除以一百。相关强调共同变化的方向和程度，回归还明确规定了用哪个量预测另一个量。

## 2. 多个输入写成一张设计矩阵 {#design}

把常数列和长度列放在一起得到设计矩阵 $X$。每行对应一个请求，系数列向量记为 $\beta$。最小化 $\lVert y-X\beta\rVert^2$ 时，所有列都要与残差正交。这给出正规方程和满列秩时的解，

$$
X^\top X\widehat\beta=X^\top y,\qquad
\widehat\beta=(X^\top X)^{-1}X^\top y.
$$

几何上，$\widehat y=X\widehat\beta$ 是响应向量到 $X$ 列空间的正交投影。即使列之间有线性依赖，投影仍然唯一，能产生这个投影的系数则可能有多组。程序求解一般矩阵问题时，可以用 [QR 或奇异值分解](./matrix-decompositions.md)避免显式求逆。本节脚本只需要一个输入，因此直接使用中心化公式。

如果还记录了是否命中缓存，令 $c_i$ 取 0 或 1。把设计矩阵一行改成 $(1,x_i,c_i,x_ic_i)$，两类请求就能有不同截距和不同斜率。只加 $c_i$ 时，两条线会保持平行。若有截距又把命中和未命中都作为指示列，三列间会出现精确的线性依赖。

### 样本内拟合解释了多少变化？

由于残差与常数列和拟合值正交，总离差平方和可以分解成拟合部分与残差部分。记 $SSE=\sum_i e_i^2$，$SST=\sum_i(y_i-\bar y)^2$，对非恒定响应有 $R^2=1-SSE/SST$。

```text
残差平方和 3236.0727  R² 0.36826  残差标准差 20.11241
```

在含截距的一元 OLS 中，训练集的 $R^2$ 等于 Pearson 相关系数的平方。用 [7.1 的 0.6068](./descriptive-statistics.md#correlation) 就能近似复核。换成未参与拟合的样本，平方误差可能比直接预测该批均值还大，此时样本外 $R^2$ 可以为负。

## 3. 第一个点和最后一个点一样特殊吗？ {#influence}

把投影矩阵写成 $H=X(X^\top X)^{-1}X^\top$，则 $\widehat y=Hy$。若只把 $y_i$ 增加 1，自己的拟合值就增加 $H_{ii}$。这个对角元叫杠杆值（leverage）。对于带截距的一元回归，

$$
h_i=\frac1n+\frac{(x_i-\bar x)^2}{S_{xx}}.
$$

它只看输入位置。因此第一个点和最后一个点离中心等远，杠杆值完全相同。到底哪一个对拟合结果影响更大，还要看它的响应值离拟合线有多远。

设拿掉第 $i$ 条后的预测为 $\widehat y_{(-i)}(x_i)$。把第 $i$ 条观测暂时替换成这个预测值，拿掉它后拟合出的直线在这条记录上的残差恰好为零，加入它也不会改变最优解。再把替换值改回实际观测，拟合值会跟着改变其中 $h_i$ 的比例。因此当删去该行后仍满秩时，

$$
y_i-\widehat y_{(-i)}(x_i)=\frac{e_i}{1-h_i}.
$$

<<< @/public/math-for-llms/code/regression-analysis.py#leverage

```text
第  1 条  杠杆 0.3455  残差 10.0182  留一 15.3056  Cook 0.1000
第  5 条  杠杆 0.1030  残差 -6.1091  留一 -6.8108  Cook 0.0059
第 10 条  杠杆 0.3455  残差 45.9818  留一 70.2500  Cook 2.1073
```

最后一列是 Cook 距离。它衡量删除一点后整组拟合值移动了多少，常用表达式为 $D_i=e_i^2h_i/[d s^2(1-h_i)^2]$，其中 $d$ 为拟合系数个数，$s^2=SSE/(n-d)$。这里 $d=2$，两个端点的杠杆相同，但最后一条的残差更大。

第十条的留一误差恢复成开头的 $120-49.75=70.25$。这个数字提示我们回查长度是否触发分块、当时是否正在排队、首词元计时是否包含预热。对相同长度重复测量、随机化请求顺序，有助于区分模型形状不对和单次的偶然波动。

## 4. 估平均延迟与猜下一次延迟 {#intervals}

给出误差模型 $y=X\beta+\varepsilon$。若给定设计矩阵后满足 $E[\varepsilon\mid X]=0$，设计满列秩，且 $\operatorname{Cov}(\varepsilon\mid X)=\sigma^2 I$，则

$$
E[\widehat\beta\mid X]=\beta,\qquad
\operatorname{Cov}(\widehat\beta\mid X)=\sigma^2(X^\top X)^{-1}.
$$

高斯–马尔可夫定理说明，在这些条件下，OLS 在线性无偏估计量中对每个系数线性组合都达到最小方差。理解这一点可以把另一个线性无偏估计写成 $\widehat\beta+Cy$。无偏要求 $CX=0$，两部分协方差为零，多出的协方差 $\sigma^2CC^\top$ 半正定。

若进一步假定误差联合正态，新的独立观测也服从同样的误差模型，可以用自由度 $n-2$ 的 $t$ 分位数构造下面两种区间。令 $h(x_*)=1/n+(x_*-\bar x)^2/S_{xx}$。

| 预测对象 | 在拟合值两侧各留多宽 |
| --- | --- |
| 相同长度的平均响应 | $t_{0.975,n-2}\,s\sqrt{h(x_*)}$ |
| 另一条独立新请求 | $t_{0.975,n-2}\,s\sqrt{1+h(x_*)}$ |

新请求自己还会波动，所以根号里多一个 1。第四格用自由度 8 的 $t$ 密度积分反求临界值。取 $x_*=5.5$，对应 550 个词元，刚好位于输入中心。

```text
临界值 2.306004  长度 5.5  预测 52.500
均值半宽 14.6664  新观测半宽 48.6430
```

两种区间的中心都是 52.5，但宽度差异非常大。这是模型条件下的演算。最后一条记录已经提示需要检查线性、方差是否稳定和误差分布，因此不能把这组区间当成服务保证。

## 5. 让斜率小一点会怎样？ {#ridge}

把目标改为 $S(a,b)+\lambda b^2$，其中 $\lambda\ge0$，保留截距不惩罚。对截距求导仍给出 $a=\bar y-b\bar x$。代入以后，斜率公式的分母多出 $\lambda$。这是一元岭回归（ridge regression）。

$$
\widehat b_\lambda=\frac{S_{xx}}{S_{xx}+\lambda}\widehat b.
$$

<MathSteps lesson="regression-analysis" title="固定十条请求，只调斜率的惩罚系数">观察中心点的预测和训练误差。惩罚恰好等于输入离差平方和时，斜率会留下多少？</MathSteps>

```text
惩罚 40  斜率 3.22041  训练均方误差 343.7208
惩罚 82.5  斜率 2.39091  训练均方误差 370.7680
惩罚 200  斜率 1.39646  训练均方误差 418.1576
```

在同一批数据上，OLS 已经把平方误差压到最低。正则化的希望来自[偏差与方差的取舍](./estimation-theory.md#risk)，需要用独立验证数据选择强度。多个特征的尺度不同，惩罚的实际影响也不同，通常先用训练集统计量标准化。换成绝对值惩罚的 Lasso，还可能把一部分系数压到精确的零。

若响应换成「是否超过 50 毫秒」，直接用直线给概率可能跑出单位区间。可以让对数赔率 $\ln[p/(1-p)]$ 等于线性预测量，得到逻辑回归，再用伯努利负对数似然拟合。若响应是单位时间内的超时次数，可以考察带对数链接的泊松回归，并检查计数方差和暴露时长是否合适。

::: warning 常见误区
- 高杠杆描述输入的位置，高影响还取决于响应。诊断出影响大的点后，先核查数据生成过程。
- 残差与设计矩阵各列正交是训练集上的代数性质，不能据此断定误差独立或没有遗漏变量。
- 给回归系数解释单位时要固定其他变量。观测数据里的条件关联本身无法建立因果关系。
:::

## 本章结论

从第一节的 120 毫秒出发，我们先看到它怎样改变均值与尾部，再看到它怎样转动回归直线。拟合给出一个预测，留一诊断指出哪些观测支撑了预测，区间则要求明确要估计平均水平还是下一次请求。三者一起报告，读者才知道这条线能用到哪里。

## 检查理解

<details><summary>1 · 把长度单位从一百个词元改成一个，斜率如何变化？</summary>

新输入值变成原来的 100 倍，为了保持预测相同，斜率除以 100。截距不变。

</details>

<details><summary>2 · 为什么含截距的 OLS 直线一定通过样本中心？</summary>

对截距的一阶条件是残差和为零，整理得 $\bar y=\widehat a+\widehat b\bar x$。

</details>

<details><summary>3 · 输入全相同时能估计什么？</summary>

只能估计该输入处的平均响应，不能唯一分开截距和斜率。

</details>

<details><summary>4 · 第一个点与最后一个点谁的杠杆更高？</summary>

两者相同。离输入中心的距离都是 4.5，杠杆值都约为 0.3455。

</details>

<details><summary>5 · 最后一个点的留一残差为什么大于普通残差？</summary>

参与拟合时该点会把直线向自己拉近。除以 $1-h_i$ 后得到删去这条记录再预测的误差。

</details>

<details><summary>6 · 为什么计算残差方差除以八？</summary>

十条记录拟合了截距和斜率两个独立系数。在本文误差假设下残差平方和的期望为 $8\sigma^2$。

</details>

<details><summary>7 · 新请求的预测区间为什么更宽？</summary>

估计均值的误差之外还要加新请求的独立噪声方差，对应根号里多出的 1。

</details>

<details><summary>8 · 惩罚系数等于 82.5 时，为什么斜率减半？</summary>

这里 $S_{xx}=82.5$，收缩因子为 $S_{xx}/(S_{xx}+\lambda)=1/2$，截距仍会调整到直线通过样本中心。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/06-Regression-Analysis/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/06-Regression-Analysis/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/06-Regression-Analysis/exercises.ipynb)。
- 回看 [矩阵分解](./matrix-decompositions.md) · [贝叶斯推断与正则化](./bayesian-inference.md#evidence) · [时间序列的滚动验证](./time-series.md#rolling)。

下一节：[8.1 凸优化](./convex-optimization.md)，从平方误差出发，看看怎样用局部梯度判断全局最优。
