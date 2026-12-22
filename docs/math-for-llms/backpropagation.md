---
title: "5.3 · 链式法则与反向传播"
description: "让两条目标相反的记录共享分差，逐边推导梯度累加，用中心差分找出一次覆盖写入，再推广到注意力层。"
pageClass: math-book
outline: 2
---

# 5.3 · 链式法则与反向传播

[全书目录](./index.md) · [上一节](./jacobian-and-hessian.md) · [术语表](./glossary.md) · [下一节](./optimality-conditions.md)

::: tip 本章学习目标
能按形状组合雅可比矩阵，手算共享参数的梯度，用差分排查丢失的分支，并写出线性层和注意力的回传顺序。

**前置：** [5.2 雅可比矩阵与海森矩阵](./jacobian-and-hessian.md) · [1.3 函数与映射](./functions-and-mappings.md)。

**实践方式：** [backpropagation.ipynb](/math-for-llms/notebooks/backpropagation)（打开实验室可逐格运行） · <a href="/math-for-llms/code/backpropagation.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

同一个上下文在语料里出现两次，第一次后面接甲，第二次接乙。模型看不到其他线索，对两次都给出 $p=0.731059$ 的甲概率。甲那条记录要求把权重调大，乙那条要求调小。各占一半，它们会抵消吗？

沿用 $g=2w+b$，$p=\sigma(g)$，起点 $(1,-1)$。用 $A,B$ 分别标记甲、乙。两次观察对应的损失和批均值是

$$
L_A=\ln(1+e^{-g}),\quad L_B=\ln(1+e^g),\quad
M=\frac{L_A+L_B}{2}.
$$

先把损失算出来。两条记录共用同一个 $g$，画计算图时可以只画一个分差节点，从这个节点分出两条边。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/backpropagation.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/backpropagation.py" download>下载完整脚本</a>后运行 `python backpropagation.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/backpropagation.py)。
:::

<<< @/public/math-for-llms/code/backpropagation.py#forward

```text
甲 0.313262  乙 1.313262  均值 0.813262
```

模型已经倾向甲，因此观察到乙更出乎意料。不过仅看损失的大小，并不能得出哪条梯度更大。需要各算一次斜率。

## 1. 一条路径上的导数为什么相乘？ {#chain}

先暂时遮住乙那条支路，考虑 $w\to g\to L_A$。权重动一小步 $h$，分差先动 $2h$。再把这个变化送给损失的一阶近似，得到 $2(p-1)h$。两段放大率相乘，就是这一条路径上的变化率。

把中间值换成向量。设 $x\in\mathbb R^n$，$y=G(x)\in\mathbb R^m$，$z=F(y)\in\mathbb R^k$，两个映射在对应点可微。先写出第一段的变化，再代入第二段。

$$
\begin{aligned}
\Delta y &= J_G(x)\Delta x+o(\lVert\Delta x\rVert),\\
\Delta z &= J_F(y)\Delta y+o(\lVert\Delta y\rVert).
\end{aligned}
$$

第一行保证 $\lVert\Delta y\rVert=O(\lVert\Delta x\rVert)$，所以第二行的余项也比 $\lVert\Delta x\rVert$ 高阶。留下线性项，得到多元链式法则（chain rule）。

$$
J_{F\circ G}(x)=J_F(G(x))J_G(x).
$$

先作用的 $m\times n$ 矩阵在右边，后作用的 $k\times m$ 矩阵在左边。若最后接一个标量损失 $M$，把各节点对它的梯度记为 $\bar z=\nabla_z M$ 等。把上面等式转置后乘以 $\bar z$，就有

$$
\bar y=J_F(y)^\top\bar z,\qquad
\bar x=J_G(x)^\top\bar y.
$$

这就是反向传播（backpropagation）里最常做的事。前向时算出局部变量，反向时拿到下游传来的向量，每一层只做自己的 VJP。

## 2. 两条路径相遇时为什么要加？ {#branches}

从输出开始，$\bar M=1$。平均运算让两条损失各拿到 $1/2$。再看它们对分差的导数，甲给出 $p-1$，乙给出 $p$。所以同一份分差变化 $dg$ 会同时改变两个损失。

$$
dM=\tfrac12(p-1)\,dg+\tfrac12p\,dg
=(p-\tfrac12)\,dg.
$$

这一步相加来自全微分的线性性。把 $dg=2\,dw+db$ 代回去，就可以读出两个参数的梯度。两条记录只有在 $p=1/2$ 时才刚好抵消。

![从均值回传时，甲和乙两条支路的贡献先在共享分差处相加，再传给权重和偏置。](/math-for-llms/figures/backpropagation.svg)

按图从上往下读回传顺序。橙色和蓝色数字都已经乘过平均系数，把它们相加后再分别乘输入 2 和常数 1。图中的数字按显示精度舍入，计算使用未舍入值。

<<< @/public/math-for-llms/code/backpropagation.py#backward

```text
甲回传 -0.134471  乙回传 0.365529  合计 0.231059
权重梯度 0.462117  偏置梯度 0.231059
```

<MathSteps lesson="backpropagation" title="从均值向两个参数回传">在甲分支暂停，猜测只看甲时的更新方向。再往后两步，看合并后的符号。</MathSteps>

在 [5.1](./partial-derivatives.md) 里，权重梯度是负的。现在变成了正的。输入、参数、甲的概率都没改，改变方向的是训练目标。若甲出现三次、乙出现一次，取四条记录的均值后分差导数又会变成 $p-3/4$。

## 3. 把一次真实的错误写出来 {#check}

假设回传程序先把甲的贡献写入分差节点，然后处理乙时使用赋值，覆盖了刚才的值。这样权重和偏置的梯度看起来仍然是 2 比 1，符号也对。只查形状、比例和方向都会放过这个错误。

用不依赖回传代码的前向函数做中心差分。两次计算都必须使用同一批记录、同一个平均方式，且只改变一个参数。

<<< @/public/math-for-llms/code/backpropagation.py#verify

```text
差分 (0.462117, 0.231059)
只留乙 (0.731059, 0.365529)
```

偏置梯度多出了约 0.134471，恰好是漏掉的负贡献的绝对值。另一个常见情况是两个分量都恰好翻倍，此时优先检查损失用的是求和还是平均。

沿正确的负梯度走一步，学习率取 0.1。先猜甲那条记录会不会也受益。

```text
分差 0.884471  甲 0.345667  均值 0.787903
```

甲的损失升高了，均值却从 0.813262 降低到 0.787903。这只度量了这两条训练记录上一步更新的效果。要判断模型面对新上下文的表现，仍需要单独的验证数据。

## 4. 从一个权重走到一层网络 {#layer}

令输入 $x$ 有 $n$ 个分量，$W$ 有 $m$ 行、$n$ 列。按列向量写 $z=Wx+b$，$a=\phi(z)$，激活函数逐元素作用。给定下游传来的 $\bar a$，先算 $\delta=\bar a\odot\phi'(z)$。展开第 $i$ 行的变化，

$$
dz_i=\sum_j(x_j\,dW_{ij}+W_{ij}\,dx_j)+db_i.
$$

乘 $\delta_i$ 后对 $i$ 相加，再按每种改动收集系数。一个权重只出现在一行，输入 $x_j$ 却会被所有行共用。

$$
\bar W=\delta x^\top,\qquad
\bar b=\delta,\qquad
\bar x=W^\top\delta.
$$

$\delta x^\top$ 是 $m\times n$ 的外积，和权重形状相同。若同一层处理许多位置，就把每个位置的外积相加。若损失在前面已经取过均值，传到这里的 $\delta$ 里已经含有平均系数。

连续两层时，后一层传来的 $W_{l+1}^\top\delta_{l+1}$ 就是前一层的 $\bar a_l$。因而 $\delta_l=(W_{l+1}^\top\delta_{l+1})\odot\phi'(z_l)$。若还有一条残差支路 $y=x+F(x)$，则 $\bar x=\bar y+J_F^\top\bar y$，直连边也要记一次。

## 5. 注意力层的梯度分几路回来？ {#attention}

读过 [15.3 注意力机制](./attention.md) 的读者可以把同样的规则用在一整个头上。这里按行排位置，暂不加 dropout，掩码固定且每行都有可见位置。先写正向计算，$d$ 是每个键的维度。

$$
S=QK^\top/\sqrt d,\qquad P=\operatorname{softmax}_{\rm row}(S),\qquad O=PV.
$$

给定输出梯度 $\bar O$，先沿最后一次矩阵乘法拆开，再逐行调用[上一节的 softmax 导数](./jacobian-and-hessian.md#products)。记 $p_i,\bar p_i$ 为第 $i$ 行提取出的列向量。

$$
\begin{aligned}
\bar V&=P^\top\bar O,&\bar P&=\bar O V^\top,\\
\bar s_i&=p_i\odot(\bar p_i-(p_i^\top\bar p_i)\mathbf1).
\end{aligned}
$$

把各行装回 $\bar S$，得到 $\bar Q=\bar S K/\sqrt d$、$\bar K=\bar S^\top Q/\sqrt d$。若三个投影来自同一份输入 $X$，还需把经 $Q,K,V$ 三路传回 $X$ 的贡献相加。一个简单的检查是每行 $\bar s_i$ 的和应接近零。固定屏蔽的位置在可见集合之外，分数梯度取零。

## 6. 深度和内存各带来什么代价？ {#depth}

一条标量链每层都乘同一个局部导数，实验最后一格给出以下结果。

```text
5 层  乘 0.8 得 0.327680  乘 1.2 得 2.488320
10 层  乘 0.8 得 0.107374  乘 1.2 得 6.191736
20 层  乘 0.8 得 0.011529  乘 1.2 得 38.337600
```

这是梯度消失与爆炸最小的例子。矩阵链还取决于方向，谱范数的连乘只给出上界。残差连接提供了直通路径，多条路径也可能互相抵消。

回传还需要前向的中间量。算 $\bar W$ 要读 $x$，算激活的局部导数往往要读 $z$ 或 $a$。激活检查点（activation checkpointing）只保留一部分边界，反向时重新执行中间片段。若片段有随机操作，重算要重现原来的选择，否则两次走的就不是同一张图。

::: warning 常见误区
- 同一次反向遍历中，到达共享节点的各条边都要累加。两次独立实验之间是否清零则取决于是否有意跨批累积。
- 一条记录的损失上升，不足以判断整批更新失败。先明确正在最小化哪一个标量。
- 在不可导点附近做中心差分，左右两步可能走到不同分支。换一个光滑的测试点再核对。
:::

## 本章结论

沿每条路径乘局部导数，把所有到达同一变量的贡献相加。链式法则告诉我们乘什么，全微分告诉我们在哪儿加。把两条记录换成一整层网络，仍能依靠这两条规则和一次独立差分检查回传。

## 检查理解

<details><summary>1 · 两次观察各占一半，为什么还会有梯度？</summary>

平均只规定权重相同。两条分差导数分别为 $p-1$ 和 $p$，绝对值一般不同，只有 $p=1/2$ 时才抵消。

</details>

<details><summary>2 · 把均值改成求和，梯度怎样变化？</summary>

两个参数的梯度都变成原来的两倍。若希望这次普通梯度下降的更新相同，可以把学习率减半。

</details>

<details><summary>3 · 若甲出现三次、乙一次，起点的权重该往哪边动？</summary>

分差导数为 $0.731059-0.75<0$。输入为正，按负梯度更新会增大权重。

</details>

<details><summary>4 · 共享参数被调用两次，需要两份参数吗？</summary>

只需要一份共享的参数。两次运算各有自己的局部输入，传回来的梯度要累加到同一个参数上。

</details>

<details><summary>5 · 为什么一个线性层的权重梯度是外积？</summary>

展开每个输出分量，$W_{ij}$ 的局部系数为 $x_j$。乘上游的 $\delta_i$ 便得到每个元素 $\delta_i x_j$。

</details>

<details><summary>6 · 怎样快速检查注意力分数梯度？</summary>

对每一行求和应接近零，因为整体平移不改变概率。固定屏蔽的位置还应检查分数梯度为零。

</details>

<details><summary>7 · 残差连接能保证梯度不消失吗？</summary>

不能。若 $F(x)=-x$，直连项与分支项正好抵消，输出恒为零。

</details>

<details><summary>8 · 为什么重算含随机掩码的片段要保留随机状态？</summary>

原始输出来自特定掩码。若重算换了掩码，使用的局部导数就可能对应另一次前向计算。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/03-Chain-Rule-and-Backpropagation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/03-Chain-Rule-and-Backpropagation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/03-Chain-Rule-and-Backpropagation/exercises.ipynb)。
- 对照 [TinyLLM 的张量与自动求导](/tinyllm/tensors-and-autograd) · [自注意力](/tinyllm/self-attention)。

下一节把分差调到两条梯度恰好抵消的位置。这样的参数只有一组吗？[5.4 最优性条件 →](./optimality-conditions.md)
