---
title: "1.2 · 集合与逻辑"
description: "把两条短句拼成一行，分别用集合运算、布尔逻辑和量词写出隔离文档的因果掩码。"
pageClass: math-book
outline: 2
---

# 1.2 · 集合与逻辑

[全书目录](./index.md) · [上一节](./number-systems.md) · [术语表](./glossary.md) · [下一节](./functions-and-mappings.md)

::: tip 本章学习目标
能区分词元与位置；能把两条可见性规则写成集合的交集；能用量词检查空行和跨文档泄漏。

**前置：** 会比较整数大小即可。上一节讨论了[数值怎么存](./number-systems.md)，这次先决定哪些位置可以参与计算。

**实践方式：** [sets-and-logic.ipynb](/math-for-llms/notebooks/sets-and-logic)（预览代码和输出） · <a href="/math-for-llms/code/sets-and-logic.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="1" />

训练时，把「我 爱 猫」和「我 爱 狗」拼进一行。第 4 个位置又是「我」。模型在这里预测下一个词时，应该能读到第 3 个位置的「猫」吗？

如果两句话来自各自独立的文档，我们希望答案是「不能」。可第 3 个位置明明在第 4 个之前。**只挡住未来，并不能隔开文档。** 我们来为这六个位置写一份可以逐格检查的规则。

## 1. 先选对集合里的元素

集合（set）只记「有哪些不同的东西」。用 $A$、$B$ 表示两句各自出现过的词元：

$$
A=\{\text{我},\text{爱},\text{猫}\},\qquad
B=\{\text{我},\text{爱},\text{狗}\}.
$$

写 $\text{猫}\in A$ 是说「猫」是元素。写 $\{\text{猫}\}\subseteq A$ 则是说单元素集合是子集。空集 $\varnothing$ 是任何集合的子集；它本身没有元素，和装着一个空集的 $\{\varnothing\}$ 不同。

| 要问的问题 | 运算 | 这两句的答案 |
| --- | --- | --- |
| 哪些词至少出现过一次？ | 并集 $A\cup B$ | 我、爱、猫、狗 |
| 哪些词两边都有？ | 交集 $A\cap B$ | 我、爱 |
| 哪些只在甲里？ | 差集 $A\setminus B$ | 猫 |
| 哪些恰好出现于一边？ | 对称差 $A\triangle B$ | 猫、狗 |

集合的大小叫基数（cardinality）。两句各有 3 个不同词元，共有的 2 个各被数了两次。容斥原理把重复部分减掉一次：

$$
|A\cup B|=|A|+|B|-|A\cap B|=3+3-2=4.
$$

但注意力要处理 **6 个位置**。用多重集（multiset）可以记住「我」出现了两次，仍然不知道哪一次排在「猫」后面。我们保留有序序列，并把掩码的全集换成位置集合 $U=\{1,2,3,4,5,6\}$。

## 2. 第四行究竟允许哪些键？ {#mask}

查询（query）是正在找信息的位置 $i$，键（key）是它考虑读取的位置 $j$。记 $d(i)$ 为位置 $i$ 所属的文档。分别列出满足每条规则的键：

$$
C_i=\{j\in U:j\le i\},\qquad
D_i=\{j\in U:d(j)=d(i)\}.
$$

第 4 行的因果条件允许 $C_4=\{1,2,3,4\}$；同文档条件允许 $D_4=\{4,5,6\}$。两条都满足，得到 $M_4=C_4\cap D_4=\{4\}$。如果误用了并集，这一行就能读完整个序列。

![两个三角形分别覆盖甲乙文档，第四行只有第四列可读。](/math-for-llms/figures/sets-and-logic.svg)

沿第 4 行从左向右读。左边三个灰格来自文档边界，右边两个灰格来自时间边界。再沿第 4 列向下读：文档乙的三个位置都能读到它。横读和竖读问的是两个方向的问题。

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/sets-and-logic.py" download>完整实验脚本</a>。下载后运行 `python sets-and-logic.py`，或在 [Notebook](./notebooks/sets-and-logic.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/sets-and-logic.py#mask

脚本从 1 给位置编号，所以查 Python 列表要减 1。`visible` 存的是有序对 $(i,j)$，换成 $(j,i)$ 往往得到不同答案。

<MathSteps lesson="sets-and-logic" title="移动查询，观察两条规则在哪些键上相交">从第 3 行走到第 4 行，留意哪些键突然消失了。</MathSteps>

## 3. 由一个位置扩展到关系

笛卡尔积（Cartesian product）$U\times U$ 枚举所有查询和键的有序配对，一共 $6^2=36$ 个。二元关系（relation）就是其中一个子集。图里有色的部分是

$$
M=\{(i,j)\in U\times U:j\in M_i\}.
$$

如果把每一行都当作任意子集，单行的候选方案构成幂集 $\mathcal P(U)$。每个键都有选或不选两种可能，所以有 $2^6=64$ 种方案。规则从这些方案中为每个查询挑出一行。

把关系的性质逐条放回图里看：

- **自反**：每个位置都能读自己，对角线全亮。
- **反对称**：若 $i$ 读得到 $j$ 且 $j$ 读得到 $i$，就有 $j\le i\le j$，只能是同一个位置。
- **传递**：若 $i$ 能读 $j$，$j$ 能读 $k$，那么三者同文档且 $k\le j\le i$，所以 $i$ 能读 $k$。

满足这三条的关系叫偏序（partial order）。跨文档的两个位置彼此不可比，所以这里不是全序。只保留「同文档」条件则得到另一种关系：它自反、对称、传递，叫等价关系（equivalence relation）。两个等价类正好就是甲、乙两组位置。

## 4. 从集合运算变成真假判断

令命题 $P$ 表示「键不晚于查询」，$Q$ 表示「两者在同一文档」。命题逻辑把每个格子变成一次布尔计算。这里约定 1 表示允许，0 表示拒绝。

| $P$ | $Q$ | $P\land Q$（且） | $P\lor Q$（或） | $P\Rightarrow Q$（蕴含） |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 0 | 1 |
| 0 | 1 | 0 | 1 | 1 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 1 | 1 | 1 | 1 |

「只要 $P$ 就有 $Q$」只排除了 $P$ 真而 $Q$ 假这一行。它等价于 $\neg P\lor Q$，用它做掩码会把未来的键放进来。真正要写的是第三列。

有些实现存的是「禁止」而非「允许」。把整个条件取反，用德摩根律（De Morgan's laws）：

$$
\neg(P\land Q)\iff (\neg P)\lor(\neg Q).
$$

对应的集合式是 $U\setminus M_i=(U\setminus C_i)\cup(U\setminus D_i)$。未来位置、其他文档的位置，碰到任意一条就拒绝。这里的补集要相对于同一个全集 $U$ 取。

## 5. 用量词写测试 {#quantifiers}

「每行至少有一个可见键」和「有一个键对所有行都可见」，听起来接近。试着在上图里分别找到证据。

$$
\begin{aligned}
&\forall i\in U,\ \exists j\in U:\ (i,j)\in M,\\
&\exists j\in U,\ \forall i\in U:\ (i,j)\in M.
\end{aligned}
$$

第一句允许 $j$ 随 $i$ 变化，选择 $j=i$ 就够了。第二句先选定一列，再要求整列有色。第 1 行只接受键 1，第 4 行只接受键 4，没有这样的列。

<<< @/public/math-for-llms/code/sets-and-logic.py#quantifiers

```text
每行有键 True 有公共键 False
```

要找第一句的反例，否定号每跨过一个量词，就把「所有」和「存在」互换一次：

$$
\exists i\in U,\ \forall j\in U:\ (i,j)\notin M.
$$

这就是一整行都被挡住。把 $j\le i$ 改成 $j<i$ 试试。甲和乙的开头都会出现空行。普通 softmax 在空集上没有可归一化的正分母，必须明确跳过这类查询或另定规则。

## 6. 加一道窗口限制

假定只保留包括当前位置在内的最近两个位置。再交一个集合 $W_i=\{j\in U:0\le i-j<2\}$ 即可。原来每篇有 $1+2+3=6$ 个配对，现在只剩 $1+2+2=5$ 个。

代价变小了，关系也变了。第 3 个位置能读 2，2 能读 1，但 3 不能直接读 1。**单层可见范围与多层能传递的信息范围不同。** 把两层的可达路径接起来，正是关系复合：存在中间位置 $j$ 使两段都成立。

::: warning 常见误区
- 集合去重时会丢掉次数和顺序。用词元 ID 代替位置做掩码，会把两次「我」合成一次。
- 判断泄漏要检查每个被允许的配对。只看每行非空，甚至全放行的错误掩码也能过关。
- 这里写的是允许集合。把它交给具体接口前，要确认布尔真值代表保留还是屏蔽。
:::

## 本章结论

先指定全集，再逐条写允许条件，最后把量词翻成测试。第 4 行只有自己可读，同时验证了两件事：它没有越过文档边界，也没有偷看未来。

## 检查理解

<details><summary>1 · 词表大小为 4，为什么掩码有 36 个格子？</summary>

有序对的两端各从 6 个位置选择，得到 $6\times6$ 个候选。即便词元相同，位置依旧不同。

</details>

<details><summary>2 · 把交集误写成并集，六行一共多放行多少格？</summary>

因果关系有 21 格，同文档关系有 18 格，交集有 12 格。并集有 $21+18-12=27$ 格，比正确结果多 15 格。

</details>

<details><summary>3 · 同文档关系为什么不是反对称的？</summary>

位置 1 和 2 同在甲，两个方向都成立，但它们不相等。反对称只允许相同元素同时满足两个方向。

</details>

<details><summary>4 · 如何否定“每个文档都存在一个空行”？</summary>

存在一个文档，其中每一行都至少有一个可见键。注意先保留文档范围，再逐层交换量词。

</details>

<details><summary>5 · 给每行都加上同一个全局键，哪条量词结论会改变？</summary>

若全局键也在键的量词范围内，第二句会从假变真。若直接用甲里的位置 1 充当这个键，乙就会读到甲，原来的隔离要求被破坏。

</details>

<details><summary>6 · 删去对角线就能解决预测时偷看答案的问题吗？</summary>

还要看标签怎么对齐。用当前位置的输入预测下一个词时，读取自身是合理的。删去对角线会让每篇开头无键可读，也无法替代文档隔离。

</details>

<details><summary>7 · 两个位置的窗口叠两层，第三个位置能接收第一个位置的信息吗？</summary>

存在路径 3 → 2 → 1，所以结构上允许。是否真的传递、传递多少，还取决于计算出的权重和值。

</details>

<details><summary>8 · 有限词表能拼出多少条任意有限长度的序列？</summary>

若词表含 $v\ge1$ 个词元，固定长度 $n$ 时有 $v^n$ 条。把长度从 0 起逐层列出，每层有限，所有有限序列构成可数无穷集。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/02-Sets-and-Logic/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/02-Sets-and-Logic/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/02-Sets-and-Logic/exercises.ipynb)。
- 对照实验：[注意力中的可见位置](./attention.md) · [TinyLLM · 自注意力](/tinyllm/self-attention)。

一个查询能对应多个键。若要求每个输入恰好对应一个输出，关系就有了新的名字。下一节：[1.3 函数与映射 →](./functions-and-mappings.md)
