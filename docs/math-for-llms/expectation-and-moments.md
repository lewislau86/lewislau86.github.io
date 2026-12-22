---
title: "6.4 · 期望与矩"
description: "从同一张联合表算出均值和四阶矩，拆解组内与组间方差，验证条件均值为什么能最小化平方预测误差。"
pageClass: math-book
outline: 2
---

# 6.4 · 期望与矩

[全书目录](./index.md) · [上一节](./joint-distributions.md) · [术语表](./glossary.md) · [下一节](./concentration-inequalities.md)

::: tip 本章学习目标
能按路径或分布计算期望，保留相关项推导方差，运用全期望、全方差和詹森不等式解释模型预测。

**前置：** [6.3 联合分布](./joint-distributions.md) · [4.4 级数与数列](./series-and-sequences.md)。

**实践方式：** [expectation-and-moments.ipynb](/math-for-llms/notebooks/expectation-and-moments)（打开实验室可逐格运行） · <a href="/math-for-llms/code/expectation-and-moments.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

两步生成结束后，让你报出甲一共出现了几次。每次猜错的代价是预测与实际之差的平方。你可以报小数。先遮住两个位置给一次预测，再揭开第一位重猜。第二次能把平均代价降多少？

沿用上一节保留前缀的生成器，甲甲、甲乙、乙甲、乙乙分别占 0.48、0.12、0.12、0.28。记甲的总次数为 $K$。若只允许报一个固定值，有人愿意报最常见的 2，有人愿意报中间的 1。先算一遍平均代价，再决定用哪一个。

## 1. 不必先求出新变量的分布 {#expectation}

对离散变量 $X$，函数 $g(X)$ 的期望（expectation）可以直接按原变量的概率加权，

$$
E[g(X)]=\sum_x g(x)P(X=x).
$$

这是无意识统计学家法则（LOTUS）常用的写法。若 $X$ 有密度，换成 $\int g(x)f_X(x)\,dx$。若它有一部分质量集中在单点，其余部分有密度，则把相应的求和与积分加起来。下面讨论的期望均假设所需绝对矩有限。

例如，直接看四条路径，$K$ 分别为 2、1、1、0。若先合并成计数分布，这三个取值的概率为 0.48、0.24、0.28。两种算法不过是把相同的项提前合并。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/expectation-and-moments.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/expectation-and-moments.py" download>下载完整脚本</a>后运行 `python expectation-and-moments.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/expectation-and-moments.py)。
:::

<<< @/public/math-for-llms/code/expectation-and-moments.py#moments

```text
均值 1.20  二阶原点矩 2.16  方差 0.72
```

为什么可以报一个永远抽不到的 1.2？把预测值记成 $a$，均值记成 $\mu$。平方展开后，中间一项含有 $E[K-\mu]=0$，

$$
E[(K-a)^2]=E[(K-\mu)^2]+(\mu-a)^2.
$$

第一项是方差（variance），与猜测无关。第二项在 $a=\mu$ 时为零。因此报 1.2 的代价为 0.72，报 1 要付 0.76，报 2 则要付 1.36。若题目改成只数猜对了几次，选出现频率最高的 2 更有利。最优预测取决于计分方式。

## 2. 期望可以拆，方差要多看一项 {#variance}

令 $U,V$ 为两个位置是否出现甲的指示变量。由于 $K=U+V$，线性性直接给出 $E[K]=E[U]+E[V]=1.2$。这里没有用到独立性。即使把一个变量写两遍，也有 $E[U+U]=2E[U]$。

把方差定义展开，得到 $\operatorname{Var}(X)=E[X^2]-(E[X])^2$。再代入 $U+V$，会多出一项。

$$
\operatorname{Var}(U+V)=\operatorname{Var}(U)+\operatorname{Var}(V)
+2\operatorname{Cov}(U,V).
$$

```text
独立时方差 0.48  两倍协方差 0.24  实际 0.72
```

如果两次独立采样，协方差为零。保留前缀以后，两个位置倾向同时为甲或同时为乙，计数更容易靠近两端。再看同一个变量加两遍的极端例子，$\operatorname{Var}(2U)=4\operatorname{Var}(U)$，忽略交叉项会少算一半。

做数值计算时还要留意，$E[X^2]$ 和 $(E[X])^2$ 可能很大且接近。用两遍算法先求均值，再累加中心化后的平方，可以减少最后一步相近大数相减带来的损失。脚本同时计算两种表达式做检查。

## 3. 看见首位，能减少哪一部分误差？ {#total}

首位甲占 0.6，这时总次数是 $1+$ 一个成功概率为 0.8 的伯努利变量。首位乙占 0.4，此时总次数就是一个成功概率为 0.3 的伯努利变量。用 $X$ 表示首位，条件均值 $m(X)=E[K\mid X]$ 在两种情形分别为 1.8 和 0.3。

<<< @/public/math-for-llms/code/expectation-and-moments.py#total

```text
首位甲  权重 0.60  组均值 1.80  组方差 0.16
首位乙  权重 0.40  组均值 0.30  组方差 0.21
组内 0.18  组间 0.54  总和 0.72
```

将条件均值按组权重加回去，$0.6\times1.8+0.4\times0.3=1.2$。这就是全期望公式 $E[E[K\mid X]]=E[K]$。

为了看清方差，先把每条记录的偏差拆成两段，

$$
K-\mu=\underbrace{K-m(X)}_{\text{组内偏差}}
+\underbrace{m(X)-\mu}_{\text{组间偏差}}.
$$

平方后，中间交叉项在给定首位的条件下平均为零，因为第二段已经固定，而第一段的条件均值为零。再对两组加权就得到全方差公式。

$$
\operatorname{Var}(K)=
E[\operatorname{Var}(K\mid X)]
+\operatorname{Var}(E[K\mid X]).
$$

![总方差 0.72 中有 0.54 来自两组中心的差别，看到首位后剩下的组内误差为 0.18。](/math-for-llms/figures/expectation-and-moments.svg)

先看上面一条的两种颜色，再看下方逐步改变预测时的误差。知道首位后，原来来自两组中心的差异可以用不同预测消除。组内波动仍然存在，因为第二位还没有揭开。

## 4. 只相信一半新信息会怎样？ {#risk}

让预测从总体均值逐步移向条件均值，写成 $a_t(X)=\mu+t(m(X)-\mu)$。若 $t=0$，始终报 1.2。若 $t=1$，按照首位报 1.8 或 0.3。

用同样的平方展开，在每个组里先平均，

$$
E[(K-a_t(X))^2]=0.18+(1-t)^2\times0.54.
$$

<MathSteps lesson="expectation-and-moments" title="从统一预测逐步移到分组预测">把系数移到一半，注意剩余的组间误差缩到多少。不要忘记还有 0.18 的组内误差。</MathSteps>

```text
均方误差 0.72000 0.48375 0.31500 0.21375 0.18000
```

当 $t=1/2$，未纠正的偏差减半，平方后只剩四分之一。知道首位并充分使用时，平均代价从 0.72 降到 0.18，降幅为 75%。这是已知真实概率表时的理论结果。用有限训练数据估计两组均值，还会引入估计误差。

把模型在不同训练集上给出的预测也看成随机变量，固定输入后，若独立测试目标的条件均值为 $m$、条件方差为 $\sigma^2$，预测值为 $\hat f$，则期望平方误差还可以写成

$$
\sigma^2+(E[\hat f]-m)^2+\operatorname{Var}(\hat f).
$$

三项分别来自目标噪声、平均预测的偏差平方和训练集变化引起的波动。这里对训练随机性和新的测试目标取平均，不能把同一训练集上的拟合误差直接代入。

## 5. 更高的矩在描述什么？ {#moments}

$r$ 阶原点矩是 $E[K^r]$，中心矩是 $E[(K-\mu)^r]$。二阶中心矩衡量波动。令 $\sigma=\sqrt{\operatorname{Var}(K)}>0$，把第三、第四阶中心矩除以适当次幂的标准差，得到无量纲的偏度与峰度。

$$
\gamma_1=E[((K-\mu)/\sigma)^3],\qquad
\gamma_2=E[((K-\mu)/\sigma)^4].
$$

```text
偏度 -0.392837  峰度 1.500000
```

偏度保留偏差的符号。计数 0 离均值有 1.2，计数 2 离均值只有 0.8，三次方加权后左边占了上风。这里采用普通峰度，若软件报告超额峰度，还要减去 3。四次方会给远离均值的读数更大权重，单靠一个峰度无法恢复整条分布。

把这些矩装进同一个函数，得到矩母函数（MGF）$M_K(t)=E[e^{tK}]$。按三种计数展开，

$$
M_K(t)=0.28+0.24e^t+0.48e^{2t}.
$$

在零点分别求一阶、二阶导数，就能读回 1.2 和 2.16。有限支持集可以逐项求导。对一般分布，通常先要求矩母函数在零点某个开邻域内有限。特征函数 $E[e^{itK}]$ 的被积函数模长恒为 1，所以总有定义。

## 6. 先平均再变换，结果一样吗？ {#jensen}

对可积随机变量和凸函数 $g$，在相关期望存在时，詹森不等式（Jensen's inequality）给出 $g(E[X])\le E[g(X)]$。若 $g$ 可导，取均值处切线作下界，再对切线取平均，一次项就消掉了。

```text
先取指数再平均 4.479135  先平均再取指数 3.320117
```

在语言模型里，令 $R>0$ 为模型给正确词元的概率。$-\ln$ 是凸函数，故 $-\ln E[R]\le E[-\ln R]$。先平均概率再取负对数，会掩盖模型偶尔给正确答案极低概率的代价。

对两个同支持的有限正概率分布 $P,Q$，再取 $R=Q(X)/P(X)$，按 $X\sim P$ 平均，$E_P[R]=1$。因此 $E_P[-\ln R]\ge0$，左边正是 $D_{\rm KL}(P\Vert Q)$。这是从凸性推导 KL 散度非负的一条短路径。

::: warning 常见误区
- 期望的线性性不要求独立。把乘积期望拆成期望乘积需要额外条件。
- 分组后必须按各组概率加权，不能对大小不同的两组直接取算术平均。
- 本节使用已知分布的总体矩。按样本估计方差时，分母取多少要看估计目标。
:::

## 本章结论

均值给出了平方损失下最好的常数预测。新信息把整体拆成若干组，条件均值给出每组最好的预测。全方差公式量出了哪些波动能被这份信息解释，哪些依然留在组内。

## 检查理解

<details><summary>1 · 为什么最常见的 2 不是平方损失下最好的预测？</summary>

平方损失的期望等于方差加上预测与均值之差的平方。报 2 会多付 $(2-1.2)^2=0.64$。

</details>

<details><summary>2 · 若只能报整数，最好的常数是多少？</summary>

离均值 1.2 最近的是 1，平均代价为 0.76。

</details>

<details><summary>3 · 第二个位置完全复制第一个位置，均值和方差是多少？</summary>

此时 $K=2U$，均值仍为 1.2，方差为 $4\times0.24=0.96$。

</details>

<details><summary>4 · 为什么首位为甲的一组方差只有 0.16？</summary>

首位贡献固定的 1，剩余一位是成功率 0.8 的伯努利变量，所以方差为 $0.8\times0.2$。

</details>

<details><summary>5 · 混合系数为一半时，平均误差为何不是 0.45？</summary>

残余组间偏差先减半再平方，误差为 $0.18+0.54/4=0.315$。

</details>

<details><summary>6 · 本节的超额峰度是多少？</summary>

普通峰度为 1.5，减去正态分布的峰度 3，得到 $-1.5$。

</details>

<details><summary>7 · 矩母函数在零点的二阶导数是方差吗？</summary>

得到的是二阶原点矩，还要减去均值的平方。对数矩母函数在零点的二阶导数才是方差。

</details>

<details><summary>8 · 所有正确词元概率完全相同时，两种平均顺序有何差异？</summary>

此时随机变量是常数，詹森不等式取等号，两种算法相同。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/04-Expectation-and-Moments/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/04-Expectation-and-Moments/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/04-Expectation-and-Moments/exercises.ipynb)。
- 回看 [协方差矩阵](./joint-distributions.md#covariance) · [凸函数的切平面](./optimality-conditions.md#regularize)。

下一节把平均行为换成尾部问题，估算 100 次抽样中至少出现 75 次甲的概率。[6.5 集中不等式 →](./concentration-inequalities.md)
