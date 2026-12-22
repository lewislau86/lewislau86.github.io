---
title: "6.2 · 常见分布"
description: "把同一前缀独立采样四次，推导二项分布、等待时间与泊松极限，再用四条记录更新未知概率。"
pageClass: math-book
outline: 2
---

# 6.2 · 常见分布

[全书目录](./index.md) · [上一节](./random-variables.md) · [术语表](./glossary.md) · [下一节](./joint-distributions.md)

::: tip 本章学习目标
能根据试验方式选择分布，区分固定概率和未知概率，说明 softmax、稀有计数与贝叶斯更新各自的前提。

**前置：** [6.1 随机变量入门](./random-variables.md) · [1.4 求和与连乘](./sums-and-products.md)。

**实践方式：** [common-distributions.ipynb](/math-for-llms/notebooks/common-distributions)（打开实验室可逐格运行） · <a href="/math-for-llms/code/common-distributions.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

上节那袋纸条里，第一位是甲的概率为 0.6。这次每抽一张只看第一位，随即放回、打乱，再独立抽下一张。四次以后，恰好两次甲与恰好三次甲，哪一个更容易出现？

一个直觉是两次甲有更多排列，另一个直觉是甲本来就占优势。两种影响都能精确算出来。先把它们分开。

## 1. 先定试验，再给分布起名 {#binomial}

把第 $i$ 次抽到甲记为 $X_i=1$，乙记为 0。这一个指示变量服从伯努利分布（Bernoulli），$P(X_i=1)=p$，$P(X_i=0)=1-p$。它的均值为 $p$，因为 $X_i^2=X_i$，方差为 $p-p^2$。

若 $n$ 次试验独立且共用概率 $0<p<1$，计数 $K=\sum_i X_i$ 服从二项分布（binomial）。指定甲出现在哪 $k$ 个位置，一条具体路径的概率是 $p^k(1-p)^{n-k}$。不同位置组合互斥，共有 $\binom nk$ 组，因此

$$
P(K=k)=\binom nk p^k(1-p)^{n-k},\qquad k=0,\ldots,n.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/common-distributions.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/common-distributions.py" download>下载完整脚本</a>后运行 `python common-distributions.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/common-distributions.py)。
:::

<<< @/public/math-for-llms/code/common-distributions.py#binomial

```text
甲出现 0 到 4 次 0.0256 0.1536 0.3456 0.3456 0.1296
```

两次甲有六种顺序，三次甲只有四种。但三次甲的每一种顺序都比两次甲的顺序多一个因子 $0.6/0.4=1.5$，恰好抵消了排列数的差距。

![独立抽四次时，甲出现两次和三次的概率同为 0.3456，零次的概率最小。](/math-for-llms/figures/common-distributions.svg)

横轴是甲的总次数，柱高已经合并了所有顺序。想查某一条具体序列，例如甲甲乙乙，要把对应柱高除以这一格的排列数。想查至少三次，则把最右两根柱子的高度相加。

还可以直接比较相邻的概率。约去阶乘后，$P(K=k+1)/P(K=k)=(n-k)p/((k+1)(1-p))$。当 $n=4,k=2,p=0.6$，这个比值恰好等于 1。

## 2. 从两个候选扩到整个词表 {#categorical}

若词表有 $d$ 项，一次输出一个编号，得到类别分布（categorical）。把类别写成独热向量 $X$，第 $j$ 项为 1 表示选中了第 $j$ 个词元。每次只有一项能取 1，因而不同分量并不独立。

给定分数 $z$，希望概率与 $e^{z_j}$ 成比例。把概率和设为 1，就得到

$$
p_j=\frac{e^{z_j}}{\sum_i e^{z_i}},\qquad
\ln P(X=x)=z^\top x-A(z),\qquad
A(z)=\ln\sum_i e^{z_i}.
$$

这就是类别分布的指数族写法。$x$ 汇集每个类别是否出现的信息，$A$ 称为对数配分函数。对 $A$ 求一次偏导得到 $p_j$，再求导得到 $\operatorname{diag}(p)-pp^\top$，与 [5.2 的 softmax 雅可比](./jacobian-and-hessian.md#products) 相同。另一种读法是它恰好等于这个独热向量的协方差矩阵。

用 $\ln3,\ln2$ 当分数，先减去最大值再算指数。把两项一起加大 1000，归一化的结果仍然相同。

```text
平移 0  甲 0.600000  乙 0.400000
平移 1000  甲 0.600000  乙 0.400000
```

保持 $p$ 固定，独立抽取 $n$ 次并记录各类计数 $k_j$，得到多项分布（multinomial）。当 $\sum_j k_j=n$ 时，概率为

$$
\frac{n!}{\prod_j k_j!}\prod_j p_j^{k_j}.
$$

若每生成一个词元就把它接回前缀，下一步概率会随历史改变。此时要保留顺序，使用下一节的条件概率连乘。

## 3. 固定试验次数，还是等待第一次出现？ {#waiting}

让 $T$ 表示首次出现甲的试验编号。按从 1 开始的约定，它服从几何分布（geometric）。前 $k-1$ 次必须都为乙，最后一次为甲。

$$
P(T=k)=(1-p)^{k-1}p,\qquad P(T>k)=(1-p)^k.
$$

等待超过四次与前四次一次甲都没有是同一个事件，概率为 0.0256。给定前四次都没有甲，第五次成功的概率仍是 0.6，因为每次都重置。用尾和公式 $E[T]=\sum_{k\ge0}P(T>k)$ 和[几何级数](./series-and-sequences.md)得到 $1/p$。

| 问题 | 随机变量 | 取值 | 均值 | 方差 |
| --- | --- | --- | --- | --- |
| 一次是否为甲 | 伯努利 | 0 或 1 | $p$ | $p(1-p)$ |
| $n$ 次中有几个甲 | 二项 | 0 到 $n$ | $np$ | $np(1-p)$ |
| 第几次见到甲 | 几何 | 正整数 | $1/p$ | $(1-p)/p^2$ |
| 固定窗口有几次到达 | 泊松 | 非负整数 | $\lambda$ | $\lambda$ |

这里几何分布要求 $p>0$。有些资料把成功前的失败次数当随机变量，支持集会从零开始，均值也要减一。

## 4. 为什么稀有事件常用泊松分布？ {#poisson}

改看一个低频词元。把试验数设成 $n$，每次出现概率设为 $\lambda/n$，让预期出现总数始终为 $\lambda$。固定计数 $k$，拆开二项概率，

$$
P(K=k)=\frac{\lambda^k}{k!}
\left[\prod_{j=0}^{k-1}(1-j/n)\right]
(1-\lambda/n)^{n-k}.
$$

随着 $n$ 增大，方括号趋于 1，最后一项趋于 $e^{-\lambda}$。因此极限是泊松分布（Poisson）的质量函数 $e^{-\lambda}\lambda^k/k!$。先用 $\lambda=2$ 检查零次和两次。

<<< @/public/math-for-llms/code/common-distributions.py#poisson

```text
n=4  零次 0.062500  两次 0.375000
n=10  零次 0.107374  两次 0.301990
n=25  零次 0.124364  两次 0.282112
n=100  零次 0.132620  两次 0.273414
n=1000  零次 0.135065  两次 0.270942
泊松极限  零次 0.135335  两次 0.270671
```

<MathSteps lesson="common-distributions" title="保持平均两次，逐步降低单次概率">拖动试验次数，同时看第二格的概率。右侧两格比较同一个事件。</MathSteps>

如果固定 $p=0.6$ 只把 $n$ 变大，均值也会变大。此时将计数减去 $np$ 再除以 $\sqrt{np(1-p)}$，在独立同分布条件下会趋向标准正态。对有限 $n$ 用连续近似时，可将整数 $k$ 对应到 $k-0.5$ 和 $k+0.5$ 之间。尾部事件仍值得用精确分布核对。

## 5. 连续分布分别描述什么？ {#continuous}

上面一直假设 $p$ 已知。现在考虑另外三种观测对象。选分布的第一步是检查取值范围。

| 对象 | 分布与密度，限于支持集内 | 均值与方差 |
| --- | --- | --- |
| 连续等待时间 $t\ge0$ | 指数分布 $r e^{-rt}$ | $1/r$，$1/r^2$ |
| 可正可负的误差 $x$ | 正态分布 $\exp(-(x-\mu)^2/(2\sigma^2))/(\sigma\sqrt{2\pi})$ | $\mu$，$\sigma^2$ |
| 未知比例 $0<p<1$ | Beta 分布，密度正比于 $p^{\alpha-1}(1-p)^{\beta-1}$ | $\alpha/s$，$\alpha\beta/[s^2(s+1)]$ |

其中 $r,\sigma,\alpha,\beta$ 都为正，$s=\alpha+\beta$。指数分布是固定速率泊松过程里等待下一次到达的时间分布。正态分布会给负数分配概率，拿它近似时延等非负数时需要检查负半轴上的质量。Beta 分布的两个形状参数则能直接吸收二元观察。

## 6. 概率未知时，四条记录够说明什么？ {#beta}

暂时把真实的 $p$ 遮住，给它一个均匀先验 $\operatorname{Beta}(1,1)$。观察甲甲乙甲，似然正比于 $p^3(1-p)$。把先验密度乘上似然，更新后的指数恰好还是 Beta 分布的形式。

$$
p\mid K=k\ \sim\ \operatorname{Beta}(\alpha+k,\beta+n-k).
$$

先验和后验留在同一分布族里，叫作共轭（conjugacy）。计算下一次甲的概率，需要按后验密度对 $p$ 求平均。

```text
看到甲  Beta(2,1)  下次甲 0.666667
看到甲  Beta(3,1)  下次甲 0.750000
看到乙  Beta(3,2)  下次甲 0.600000
看到甲  Beta(4,2)  下次甲 0.666667
```

经验比例为 $3/4$，后验预测为 $4/6$。两者的差别来自先验。多类别时对应的 Dirichlet 先验也是给每一类的参数加上它的观察次数。这个模型要求各次观察在给定同一组概率后独立。

**动手试一次。** 把第四格观察顺序换成乙甲甲甲，比较中间和最终预测。再把先验改为 $\operatorname{Beta}(10,10)$，同步修改检查后验参数的断言，看看四次观察还能把预测从 0.5 推开多远。

::: warning 常见误区
- 某一条有序路径的概率和总计数的概率相差一个排列系数。
- 泊松近似需要明确稀有事件机制。重复片段导致的成簇出现会改变计数方差。
- 已知 $p$ 时的抽样波动，与不知道 $p$ 时对参数的后验不确定性是两个问题。
:::

## 本章结论

先决定一次观察记录类别、次数、等待时间还是未知参数，再核对独立性和概率是否固定。相同的一组甲乙记录，换一个问题，就可能需要不同的分布。

## 检查理解

<details><summary>1 · 恰好三个甲与指定顺序甲甲乙甲的概率差几倍？</summary>

前者包含四个等可能的顺序，所以是后者的四倍。

</details>

<details><summary>2 · 至少三个甲的概率是多少？</summary>

把三次和四次相加，$0.3456+0.1296=0.4752$。

</details>

<details><summary>3 · 四次计数的标准差是多少？</summary>

方差为 $4\times0.6\times0.4=0.96$，标准差约为 0.979796。

</details>

<details><summary>4 · 连续四次没出现甲，独立重采样的下一次成功率是多少？</summary>

仍为 0.6。这里假设每次使用相同且已知的概率。

</details>

<details><summary>5 · 为什么两个独热分量不独立？</summary>

若两类概率都大于零，同时取 1 的概率为零，严格小于边缘概率乘积。

</details>

<details><summary>6 · 泊松参数为 2，恰好两次和零次的概率之比是多少？</summary>

比值为 $2^2/2!=2$，指数项抵消。

</details>

<details><summary>7 · 把先验改为 Beta(10,10)，看到三个甲一个乙后如何预测？</summary>

后验为 $\operatorname{Beta}(13,11)$，预测为 $13/24$，约 0.5417。

</details>

<details><summary>8 · 若每步把词元接回上下文，计数还能直接套二项分布吗？</summary>

需要检查条件概率。上下文改变可能同时破坏独立和固定概率两个假设。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/02-Common-Distributions/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/02-Common-Distributions/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/02-Common-Distributions/exercises.ipynb)。
- 回看 [几何级数](./series-and-sequences.md) · [softmax 的雅可比矩阵](./jacobian-and-hessian.md#products)。

下一节重新接上前缀，看看两个位置为什么会彼此影响。[6.3 联合分布 →](./joint-distributions.md)
