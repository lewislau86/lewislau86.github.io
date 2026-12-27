---
title: "14.5 · Transformer 架构"
description: "沿一个解码器块追踪张量形状，手算掩码注意力，用未来值扰动检查因果性。"
pageClass: math-book
outline: 2
---

# 14.5 · Transformer 架构

[全书目录](./index.md) · [上一节](./rnn-and-lstm.md) · [术语表](./glossary.md) · [下一节](./reinforcement-learning.md)

::: tip 本章学习目标
沿一个解码器块追踪张量形状，手算掩码注意力，用未来值扰动检查因果性。

**前置：** [2.2 矩阵运算](./matrix-operations.md) · [14.4 RNN 与 LSTM](./rnn-and-lstm.md)。

**实践方式：** [transformer-architecture.ipynb](/math-for-llms/notebooks/transformer-architecture)（打开实验室可逐格运行） · <a href="/math-for-llms/code/transformer-architecture.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

把“门口停着一辆蓝色汽车”的最后两个字换成“单车”。模型读到“蓝色”为止，两个前缀完全相同。如果此处用于预测下一个词的分数已经不同，就要查一查训练时有没有提前看见答案。

## 1. 先只算一行

把批维暂时省略。输入 $X\in\mathbb R^{T\times d}$ 的每一行代表一个位置。一个头用三个投影得到查询 $Q=XW_Q$、键 $K=XW_K$ 和值 $V=XW_V$。查询与键的最后一维都是 $d_k$，值可以有自己的宽度 $d_v$。

$$
S=QK^\top/\sqrt{d_k}+M,\qquad H=\operatorname{softmax}_{\rm row}(S)V.
$$

$S$ 是 $T\times T$，输出 $H$ 是 $T\times d_v$。对自回归解码器，若 $j>i$ 就令 $M_{ij}=-\infty$，其余位置为零。每行只在可见位置上分配总量为一的权重。

若各分量独立、零均值且单位方差，点积中各乘积项互不相关，和的方差为 $d_k$。除以平方根使方差回到一附近，减少仅因维度增加而让 softmax 过度集中的风险。

## 2. 看得更多时，分母也会改变

固定 $q=(1,1)$，三个键依次为 $(0,0),(1,1),(2,2)$，对应的标量值是 2、4、10。只看前两个键时，缩放分数为 $0,\sqrt2$。减去最大值后，

$$
h=\frac{2e^{-\sqrt2}+4}{e^{-\sqrt2}+1}\approx3.609.
$$

第三个位置即使存放一百万，也不会进入这一行的分子或分母。若先对全部位置做 softmax，再把未来权重置零而不重新归一化，未来的键仍会通过分母影响现在。

## 动手实验 · 逐个放开可见的键 {#lab}

固定查询，只扩大可见前缀。脚本把第三个值改成 −1000，断言前两项的读出不变，并用全一值向量检查归一化。

<MathSteps lesson="transformer-architecture" title="逐个放开可见的键">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/transformer-architecture.md)。</MathSteps>

<<< @/public/math-for-llms/code/transformer-architecture.py#model

下面是脚本的实际输出，前四列依次为可见位置、当前分数、归一化分母、加权输出。

```text
1  0.000  1.000  2.000
2  1.414  1.243  3.609
3  2.828  1.302  8.517
```

## 3. 多个头如何回到同一个残差流

取模型宽度 512、8 个头，每头宽度 64。每个头读出 $T\times64$，沿特征轴拼接得到 $T\times512$，再经输出投影混合。以预归一化结构为例，

$$
Y=X+\operatorname{MHA}(\operatorname{LN}(X)),\qquad
Z=Y+\operatorname{FFN}(\operatorname{LN}(Y)).
$$

层归一化在一个位置的特征维上统计。前馈网络把每行从 512 维升到例如 2048 维，经非线性再投回 512 维。注意力在位置间传递内容，前馈层对每个位置分别使用同一套参数。两个加号都要求分支回到相同形状。

[![先沿蓝色残差流走，再读归一化后的绿色支路。每次相加前两路都回到 T × 512；注意力头拼接后还经过输出投影。](/math-for-llms/figures/transformer-architecture.svg)](/math-for-llms/figures/transformer-architecture.svg)

先沿蓝色残差流走，再读归一化后的绿色支路。每次相加前两路都回到 T × 512；注意力头拼接后还经过输出投影。

## 4. 位置从哪里来

全可见自注意力若没有任何位置信息，同时交换输入的两行，输出也只会交换对应两行。位置嵌入可以直接加到输入上，旋转位置编码则旋转查询和键，使点积依赖相对位移。因果掩码决定能读谁，位置编码帮助区分距离和次序。

编码器通常双向读取输入。编码器—解码器还用解码状态作查询、编码状态作键和值。仅解码器模型则把条件与待生成内容放到同一序列，用移位标签监督。训练前先把三个词元和它们的目标手写成两行，能抓出很多错一位的问题。

## 5. 训练和生成分别花在哪里

标准密集注意力的分数与加权求和量级为 $O(T^2d)$，投影为 $O(Td^2)$。显式保存每头的分数需要 $hT^2$ 个元素，分块计算可以减少中间存储。生成时缓存旧键和值，单个新查询仍需读历史。长度翻倍时，缓存元素大约翻倍，完整分数矩阵则变成四倍。进一步推导见 [15.3 注意力机制](./attention.md)。

::: warning 常见误区
每帧都复用同一个查询，方便单独观察掩码。完整网络每行有各自的查询。若一整行都被遮住，普通 softmax 无法给出有效分布。
:::

## 本章结论

同一查询看两个位置时输出约 3.609，开放第三个位置后约 8.517。要检查因果性，既要看权重，也要改动未来输入再比较前缀。

## 检查理解

<details><summary>1 · 为何展示的分母没有随可见位置数成比例增加？</summary>

每一步都减去该行新的最大值，分母使用的是平移后的指数。

</details>

<details><summary>2 · 把所有值都改成 7，输出是什么？</summary>

任一非空有效行的权重和为一，输出恒为 7。

</details>

<details><summary>3 · 8 个头的输出能直接相加代替拼接吗？</summary>

直接相加只剩 64 维，会丢失分头信息，也改变输出投影的形状。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/05-Transformer-Architecture/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/05-Transformer-Architecture/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/05-Transformer-Architecture/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/transformer-architecture.md) · [打开静态图](/math-for-llms/figures/transformer-architecture.svg)。

[下一节 · 14.6 强化学习 →](./reinforcement-learning.md)
