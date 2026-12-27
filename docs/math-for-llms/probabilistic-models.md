---
title: "14.3 · 概率模型"
description: "从联合概率推到后验，手算混合模型的责任度，区分边缘化、参数估计和隐状态推断。"
pageClass: math-book
outline: 2
---

# 14.3 · 概率模型

[全书目录](./index.md) · [上一节](./neural-networks.md) · [术语表](./glossary.md) · [下一节](./rnn-and-lstm.md)

::: tip 本章学习目标
从联合概率推到后验，手算混合模型的责任度，区分边缘化、参数估计和隐状态推断。

**前置：** [6.3 联合分布](./joint-distributions.md) · [7.4 贝叶斯推断](./bayesian-inference.md)。

**实践方式：** [probabilistic-models.ipynb](/math-for-llms/notebooks/probabilistic-models)（打开实验室可逐格运行） · <a href="/math-for-llms/code/probabilistic-models.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

检索器从两个文库抽取文档。文库 A 的文档有 80% 出现某个词，文库 B 只有 20%。现在看见这个词，却不知道文档来自哪一库。若 A 只提供十分之一的文档，押 A 合算吗？

## 1. 先画一张有一百个格子的表

记来源为隐变量 $Z$，命中为 $X=1$。按模型期望，一百次抽取中 A 提供十篇，其中八篇命中。B 提供九十篇，其中十八篇命中。看到命中之后，候选范围缩小到二十六篇，A 只占 $8/26$。

令 $\pi=P(Z=A)$。全概率公式先把两条互斥路径相加，贝叶斯公式再取其中一条的占比：

$$
P(X=1)=0.8\pi+0.2(1-\pi),\qquad
P(A\mid X=1)=\frac{0.8\pi}{0.8\pi+0.2(1-\pi)}.
$$

把后验改写成几率，先验几率乘以似然比 $0.8/0.2=4$。若要后验正好一半，先验几率必须为四分之一，对应先验概率 0.2。

[![先按颜色数来源，再只数深色的命中文档。后验的分母是 8 + 18 = 26，浅色未命中格不进入这次条件概率。](/math-for-llms/figures/probabilistic-models.svg)](/math-for-llms/figures/probabilistic-models.svg)

先按颜色数来源，再只数深色的命中文档。后验的分母是 8 + 18 = 26，浅色未命中格不进入这次条件概率。

## 动手实验 · 观测到一次命中后更新来源概率 {#lab}

两库命中率保持不变。先预测 A 的先验多大时两库打平，再看每行的证据概率。

<MathSteps lesson="probabilistic-models" title="观测到一次命中后更新来源概率">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/probabilistic-models.md)。</MathSteps>

<<< @/public/math-for-llms/code/probabilistic-models.py#model

下面是脚本的实际输出，前四列依次为来源先验、来源贡献、证据概率、来源后验。

```text
0.100  0.080  0.260  0.308
0.200  0.160  0.320  0.500
0.500  0.400  0.500  0.800
0.800  0.640  0.680  0.941
```

## 2. 同一张表可以提出三种问题

给定参数求命中率，是预测。给定命中求来源，是推断。观察许多次命中和未命中，用它们反推参数，是估计。若抽样独立、两库命中率已知，则总命中率 $q=0.2+0.6\pi$。在 $n$ 次抽取中有 $k$ 次命中，忽略与参数无关的常数，

$$
\ell(\pi)=k\log q+(n-k)\log(1-q).
$$

先求 $q$ 的极大似然解，再限制在可行区间 $[0.2,0.8]$。例如一百篇中三十二篇命中，得到 $\widehat\pi=(0.32-0.2)/0.6=0.2$。若两库的命中率也未知，只观察一个二元词频就无法唯一确定三个参数。

## 3. 缺失来源标签时怎样更新

期望最大化算法（EM）先用旧参数为每篇文档算一个属于 A 的软权重 $r_i$，再更新 $\pi'=\sum_i r_i/n$。未命中的文档也要参与。其责任度分子是 $0.2\pi$，分母是 $0.2\pi+0.8(1-\pi)$。

以上面的三十二篇命中为例，若初始先验为 0.5，命中的责任度为 0.8，未命中为 0.2。第一轮更新得到 $(32\times0.8+68\times0.2)/100=0.392$。精确 EM 每轮不会降低观测对数似然，复杂混合模型仍可能停在局部解。

## 4. 从一个词扩展到整段文本

朴素贝叶斯假定给定来源后各特征条件独立，于是对数后验分数可写成对数先验加各项对数似然。把同一词特征重复计入会重复使用证据。判别模型可以直接拟合 $P(Z\mid X)$，省去对整个文档分布的建模。

若来源随时间变化，用隐马尔可夫模型描述转移。前向量 $\alpha_t(j)=P(x_{1:t},Z_t=j)$ 满足

$$
\alpha_t(j)=P(x_t\mid j)\sum_i \alpha_{t-1}(i)P(j\mid i).
$$

求和保留所有历史路径的贡献。把求和换成最大值并记录前驱，可回溯最可能的整条路径。序列很长时可逐步缩放或在对数域计算。更复杂的隐变量图若无法精确求和，可用采样或变分分布近似，再用小规模可枚举实例检查偏差。

::: warning 常见误区
似然把观测固定后看参数如何变化，未必对参数积分为一。后验还需要明确的先验和归一化。
:::

## 本章结论

在 10% 的来源占比下，看到一次命中只把 A 的概率提高到约 30.8%。要解释一次预测，先写出所有可能路径，再决定哪些变量需要求和。

## 检查理解

<details><summary>1 · 完全没有命中时，A 的后验几率如何变？</summary>

一次未命中把先验几率乘以 0.2/0.8，即缩小到四分之一。

</details>

<details><summary>2 · 若两库命中率相同，观察一次有用吗？</summary>

只要观察事件概率非零，似然比为一，后验等于先验。

</details>

<details><summary>3 · 只统计命中文档的责任度来估计来源占比会怎样？</summary>

得到的是命中子集中的占比，遗漏大量未命中文档，会高估本例中 A 的总体占比。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/03-Probabilistic-Models/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/03-Probabilistic-Models/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/03-Probabilistic-Models/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/probabilistic-models.md) · [打开静态图](/math-for-llms/figures/probabilistic-models.svg)。

[下一节 · 14.4 RNN 与 LSTM →](./rnn-and-lstm.md)
