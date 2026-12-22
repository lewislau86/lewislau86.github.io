---
title: "6.3 · 联合分布"
description: "从两词元联合表恢复边缘概率、条件概率和自回归连乘，保持边缘不变来观察协方差，再检查独立性。"
pageClass: math-book
outline: 2
---

# 6.3 · 联合分布

[全书目录](./index.md) · [上一节](./common-distributions.md) · [术语表](./glossary.md) · [下一节](./expectation-and-moments.md)

::: tip 本章学习目标
能由条件概率构建联合表，按指定方向归一化，区分独立、不相关与条件独立，并用协方差矩阵描述联动。

**前置：** [6.1 随机变量入门](./random-variables.md) · [2.2 矩阵运算](./matrix-operations.md)。

**实践方式：** [joint-distributions.ipynb](/math-for-llms/notebooks/joint-distributions)（打开实验室可逐格运行） · <a href="/math-for-llms/code/joint-distributions.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

两台生成器都写两个词元。分别统计每一个位置，看到甲的概率都是 0.6。产品同学说第二台更爱重复。只看这两个 0.6，能判断他说得对吗？

第一台在每一步都重置到原来的前缀，独立抽样。第二台保留刚写出的词元，第一步抽到甲的概率仍是 0.6，第二步则按以下规则生成。

| 已经写出 | 下一步甲 | 下一步乙 |
| --- | --- | --- |
| 甲 | 0.8 | 0.2 |
| 乙 | 0.3 | 0.7 |

先别急着把表里的两个对角数相加。0.8 对应已经以甲开头的那组样本，0.7 对应另一组，两个分母不同。先把它们换成全部样本中的占比。

## 1. 每一格都从整批样本中取份额 {#joint}

记 $X,Y$ 为第一、第二个位置的词元。联合概率质量函数（joint PMF）给每一对可能取值分配一个数 $p_{ij}=P(X=i,Y=j)$。把第一步的概率乘到对应行上，

$$
p_{ij}=P(X=i)P(Y=j\mid X=i).
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/joint-distributions.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/joint-distributions.py" download>下载完整脚本</a>后运行 `python joint-distributions.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/joint-distributions.py)。
:::

<<< @/public/math-for-llms/code/joint-distributions.py#joint

```text
首位甲  0.48  0.12  行和 0.60
首位乙  0.12  0.28  行和 0.40
列和 0.60 0.40
```

这正是 [6.1 的纸条表](./random-variables.md#space)。逐格非负、全表和为 1。沿行求和得到第一位的边缘分布（marginal distribution），沿列求和得到第二位的边缘分布。现在可以把对角线两格相加，第二台的重复概率是 $0.48+0.28=0.76$。

![两台生成器的行和列分别相同，保留前一词元后两格对角概率更大，重复概率从 0.52 升到 0.76。](/math-for-llms/figures/joint-distributions.svg)

对照两张表的左上和右下两格。独立生成时，甲甲是 $0.6^2$，乙乙是 $0.4^2$。把两个非对角格各移走 0.12，分别补到对角格，行和、列和都没有动，重复率却提高了 24 个百分点。

## 2. 条件化要沿哪个方向除？ {#conditional}

给定首位，就把对应行除以行和。给定末位，就把对应列除以列和。例如只看末位为乙的列，首位为甲的条件概率为 $0.12/0.40=0.30$。

```text
已知末位甲  首位甲 0.80
已知末位乙  首位甲 0.30
```

这里反向恢复出的数与正向转移表中相应数字一致，原因是联合表碰巧对称。一般只要把第一步甲的概率改为 0.5，转移规则保持不动，甲甲就变成 0.4，乙甲为 0.15。此时看到末位甲，开头是甲的概率为 $0.4/0.55$，已经不同于 0.8。

### 若两个读数都连续

联合分布函数 $F(x,y)=P(X\le x,Y\le y)$ 记录左下区域的概率。若存在联合密度 $f(x,y)$，把离散的求和换成积分即可。举一个三角形例子，在 $0<y<x<1$ 上取常数密度 2，其他地方为零。

$$
f_X(x)=\int_0^x2\,dy=2x,\qquad
f_Y(y)=\int_y^1 2\,dx=2(1-y).
$$

上式分别适用于 $0<x<1$ 和 $0<y<1$。给定 $X=x$ 后，$Y$ 的条件密度为 $2/(2x)=1/x$，支持区间为 $(0,x)$。把联合密度除以边缘密度时，积分范围也要一起保留。这里使用的是密度比，连续变量恰好等于 $x$ 的单点概率为零。

## 3. 固定两个边缘，联合表还能动多少？ {#coupling}

令左上角甲甲的概率为 $t$。两边甲的概率都固定在 0.6，另外三格只能取下面的数。

$$
P_t=\begin{bmatrix}
t&0.6-t\\
0.6-t&t-0.2
\end{bmatrix}.
$$

四项都得非负，因此 $0.2\le t\le0.6$。这就把所有可能的联合表压缩成了一个滑动参数。重复率为 $2t-0.2$，可以在 0.2 和 1 之间变化。

<<< @/public/math-for-llms/code/joint-distributions.py#coupling

<MathSteps lesson="joint-distributions" title="锁住两个边缘分布，重新分配四格概率">每一帧先验算第一行和第一列，再找出独立生成的那一帧。</MathSteps>

把两个位置是否为甲记成指示变量 $U,V$。它们都以 0.6 的概率取 1，而且乘积 $UV$ 只在甲甲那格为 1。协方差（covariance）是同时偏离各自均值的平均乘积。

$$
\operatorname{Cov}(U,V)=E[(U-EU)(V-EV)]=t-0.36.
$$

两个指示变量的方差都是 $0.6\times0.4=0.24$，所以除以两者标准差之积 0.24，就得到相关系数。

```text
甲甲 0.20  协方差 -0.16  相关系数 -0.667
甲甲 0.30  协方差 -0.06  相关系数 -0.250
甲甲 0.36  协方差 0.00  相关系数 0.000
甲甲 0.48  协方差 0.12  相关系数 0.500
甲甲 0.60  协方差 0.24  相关系数 1.000
```

为什么最负只能到 $-2/3$？要让两个二元变量完全反着来，甲出现的概率之和必须为 1。现在和是 1.2，至少有 0.2 的质量得同时取甲。

## 4. 零相关、独立和两两独立 {#independent}

离散变量独立的充要条件是每一格都满足 $p_{ij}=P(X=i)P(Y=j)$。等价地，在每个正概率行内，第二位的条件分布都等于它的边缘分布。也可以对所有集合 $C,D$ 要求 $P(X\in C,Y\in D)=P(X\in C)P(Y\in D)$。

这里一对二元变量只有一个自由格，协方差为零就能确定整张独立表。一般变量不能照搬。令 $Z$ 等概率取 $-1,0,1$，令 $W=Z^2$。因为 $E[Z]=E[Z^3]=0$，协方差为零。一旦知道 $Z$，却完全知道了 $W$。

再取两个独立公平比特 $I,J$，让第三个比特 $R$ 为它们的异或。四个结果是 000、011、101、110。任意两个位置都能等可能地取四种组合，但知道前两个就确定了第三个。

```text
三者全零 0.250  边缘连乘 0.125
```

若只在已知某个标签 $C$ 时才有 $P(X,Y\mid C)=P(X\mid C)P(Y\mid C)$，就说给定 $C$ 后条件独立。把 $C$ 再求和消去时，混合权重可能让变量重新相关。[6.1 的两台机器](./random-variables.md#independence)就是这种情形。

## 5. 协方差矩阵里藏着哪两个方向？ {#covariance}

将 $Z=(U,V)^\top$ 排成列，$\mu=E[Z]$。第二台生成器的协方差矩阵为

$$
\Sigma=E[(Z-\mu)(Z-\mu)^\top]
=\begin{bmatrix}0.24&0.12\\0.12&0.24\end{bmatrix}.
$$

任取向量 $a$，$a^\top\Sigma a=\operatorname{Var}(a^\top Z)\ge0$，因此任何有有限二阶矩的随机向量，其协方差矩阵都半正定。代入 $a=(1,1)^\top$ 得到总计数的方差 0.72，代入 $(1,-1)^\top$ 得到两个位置之差的方差 0.24。把方向归一化后，分别对应特征值 0.36 和 0.12。

这就是 [PCA](./pca.md) 寻找最大投影方差时读到的信息。对仿射变换 $AZ+b$，均值变成 $A\mu+b$，协方差变成 $A\Sigma A^\top$。若向量服从联合高斯分布，均值和协方差就能确定分布，零协方差分量也会独立。仅知道各分量分别服从正态分布，仍需检查联合假设。

## 6. 把联合表延长成一段生成 {#chain}

三个位置有八条可能路径。反复使用条件概率定义，可以将任一正概率路径写成

$$
P(x_1,x_2,x_3)=P(x_1)P(x_2\mid x_1)P(x_3\mid x_1,x_2).
$$

这是概率链式法则，对任意长度都能继续展开。实验再增加一个假设，第三步只看第二步。于是甲乙甲的概率为 $0.6\times0.2\times0.3$。

```text
甲乙甲 0.036000  负对数 3.324236
```

算负对数时，连乘变成了三项之和。自回归语言模型也使用这种拆法，不过通常会让当前位置读取可用的整个历史。最后一步只看最近一个词元，是我们在 [6.7 马尔可夫链](./markov-chains.md) 中要研究的特殊限制。

**动手核对。** 在第四格把甲乙甲换成乙甲甲，同时更新对数检查中的三个因子。两条路径含有同样多的甲，试着先按条件表估计哪一条更常见。

::: warning 常见误区
- 联合表的总和是 1，条件转移表的每一行和是 1。不要混用两张表。
- 边缘分布相同只说明单个位置的统计量相同，序列中的重复模式可能不同。
- 概率链式法则不要求独立。把每个条件压缩到最后一个词元需要额外假设。
:::

## 本章结论

联合分布保留多个位置如何同时取值的信息。固定边缘仍可以改变重复率和相关性。对联合表按方向归一化得到条件概率，按时间顺序把条件概率连乘，又能恢复一整条生成路径的概率。

## 检查理解

<details><summary>1 · 甲甲的概率为什么是 0.48？</summary>

第一步为甲的概率是 0.6，接着仍是甲的条件概率为 0.8，两者相乘为 0.48。

</details>

<details><summary>2 · 已知首位是乙，末位为甲的概率怎么算？</summary>

取乙甲格除以乙行的行和，$0.12/0.40=0.30$。

</details>

<details><summary>3 · 若两个位置完全独立，重复概率是多少？</summary>

两条对角路径相加，$0.6^2+0.4^2=0.52$。

</details>

<details><summary>4 · 左上角的概率能否取 0.1？</summary>

不能。两边甲的概率固定为 0.6 时，右下角会变成 $0.1-0.2=-0.1$。

</details>

<details><summary>5 · 为什么差值的方差比总和的方差小？</summary>

协方差为正。在差值里要减去两倍协方差，在总和里要加上它。

</details>

<details><summary>6 · 异或例子中，给定前两位都是 1，第三位为 1 的概率多大？</summary>

为零。两个相同比特的异或为 0。

</details>

<details><summary>7 · 三角形密度例子中，给定第一个数为 0.8，第二个数小于 0.2 的概率是多少？</summary>

条件分布在 $(0,0.8)$ 上均匀，所求概率为 $0.2/0.8=1/4$。

</details>

<details><summary>8 · 乙甲甲的概率是多少？</summary>

按本节只看上一位的规则，$0.4\times0.3\times0.8=0.096$，比甲乙甲更常见。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/03-Joint-Distributions/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/03-Joint-Distributions/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/03-Joint-Distributions/exercises.ipynb)。
- 回看 [累计分布](./random-variables.md#cdf) · [主成分分析](./pca.md) · [求和与连乘记号](./sums-and-products.md)。

下一节先揭开第一个位置，看看对总计数的预测能改善多少。[6.4 期望与矩 →](./expectation-and-moments.md)
