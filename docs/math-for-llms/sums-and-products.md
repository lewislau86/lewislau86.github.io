---
title: "1.4 · 求和与连乘记号"
description: "用四个词元手算联合概率与困惑度，理解换序求和、下溢，以及按句平均和按词元平均的区别。"
pageClass: math-book
outline: 2
---

# 1.4 · 求和与连乘记号

[全书目录](./index.md) · [上一节](./functions-and-mappings.md) · [术语表](./glossary.md) · [下一节](./index-notation.md)

::: tip 本章学习目标
能把 Σ、Π 展开为有限项；能沿行、列两种顺序数出相同的因果配对；能从条件概率计算平均损失和困惑度。

**前置：** 读过 [1.1 数系与数值表示](./number-systems.md) 中的下溢现象，知道对数是指数运算的逆运算。

**实践方式：** [sums-and-products.ipynb](/math-for-llms/notebooks/sums-and-products)（预览代码和输出） · <a href="/math-for-llms/code/sums-and-products.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="1" />

模型读一段话，连续四步给真实词元的概率分别是 $1/2$、$1/4$、$1/2$、$1/8$。把这四个数加起来得到 $11/8$，已经超过 1。是不是模型错了？

四个数来自四次预测，每次都看到了不同长度的前缀。它们并非同一个问题下的四个候选项。要求四步沿着给定路径依次发生的概率，要沿路径相乘；要统计模型为这条路径付出了多少预测代价，就把每步的代价相加。

## 1. 同一组下标，两种累积方式

把第 $t$ 步给真实词元的条件概率记作 $p_t=P(x_t\mid x_1,\ldots,x_{t-1})$。第一步没有已读词元；若有固定提示词，则所有概率都再以它为条件。概率链式法则给出

$$
P(x_1,\ldots,x_T)=\prod_{t=1}^{T}p_t.
$$

前两步就是 $P(x_1)P(x_2\mid x_1)=P(x_1,x_2)$。再把这个共同前缀当成整体，乘上第三步的条件概率，以此类推。这里用的是条件概率，**不需要假设各位置独立**。

连乘号 $\prod$ 和求和号 $\sum$ 都给出一个遍历范围。下面两行分别从 1 和 0 起步：

$$
\begin{aligned}
P_4&=\prod_{t=1}^4 p_t
=\tfrac12\cdot\tfrac14\cdot\tfrac12\cdot\tfrac18=\tfrac1{128},\\
L_4&=\sum_{t=1}^4(-\log_2 p_t)
=1+2+1+3=7.
\end{aligned}
$$

为什么空积是 1、空和是 0？因为接上第一项后应该原样得到它：$P_0p_1=p_1$，$L_0+\ell_1=\ell_1$。它们是各自运算的单位元。同理，阶乘 $n!=\prod_{i=1}^n i$ 在 $n=0$ 时自然得到 1。

![前缀概率从 1 逐步降为 1/128，累计信息量从 0 增长到 7 比特。](/math-for-llms/figures/sums-and-products.svg)

选中间任意一列，把上排概率写成 2 的幂。第 3 步的 $1/16=2^{-4}$，正好对应下排的 4 比特。横着看是递推，竖着看是换算。

## 2. 把循环写回数学式 {#prefix}

令 $\ell_t=-\log_2 p_t$。正数乘积取对数等于各项对数的和，于是

$$
P_t=P_{t-1}p_t,\quad
L_t=L_{t-1}+\ell_t=-\log_2 P_t.
$$

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/sums-and-products.py" download>完整实验脚本</a>。下载后运行 `python sums-and-products.py`，或在 [Notebook](./notebooks/sums-and-products.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/sums-and-products.py#prefix

<MathSteps lesson="sums-and-products" title="读入下一个词元，哪两个量在同步变化？">退回空前缀，再走到第 4 步。注意累计代价和平均代价不一定同向变化。</MathSteps>

Python 的 `range(T)` 走过 $0,\ldots,T-1$，数学式用 $1,\ldots,T$。把求和变量换成 $k=t-1$，上下限与被加项要一起变：

$$
\sum_{t=1}^T\ell_t=\sum_{k=0}^{T-1}\ell_{k+1}.
$$

看清下标还能发现一类消去。把 $\ell_t$ 换回 $L_t-L_{t-1}$，中间项逐对抵消，剩 $L_T-L_0$。这种写法叫望远镜求和（telescoping sum）。例如只想知道最后两步新增的代价，直接取 $L_4-L_2=4$ 即可。

## 3. 平均损失怎么变成困惑度？ {#ppl}

每个位置都有整张词表上的预测分布 $q_{tc}$。用独热标签 $y_{tc}$ 表示真实词元：真实类别处为 1，其余为 0。以 2 为底，平均交叉熵（cross-entropy）写成

$$
\begin{aligned}
H_2&=-\frac1T\sum_{t=1}^T\sum_{c\in V}y_{tc}\log_2 q_{tc}\\
&=-\frac1T\sum_{t=1}^T\log_2 p_t.
\end{aligned}
$$

内层沿类别求和，只选中一个词元；外层沿位置求和，才把四步合并。若标签是软分布，就必须保留内层的其他非零贡献。这里假设模型给每类正概率。

困惑度（perplexity，PPL）把每个词元的平均代价换回一个等效的选择数：

$$
\mathrm{PPL}=2^{H_2}
=\left(\prod_{t=1}^T\frac1{p_t}\right)^{1/T}.
$$

如果每步都在 $k$ 个候选中均匀猜，且真实词元就在其中，那么 $p_t=1/k$，困惑度正好是 $k$。本例不均匀，结果是倒数的**几何平均**，可以不是整数。

<<< @/public/math-for-llms/code/sums-and-products.py#ppl

```text
平均 1.7500 比特，1.2130 奈特，困惑度 3.3636
```

用自然对数时，平均代价单位是奈特（nat），最后用 $\exp$ 还原。比较两个模型时，分词方式、评估文本、计入哪些位置都要一致；一个词元代表的文本长度变了，直接比较每词元困惑度就会失去共同单位。

## 4. 先加再除，还是先除再加？

把代价 $[1,2,1,3]$ 切成前 3 项和最后 1 项。只变分组，保留先前计算的条件概率。两组均值是 $4/3$ 和 $3$。现在有两个合理的问题：

| 从哪里等概率抽样？ | 算式 | 比特 |
| --- | --- | --- |
| 先等概率抽组，再在组内抽位置 | $(4/3+3)/2$ | 2.1667 |
| 在全部位置中等概率抽一个 | $(4+3)/(3+1)$ | 1.7500 |

<<< @/public/math-for-llms/code/sums-and-products.py#batch

第一种做法让最后一个位置独占一半权重，第二种只给它四分之一。想从各组平均值恢复全体词元的平均值，要乘回每组的有效长度 $n_b$：

$$
H=\frac{\sum_b n_b H_b}{\sum_b n_b}.
$$

这也是处理补齐位置的办法：只把有效词元的损失放进分子，分母统计同一批有效词元。整批都被忽略时，分母为零，需要跳过或单独处理。空和有定义，空平均没有。

## 5. 换个方向，数一遍注意力

回到[可见关系](./sets-and-logic.md#mask)。一篇长度 $T$ 的文档，查询 $i$ 可以看到 $j=1,\ldots,i$。如果想统计所有允许配对，可以逐行加，也可以逐列加：

$$
\sum_{i=1}^{T}\sum_{j=1}^{i}1
=\sum_{j=1}^{T}\sum_{i=j}^{T}1
=\frac{T(T+1)}{2}.
$$

换序时先选一个固定的键 $j$。它从查询 $j$ 开始一直被读到 $T$，所以内层下限变成 $j$。把行计数 $1,\ldots,T$ 和列计数 $T,\ldots,1$ 对齐，每对之和都是 $T+1$，加完再除以 2 就得到闭式。

```text
按行 [1, 2, 3, 4] 按列 [4, 3, 2, 1] 合计 10
```

这数的是可见配对，不等于某个程序实际做的乘法次数。若先算完整方阵再屏蔽，仍会算出上三角的分数。

### 有限和能换序，无穷和要看条件

另一种常见的累积来自对过去的量按比例衰减。设 $S_n=1+r+\cdots+r^{n-1}$，把 $rS_n$ 从 $S_n$ 中减去，得到 $(1-r)S_n=1-r^n$。当 $r\ne1$ 时，

$$
S_n=\frac{1-r^n}{1-r}.
$$

若 $r=1$，直接数项得 $n$。只有 $|r|<1$ 时才可以让 $n$ 趋向无穷并丢掉 $r^n$。上面的三角形是有限和；对无穷级数，绝对收敛是可以任意重排的一个充分条件。即便是有限和，在浮点计算里换序也可能改变舍入误差。

## 6. 一条概率下溢的路径

把例子拉长，每步真实词元的概率都取 $1/2$。数学上的联合概率永远为正。用常见的二进制双精度 `float` 逐次相乘，脚本依次打印长度、直接连乘的值、累计比特和困惑度：

```text
1074 5e-324 1074 2.0
1075 0.0 1075 2.0
2000 0.0 2000 2.0
```

$2^{-1074}$ 是这种格式中最小的正次正规数。再除以 2 落在中点，就近取偶舍到 0。先乘完再取对数已经晚了；逐项先取负对数，每次只加 1，最终仍然得到正确的平均代价。

::: warning 常见误区
- $\sum_t a_tb_t$ 通常不等于 $(\sum_t a_t)(\sum_t b_t)$，后者多出了下标不同的交叉项。
- 模型确实给真实事件零概率时，负对数代价为正无穷。这和正数在计算中下溢成零是两种问题。
- 对数能把乘法变加法，却不能把和的对数拆成各项对数之和。
:::

## 本章结论

同一条路径既能用概率连乘记录，也能用信息量累加记录。看到多重求和，先圈出遍历范围，再问哪些项被计入、每项权重是多少。最后才决定要不要除以一个计数。

## 检查理解

<details><summary>1 · 三步概率为 1/2、1/2、1/4，联合概率和困惑度是多少？</summary>

联合概率为 $1/16$，总计 4 比特。每步 $4/3$ 比特，困惑度为 $2^{4/3}\approx2.52$。

</details>

<details><summary>2 · 删掉最后一步，前缀概率和累计损失各如何改变？</summary>

从四步退到三步，概率由 $1/128$ 升到 $1/16$，累计代价由 7 降到 4 比特。平均代价由 $7/4$ 降到 $4/3$。

</details>

<details><summary>3 · 长度为 T 的严格下三角有多少个配对？</summary>

从含对角线的三角形减去 $T$ 个对角元，得到 $T(T-1)/2$。第一行的内层求和为空，贡献为 0。

</details>

<details><summary>4 · 每项加同一个常数 c，总和增加多少？</summary>

若有 $T$ 项，线性性给出 $\sum_t(a_t+c)=\sum_t a_t+Tc$。平均值只增加 $c$。

</details>

<details><summary>5 · 把 3 个有效位置和 1 个填充位置放在一起，为什么只把填充损失置零还不够？</summary>

如果仍除以 4，得到的值只有有效词元均值的四分之三。分子和分母必须使用同一掩码。

</details>

<details><summary>6 · 反复乘 0.5 时，为什么概率为零而困惑度仍是 2？</summary>

有限精度下直接连乘会下溢。逐项计算时，每个词元的代价一直是 1 比特；平均后以 2 为底还原得到 2。

</details>

<details><summary>7 · 按组和按词元平均什么时候一定相同？</summary>

所有非空组等长时，对每组均值赋同一权重恰好等价于对每个词元赋同一权重。即使不等长，若各组均值相同也会一致。

</details>

<details><summary>8 · 权重依次为 1、1/2、1/4……，前五项之和离极限还差多少？</summary>

极限为 2。前五项和为 $2(1-2^{-5})=31/16$，尾部还剩 $1/16$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/04-Summation-and-Product-Notation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/04-Summation-and-Product-Notation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/04-Summation-and-Product-Notation/exercises.ipynb)。
- 回看：[浮点写回与舍入](./number-systems.md#rounding) · [可见位置的交集](./sets-and-logic.md#mask)。

当求和号多到挡住主线时，可以把收缩的维度直接写在下标里。下一节：[1.5 爱因斯坦求和约定与指标记号 →](./index-notation.md)
