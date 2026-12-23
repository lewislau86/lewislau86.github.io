---
title: "13.2 · 激活函数"
description: "从三点折线推到 SiLU、GELU 与 SwiGLU，检查零输出处的两条梯度，再用 softmax 雅可比复核检索损失。"
pageClass: math-book
outline: 2
---

# 13.2 · 激活函数

[全书目录](./index.md) · [上一节](./loss-functions.md) · [术语表](./glossary.md) · [下一节](./normalization-techniques.md)

::: tip 本章学习目标
能判断两层仿射变换何时可以合并，算出门控支路与 softmax 的偏导，区分激活的方差和二阶矩。

**前置：** [5.2 雅可比矩阵与海森矩阵](./jacobian-and-hessian.md) · [13.1 损失函数](./loss-functions.md)。

**实践方式：** [activation-functions.ipynb](/math-for-llms/notebooks/activation-functions)（打开实验室可逐格运行） · <a href="/math-for-llms/code/activation-functions.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

检索器为每篇文档准备了两个数。第一个数 $a$ 表示某个特征的强度，第二个数 $b$ 决定这个特征在当前问题里有多重要。现在 $a=3,b=0$，两条支路合并后恰好输出 0。这个特征下次还有机会被用到吗？

先别急着删掉它。要知道训练能否改变这次选择，需要沿两条支路分别求导。我们先从一个更小的问题入手。

## 1. 两层为什么画不出一个折角？ {#affine}

想让三个输入 $-1,0,1$ 分别得到 $1,0,1$。任何直线通过左右两点，中点就只能取 1。再加一层，把中间的宽度扩大到几千个坐标，能改变这个结论吗？

$$
W_2(W_1x+b_1)+b_2=(W_2W_1)x+(W_2b_1+b_2).
$$

右侧仍是一张仿射映射。无论中间有多宽，三个等距点的连续两段增量相等，二阶差分 $y_{-1}-2y_0+y_1$ 为零。

现在让第一层给出两路 $x$ 和 $-x$，各自通过 $\operatorname{ReLU}(t)=\max(0,t)$，再相加。负半轴只有第二路工作，正半轴只有第一路工作，合起来就是 $\lvert x\rvert$。

```text
恒等  三点 [0, 0, 0]  二阶差分 0
整流  三点 [1, 0, 1]  二阶差分 2
```

多层网络可以在不同输入上启用不同的线性路径。在 ReLU 的每个固定开关区域内，整张网络仍可化为仿射函数。跨过开关边界，允许使用的斜率就变了。

## 2. 一次输出零，能诊断神经元死亡吗？ {#saturation}

沿一条标量路径，若 $y=f(x)$，上游传来 $g=\partial L/\partial y$，则传给输入的是 $gf'(x)$。逐元素作用在向量上，雅可比是以各位置斜率为对角元的对角矩阵。几个常见的选择把梯度留在不同位置。

| 函数 | 斜率 | 要检查的位置 |
| --- | --- | --- |
| $\sigma(x)=1/(1+e^{-x})$ | $\sigma(x)(1-\sigma(x))$ | 两端都趋于零，中心最大为 $1/4$ |
| $\tanh x$ | $1-\tanh^2 x$ | 零点为 1，两端趋于零 |
| $\ln(1+e^x)$ | $\sigma(x)$ | Softplus 在零点平滑过渡 |
| $\max(0,x)$ | 负侧 0，正侧 1 | 原点左右斜率不同，反传需选约定 |
| $\max(\alpha x,x)$ | 负侧 $\alpha$，正侧 1 | 这里取 $0<\alpha<1$，负侧仍可传梯度 |

最后一行是 Leaky ReLU。把负侧斜率也交给训练就得到 PReLU 的思路。若希望负侧逐渐靠近一个下界，可以用 ELU 的负支 $\alpha(e^x-1)$。这些选择对很负的输入会给出不同的修正速度。

检查某个通道时，按通道统计一批输入上的正值比例和梯度大小。某篇文档没有触发一个 ReLU 很常见。若它连续许多批都落在负侧，且进入该通道的参数梯度始终为零，才值得追查偏置、步长和输入分布。上游梯度本身为零时，单看参数梯度也可能误诊。

## 3. 都乘一个正数，斜率怎么会变负？ {#slopes}

把硬开关换成平滑函数。记标准正态分布的累积分布函数为 $\Phi$，密度为 $\phi$。SiLU 使用逻辑函数，精确形式的 GELU 使用 $\Phi$。

$$
\begin{aligned}
s(x)&=x\sigma(x), & s'(x)&=\sigma(x)+x\sigma(x)(1-\sigma(x)),\\
g(x)&=x\Phi(x), & g'(x)&=\Phi(x)+x\phi(x).
\end{aligned}
$$

两个乘子都在零与一之间，但求导会额外产生第二项。输入为负时，第二项也为负。先猜 $x=-1$ 时，哪一种函数的第二项会盖过第一项？

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/activation-functions.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/activation-functions.py" download>下载完整脚本</a>后运行 `python activation-functions.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/activation-functions.py)。
:::

<<< @/public/math-for-llms/code/activation-functions.py#curves

```text
x=-2  SiLU -0.2384  斜率 -0.0908  GELU -0.0455  斜率 -0.0852
x=-1  SiLU -0.2689  斜率 0.0723  GELU -0.1587  斜率 -0.0833
x= 0  SiLU 0.0000  斜率 0.5000  GELU 0.0000  斜率 0.5000
x= 1  SiLU 0.7311  斜率 0.9277  GELU 0.8413  斜率 1.0833
x= 2  SiLU 1.7616  斜率 1.0908  GELU 1.9545  斜率 1.0852
```

![SiLU 与 GELU 的导数在负半轴不同位置穿过零，在正半轴各有一段高于一。](/math-for-llms/figures/activation-functions.svg)

读图时先找横轴上的 $-1$。蓝线已在零线上面，橙线还在下面。向右走到 1，橙线又超过了 1。图中画的是**导数**，超过 1 表示局部变化被放大。此时 GELU 的输出仍小于输入。

<MathSteps lesson="activation-functions" title="同一个上游梯度会被送往哪边？">拖到输入 −1，给两个函数相同的正上游梯度。向左右各走两格，找出两条支路分别在哪一段改变符号。</MathSteps>

实验用间距 $10^{-5}$ 的中心差分检查了播放器中每个位置的两条导数。比较实现时还要看 GELU 使用的是精确分布函数还是双曲正切近似。换了近似公式，反向传播也要对同一个公式求导。

## 4. 门关到零，哪个参数还能学？ {#gate}

回到开头的文档。给同一输入 $x$ 做两次投影，得到内容 $a=W_ax$ 与门输入 $b=W_bx$，按对应位置相乘。

$$
h=a\odot f(b),\qquad
\nabla_aL=u\odot f(b),\qquad
\nabla_bL=u\odot a\odot f'(b).
$$

这里 $u=\nabla_hL$。选 $f=\sigma$ 得到 GLU，换成 GELU 得到 GEGLU，换成 SiLU 就是本节的 SwiGLU。前者把内容乘以零到一之间的数，后两者还能翻转符号或放大内容。

<<< @/public/math-for-llms/code/activation-functions.py#swiglu

```text
门 -2  输出 -0.7152  内容梯度 -0.2384  门梯度 -0.2724
门  0  输出 0.0000  内容梯度 0.0000  门梯度 1.5000
门  2  输出 5.2848  内容梯度 1.7616  门梯度 3.2724
```

中间一行给出答案。$s(0)=0$ 把内容支路的梯度清零，$s'(0)=1/2$ 却让门支路收到 $3/2$。若 $a$ 也恰好为零，两个偏导才会同时为零。传回共同输入时还要把两路贡献相加。

$$
\nabla_xL=W_a^\top\nabla_aL+W_b^\top\nabla_bL.
$$

多一条投影也要付出参数。设输入与输出宽度同为 $d$，忽略偏置，普通前馈层中间宽度为 $m$，两次投影共 $2dm$ 个权重。门控层中间宽度设为 $k$，两次输入投影加一次输出投影共 $3dk$ 个权重。要对齐参数量可先取 $k\approx2m/3$，再按实现需要取整。

## 5. 只动乙，为什么甲和丙的概率也变？ {#softmax}

检索头给出分数 $z=(\ln6,\ln3,\ln1)$。softmax 将三个数耦合起来，$p_i=e^{z_i}/\sum_j e^{z_j}$。提高乙的分数时，三个分母同时增大。商法则给出

$$
\frac{\partial p_i}{\partial z_j}=p_i(\mathbf 1[i=j]-p_j),
\qquad J=\operatorname{diag}(p)-pp^\top.
$$

第二列对应乙。对角项 $0.3(1-0.3)=0.21$，两个非对角项为 $-0.6\times0.3$ 和 $-0.1\times0.3$。三个变化之和恰好为零，符合概率总和不变的要求。

<<< @/public/math-for-llms/code/activation-functions.py#column

```text
乙的分数增加时  三个斜率 -0.180 0.210 -0.030
乙的负对数概率斜率 -0.700
```

再对乙的概率取负对数，链式法则给出 $-0.21/0.3=-0.7$。这与上一节直接对交叉熵求导的结果一致。实际反传无需存储整张稠密矩阵。对于任意上游向量 $v$，先求一次内积，再逐项相乘即可。

$$
J^\top v=p\odot(v-(p^\top v)\mathbf 1).
$$

温度为 $T$ 时，用 $z/T$ 算概率，对原始分数求导还要除以 $T$。若一个候选几乎独占全部概率，雅可比的各项可能都很小。负对数损失对小概率的导数却很大，合并计算能直接得到稳定的梯度表达式。

## 6. 每层只留下半边，初始化要补多少？ {#moment}

固定输入，令 $z=\sum_{j=1}^n w_jx_j$，权重独立、零均值，方差为 $v$。展开平方，交叉项的期望为零。如果权重分布还关于零对称，就有

$$
\mathbb E[z^2\mid x]=v\sum_j x_j^2,\qquad
\mathbb E[\operatorname{ReLU}(z)^2\mid x]=\tfrac12v\sum_j x_j^2.
$$

要让后一项等于输入坐标的平均平方，可以取 He 初始化的方差 $2/n$。对近似线性且两端宽度相同的层，Xavier 的方差 $2/(n_{\rm in}+n_{\rm out})$ 会给出 $1/n$。实验固定输入 $(1,1)$，两个权重各自等概率取正负 $\sqrt v$，穷举四种组合。

```text
权重方差 0.5  二阶矩 0.500  方差 0.375
权重方差 1.0  二阶矩 1.000  方差 0.750
八层零点 sigmoid 导数乘积 1.525879e-05
```

方差为 1 的权重给出四个整流输出 $0,0,0,2$。平均平方为 1，减去均值平方后只剩 0.75。**二阶矩和方差在这里相差四分之一。**

最后一行只连乘八个零点处的 sigmoid 导数，假设中间线性系数全为 1，且各层的偏置都使输入落在零点。真实网络还有权重、残差路径和归一化，不能用这一个乘积推断整网梯度。

**动手检查。** 把第三格的内容从 3 换成 $-3$，保持上游梯度为 1。先列出三列中会翻转符号的两列，再逐格复算。

::: warning 常见误区
- 零输出对应的偏导取决于函数和输入支路。
- 逐元素激活只需逐点乘斜率，softmax 反传还要考虑分母的共同变化。
- 对齐中间宽度会让门控层使用更多参数。比较架构时应说明预算。
:::

## 本章结论

先看函数在哪些输入上改变斜率，再沿每条支路传一次梯度。这个办法既解释了零输出的门为什么还能学习，也能从乙的概率变化恢复上一节的损失梯度。

## 检查理解

<details><summary>1 · 三个等距输入的输出为 2、3、5，仿射层能精确拟合吗？</summary>

二阶差分是 $2-2\times3+5=1$，任何一维仿射函数在等距点上的二阶差分都为零。

</details>

<details><summary>2 · 负输入为 −4，Leaky ReLU 负侧斜率为 0.1，上游梯度为 3，传回多少？</summary>

局部导数是 0.1，传回 $3\times0.1=0.3$，输出值则为 $-0.4$。

</details>

<details><summary>3 · SiLU 在零点的斜率为什么为一半？</summary>

乘积求导后第二项含有因子 $x$，在零点消失，第一项为 $\sigma(0)=1/2$。

</details>

<details><summary>4 · 在 −1 处给 GELU 一个正的微小扰动，输出先往哪边走？</summary>

局部斜率约为 $-0.0833$，输出先减小。SiLU 在同一点的斜率约为 $0.0723$。

</details>

<details><summary>5 · 门输入为零，内容为 −3，上游为 2，门梯度是多少？</summary>

$2\times(-3)\times0.5=-3$。内容梯度仍为零。

</details>

<details><summary>6 · 乙的分数上调 0.01，甲的概率一阶近似变化多少？</summary>

第二列第一项为 $-0.18$，乘以 0.01 得 $-0.0018$。有限变化仍有高阶误差。

</details>

<details><summary>7 · 所有分数同时上调，雅可比会给出什么？</summary>

$J\mathbf 1=p-p(p^\top\mathbf 1)=0$，与 softmax 的平移不变性一致。

</details>

<details><summary>8 · ReLU 后二阶矩保持不变，为什么方差变小了？</summary>

整流输出的均值通常为正。方差还要减去均值的平方，实验中减掉了 $0.5^2$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/02-Activation-Functions/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/02-Activation-Functions/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/02-Activation-Functions/exercises.ipynb)。
- [Shazeer · Transformer 中的 GLU 变体](https://arxiv.org/abs/2002.05202) · [站内延伸 · 反向传播](./backpropagation.md)。

下一节：[13.3 归一化方法](./normalization-techniques.md)。
