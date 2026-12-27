---
title: "1.5 · 爱因斯坦求和约定与指标记号"
description: "从一个点积推导 ia,ja→ij，辨认保留轴与收缩轴，再展开多头注意力和矩阵乘法的反向传播。"
pageClass: math-book
outline: 2
---

# 1.5 · 爱因斯坦求和约定与指标记号

[全书目录](./index.md) · [上一节](./sums-and-products.md) · [术语表](./glossary.md) · [下一节](./proof-techniques.md)

::: tip 本章学习目标
能从输出指标读出形状；能把显式 einsum 记号还原成求和与循环；能解释注意力的两次收缩为什么消去不同的轴。

**前置：** 先读 [1.4 求和与连乘记号](./sums-and-products.md)。把矩阵看成按行、列排好的数表就能开始。

**实践方式：** [index-notation.ipynb](/math-for-llms/notebooks/index-notation)（预览代码和输出） · <a href="/math-for-llms/code/index-notation.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="1" />

两条查询去查四个键。每条查询和每个键都用三个数描述。现在请画出分数表的外框：是两行三列、三行四列，还是两行四列？

每个查询和每个键配成一对，得到一个分数。要保留的是「哪条查询」和「哪个键」，三个特征只负责算出那个数。于是表有两行四列。**先说清输出的一格代表什么，再写乘法。**

## 1. 只算第 2 行第 3 列 {#dot}

把查询按行排成 $Q$，键按行排成 $K$。特意让三个维度大小互不相同，这样转错一次，形状往往就能报警。

$$
Q=\begin{bmatrix}1&2&0\\2&-1&3\end{bmatrix},
\quad
K=\begin{bmatrix}1&0&1\\0&2&1\\3&2&1\\-1&1&0\end{bmatrix}.
$$

用 $i$ 编号查询，用 $j$ 编号键，用 $a$ 编号特征。先固定 $i=2,j=3$，读出两行。从左到右只改变 $a$：

$$
S_{23}=\sum_{a=1}^3 Q_{2a}K_{3a}
=2\cdot3+(-1)\cdot2+3\cdot1=7.
$$

![第二条查询与第三个键按列相乘得到 6、负 2、3，累加得到分数 7。](/math-for-llms/figures/index-notation.svg)

从上往下读同一列，是一次乘法。沿着最后一行从左往右读，是一次加总。三列变成一个数，消失的是特征轴。

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/index-notation.py" download>完整实验脚本</a>。下载后运行 `python index-notation.py`，或在 [Notebook](./notebooks/index-notation.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/index-notation.py#dot

<MathSteps lesson="index-notation" title="一个点积要走过几个特征？">单步走到第二项。负的乘积会把部分和从 6 拉回 4。</MathSteps>

## 2. 哪些下标可以省去求和号？

将刚才的 $2,3$ 换成可变下标，就得到整张表的计算规则：

$$
S_{ij}=\sum_{a=1}^{3}Q_{ia}K_{ja}.
$$

$i,j$ 是自由指标（free indices），给定它们即可指定输出的一格。$a$ 是哑指标（dummy index），只在求和内部有效。把右边两个 $a$ 一起改成 $k$，结果不变；只改一处就破坏了配对。

在本节采用的欧氏数组简写里，一个乘积项中出现两次、且要被求和的指标可以隐去求和号，写作 $S_{ij}=Q_{ia}K_{ja}$。这是爱因斯坦求和约定（Einstein summation convention）的一种常用写法。严格的张量记法还区分上下指标；这里用的都是普通数组，且在有歧义时显式写出求和范围。

把 $K$ 转置，原来第 $j$ 行的第 $a$ 个数就位于第 $a$ 行第 $j$ 列。因此 $K_{ja}=(K^\top)_{aj}$，上式也就是 $S=QK^\top$。转置的目的，是让两个特征下标相遇。

<<< @/public/math-for-llms/code/index-notation.py#contract

```text
分数 [[1, 4, 7, 1], [5, 1, 7, -3]]
```

另一种等价算法是先固定一个特征 $a$，生成一张 $2\times4$ 的乘积表，再把三张表相加。Notebook 用两种循环顺序核对了整数结果。

## 3. 把公式翻成显式 einsum {#einsum}

`ia,ja->ij` 是描述数组计算的一串标签。逗号分开输入，箭头右侧列出输出轴及其顺序。本节所有表达式都写出箭头。先匹配同名轴，再把没有出现在输出里的轴加掉。

| 显式记号 | 按下标展开 | 输出的含义 |
| --- | --- | --- |
| `a,a->` | $\sum_a x_a y_a$ | 点积，一个数 |
| `i,j->ij` | $x_i y_j$ | 外积，保留所有配对 |
| `ij,j->i` | $\sum_j W_{ij}x_j$ | 一行一个数 |
| `ia,aj->ij` | $\sum_a X_{ia}W_{aj}$ | 矩阵乘法 |
| `ij->ji` | $Y_{ji}=X_{ij}$ | 转置，不求和 |
| `ij,ij->ij` | $X_{ij}Y_{ij}$，逐格相乘 | 仍是一张表 |
| `ij,ij->` | $\sum_i\sum_j X_{ij}Y_{ij}$ | 整张表的内积 |

**经典省略约定和程序里的显式输出规则要分开读。** 在 `ij,ij->ij` 中，输入标签虽然重复，箭头却要求保留两条轴。写成数学式时应注明「逐格」或「不求和」，不能机械地把每一对重复指标都消掉。

同一个输入里标签重复还有一层意思：先沿对角线选取元素。对一个 $3\times3$ 方阵按行填入 1 到 9，`ii->i` 得到 $[1,5,9]$；`ii->` 再求和，得到迹（trace）15。

### 一个只负责筛选的矩阵

定义克罗内克 δ（Kronecker delta）：$i=j$ 时 $\delta_{ij}=1$，否则为 0。于是

$$
\sum_j\delta_{ij}x_j=x_i,\qquad
\sum_{i,j}\delta_{ij}X_{ij}=\sum_i X_{ii}.
$$

前式说明单位矩阵如何原样传递分量，后式说明为什么取迹只读对角线。独热词元向量乘嵌入表也在做类似的事：只有对应行的权重是 1。

## 4. 注意力需要两次不同的收缩

求和消去一条或多条轴，叫收缩（contraction）。分数表还不是注意力的输出。先把每行分数除以 $\sqrt{3}$，再在同一个查询对应的四个键之间归一化。为了让所有配对都参与，这里做的是**无掩码交叉注意力**。

$$
A_{ij}=\frac{\exp(S_{ij}/\sqrt{3})}
{\sum_{k=1}^4\exp(S_{ik}/\sqrt{3})}.
$$

分母里为什么用 $k$？因为分子里的 $j$ 已经指定了当前这格要算哪个键，而分母还要独立地扫过所有键。固定 $i$，四个权重之和为 1。

每个键再配一个值向量。令 $V$ 的四行依次是 $(1,0),(0,1),(2,1),(1,-1)$。现在要给每条查询返回两个分量，输出指标是 $i,v$：

$$
Y_{iv}=\sum_{j=1}^4 A_{ij}V_{jv}.
$$

<<< @/public/math-for-llms/code/index-notation.py#values

```text
输出 [1.66403, 0.92424]
输出 [1.71779, 0.76187]
```

第一条输出的第一个分量是 $A_{11}+2A_{13}+A_{14}$。第二个分量则是 $A_{12}+A_{13}-A_{14}$。同一行权重用两遍，每次沿键的位置求和。

| 阶段 | 记号 | 保留 | 消去 |
| --- | --- | --- | --- |
| 比较查询和键 | `ia,ja->ij` | 查询、键 | 特征 $a$ |
| 沿键做 softmax | 每行独立归一化 | 查询、键 | 输出形状不变 |
| 按权重读值 | `ij,jv->iv` | 查询、值分量 | 键 $j$ |

### 把批和头加回来

用 $b$ 表示样本，$h$ 表示头。在标准多头注意力中，同一个样本、同一个头内部做上面的两步。写成显式标签：

- `bhia,bhja->bhij`：查询和键共享 $b,h,a$，只有 $a$ 被求和。
- `bhij,bhjv->bhiv`：权重和值共享 $b,h,j$，只有 $j$ 被求和。

这里省略了两步之间的缩放、掩码与 softmax。若把第一式的输出写成 `ij`，就会连样本和头一起加掉。用单样本、单头测试时，这种错误容易被忽略。

[![每排高亮左矩阵的一行和右矩阵的一列。沿相同颜色相乘求和得到高亮输出格；上下两次收缩消去的轴分别是 d 和 j。](/math-for-llms/figures/index-notation-intuition.svg)](/math-for-llms/figures/index-notation-intuition.svg)

每排高亮左矩阵的一行和右矩阵的一列。沿相同颜色相乘求和得到高亮输出格；上下两次收缩消去的轴分别是 d 和 j。

## 5. 同步换行，输出为什么不变？

把第 1 个键和第 3 个键交换。分数表的对应列也会交换，分母不变，权重随之交换。若让对应的值向量一起搬家，结果只是把同一批乘积换了个顺序。对置换 $\pi$，

$$
\sum_j A_{i,\pi(j)}V_{\pi(j),v}
=\sum_k A_{ik}V_{kv}.
$$

Notebook 还做了一个对照，只换键，值留在原地：

```text
同步交换 [1.66403, 0.92424]
只换键 [0.88252, 0.14273]
```

这说明求和对配对顺序不敏感，却非常在意**谁和谁配对**。本例的查询保持不动，也没有位置相关掩码。若某些位置原本被禁止，还得一起处理掩码对应列，不能直接推断任意重排文本也不影响模型。

## 6. 扩展：反向传播也能按下标读

设 $Y_{ij}=\sum_a X_{ia}W_{aj}$，损失 $L$ 对 $Y$ 每格的导数已知，记为 $G_{ij}$。暂时把导数看成「这格变一点，损失会跟着变多少」。要找某个 $W_{ak}$ 的影响，先圈出所有用到它的位置。

只有第 $k$ 列的输出会使用这个权重。第 $i$ 行里，它前面的系数是 $X_{ia}$。各行贡献相加：

$$
\frac{\partial L}{\partial W_{ak}}
=\sum_i X_{ia}G_{ik}.
$$

结果保留 $a,k$，恰好与被求导的权重形状一致。换到输入一侧，则要累加所有用到 $X_{ia}$ 的输出列，得到 $\partial L/\partial X_{ia}=\sum_j G_{ij}W_{aj}$。这是用自由指标检查梯度形状的一种办法。

::: warning 常见误区
- 标签代表轴的含义。查询数与键数碰巧一样时，`ij` 和 `ji` 仍然可能表示不同的格子。
- 一格注意力分数是点积；一行权重还需要缩放和归一化。两次收缩中间隔着非线性，不能直接把它们当作三个矩阵任意加括号。
- 本节用标准库循环实现显式记号的含义，未比较框架内核的性能。
:::

## 本章结论

写出输出指标，圈出要加掉的指标，再挑一格手算。分数表留下两个位置，输出表留下查询位置和值分量。凭这条线索，即使同时加上批和头，也能把一长串字母拆回熟悉的两次求和。

## 检查理解

<details><summary>1 · 不看输出表，手算第 2 个查询与第 4 个键的分数。</summary>

两行为 $(2,-1,3)$ 和 $(-1,1,0)$，点积是 $-2-1+0=-3$。这还是未缩放的分数。

</details>

<details><summary>2 · 把 ia,ja→ij 改成 ia,ja→ji，数值和形状怎样变？</summary>

每对行的点积不变，放置顺序改变。结果从 $2\times4$ 变为 $4\times2$，即原分数表的转置。

</details>

<details><summary>3 · 为什么本例不能直接做 QK？</summary>

$Q$ 是 $2\times3$，$K$ 是 $4\times3$。直接相乘的内部维度 3 和 4 不一致。把键转置后，同一个特征轴才对齐。

</details>

<details><summary>4 · 一批 2 个样本，每个 3 个头，查询长 5、键长 7、头维 4。分数有多少个？</summary>

输出保留 $b,h,i,j$，所以有 $2\times3\times5\times7=210$ 个标量。头维 4 参与每个点积，不是输出轴。

</details>

<details><summary>5 · 如果把值向量从两维换成五维，分数表会变吗？</summary>

固定查询和键，分数仍是 $2\times4$。读值后的输出改成 $2\times5$。

</details>

<details><summary>6 · 三个纯矩阵连乘时，收缩顺序会改变多少工作量？</summary>

取形状 $10\times100$、$100\times5$、$5\times50$。先乘左两项需 $10\cdot100\cdot5+10\cdot5\cdot50=7500$ 次标量乘法；先乘右两项需 $100\cdot5\cdot50+10\cdot100\cdot50=75000$ 次。这里只数朴素乘法。

</details>

<details><summary>7 · 把同一查询行的所有分数加 10，哪条轴上的归一化能消掉它？</summary>

沿键轴 $j$。固定 $i$ 后，分子和分母都乘同一个正因子。若换成沿查询轴归一化，其他行未必同时平移。

</details>

<details><summary>8 · 为什么权重梯度会对样本求和？</summary>

同一个权重参与了每个样本的计算。把 $i$ 扩成 $(b,i)$，每个样本、位置都贡献一项。如果损失定义成均值，相应系数已经包含在上游梯度中。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/05-Einstein-Summation-and-Index-Notation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/05-Einstein-Summation-and-Index-Notation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/05-Einstein-Summation-and-Index-Notation/exercises.ipynb)。
- 沿两次收缩往下读：[15.3 注意力机制的数学原理](./attention.md) · [TinyLLM · 自注意力](/tinyllm/self-attention)。

如果不保留整张分数表，而是读一个键就更新一次，怎样证明最后的输出相同？下一节：[1.6 证明方法 →](./proof-techniques.md)
