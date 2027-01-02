---
title: "1.3 · 函数与映射"
description: "从一张有碰撞的嵌入表理解像、原像和可逆性；交换仿射变换与 ReLU，再用残差支路找回输入。"
pageClass: math-book
outline: 2
---

# 1.3 · 函数与映射

[全书目录](./index.md) · [上一节](./sets-and-logic.md) · [术语表](./glossary.md) · [下一节](./sums-and-products.md)

::: tip 本章学习目标
能从输入输出判断单射与满射；能按正确次序展开复合函数；能通过分段计算判断一个残差映射是否可逆。

**前置：** 先读 [1.2 集合与逻辑](./sets-and-logic.md)，会在数轴上比较两个实数。

**实践方式：** [functions-and-mappings.ipynb](/math-for-llms/notebooks/functions-and-mappings)（预览代码和输出） · <a href="/math-for-llms/code/functions-and-mappings.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="1" />

给你一张词嵌入表，输入「猫」或「狗」都得到向量 $(1,0)$。现在只给你这个向量，能还原输入吗？

很多人会先去找解码算法。其实只看表就能判定：如果两个词元走到了同一个点，再精巧的确定性解码器也只能给这个点一个答案。先把「走到哪里」说清楚，才知道哪一步丢了信息。

## 1. 在箭头两端写上集合

上一节的可见关系允许一次查询读多个键。函数（function）有更强的要求：对定义域（domain）里的每个输入，都有且只有一个输出。记作

$$
E:V\to\mathbb R^2,\qquad t\mapsto E(t).
$$

这里 $V=\{\text{猫},\text{狗},\text{鱼}\}$。箭头右端的 $\mathbb R^2$ 叫陪域（codomain），它是承诺输出所在的空间。真正能得到的结果组成像集（image），也叫值域。我们故意造一张有重复向量的表：

::: info 动手核对
本节代码均引用自<a href="/math-for-llms/code/functions-and-mappings.py" download>完整实验脚本</a>。下载后运行 `python functions-and-mappings.py`，或在 [Notebook](./notebooks/functions-and-mappings.md) 中按顺序逐格运行。
:::

<<< @/public/math-for-llms/code/functions-and-mappings.py#embedding

![猫和狗的连线汇合到同一向量，鱼单独对应另一个向量。](/math-for-llms/figures/functions-and-mappings.svg)

从左往右看，每个词元都只连到一个向量，所以 $E$ 是函数。从右往左看，$(1,0)$ 有两条来路。查不到的 $(0,0)$ 也属于陪域，却不属于像集。

对输入子集 $S\subseteq V$，像是把元素逐个送过去；对输出侧的集合 $T$，原像（preimage）是把满足条件的输入全部收回来：

$$
\begin{aligned}
E(S)&=\{E(t):t\in S\},\\
E^{-1}(T)&=\{t\in V:E(t)\in T\}.
\end{aligned}
$$

取 $S=\{\text{猫}\}$，先求像，再求原像，回来的是「猫」和「狗」。符号 $E^{-1}(T)$ 表示一次集合查询，**即使没有反函数，也可以求原像。**

## 2. 哪种“回去”才算可逆？ {#inverse}

| 性质 | 从输出侧检查 | 这张表 |
| --- | --- | --- |
| 单射（injection） | 每个点至多有一个输入 | 猫和狗碰撞，不满足 |
| 满射（surjection） | 陪域每个点至少有一个输入 | 零向量没有输入，不满足 |
| 双射（bijection） | 陪域每个点恰好有一个输入 | 两个条件都没满足 |

试着只改函数声明，把陪域缩为 $Y=\{(1,0),(0,1)\}$。同样三行数值现在构成满射 $E:V\to Y$，碰撞依然存在。再定义解码器 $D$：第一个向量解码为猫，第二个解码为鱼。

- 从向量出发，先解码再编码，$E(D(y))=y$ 对所有 $y\in Y$ 成立。$D$ 是 $E$ 的**右逆**。
- 从词元出发，先编码再解码，狗变成了猫。$D(E(t))=t$ 失败，$D$ 不是左逆。

「左」「右」指复合表达式 $D\circ E$ 或 $E\circ D$ 中的位置。如果存在左逆，便能对 $E(a)=E(b)$ 两边同时应用它，得到 $a=b$。因此只要找出一次碰撞，就排除了恢复所有输入的可能。

回到模型里，嵌入表给每个词元一个独立的**行号**，并不保证每行的**数值**一定互异。还要区分浮点数完全相等和相似度很高：后者未必破坏单射，却可能让带噪声的解码变困难。

## 3. 交换两层，哪一段输入会暴露差异？

用一个标量模拟一个神经元。设仿射变换（affine map）$f(x)=2x-1$，激活函数 $g(x)=\max(0,x)$，也就是 ReLU。复合（composition）从右往左读：

$$
h(x)=(g\circ f)(x)=\max(0,2x-1).
$$

先试 $x=1$。两种次序都得到 1。如果只测这个点，可能会把两个函数当成相同的函数。再试 $x=0$：

$$
g(f(0))=g(-1)=0,\qquad f(g(0))=f(0)=-1.
$$

<<< @/public/math-for-llms/code/functions-and-mappings.py#compose

<MathSteps lesson="functions-and-mappings" title="让输入穿过同样两层，交换先后顺序">上排和下排各从左向右读。先看输入为 0，再走到 0.5。</MathSteps>

可以把所有情形写成两个分段式：

$$
\begin{aligned}
g(f(x))&=\begin{cases}0 & x\le 1/2,\\ 2x-1 & x>1/2,\end{cases}\\
f(g(x))&=\begin{cases}-1 & x\le 0,\\ 2x-1 & x>0.\end{cases}
\end{aligned}
$$

两条路径在 $x\ge 1/2$ 时一致。一个函数在几个点上的值相同，和两个函数处处相等之间，差了一个全称量词。

复合满足结合律：三层可以先把相邻两层打包，括号不改变结果。交换层次则要另证。如果两层都可逆，撤销时还要倒序：$(g\circ f)^{-1}=f^{-1}\circ g^{-1}$。本例的 ReLU 把整段负半轴压成一个点，不满足这个前提。

## 4. 一层会把差异放大多少？

线性函数要求保持加法和数乘，特别是把零送到零。$f(0)=-1$，所以带偏置的 $f$ 是仿射而非线性。但比较两次输入时，偏置正好消去：

$$
|f(x)-f(y)|=2|x-y|.
$$

ReLU 的情形分三类。两点都在正半轴，距离不变；都在负半轴，距离变成零；若 $x\le0\le y$，输出距离为 $y$，不超过原来的 $y-x$。于是

$$
|h(x)-h(y)|\le |f(x)-f(y)|=2|x-y|.
$$

这样的常数叫利普希茨常数（Lipschitz constant）。这里 2 也不能再缩小，因为在 $x,y>1/2$ 的同一段上可以取等号。把两层的上界相乘，是处理深层复合时常用的估计方法，通常未必能取到等号。

<<< @/public/math-for-llms/code/functions-and-mappings.py#slopes

```text
割线斜率 [0.0, 0.0, 0.0, 2.0, 2.0, 2.0]
```

在折点 $1/2$ 附近，输出变化仍受这个界控制，所以函数连续。可从左侧逼近时斜率是 0，从右侧逼近时是 2，导数不存在。连续性说的是「输出靠得近」，可导性还要求有一致的一阶近似。

## 5. 加一条旁路能恢复输入吗？ {#residual}

现在保留输入本身，让它绕过两层，最后加回来。这是标量版的残差连接（residual connection）：

$$
r(x)=x+h(x)=
\begin{cases}
x & x\le 1/2,\\
3x-1 & x>1/2.
\end{cases}
$$

原先压成 0 的整段输入，现在沿着旁路原样保留。两段分别严格递增，在分界处连上，输出覆盖整条实线。因此 $r:\mathbb R\to\mathbb R$ 是双射。反解两条直线：

$$
r^{-1}(y)=
\begin{cases}
y & y\le 1/2,\\
(y+1)/3 & y>1/2.
\end{cases}
$$

这里能恢复输入，是因为 $h$ 单调不减，加上严格递增的恒等函数后严格递增。换成 $x-h(x)$，输入 0 和 1 都输出 0。仅凭「有一条残差支路」就断言网络可逆，会被这个例子推翻。

## 6. 把标量换成一整段文字

固定词表、分词规则和模型参数，关闭随机扰动。设序列长度为 $T$，词元向量宽度为 $d$。一条简化的前向路径可以按输入输出写成：

| 步骤 | 输入 → 输出 | 检查点 |
| --- | --- | --- |
| 按行查表 | $V^T\to\mathbb R^{T\times d}$ | 是否有相同行？ |
| 隐藏层变换 | $\mathbb R^{T\times d}\to\mathbb R^{T\times d}$ | 残差相加时形状是否一致？ |
| 末位置读出 | $\mathbb R^{T\times d}\to\mathbb R^{\lvert V\rvert}$ | 哪个位置给出预测？ |
| softmax | 实数分数向量 → 概率向量 | 整体平移是否改变概率？ |

读出之后，确定的概率分布仍然是输入的函数。若从中随机抽一个词，想让采样结果也由输入唯一确定，需要把随机源的状态一并作为输入。下一节暂时不采样，只记录模型给真实词元分配的概率。

::: warning 常见误区
- 声明陪域时别把「可能容纳」和「实际到达」混为一谈。同一张表换个陪域，满射性可以改变。
- 多个输入落在同一点，仍然是函数；一个输入对应两个不同输出，才违反唯一性。
- 测得几个斜率只能提供线索。上面的全局界来自覆盖所有情况的推导。
:::

## 本章结论

顺着箭头检查能否复合，逆着箭头检查输入能否恢复。查表的碰撞、ReLU 的平坦区、残差旁路保留的信息，都能用同一个问题来判断：给定输出，它有多少个原像？

## 检查理解

<details><summary>1 · 只把三个词元映射到三个互不相同的二维向量，这个映射是到整个二维实数空间的双射吗？</summary>

现在三个向量互异，所以是单射。陪域 $\mathbb R^2$ 里仍有无穷多个点无法到达，因而不是满射。把陪域限制到新的像集才是双射。

</details>

<details><summary>2 · 嵌入表 E 的每一行都是非零向量。零向量的原像是什么？</summary>

$E^{-1}(\{(0,0)\})=\varnothing$，因为表里没有零向量。$E^{-1}(\varnothing)=\varnothing$ 对任何函数都成立。

</details>

<details><summary>3 · 实数 x 满足 h(x) = max(0, 2x − 1) = 0，x 的取值范围是什么？</summary>

解 $2x-1\le0$，得 $(-\infty,1/2]$。实验只列了步长 0.5 的有限采样点。

</details>

<details><summary>4 · 为什么连续两层纯仿射变换仍是仿射变换？</summary>

令 $f(x)=Ax+b$、$g(y)=Cy+d$，则 $g(f(x))=(CA)x+(Cb+d)$。没有中间非线性时，两层可以合成一层。

</details>

<details><summary>5 · 若复合函数是单射，第一层一定是单射吗？</summary>

是。若 $f(a)=f(b)$，再作用 $g$ 仍相等。由 $g\circ f$ 单射可得 $a=b$。第二层只需在第一层的像上不发生碰撞。

</details>

<details><summary>6 · 残差映射 r(x) = x + max(0, 2x − 1)。已知 r(x) = 5，求 x。</summary>

$5>1/2$，取第二段，$x=(5+1)/3=2$。代回 $2+\max(0,4-1)=5$。

</details>

<details><summary>7 · 把两层的利普希茨上界相乘，能得到精确值吗？</summary>

未必。先取 ReLU，再把结果取负并送入另一个 ReLU，复合恒为 0。每个单层都可取上界 1，复合的最小上界却是 0。

</details>

<details><summary>8 · 一个长度为 3 的分数向量可以从 softmax 输出唯一恢复吗？</summary>

不行。每个分数加同一个常数，分子和分母会同时乘相同的正数，输出保持不变。若额外指定一个分数，可用概率之比的对数恢复其余分数。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/03-Functions-and-Mappings/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/03-Functions-and-Mappings/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/01-Mathematical-Foundations/03-Functions-and-Mappings/exercises.ipynb)。
- 延伸阅读：[残差与 Transformer 层](/tinyllm/transformer-block) · [注意力作为映射](./attention.md)。

模型依次给出了每个真实词元的概率。怎么用一个数评价整段预测？下一节：[1.4 求和与连乘记号 →](./sums-and-products.md)
