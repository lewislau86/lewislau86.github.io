---
title: "15.2 · 嵌入空间"
description: "从嵌入查表推导点积、余弦和距离的关系，解释训练目标与索引度量为何需要匹配。"
pageClass: math-book
outline: 2
---

# 15.2 · 嵌入空间

[全书目录](./index.md) · [上一节](./tokenization.md) · [术语表](./glossary.md) · [下一节](./attention.md)

::: tip 本章学习目标
从嵌入查表推导点积、余弦和距离的关系，解释训练目标与索引度量为何需要匹配。

**前置：** [2.1 向量与空间](./vectors.md) · [15.1 分词原理](./tokenization.md)。

**实践方式：** [embedding-space.ipynb](/math-for-llms/notebooks/embedding-space)（打开实验室可逐格运行） · <a href="/math-for-llms/code/embedding-space.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

查询向量为 $q=(1,0)$。有两个候选，A 是 $(1,0)$，B 是 $(3,4)$。按点积选 B，按夹角却选 A。两个检索器用的是同一批向量，分歧从哪里来？

## 1. 查表就是挑出一行

设嵌入矩阵 $E\in\mathbb R^{V\times d}$。词元 $i$ 的独热列向量为 $e_i$，则 $e_i^\top E=E_{i,:}$。训练时不必真的构造长度为 $V$ 的独热向量。批大小为 $B$、每条长度为 $T$，查表后形状从 $B\times T$ 变为 $B\times T\times d$。

若同一个词元在三个位置出现，查表这条路径对同一行的梯度是三个位置贡献之和。静态表给出相同的初值，经过上下文层后，“苹果发布新品”和“苹果切成片”的同一词元可以得到不同向量。句子检索还要决定取哪个位置或怎样池化，无效填充不能参与均值的分母。

## 2. 一个分数同时看了长度和方向

$$
q^\top v=\|q\|_2\|v\|_2\cos\theta,\qquad
\|q-v\|_2^2=\|q\|_2^2+\|v\|_2^2-2q^\top v.
$$

B 的长度是 5，点积为 3，余弦为 0.6。把它缩成 $0.2B$，点积变为 0.6，余弦仍是 0.6。若改用 $sB$ 与 A 比点积，临界点由 $3s=1$ 给出。仅缩放查询的正倍数则会等比例改变所有点积，不会改变次序。

[![两支绿色向量方向相同，因此余弦相同。放大后水平投影变长，点积增加；橙色虚线表示的欧氏距离也随之改变。](/math-for-llms/figures/embedding-space.svg)](/math-for-llms/figures/embedding-space.svg)

两支绿色向量方向相同，因此余弦相同。放大后水平投影变长，点积增加；橙色虚线表示的欧氏距离也随之改变。

## 动手实验 · 方向相同的向量放大后会怎样 {#lab}

固定查询和 B 的方向，只改变 B 的长度。对照 A 的点积 1，找出发生名次交换的两帧。

<MathSteps lesson="embedding-space" title="方向相同的向量放大后会怎样">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/embedding-space.md)。</MathSteps>

<<< @/public/math-for-llms/code/embedding-space.py#model

下面是脚本的实际输出，前四列依次为放大倍数、点积、余弦、欧氏距离。

```text
0.2  0.60  0.60  0.894
0.5  1.50  0.60  2.062
1  3.00  0.60  4.472
2  6.00  0.60  9.434
```

## 3. 何时能互换检索索引

将查询和每个候选都归一到单位球面，距离平方化为 $2-2\cos\theta$。此时最大内积、最大余弦和最小欧氏距离给出相同的精确排序。近似搜索仍可能因候选生成和索引参数而返回不同结果。零向量没有方向，脚本明确拒绝把它归一化。

只归一化查询会留下候选长度。若训练有意把置信信息放在范数里，归一化也会删掉这个信号。决定前应把高范数和低范数候选分开，查看它们在标注查询上的命中情况。

## 4. 正例为什么要和别人一起训练

设一个查询有一个正确段落 $v_+$ 和一组候选 $v_j$，相似度为 $s_j$。温度 $\tau>0$ 的对比损失为

$$
L=-s_+/\tau+\log\sum_j\exp(s_j/\tau).
$$

它对正例分数的导数为 $(p_+-1)/\tau$，对其他分数为 $p_j/\tau$。分数高的错误段落收到更大的下调压力。若同一答案有两个有效版本却只标了一个，另一个会被当作难负例，梯度反而拉开了应当相近的内容。

## 5. 从词表到注意力

若输出投影与输入嵌入共享权重，隐藏列向量 $h$ 的词表分数可写成 $Eh$。只存一张表节约 $Vd$ 个参数，但输出端也会向它回传梯度。注意力另有查询和键投影，比较的是经过学习变换的表示。原始嵌入空间里最相似的词，不一定在某个头里得到最高权重。

诊断时先固定同一个模型版本、池化方式和归一化方式，查看向量范数分布、随机对的余弦以及近邻中的重复项。再带着这三个检查点去看 [检索与 RAG](./retrieval-and-rag.md)。

::: warning 常见误区
余弦对正倍缩放不变。乘负数会反向，乘零会让角度失去定义。
:::

## 本章结论

点积会保留候选长度的影响。索引、训练和查询预处理采用一致的度量，才容易解释排名变化。

## 检查理解

<details><summary>1 · 把 B 乘以 −1，余弦是多少？</summary>

方向反转，余弦变为 −0.6。

</details>

<details><summary>2 · 两个单位向量的余弦为 0.6，距离是多少？</summary>

距离平方为 0.8，距离约为 0.8944。

</details>

<details><summary>3 · 两个候选分数都为 3，其中一个是正例，损失多大？</summary>

概率各为一半，使用自然对数时损失为 ln 2，与温度无关。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/02-Embedding-Space-Math/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/02-Embedding-Space-Math/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/02-Embedding-Space-Math/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/embedding-space.md) · [打开静态图](/math-for-llms/figures/embedding-space.svg)。

[下一节 · 15.3 注意力机制的数学原理 →](./attention.md)
