---
title: "15.10 · 混合专家与路由"
description: "从路由分数计算专家负载，手算容量与溢出，分清总参数、激活参数和跨卡通信。"
pageClass: math-book
outline: 2
---

# 15.10 · 混合专家与路由

[全书目录](./index.md) · [上一节](./efficient-inference.md) · [术语表](./glossary.md) · [下一节](./quantization-and-distillation.md)

::: tip 本章学习目标
从路由分数计算专家负载，手算容量与溢出，分清总参数、激活参数和跨卡通信。

**前置：** [15.3 注意力机制](./attention.md) · [15.6 大规模训练](./training-at-scale.md)。

**实践方式：** [expert-routing.ipynb](/math-for-llms/notebooks/expert-routing)（打开实验室可逐格运行） · <a href="/math-for-llms/code/expert-routing.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

八个词元来到四个专家面前，每个专家能接两个。路由器把五个送到 0 号，两个送到 1 号，一个送到 2 号。3 号空着。若不许改派，八个名额里能用上几个？

## 1. 从一行分数到实际派单

给定隐藏列向量 $h\in\mathbb R^d$，路由矩阵 $W_r\in\mathbb R^{E\times d}$ 产生 $E$ 个分数。记 $p=\operatorname{softmax}(W_rh)$，取概率最大的 $k$ 个专家组成集合 $S$。一种常见实现会在入选集合上重新归一化：

$$
y=\sum_{e\in S}\frac{p_e}{\sum_{j\in S}p_j}F_e(h).
$$

若四个概率为 0.5、0.3、0.15、0.05，保留前两个后权重为 0.625 和 0.375。若只保留一个，再归一化后权重恒为一。有的实现保留原始门值，使输出幅度也依赖路由器。读模型时要核对具体约定，特别是路由器从哪里获得梯度。

## 2. 总量相等，局部容量却不够

在一个路由组中有 $T$ 个有效词元，每个选 $k$ 个专家，共有 $Tk$ 次分配。按容量因子 $c$ 给每个专家设置相同上限

$$
C=\left\lceil cTk/E\right\rceil,\qquad
O=\sum_e\max(n_e-C,0).
$$

$n_e$ 是截断前的分配数。本例 $k=1,c=1$，所以 $C=2$。四个专家分别接收 2、2、1、0，总共只执行五次。剩下的三个空位分散在别的专家，无法接走 0 号的溢出。

[![先看虚线左侧的接收名额，再看右侧橙色词元。专家 0 有三个溢出，而其他专家仍有三个空位；总容量相等并不保证局部可用。](/math-for-llms/figures/expert-routing.svg)](/math-for-llms/figures/expert-routing.svg)

先看虚线左侧的接收名额，再看右侧橙色词元。专家 0 有三个溢出，而其他专家仍有三个空位；总容量相等并不保证局部可用。

<MathLens lesson="expert-routing" figure="expert-routing" />

## 动手实验 · 给相同路由分配不同容量 {#lab}

固定八次路由，只提高专家容量。观察第一个零溢出点，再与脚本末尾的均衡分配对照。

<MathSteps lesson="expert-routing" title="给相同路由分配不同容量">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/expert-routing.md)。</MathSteps>

<<< @/public/math-for-llms/code/expert-routing.py#model

下面是脚本的实际输出，前四列依次为容量因子、每专家上限、接收数、溢出数。

```text
1  2  5  3
1.25  3  6  2
2  4  7  1
2.5  5  8  0
```

## 3. 提高上限要付多少钱

把因子改成 1.25，平均负载乘因子为 2.5，向上取整得到 3。若按容量填充全部专家缓冲区，就要准备 12 个槽位，其中只用到 6 个。若要完全接下原路由，容量至少为 5，四个专家需预留 20 个槽位。

也可以允许动态长度、改派到备选专家，或保留残差跳过本次专家计算。每种策略对质量和负载的影响不同。若每个词元选两个专家，一次分配失败不代表该词元失去全部专家输出。统计要明确分母是词元还是分配次数。

## 4. 如何让路由器看见拥堵

对 top-1 路由，记 $f_e$ 为分到专家 $e$ 的词元比例，$P_e$ 为所有词元给它的平均软概率。一类辅助项写成

$$
L_{\rm bal}=E\sum_e f_e P_e.
$$

均匀时该式为 1。若每个词元把概率和硬选择都集中到同一个专家，值为 $E$。硬计数在反传时通常当常量，梯度通过软概率流动。只看平均概率会遗漏并列分数被固定规则打破时的拥堵，因此还要记录每层的最大负载、空闲专家数和溢出比例。

## 5. 权重存储与单步计算

设每个专家有 $P$ 个参数，共享部分有 $S_0$ 个，暂忽略路由器。总参数为 $S_0+EP$，单个词元经过的参数约为 $S_0+kP$。专家增加而 $k$ 固定时，总存储上升，单词元的专家算术量可以基本不变。

若专家分布在不同卡上，还要先把隐藏向量发到目标卡，再把结果送回来。小批解码可能让每个专家只分到很少的行。此时路由、通信和最慢专家会影响延迟，需要把每卡完成时间和有效批量一起看。

::: warning 常见误区
本例使用固定 top-1 分配，不重路由，不训练门控网络。溢出只表示没进入该专家的分配，实际系统如何处理由实现决定。
:::

## 本章结论

容量约束逐个专家生效。总名额充足仍可能发生拥堵，判断执行代价要同时看路由分布、容量、填充和跨卡传输。

## 检查理解

<details><summary>1 · 因子为 2 时为什么仍有溢出？</summary>

每个专家最多接四次，0 号收到五次，仍多一次。

</details>

<details><summary>2 · 若路由变成每个专家各两个，最低整数容量是多少？</summary>

两个即可，八次分配全部执行。

</details>

<details><summary>3 · 总专家数翻倍，单词元计算量也会翻倍吗？</summary>

若专家大小和每次激活数量不变，专家部分的单词元乘加量基本不变，路由和通信开销仍可能变化。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/10-Mixture-of-Experts-and-Routing/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/10-Mixture-of-Experts-and-Routing/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/10-Mixture-of-Experts-and-Routing/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/expert-routing.md) · [打开静态图](/math-for-llms/figures/expert-routing.svg)。

[下一节 · 15.11 量化与蒸馏 →](./quantization-and-distillation.md)
