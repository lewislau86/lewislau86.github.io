---
title: "7.2 · 估计理论"
description: "二十次里出现十六次甲，用精确枚举比较最大似然与加一平滑，再从得分函数推到信息量和区间覆盖率。"
pageClass: math-book
outline: 2
---

# 7.2 · 估计理论

[全书目录](./index.md) · [上一节](./descriptive-statistics.md) · [术语表](./glossary.md) · [下一节](./hypothesis-testing.md)

::: tip 本章学习目标
能区分估计量与估计值，推导伯努利模型的最大似然估计，分解均方误差，并用重复抽样解释置信区间。

**前置：** [6.2 常见分布](./common-distributions.md#binomial) · [6.4 期望与矩](./expectation-and-moments.md) · [7.1 描述统计](./descriptive-statistics.md)。

**实践方式：** [estimation-theory.ipynb](/math-for-llms/notebooks/estimation-theory)（打开实验室可逐格运行） · <a href="/math-for-llms/code/estimation-theory.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

把第 6 章那袋纸条封起来，不告诉你甲的比例。每次抽一张只看第一位，放回后打乱。二十次里出现十六次甲。现在请你给下一次的甲概率报一个数。

有人直接写下 $16/20=0.8$。另一位先给甲乙各补一票，写下 $17/22\approx0.773$。如果把这袋纸条换成许多参数不同的生成器，哪条规则在反复实验中更准？

先固定实验单位。每次都重置到相同前缀，采样策略不变，各次使用独立随机性，假设首位为甲的概率是同一个未知数 $p$。这是一份教学用计数。若把同一段连续续写里的二十个位置拿来计数，就要回到[马尔可夫链](./markov-chains.md)重新检查依赖关系。

## 1. 先写出估计量，再代入观测 {#estimator}

令 $X_i$ 表示第 $i$ 次是否为甲，$K=\sum_i X_i$。数据还没打开时，$K$ 有二项分布。估计量（estimator）是观测数据的函数，能在不知道 $p$ 的情况下计算。例如

$$
\widehat p=\frac Kn,\qquad \widetilde p=\frac{K+1}{n+2}.
$$

它们有各自的抽样分布（sampling distribution）。如果重做二十次抽样，可能遇到 $K=12$，也可能遇到 $K=17$，两个估计量都会变。本次代入 $K=16$ 得到的具体数字叫估计值（estimate）。

先替第一种规则找一个理由。令模型给甲的候选概率为 $p$，数据已经固定。每个甲贡献因子 $p$，每个乙贡献 $1-p$。对计数而言，其似然（likelihood）为

$$
L(p;k)=\binom nk p^k(1-p)^{n-k}.
$$

比较不同候选参数时，组合数对所有候选都一样。取负自然对数并去掉这个公共常数，得到要最小化的总损失。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/estimation-theory.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/estimation-theory.py" download>下载完整脚本</a>后运行 `python estimation-theory.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/estimation-theory.py)。
:::

<<< @/public/math-for-llms/code/estimation-theory.py#mle

```text
候选 0.5  总损失 13.862944
候选 0.6  总损失 11.838373
候选 0.7  总损失 10.522690
候选 0.8  总损失 10.008048
候选 0.9  总损失 10.896109
```

## 2. 极大似然为什么给出样本比例？ {#mle}

对 $0<p<1$，负对数似然（NLL）及其导数为

$$
\begin{aligned}
\ell(p)&=-k\ln p-(n-k)\ln(1-p),\\
\ell'(p)&=-\frac{k}{p}+\frac{n-k}{1-p}
=\frac{np-k}{p(1-p)}.
\end{aligned}
$$

有甲也有乙时，导数在 $k/n$ 左边为负，右边为正。最小值就在 $k/n$，这就是最大似然估计（MLE）。全为甲时损失随 $p$ 增加而下降，若允许闭区间参数，解在边界 1。换成只能输出有限分差的 sigmoid，概率只能趋近 1，这和[第五章没有有限最优解的例子](./optimality-conditions.md)相同。

另一个理由来自矩估计。由于 $E[X]=p$，让总体一阶矩等于样本一阶矩，解出的也是 $\widehat p=\bar X$。两种原则在这里相遇，换模型就未必重合。

把 $\ell$ 除以 $n$ 得到经验二分类交叉熵。语言模型里，每个位置的前缀可以不同，序列概率按条件概率连乘。取负对数后各项相加，训练时读到的逐词元平均损失来自同一个似然原则。用这个原则写损失并不要求所有位置共用同一个 $p$。

## 3. 带一点偏差，为什么有时更准？ {#risk}

指定固定真值 $p$，对重新抽样产生的估计量 $T$ 求期望。把误差写成 $T-E[T]+E[T]-p$，平方后交叉项的期望为零，得到

$$
\underbrace{E[(T-p)^2]}_{\mathrm{MSE}}
=\operatorname{Var}(T)+(E[T]-p)^2.
$$

样本比例满足 $E[\widehat p]=p$、$\operatorname{Var}(\widehat p)=p(1-p)/n$。第二种规则可以写成两个数的加权平均，

$$
\widetilde p=\frac{n}{n+2}\widehat p+\frac{2}{n+2}\cdot\frac12.
$$

它把每次结果往一半拉近，方差乘上 $[n/(n+2)]^2$，代价是引入 $(1-2p)/(n+2)$ 的偏差。真值正好在一半时，方差下降而偏差为零。真值靠近边界时，固定往中间拉就可能吃亏。

<<< @/public/math-for-llms/code/estimation-theory.py#risk

这里不需要掷几千次硬币。计数只有 0 到 20 共 21 种可能，逐项乘上各自的二项概率就能得到均方误差。

```text
真值 0.6  原始 0.012000  平滑 0.010000  平滑偏差 -0.009091
真值 0.7  原始 0.010500  平滑 0.009008  平滑偏差 -0.018182
真值 0.8  原始 0.008000  平滑 0.007355  平滑偏差 -0.027273
真值 0.9  原始 0.004500  平滑 0.005041  平滑偏差 -0.036364
```

![在二十次抽样的实验里，真值处于中间时加一平滑的均方误差较低，靠近右边界时两者次序反转。](/math-for-llms/figures/estimation-theory.svg)

每一组点表示一只假想的袋子。先比较同一组内哪个点更低，再看从 0.8 到 0.9 之间名次怎样改变。横轴的真值用来评价方法，估计量本身并没有读到它。

<MathSteps lesson="estimation-theory" title="把袋子里甲的真实比例逐渐调高">先判断平滑偏差的符号，再看方差减少的收益够不够抵消偏差平方。</MathSteps>

还可以自己求交点。记 $v=p(1-p)$，平滑的均方误差为 $[nv+(1-2p)^2]/(n+2)^2$。与 $v/n$ 比较并使用 $(1-2p)^2=1-4v$，平滑占优的条件为 $v>n/(8n+4)$。样本越多，两条规则的差异越小，两者也都依概率收敛到 $p$。

## 4. 无偏估计还有多少改进空间？ {#information}

把对数似然对参数的导数叫作得分函数（score）。注意这里求的是对数似然，前面最小化的损失多了一个负号。

$$
U=\frac{K-np}{p(1-p)},\qquad E[U]=0,\qquad
I_n(p)=E[U^2]=\frac{n}{p(1-p)}.
$$

最后一个量是费舍尔信息（Fisher information）。如果 $T$ 在整个参数区间内无偏，$E_p[T]=p$。对这个等式求导，在本例有限求和中可以逐项求导，得到 $E_p[TU]=1$。由于 $E[U]=0$，这也是协方差。由柯西–施瓦茨不等式，

$$
1\le \operatorname{Var}(T)I_n(p),\qquad
\operatorname{Var}(T)\ge\frac{p(1-p)}n .
$$

这是本例的克拉美–罗下界。样本比例正好达到它。加一平滑可以在某些真值下有更小的均方误差，因为推导中用到了对所有 $p$ 都无偏这个条件。

```text
信息量 83.333333  倒数 0.012000  比例方差 0.012000
```

换到高斯模型也会遇到相似的取舍。对独立正态样本同时估计均值和方差，最大似然给出均值 $\bar X$ 和分母为 $n$ 的方差。由[上一节的分解](./descriptive-statistics.md#variance)，后者的期望是 $(n-1)\sigma^2/n$。最大化似然和消除有限样本偏差是两种不同的目标。

## 5. 一个区间里的 95% 指什么？ {#coverage}

已知重复抽样时 $\widehat p$ 的标准差为 $\sqrt{p(1-p)/n}$。若用观测比例代替根号里的真值，并使用正态近似的双侧临界值 $z\approx1.96$，就得到 Wald 区间。全胜时根号变成零，区间退化成一个点。

换个思路。对每个候选 $p$，把该候选自己的标准差放进不等式，再找所有满足条件的候选值。

$$
n(\widehat p-p)^2\le z^2 p(1-p).
$$

把左边展开，移项得到关于 $p$ 的二次不等式。两根之间就是 Wilson 区间。它仍使用正态近似，却避免了直接把全胜样本的标准误差估成零。

```text
16/20  Wald  [0.62470, 0.97530]
16/20  Wilson  [0.58398, 0.91934]
20/20  Wald  [1.00000, 1.00000]
20/20  Wilson  [0.83887, 1.00000]
```

让真值固定，数据重复出现。每个计数产生一个区间，把包含真值的那些计数的概率加起来，就得到实际覆盖率。

```text
真值 0.6  Wald 92.80%  Wilson 96.30%
真值 0.8  Wald 92.08%  Wilson 95.63%
真值 0.95  Wald 63.89%  Wilson 92.45%
```

真值 0.95 时，二十次全胜本身就有 $0.95^{20}$ 的概率，约为 35.85%。这些样本用 Wald 区间全部漏掉真值。Wilson 在本组数字上好一些，覆盖率仍会随真实参数变化。

**动手核对。** 把第一格改成 $n=40,k=32$，比例保持不变。预测样本比例的方差会减半，标准误差约变成原来的 $1/\sqrt2$。再看两种区间是否恰好按同一比例缩短。

::: warning 常见误区
- 似然固定观测、比较参数。直接把各候选的似然归一化，需要先说明参数空间和采用的先验。
- 估计量无偏描述重复实验的平均结果，单次估计仍可能偏离真值。
- 标称 95% 描述构造区间的程序。对这一次已算出的区间，要谈参数落在其中的概率，还需给参数建立概率模型。
:::

## 本章结论

从二十次观测里得到一个比例很容易。评价这条估计规则，需要把所有可能的观测放回抽样分布里。这样才能区分偏差、方差和区间覆盖率，也能看懂为什么同一个估计量在不同真值下表现不同。

## 检查理解

<details><summary>1 · 估计量和估计值各是什么？</summary>

$K/20$ 是抽样前写好的随机变量。代入这批数据得到的 0.8 是估计值。

</details>

<details><summary>2 · 组合数在求最大似然时为何能略去？</summary>

对固定的 $n,k$，组合数与候选概率无关，去掉它不改变最大点。计算计数事件的概率时要保留它。

</details>

<details><summary>3 · 真值为 0.6 时，二十次抽样的比例方差是多少？</summary>

$0.6\times0.4/20=0.012$。它的平方根约为 0.1095。

</details>

<details><summary>4 · 加一平滑会往哪边拉？</summary>

往 0.5 拉。小于一半时增大，大于一半时减小，恰好一半时不变。

</details>

<details><summary>5 · 平滑后的方差更小，是否违反无偏估计的下界？</summary>

一般有偏，不能直接套用无偏估计的下界。还要将偏差平方计入风险。

</details>

<details><summary>6 · 样本变成四倍，比例的标准误差怎样变？</summary>

独立同分布且真值固定时，方差变成四分之一，标准误差变为一半。

</details>

<details><summary>7 · 全胜为什么不能断言以后永远为甲？</summary>

任何正的 $p$ 都可能产生全胜样本，概率为 $p^n$。全胜只说明观察期间没有看到乙。

</details>

<details><summary>8 · 实际覆盖率为何能直接枚举？</summary>

每个可能的计数决定一对区间端点，累加所有覆盖固定真值的计数概率即可。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/02-Estimation-Theory/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/02-Estimation-Theory/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/02-Estimation-Theory/exercises.ipynb)。
- 回看 [二项分布](./common-distributions.md#binomial) · [集中不等式](./concentration-inequalities.md) · [最优性条件](./optimality-conditions.md)。

下一节把旧规则的 0.6 当成基准。二十次里出现十六次甲，证据够强吗？[7.3 假设检验 →](./hypothesis-testing.md)
