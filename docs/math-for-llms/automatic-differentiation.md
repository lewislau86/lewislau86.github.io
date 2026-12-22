---
title: "5.5 · 自动微分"
description: "用标准库实现双数、计算图和逆拓扑回传，交叉验证方向导数，再把双数放进反向程序计算海森向量积。"
pageClass: math-book
outline: 2
---

# 5.5 · 自动微分

[全书目录](./index.md) · [上一节](./optimality-conditions.md) · [术语表](./glossary.md) · [下一节](./random-variables.md)

::: tip 本章学习目标
能为加法、乘法和 softplus 写局部求导规则，区分节点去重与边累加，选择前向或反向模式，并通过嵌套求导得到 HVP。

**前置：** [5.3 链式法则与反向传播](./backpropagation.md) · [5.2 海森向量积](./jacobian-and-hessian.md#hvp)。

**实践方式：** [automatic-differentiation.ipynb](/math-for-llms/notebooks/automatic-differentiation)（打开实验室可逐格运行） · <a href="/math-for-llms/code/automatic-differentiation.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="3" />

把 $2w+b$ 改写成 $w+w+b$，前向结果一样。你写的求导程序还能返回同一个梯度吗？如果它把两次出现的 $w$ 合并得过早，可能只会给出正确答案的一半。

这一节回到 [5.3 的两条记录](./backpropagation.md#branches)，去掉上一节额外加入的约束和二次代价。甲乙各出现一次，参数仍为 $(1,-1)$。记 $s(x)=\ln(1+e^x)$，程序只算下面这个标量。

$$
g=w+w+b,\qquad M=\frac{s(-g)+s(g)}{2}.
$$

手算已经告诉我们正确答案约为 $(0.462117,0.231059)^\top$。这次把求导规则写给每种基础运算，让程序自己找出哪些贡献要相乘、哪些贡献要相加。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/automatic-differentiation.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/automatic-differentiation.py" download>下载完整脚本</a>后运行 `python automatic-differentiation.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/automatic-differentiation.py)。
:::

<<< @/public/math-for-llms/code/automatic-differentiation.py#program

`half` 表示常数 $1/2$，调用者把它包装成和其他输入相同的类型。`program` 中没有显式写出损失梯度。只换输入的类型，同一段代码就能算普通数值、传播方向变化率、建立反向计算图。

## 1. 让一个数带着自己的变化率 {#dual}

设想权重和偏置同时沿方向 $v=(u,v_b)^\top$ 移动。令 $w(t)=1+tu$、$b(t)=-1+tv_b$。程序里的每个中间变量都成了 $t$ 的函数。每次运算只保留它在零处的值和导数，写作 $(x,\dot x)$。

例如乘积的规则是 $(x,\dot x)(y,\dot y)=(xy,\dot x y+x\dot y)$。为了记住这个形式，可以把一对数写成双数（dual number）$x+\dot x\varepsilon$，规定 $\varepsilon^2=0$。展开乘积时二次项正好消失。

$$
(x+\dot x\varepsilon)(y+\dot y\varepsilon)
=xy+(\dot x y+x\dot y)\varepsilon.
$$

$\varepsilon$ 是一条代数规则，无需选一个很小的浮点步长。对光滑的一元函数，用同样的记法定义 $f(x+\dot x\varepsilon)=f(x)+f'(x)\dot x\varepsilon$。

<<< @/public/math-for-llms/code/automatic-differentiation.py#dual

第一格用 $x=3,\dot x=1$ 检查平方。乘法左右两边都是同一个数，各贡献 3，所以结果是 $(9,6)$。把导数种子改成 2，值仍为 9，变化率会变成 12。

本例还有一个非线性运算 $s$。直接求导得 $s'(x)=\sigma(x)$，所以输出的第二项为 $\sigma(x)\dot x$。数值部分可以继续使用稳定的 `max` 和 `log1p` 写法。我们给整个光滑的 softplus 定义导数，就不必在零点分别处理内部绝对值和最大值的折角。

## 2. 前向模式一次回答哪一个问题？ {#forward}

用 $(u,v_b)=(1,0)$ 播下种子，得到 $\dot g=1+1+0=2$。直走到末尾，

$$
\dot M=\tfrac12[-\sigma(-g)+\sigma(g)]\dot g
=(p-\tfrac12)\dot g.
$$

这就是前向模式（forward mode）。每一个节点接收输入值和切向量，返回输出值和新的切向量。对于向量输出 $F$，最后拿到的是 $J_Fv$。

```text
方向 (1, 0)  值 0.813262  变化率 0.462117
方向 (0, 1)  值 0.813262  变化率 0.231059
方向 (1, -2)  值 0.813262  变化率 0.000000
方向 (2, 1)  值 0.813262  变化率 1.155293
```

四行的函数值相同，因为都在同一个点取导数。前两行逐列取出了梯度分量。第三行处在分差不变的方向，第四行是两个坐标导数的线性组合。这里种子按给定的速度使用，若要比较每单位距离的变化率，仍需先归一化。

![前向模式从输入方向出发得到一个斜率，反向模式从标量损失出发一次得到两个偏导数。](/math-for-llms/figures/automatic-differentiation.svg)

沿上排从左向右读，固定的是输入方向。沿下排从右向左读，固定的是输出权重。两排在相同的分差上计算，却把不同的信息带过了这段程序。

## 3. 反向模式需要记下什么？ {#tape}

反向模式（reverse mode）先执行前向运算。遇到乘法 $z=xy$ 时，记下两条边，通向 $x$ 的边带着局部导数 $y$，通向 $y$ 的边带着局部导数 $x$。等下游传回 $\bar z$，就能分别加上 $\bar z y$ 和 $\bar z x$。

<<< @/public/math-for-llms/code/automatic-differentiation.py#node

这里的 `edges` 存向输入节点的引用和局部导数。`w+w` 的两条边都指向同一个对象，每条边的系数都是 1。若用父节点作字典键直接赋值，第二次就会覆盖第一次。用元组按输入位置保存，可以完整保留两条边。

```text
图的输出 0.813262  重复输入的边数 2
```

还有另一类共享。$g$ 先用于 $s(-g)$，又用于 $s(g)$。若甲分支刚算完就把 $g$ 的梯度往前传，此时乙分支的贡献还没到。如何保证回传时每个节点都已收齐下游贡献？

## 4. 一个节点处理一次，每条边贡献一次 {#reverse}

从最终输出出发，先递归访问所有直接输入，再把当前节点追加到列表。这样在列表里，任何运算都排在它所依赖的输入之后，称为拓扑序（topological order）。逆序读取列表时，一个节点的所有使用者都会先于它处理完。

<<< @/public/math-for-llms/code/automatic-differentiation.py#reverse

`seen` 在遍历时给节点去重。实际回传时，内层循环仍然逐条读边。每个节点只需要把已经累积好的梯度向前传一次。这里假定前向计算产生有向无环图，递归版本适合教学小图，深图还需考虑调用栈深度。

拿 $w+w$ 逐步跟踪。设和节点为 $r$，它从 $g=r+b$ 收到 $0.231059$。第一条边让 $\bar w$ 从零变成约 $0.231059$，第二条边再加一次，于是得到约 $0.462117$。脚本对同一个输出连续调用两次 `backward`，每次开始都会清零。

```text
节点 10  反向梯度 (0.462117, 0.231059)
```

<MathSteps lesson="automatic-differentiation" title="用三种算法检查同一个方向">每帧比较前向传播的切向量、反向梯度与种子的点积，以及独立的中心差分。</MathSteps>

三列相符是很有用的检查。前两列都使用了手写的 sigmoid 局部导数，如果把这个规则同时写错，它们仍可能相等。第三列只调用普通浮点前向计算，提供另一条验证路径。差分自身也有截断和舍入误差，因此实验用容差比较。

## 5. 把双数放进反向计算图 {#nested}

想知道沿方向 $v$ 前进时梯度怎样变，可以对返回梯度的程序再做一次前向模式。假设损失二阶连续可导，

$$
\left.\frac{d}{dt}\nabla M(\theta+tv)\right|_{t=0}
=J_{\nabla M}(\theta)v=H_Mv.
$$

这次每个节点的值都是双数，回传的梯度也是双数。梯度的第一项仍是原来的偏导，第二项就是所求的海森向量积。把伴随量初始化为双数 $(0,0)$，输出种子取 $(1,0)$，因为常数 1 不随输入方向变化。

<<< @/public/math-for-llms/code/automatic-differentiation.py#nested

这里有个关键细节。softplus 的局部导数是 $\sigma(x)$，它也必须保留切向量 $\sigma(x)(1-\sigma(x))\dot x$。若只把局部导数的普通数值存进图，第一次求导仍能通过，第二次就会丢掉曲率。

```text
方向 (1, 0)  Hv (0.786448, 0.393224)
方向 (0, 1)  Hv (0.393224, 0.196612)
方向 (1, -2)  Hv (0.000000, 0.000000)
方向 (2, 1)  Hv (1.966119, 0.983060)
```

这些结果和 [5.2 单条甲记录](./jacobian-and-hessian.md#hvp) 的曲率一致。原因藏在 $s(g)-s(-g)=g$ 里面，$M=L_A+g/2$，新增的是参数的仿射函数。它改变了一阶导数，二阶导数恰好为零。

## 6. 要算哪种导数，决定用哪种模式 {#choice}

对于 $n$ 个输入、$m$ 个输出的稠密映射，若每次只传一个种子，完整雅可比按列算要做 $n$ 次 JVP，按行算要做 $m$ 次 VJP。实际是否能复用前向结果、能否批量处理种子，都会影响耗时和峰值内存。更重要的是，先问自己是否真的需要完整矩阵。

| 想得到什么 | 选择 | 要准备的种子 |
| --- | --- | --- |
| 一个输入扰动对所有输出的影响 | 前向 JVP | 输入方向 |
| 一个标量损失对所有权重的偏导 | 反向 VJP | 输出端的 1 |
| 某个方向上梯度怎样变化 | 前向套反向 | 输入方向和标量输出种子 |
| 检查手写规则是否正确 | 中心差分 | 扰动方向和步长 |

反向模式节省了逐参数重复求导的工作，也需要保存或重算局部导数用到的信息。以一条有 $N$ 层、每层激活一样大的链为例，每隔 $k$ 层留一个检查点，反向时一次只重建一段。忽略参数与工作区，保留的边界约为 $N/k$ 份，段内临时激活约为 $k$ 份。取 $k$ 接近 $\sqrt N$ 可平衡两项，代价是额外的前向重算。这一估算针对等大小的顺序链。

**动手改一处。** 先把第二格的种子列表加上 $(3,-1)$。分差变化率为 5，预测输出应是 $5(p-1/2)$。再在第四格把累加改成覆盖，运行全部，观察哪条断言先失败。恢复累加后重新运行，确认结果与原来的四个方向一致。

::: warning 常见误区
- 自动微分逐步应用局部求导规则，仍受浮点精度和规则本身正确性的限制。遇到不可导的运算，需要明确约定。
- 前向模式和普通前向计算传递的信息不同。只算数值时没有切向量。
- 这个微型实现只支持本例用到的标量运算，常数需按示例包装。张量广播、原地修改、循环依赖检查和并行调度都超出实验范围。
:::

## 本章结论

第 4 章从一条损失曲线出发，第 5 章给它加了一个偏置、一条相反的记录和一项约束。沿途得到的梯度、曲率与最优性条件，现在都可以用一小段可执行程序核对。读实际训练代码时，可以先圈出损失的归约方式、同一变量出现的次数，以及最终需要的导数形状。

## 检查理解

<details><summary>1 · 双数里的 ε 要选多小？</summary>

无需指定大小。它满足 $\varepsilon^2=0$，一次项系数直接保存导数。有限差分才需要选步长。

</details>

<details><summary>2 · 对平方函数在 3 处使用种子 2，会读出什么？</summary>

值为 9，变化率为 $2\times3\times2=12$。种子把单位方向的速度放大了一倍。

</details>

<details><summary>3 · 为什么对同一个节点访问一次，却要保留重复的边？</summary>

节点只需在收齐梯度后回传一次，但每个输入位置都能影响结果。$w+w$ 有两条贡献为 1 的边。

</details>

<details><summary>4 · 输出是向量时，能直接把反向种子全设为 1 吗？</summary>

可以，但得到的是各输出之和的梯度。若只想看其中一个输出，应把种子换成对应的单位向量。

</details>

<details><summary>5 · 为什么两次调用回传没有让梯度翻倍？</summary>

本例的 `backward` 在每次调用开始时清零所有可达节点的伴随量。跨批累积需要另外保存结果。

</details>

<details><summary>6 · 两种自动微分都相等，还要做差分吗？</summary>

它们可能共用一个写错的局部导数。差分只依赖原函数的前向值，可独立检查光滑点附近的变化。

</details>

<details><summary>7 · 怎样从两次海森向量积还原本例的海森矩阵？</summary>

分别用两个坐标单位向量作种子，返回的两个向量按列排列即可。参数很多时通常只取需要的方向。

</details>

<details><summary>8 · 只看甲和取两条记录均值，为什么梯度不同而曲率相同？</summary>

两种目标相差 $g/2$，这是参数的仿射函数。它给梯度加上常向量，对海森矩阵没有贡献。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/05-Automatic-Differentiation/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/05-Automatic-Differentiation/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/05-Multivariate-Calculus/05-Automatic-Differentiation/exercises.ipynb)。
- 对照 [TinyLLM 的张量与自动求导](/tinyllm/tensors-and-autograd) · [5.3 激活检查点](./backpropagation.md#depth)。

下一节固定模型，观察它生成的两步续写。看到末尾以后，对开头的判断会改变吗？[6.1 随机变量入门 →](./random-variables.md)
