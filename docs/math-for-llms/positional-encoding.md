---
title: "15.4 · 位置编码"
description: "用二维旋转证明 RoPE 的相对位置性质，比较绝对位置、相对偏置和长度外推。"
pageClass: math-book
outline: 2
---

# 15.4 · 位置编码

[全书目录](./index.md) · [上一节](./attention.md) · [术语表](./glossary.md) · [下一节](./language-model-probability.md)

::: tip 本章学习目标
用二维旋转证明 RoPE 的相对位置性质，比较绝对位置、相对偏置和长度外推。

**前置：** [3.5 正交与标准正交](./orthogonality.md) · [15.3 注意力机制](./attention.md)。

**实践方式：** [positional-encoding.ipynb](/math-for-llms/notebooks/positional-encoding)（打开实验室可逐格运行） · <a href="/math-for-llms/code/positional-encoding.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

把“红灯亮了”从短句开头移到长句末尾。假设我们能固定某个注意力头投影出的查询和键，只改变这两个向量的位置编号。哪一部分计算能保证它们之间的分数不变？

## 1. 先让向量带上地址

绝对位置编码给第 $i$ 行输入加上 $p_i$。可学习的位置表允许每个位置单独调整，超出表长时必须规定新位置如何处理。正弦方案把第 $r$ 对通道设为 $\sin(i\omega_r)$ 和 $\cos(i\omega_r)$，常用 $\omega_r=10000^{-2r/d}$。

同频率的两对位置向量点积为 $\cos((i-j)\omega_r)$，来自余弦差角公式。但若直接相加，$(x_i+p_i)^\top(x_j+p_j)$ 还包含两个内容与位置的交叉项。不能据此断言整个注意力分数只依赖间距。

## 2. 把旋转放在查询与键上

在二维平面上，用角度 $m\omega$ 旋转向量：

$$
R_m=\begin{bmatrix}
\cos(m\omega)&-\sin(m\omega)\\
\sin(m\omega)&\cos(m\omega)
\end{bmatrix}.
$$

旋转不改变长度，转置等于逆。对位置 $i$ 的查询和位置 $j$ 的键，

$$
(R_iq)^\top(R_jk)=q^\top R_i^\top R_jk=q^\top R_{j-i}k.
$$

同时把两个位置加上五，右边的下标没有变化。若 $q=k=(1,0)$，每步转 30 度，位置 3 与 1 相差 60 度，点积为 0.5。位置 8 与 6 也应得到 0.5。

[![左右两组位置同时增加 5，查询和键都旋转 150°。两箭头间的夹角保持 60°，因此固定内容时点积仍为 0.5。](/math-for-llms/figures/positional-encoding.svg)](/math-for-llms/figures/positional-encoding.svg)

左右两组位置同时增加 5，查询和键都旋转 150°。两箭头间的夹角保持 60°，因此固定内容时点积仍为 0.5。

<MathLens lesson="positional-encoding" figure="positional-encoding" />

## 动手实验 · 同时平移查询和键的位置 {#lab}

从头播放，比较位置对 (3, 1) 与 (8, 6)。把角频率改成其他值时，最后一条周期断言也要按新周期修改。

<MathSteps lesson="positional-encoding" title="同时平移查询和键的位置">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/positional-encoding.md)。</MathSteps>

<<< @/public/math-for-llms/code/positional-encoding.py#model

下面是脚本的实际输出，前四列依次为查询位置、键位置、相对距离、旋转后点积。

```text
2  2  0  1.000
2  1  1  0.866
3  1  2  0.500
8  6  2  0.500
9  6  3  0.000
```

## 3. 为什么模型要用一组频率

单个平面每十二步刚好转一圈，所以距离 0 和 12 的位置本例无法区分。把向量按通道配对，在不同平面用不同频率旋转，总点积就是各平面点积之和。快转的通道对近距离变化敏感，慢转的通道在更长跨度上仍保留相位差。

若查询和键并不平行，点积一般还有正弦项。例如 $q=(1,0)$、$k=(0,1)$ 时，结果为 $-\sin((j-i)\omega)$。这能识别相同绝对距离的左右方向。测试实现时应当加入这种向量，否则旋转符号写反也可能通过。

## 4. 另一条路是改分数

相对位置偏置直接给分数加入 $b_{i-j}$。在因果注意力里，ALiBi 的一种写法是从可见键的分数中减去 $m_h(i-j)$，各头使用不同正斜率。若两个键的内容分数相同，距离多三步且斜率为 0.5，远键相对近键的未归一化权重比为 $e^{-1.5}$。再远也只是受到惩罚，未来位置仍要靠因果掩码排除。

## 5. 在长上下文中做两个对照

先固定查询和键，只平移位置，验证数学恒等式。再对同一段文本比较整段前向与逐词元缓存前向，检查结果是否在浮点容差内一致。常见错误是每次新输入都把位置从零开始计数，却继续使用按旧位置旋转的键。

在真实长文中加入前缀会改变上下文表示。即使位置公式能生成更大的索引，模型也未必学会了那些相位组合。评估时应分开改变总长度与关键信息到问题的距离。

::: warning 常见误区
实验展示缩放之前的点积。只有查询、键的内容和旋转频率保持不变时，才能用同时平移来检验相对位置性质。
:::

## 本章结论

RoPE 依靠旋转矩阵的复合把绝对编号化成相对位移。这个局部恒等式可以检查实现，却不能保证长上下文上的任务准确率。

## 检查理解

<details><summary>1 · 只把键后移一步会怎样？</summary>

相对位移增加一，旋转角增加一个频率单位，点积通常改变。

</details>

<details><summary>2 · 位置编号整体加一会改变向量长度吗？</summary>

不会。正交旋转保留二范数。

</details>

<details><summary>3 · 为什么还要测试非平行向量？</summary>

平行向量只留下余弦项，正负方向的相位差会得到相同读数。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/04-Positional-Encodings/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/04-Positional-Encodings/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/04-Positional-Encodings/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/positional-encoding.md) · [打开静态图](/math-for-llms/figures/positional-encoding.svg)。

[下一节 · 15.5 语言模型的概率基础 →](./language-model-probability.md)
