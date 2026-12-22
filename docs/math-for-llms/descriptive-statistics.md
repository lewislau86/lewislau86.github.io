---
title: "7.1 · 描述统计"
description: "同一批首词元延迟，两种 p95 为什么相差三十多毫秒？从经验分布、稳健统计量和秩相关看清小样本。"
pageClass: math-book
outline: 2
---

# 7.1 · 描述统计

[全书目录](./index.md) · [上一节](./markov-chains.md) · [术语表](./glossary.md) · [下一节](./estimation-theory.md)

::: tip 本章学习目标
能根据问题选择中心与离散程度的度量，说明分位数算法和方差分母，用三种相关系数检查一条慢请求的影响。

**前置：** [6.1 随机变量入门](./random-variables.md) · [6.4 期望与矩](./expectation-and-moments.md)。

**实践方式：** [descriptive-statistics.ipynb](/math-for-llms/notebooks/descriptive-statistics)（打开实验室可逐格运行） · <a href="/math-for-llms/code/descriptive-statistics.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

两位同事给同一批请求做了延迟报表。一位说 p95 是 120 毫秒，另一位说是 88.05 毫秒。你查了原始记录，里面根本没有 88.05。谁算错了？

先把测量对象说清楚。这里的首词元延迟从发出请求算到收到第一个词元为止。十条合成记录来自十次请求，输入长度依次从 100 增至 1 000 个词元，每次增加 100。每个长度只有一次观测。这组数专门用来观察一个长尾读数会怎样改变结论。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/descriptive-statistics.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/descriptive-statistics.py" download>下载完整脚本</a>后运行 `python descriptive-statistics.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/descriptive-statistics.py)。
:::

<<< @/public/math-for-llms/code/descriptive-statistics.py#sample

```text
排序 41 42 43 44 45 46 47 48 49 120
9 条  均值 45.00  中位数 45.00
10 条  均值 52.50  中位数 45.50
```

[第 6 章](./random-variables.md)先给出概率规则，再问哪些观测常见。现在我们只拿到了观测。描述统计（descriptive statistics）的第一步，是把这十个数说准确。至于下一批请求是否也服从相同规律，还需要额外假设。

## 1. 典型的一次与全部的总量 {#center}

把九次请求的延迟相加，得到 $9\times45=405$ 毫秒。第十次再加 120，总和为 525。要用一个数乘以请求数还原这批延迟的总和，应该用样本均值 $\bar x=\sum_i x_i/n$。请求可能并发，因此这个和不代表整批的墙钟耗时。

换一个任务。用户想知道把所有请求从快到慢排队，排在正中间的是多少。十个数的中间两项是 45 和 46，常用的样本中位数（median）取它们的平均 45.5。这个数对最后一条究竟慢到什么程度不太敏感。

为什么两个问题对应两种统计量？试着用同一个常数 $c$ 代替所有记录。平方误差有一个很有用的分解，

$$
\sum_i(x_i-c)^2
=\sum_i(x_i-\bar x)^2+n(c-\bar x)^2.
$$

把 $x_i-c$ 拆成相对均值的偏差与均值到 $c$ 的距离，交叉项求和为零。右侧在 $c=\bar x$ 处最小。若改用绝对误差，向右挪一小步，左边每个点使代价增加一步，右边每个点使代价减少一步。左右各半时就达到最小。这里从 45 到 46 的任意值都能最小化绝对误差。

还有一种常用的中心是众数（mode），即出现次数最多的值。这十个数各出现一次，众数无法帮忙选出一个代表。若先分桶，最常见的桶还会随分桶边界移动。

## 2. 从阶梯上读出 p95 {#quantiles}

把每条记录看成质量为 $1/n$ 的点。在任意阈值 $t$ 处，落在它左侧或恰好等于它的比例构成经验累积分布函数（ECDF）。

$$
\widehat F_n(t)=\frac1n\sum_{i=1}^n\mathbf1\{x_i\le t\}.
$$

它直接回答一个服务问题，首词元在 50 毫秒内返回的请求占多少？这批里有九条，所以答案为 90%。阈值提高到 100 毫秒时比例仍然一样。把问题反过来，至少覆盖 95% 的请求，最小的阈值是多少？

![九条请求集中在 41 至 49 毫秒，经验分布一直等到 120 毫秒才跨过 95%。](/math-for-llms/figures/descriptive-statistics.svg)

从纵轴的 95% 水平线往右找，第一次碰到阶梯上升的地方是 120。再沿着 90% 的平台往左看，平台从 49 开始。平台的长度正是两种分位数算法分歧的来源。

把排序后第 $j$ 小的值记作 $x_{(j)}$，下标从 1 开始。下面两种约定都很常见。

- 经验分布的广义逆取第一个满足 $\widehat F_n(t)\ge q$ 的值，即 $x_{(\lceil nq\rceil)}$，其中 $0<q\le1$。
- 线性插值把最小值放在比例 0，最大值放在比例 1。用从零开始的位置 $r=(n-1)q$，按小数部分混合左右两个值。

<<< @/public/math-for-llms/code/descriptive-statistics.py#quantile

```text
p25  经验 43  插值 43.25
p50  经验 45  插值 45.50
p75  经验 48  插值 47.75
p90  经验 49  插值 56.10
p95  经验 120  插值 88.05
```

代入 $q=0.95$，零起点位置是 $8.55$，左右为第九和第十个数。于是 $49+0.55(120-49)=88.05$。两位同事各自算对了所选定义。若报表承诺「至少 95% 的这批请求不超过该值」，88.05 只覆盖九条，这个承诺就不成立。

十条记录只给出十个相同大小的概率台阶。采用经验分位数时，p95 和 p99 都等于最大值。要分辨尾部形状，需要更多落到尾部的观测，保留更多小数位没有帮助。

## 3. 除以十还是除以九？ {#variance}

如果把这十条看作完整清单，直接计算清单的平均平方偏差。若把它们假设成从某个总体独立同分布抽到的样本，想估计未知的总体方差，常用贝塞尔校正（Bessel's correction）。

$$
v_n=\frac1n\sum_i(x_i-\bar x)^2,\qquad
s^2=\frac1{n-1}\sum_i(x_i-\bar x)^2.
$$

为什么要减一？假设总体均值为 $\mu$、有限方差为 $\sigma^2$，把第一节的分解用于 $c=\mu$，再取期望。左边期望是 $n\sigma^2$，右边最后一项的期望为 $n\operatorname{Var}(\bar X)=\sigma^2$。因此围绕样本均值的平方和期望是 $(n-1)\sigma^2$。

这个证明还解释了适用范围。若连续窗口高度相关，均值的方差不再简单等于 $\sigma^2/n$。本例又有意改变了输入长度，不能凭一个分母就把它变成同一负载的独立重复实验。标准差取方差的平方根，恢复毫秒单位，开方后也不会自动保留无偏性。

## 4. 三种办法辨认慢请求 {#robust}

用经验分位数时，五数概括依次是最小值、下四分位数、中位位置的经验分位数、上四分位数和最大值，即 $(41,43,45,48,120)$。四分位距 $\mathrm{IQR}=48-43=5$。按 Tukey 规则，超出 $[Q_1-1.5\,\mathrm{IQR},Q_3+1.5\,\mathrm{IQR}]$ 的点单独标记。画箱线图时，上须止于围栏内最大的实际读数 49。

若取通常的中位数 45.5，再对到它的绝对距离取中位数，得到绝对中位差（MAD）。它保留原始单位，在关注中心附近的波动时很好用。第三种方法用样本标准差把每个点转成标准分 $z_i=(x_i-\bar x)/s$。

```text
总体口径方差 512.250  校正方差 569.167
上围栏 55.5  MAD 2.5  样本标准分 2.829
```

为什么肉眼很显眼的点连三个标准差都不到？它自己抬高了均值和标准差。更强的结论是，对这十条非恒定数据，用同一批的校正标准差计算时，任何一点的绝对标准分都不可能达到 3。

令某一点相对均值的偏差为 $d$，其余偏差的和为 $-d$。由柯西–施瓦茨不等式，其余平方和至少为 $d^2/(n-1)$。代入标准差的定义，得到 $\lvert z_i\rvert\le(n-1)/\sqrt n$。当 $n=10$，上限约为 2.846。

<MathSteps lesson="descriptive-statistics" title="只让最后一次请求变慢">先看均值何时超过 50，再看中位数和两端各删一个点的截尾均值。</MathSteps>

把末次延迟推到任意大，均值也能变得任意大。中位数要替换大约一半的记录才会这样失控。这种抵抗极端污染的能力可以用崩溃点（breakdown point）描述。慢请求也可能是真实拥塞的证据，稳健汇总与保留尾部报警可以同时做。

## 5. 增长趋势有多强？ {#correlation}

回到原始请求顺序，把输入长度记作 $x$、首词元延迟记作 $y$。皮尔逊相关系数（Pearson correlation）是两列中心化向量的夹角余弦。分子是中心化乘积之和，分母是两列中心化向量的长度之积。

$$
r=\frac{\sum_i(x_i-\bar x)(y_i-\bar y)}
{\sqrt{\sum_i(x_i-\bar x)^2\sum_i(y_i-\bar y)^2}}.
$$

如果只关心顺序，把每列替换成秩之后再算 Pearson，得到 Spearman 系数。还可以找出每一对请求，统计长度更大时延迟是否也更大。没有并列时，Kendall 的 $\tau$ 就是同序对数减逆序对数，再除以总对数。

```text
Pearson 0.6068  Spearman 0.9636  Kendall 0.8667
```

十条记录共有 45 对，只有三对逆序，所以 Kendall 系数为 $(42-3)/45$。末次延迟从 120 变成 200 不会影响秩，却会旋转中心化后的向量。若出现并列，通常需要平均秩和处理并列的 Kendall 版本。

把多列中心化数据排成矩阵 $Z$，样本协方差矩阵就是 $S=Z^\top Z/(n-1)$。对任意方向 $u$，$u^\top Su=\lVert Zu\rVert^2/(n-1)\ge0$。这也解释了 [PCA](./pca.md) 为什么会把协方差的特征值读作各个方向上的方差。

**动手试一次。** 在第一格把最后一个数从 120 改成 200，运行全部。先预测不变的两个相关系数，再核对 p95、上围栏和样本标准分各变了多少。保留请求与长度的配对关系，只给延迟单独排序会制造虚假的完美秩相关。

::: warning 常见误区
- 报告分位数时写清样本数、算法和单位。若只记录成功返回的请求，还要另报超时数量。
- 标记异常值只是排查的开始。直接删除慢请求，会改变要回答的问题。
- 训练集和验证集需要标准化时，只从训练集估计中心与尺度，再应用到验证集。
:::

## 本章结论

同一张延迟清单可以回答总量、典型水平、尾部覆盖与排序关系四类问题。先选问题，再选统计量，并把统计量的算法写清楚。若要用这批数据推断生成它的未知参数，就得进一步研究重新抽样后答案会怎样变。

## 检查理解

<details><summary>1 · 为什么平均延迟乘请求数不一定是整批耗时？</summary>

这个乘积还原的是各次延迟之和。并发请求的等待时间可能重叠。

</details>

<details><summary>2 · 把末次从 120 改成 200，均值会增加多少？</summary>

总和增加 80，除以十条记录，均值增加 8 毫秒。

</details>

<details><summary>3 · 经验 p50 和通常的样本中位数为何不同？</summary>

经验广义逆在累计比例首次达到一半时取第 5 项，通常的偶数样本中位数取第 5 和第 6 项的平均。

</details>

<details><summary>4 · 阈值 88.05 在这批记录里覆盖了几条？</summary>

覆盖九条，即 90%。插值得到的分位数未必满足经验覆盖比例。

</details>

<details><summary>5 · 十条记录的上须画在 55.5 还是 49？</summary>

55.5 是上围栏，围栏内最大的读数是 49，按本文规则上须画到 49。

</details>

<details><summary>6 · 除以 n−1 为什么还要求抽样条件？</summary>

推导利用了 $\operatorname{Var}(\bar X)=\sigma^2/n$。相关观测会额外带来协方差项。

</details>

<details><summary>7 · 为何三倍样本标准差规则没有标出 120？</summary>

用同一批十条数据估计均值与校正标准差后，绝对标准分上界为 $9/\sqrt{10}<3$。

</details>

<details><summary>8 · 相关很高能否推出长度增加导致延迟上升？</summary>

无法单靠这批记录区分长度、采样顺序和负载变化。要讨论因果影响，需进一步控制测量条件。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/01-Descriptive-Statistics/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/01-Descriptive-Statistics/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/07-Statistics/01-Descriptive-Statistics/exercises.ipynb)。
- 回看 [期望与矩](./expectation-and-moments.md) · [主成分分析](./pca.md) · [向量与空间](./vectors.md)。

下一节把生成器的概率藏起来，只给出二十次抽样的结果。[7.2 估计理论 →](./estimation-theory.md)
