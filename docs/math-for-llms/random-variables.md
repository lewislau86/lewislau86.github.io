---
title: "6.1 · 随机变量入门"
description: "用四条生成路径推导条件概率与贝叶斯更新，把词元序列变成计数，读懂离散与连续分布的累计概率。"
pageClass: math-book
outline: 2
---

# 6.1 · 随机变量入门

[全书目录](./index.md) · [上一节](./automatic-differentiation.md) · [术语表](./glossary.md) · [下一节](./common-distributions.md)

::: tip 本章学习目标
能划清样本、事件和随机变量的边界，用条件概率更新判断，画出累计分布并从均匀数恢复抽样结果。

**前置：** [1.2 集合与逻辑](./sets-and-logic.md) · [4.3 积分](./integration.md)。

**实践方式：** [random-variables.ipynb](/math-for-llms/notebooks/random-variables)（打开实验室可逐格运行） · <a href="/math-for-llms/code/random-variables.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

给定一个前缀，模型只会续写甲、乙两个词元，每次恰好写两步。现在用纸挡住第一个位置，只让你看见末尾是甲。原先你认为开头是甲的概率为 60%，看过末尾后，你愿意把这个数字调高吗？

[第 5 章](./backpropagation.md)固定观察到的词元，研究如何通过梯度改变模型。现在先把模型固定下来，观察不同的生成结果。为方便手算，我们重新选一组有理数概率。想象袋中有 25 张等可能抽到的纸条，分别印着下面四种完整续写。

| 结果 | 甲甲 | 甲乙 | 乙甲 | 乙乙 |
| --- | --- | --- | --- | --- |
| 纸条数 | 12 | 3 | 3 | 7 |
| 概率 | $12/25$ | $3/25$ | $3/25$ | $7/25$ |

这张表直接规定了本章的玩具分布。纸条数用来表示精确权重。若换成从模型实际抽出的 25 条记录，频率还会带有抽样误差。

## 1. 先写清一次试验的结果 {#space}

一次试验抽一张纸条。只记录文字时，样本空间 $\Omega$ 有四个元素。事件（event）是其中的一组结果。记 $A$ 为首位甲，$B$ 为末位甲，那么 $A$ 包含甲甲、甲乙，$B$ 包含甲甲、乙甲。交集只有甲甲。

概率空间写成 $(\Omega,\mathcal F,P)$。这里 $\mathcal F$ 是所有子集组成的集合。一般要求它包含全集，对补集和可数并封闭，这样的事件族叫作 σ 代数。概率 $P$ 给事件赋数，满足三条公理。

1. 任一事件的概率非负。
2. 全集的概率为 1。
3. 可数个两两互斥的事件并在一起，概率等于各项概率之和。

把全集拆成 $A$ 与它的补集，得到 $P(A^c)=1-P(A)$。若 $C\subseteq A$，把 $A$ 拆成 $C$ 和剩余部分，就有 $P(C)\le P(A)$。计算 $P(A\cup B)$ 时，甲甲在两边各数了一遍，要扣除一次。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/random-variables.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/random-variables.py" download>下载完整脚本</a>后运行 `python random-variables.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/random-variables.py)。
:::

<<< @/public/math-for-llms/code/random-variables.py#space

```text
首位甲 3/5  末位甲 3/5  两位甲 12/25
```

所以至少出现一个甲的概率为 $3/5+3/5-12/25=18/25$。也可以直接排除乙乙，得到同一个答案。脚本使用标准库的 `Fraction` 保存分数，全程无需四舍五入。

## 2. 看见末位以后，分母换成了什么？ {#bayes}

揭开末尾后，能留在桌上的只有 15 张纸条，其中 12 张以甲开头。条件概率（conditional probability）就是把留下的概率质量重新归一化。

$$
P(A\mid B)=\frac{P(A\cap B)}{P(B)}
=\frac{12/25}{15/25}=\frac45.
$$

分母要为正。把等式移项，就有 $P(A\cap B)=P(B)P(A\mid B)$。交换观察顺序，再把两种写法相等，就得到贝叶斯公式。

$$
P(A\mid B)=\frac{P(B\mid A)P(A)}
{P(B\mid A)P(A)+P(B\mid A^c)P(A^c)}.
$$

分母展开用的是全概率公式。先假设第一位为甲或乙，再分别计算生成末位甲的概率，最后按首位的概率加权。

| 量 | 在纸条实验中的含义 | 数值 |
| --- | --- | --- |
| 先验 $P(A)$ | 揭开末位之前对开头的判断 | $3/5$ |
| 似然 $P(B\mid A)$ | 若开头是甲，看到末位甲有多容易 | $4/5$ |
| 另一种解释 $P(B\mid A^c)$ | 若开头是乙，看到末位甲有多容易 | $3/10$ |
| 证据 $P(B)$ | 末位甲的总概率 | $3/5$ |
| 后验 $P(A\mid B)$ | 看到末位后对开头的判断 | $4/5$ |

```text
至少一个甲 18/25  先验 3/5  后验 4/5
```

这里正向和反向的条件概率恰好相等，因为两个事件的边缘概率相等。若把甲乙的纸条从 3 张增到 8 张，反推仍然是 $12/15$，从开头预测末尾却变成了 $12/20$。

## 3. 哪些信息可以忽略？ {#independence}

当 $P(A\cap B)=P(A)P(B)$，称 $A,B$ 独立。若 $P(B)>0$，等价于 $P(A\mid B)=P(A)$。本例中 $12/25$ 大于 $9/25$，说明甲甲比独立假设预报的更常见。

独立还取决于给定了什么信息。想象先等概率选一台机器，第一台每次出甲的概率为 0.9，第二台为 0.1。选好后用同一台机器独立抽两次。已知机器时，两次结果条件独立。若机器编号被遮住，两次都是甲的概率为 $(0.9^2+0.1^2)/2=0.41$，大于边缘概率乘积 $0.5^2$。第一条结果能帮助你推断机器，从而改变对第二条结果的预测。

这也是整理语料时要留意文档来源的原因。多条记录共用一篇文档或一个采样条件，独立性需要单独论证。

## 4. 从四条路径到三个计数 {#cdf}

现在改一个问题，只想知道这两步一共出现了几次甲。定义随机变量（random variable）$K:\Omega\to\mathbb R$，把每条路径映射为其中甲的个数。为了能讨论概率，要求任意实数 $x$ 对应的事件 $\{\omega:K(\omega)\le x\}$ 都属于 $\mathcal F$，这就是这里需要的可测性。

甲乙、乙甲都映到 1，因而 $P(K=1)=6/25$。这张按值分组的表称为概率质量函数（PMF）。把所有不超过 $x$ 的质量加起来，就是累计分布函数（CDF）$F_K(x)=P(K\le x)$。

<<< @/public/math-for-llms/code/random-variables.py#count

```text
甲出现 0 次  概率 7/25  累计 7/25
甲出现 1 次  概率 6/25  累计 13/25
甲出现 2 次  概率 12/25  累计 1
```

![甲乙与乙甲汇到同一格，累计分布在计数 1 处跳过的高度等于两条路径的概率之和。](/math-for-llms/figures/random-variables.svg)

先看每一格的概率，再看右边的台阶。台阶在整数处升高，实心点表示恰好取到该整数时已经算入这一格。

<MathSteps lesson="random-variables" title="把阈值从计数左侧移到右侧">停在 0.5 和 1.5 两帧，看看累计概率何时增加、何时保持不动。</MathSteps>

所有 CDF 都单调不减、右连续，在负无穷和正无穷处的极限分别是 0 和 1。右连续可以从事件看出来，若 $x_n$ 从右边递减到 $x$，事件 $\{K\le x_n\}$ 逐次缩小，交集正是 $\{K\le x\}$。区间概率可用 $P(a<K\le b)=F_K(b)-F_K(a)$ 计算。遇到离散点时，开闭端点会改变结果。

## 5. 连续变量要读面积 {#density}

把整张纸条换成区间 $[0,1]$ 内的一个数 $Y$。假设区间内的 CDF 是 $F_Y(y)=y^2$，左边补零，右边补一。它在区间内部的概率密度（PDF）为 $f_Y(y)=2y$。例如 $f_Y(0.9)=1.8$，仍然满足归一化，

$$
P(0.8<Y\le0.9)=\int_{0.8}^{0.9}2y\,dy=0.17.
$$

单点概率为零，密度可以大于 1。若系统有一部分请求立即命中缓存，耗时恰为零，其余耗时服从连续分布，就会同时出现跳跃和连续上升的区间。直接读 CDF 仍然有效，只积分连续部分会漏掉缓存命中的概率。

## 6. 怎样把均匀数变回词元？ {#inverse}

让 $U$ 在 $(0,1)$ 上均匀分布，选择第一个累计概率达到 $U$ 的值。离散时相当于把单位区间依次切成长度为 $7/25,6/25,12/25$ 的三段。连续例子里取 $Y=\sqrt U$，因为 $P(\sqrt U\le y)=P(U\le y^2)=y^2$。

```text
等距点数 [7, 6, 12]
均匀数 0.81  连续分位数 0.90
```

最后一格取 25 个等宽小区间的中点做确定性检查。切点恰好落在网格边界上，所以计数精确吻合。真正随机抽 25 次不保证得到同样的次数。

**动手试一次。** 保持总数 25，把一张甲乙换成乙甲。先预测首位甲的概率和 $K$ 的分布哪一个会改变。重新运行全部单元，看看只存计数会丢掉什么信息。

::: warning 常见误区
- 四个结果的权重不同。用事件里的结果数除以总结果数，需要先确认基本结果等可能。
- 条件概率的分母来自已知事件。对零概率事件不能直接用上面的比值。
- 一次生成中的两个位置可能相关。把同一前缀重置两次再独立采样，定义了另一个试验。
:::

## 本章结论

先定义一次试验，再决定观察哪个量。条件概率会筛选结果并重新分配权重，随机变量会合并得到同一读数的路径。CDF 把这些权重累积起来，也给出了从均匀数生成样本的办法。

## 检查理解

<details><summary>1 · 为什么四条路径各占四分之一的算法不成立？</summary>

四种文字对应的纸条数分别为 12、3、3、7。等可能的是 25 张纸条。

</details>

<details><summary>2 · 已知至少有一个甲，两位都是甲的概率是多少？</summary>

保留 18 张纸条，12 张为甲甲，故概率是 $12/18=2/3$。

</details>

<details><summary>3 · 只知道两次甲概率都是 0.6，能推出甲甲为 0.36 吗？</summary>

还需要独立条件。本节的甲甲概率是 0.48。

</details>

<details><summary>4 · 把一张甲乙换成乙甲，会改变甲的总个数分布吗？</summary>

不会。两条路径的计数都是 1，首位甲的概率却会减少 $1/25$。

</details>

<details><summary>5 · 已知恰有一个甲，首位是甲的概率是多少？</summary>

在原表中甲乙与乙甲各有 3 张，因此条件概率为 $1/2$。

</details>

<details><summary>6 · 为什么累计分布在 1 和 1.5 处取值相同？</summary>

这个区间里没有新的计数值，两个阈值都只纳入 0 和 1。

</details>

<details><summary>7 · 连续例子里密度达到 1.8 为什么合理？</summary>

密度要乘区间宽度再积分才能得到概率。整个区间的面积为 1。

</details>

<details><summary>8 · 均匀数 0.5 在计数表中会选到哪个值？</summary>

它大于 $7/25$ 且不超过 $13/25$，对应 $K=1$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/01-Introduction-and-Random-Variables/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/01-Introduction-and-Random-Variables/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/01-Introduction-and-Random-Variables/exercises.ipynb)。
- 回看 [集合与逻辑](./sets-and-logic.md) · [函数与映射](./functions-and-mappings.md) · [积分](./integration.md)。

下一节把前缀重置四次，再问甲会出现几次。[6.2 常见分布 →](./common-distributions.md)
