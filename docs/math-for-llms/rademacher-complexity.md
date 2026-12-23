---
title: "21.5 · 拉德马赫复杂度"
description: "给四个固定输入抛四枚公平硬币，穷举十六种符号，手算阈值类的经验拉德马赫复杂度，再从对称化走到线性模型的范数界。"
pageClass: math-book
outline: 2
---

# 21.5 · 拉德马赫复杂度

[全书目录](./index.md) · [上一节](./generalization-bounds.md) · [术语表](./glossary.md) · [下一节](./structural-causal-models.md)

::: tip 本章学习目标
能正确安排取最大值与求期望的顺序，手算小样本的经验拉德马赫复杂度，理解对称化、有限类界和线性范数界怎样控制泛化差距。

**前置：** [21.2 VC 维](./vc-dimension.md) · [21.4 泛化界](./generalization-bounds.md)。

**实践方式：** [rademacher-complexity.ipynb](/math-for-llms/notebooks/rademacher-complexity)（打开实验室可逐格运行） · <a href="/math-for-llms/code/rademacher-complexity.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

把四张光强记录卡摆在桌上，遮住值班员写的答案。每张卡抛一次硬币，正面写 $+1$，反面写 $-1$。允许你先看完四枚硬币，再挑一个最合适的报警阈值。每猜对一张得 1 分，猜错一张扣 1 分，最后除以 4。

若四张卡依次写着 $+,-,+,-$，怎样移动阈值才能拿到正分？先在纸上把切点从最左端移到最右端。每次移动只会改变一张卡的预测。

## 1. 先看符号，再挑规则 {#game}

固定输入为 1、2、3、4。仍然只允许向右阈值，左边预测负，右边预测正。用 $t$ 表示有几张卡被判成负。切点从 0 走到 4 时，逐项相乘再平均。

| 切点 | 预测 | 和交替符号相同的个数 | 得分 |
| ---: | --- | ---: | ---: |
| 0 | `++++` | 2 | 0 |
| 1 | `-+++` | 1 | −0.5 |
| 2 | `--++` | 2 | 0 |
| 3 | `---+` | 1 | −0.5 |
| 4 | `----` | 2 | 0 |

原来最高只能拿零分。若允许一个连续区间为正，只圈第一张卡，预测 `+---`，四张里就能对三张。若允许对每个互异输入随意指定预测，连交替符号也可以全部猜中。

::: info 动手核对
以下代码与输出来自本站[中文实验](./notebooks/rademacher-complexity.md)。在实验室选择「运行全部」，或<a href="/math-for-llms/code/rademacher-complexity.py" download>下载完整脚本</a>后运行 `python rademacher-complexity.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/rademacher-complexity.py)。
:::

<<< @/public/math-for-llms/code/rademacher-complexity.py#score

```text
四类预测向量数 [2, 5, 11, 16]
交替符号下五个阈值的得分 [0.0, -0.5, 0.0, -0.5, 0.0]
各类最高分 [0.0, 0.0, 0.5, 1.0]
```

程序依次比较常数、向右阈值、单区间、任意二元函数。常数类包含全正和全负两种选择。输出第一行数的是这些类在四个互异输入上能给出的不同预测向量，第二行逐个核对上表，第三行让四类规则各交一份最好成绩。

## 2. 把十六局全部打完 {#exact}

独立、等概率取 $+1$ 或 $-1$ 的随机变量叫拉德马赫变量（Rademacher variable）。固定输入样本 $S=(x_1,\ldots,x_n)$，给定实值函数类 $\mathcal F$，本节采用以下经验复杂度定义。

$$
\widehat{\mathfrak R}_S(\mathcal F)
=\mathbb E_\sigma\left[
\sup_{f\in\mathcal F}\frac1n
\sum_{i=1}^n\sigma_i f(x_i)\right].
$$

从内往外读。先算一个函数与这一组符号的平均乘积，再为这组符号选择最高分，最后对符号求平均。若先固定函数再平均符号，每一项期望都为零，这样就看不出类与类之间的差异了。

本节在上确界里不取绝对值，归一化系数为 $1/n$。若另一本书用了绝对值，相当于把所有函数的相反数也加入竞争。对不封闭于取负的向右阈值类，两种结果可能不同。还有些定义在外面乘 2，读定理时要把系数一起核对。

<<< @/public/math-for-llms/code/rademacher-complexity.py#exact

```text
最高分频数 [(0.0, 2), (0.5, 9), (1.0, 5)]
有限类上界 0.89706
```

四张卡只需要枚举 $2^4=16$ 局。五个阈值向量各能精确命中一种标记，因此有五局得满分。九局只错一项，另两局最多对一半。于是

$$
\widehat{\mathfrak R}_S(\mathcal H_{\rm threshold})
=\frac{2\times0+9\times0.5+5\times1}{16}
=\frac{19}{32}=0.59375.
$$

<MathSteps lesson="rademacher-complexity" title="按顺序翻开十六组符号">五根柱子从左到右对应切点 0 到 4，零线下方表示负分。每一帧先找最高柱，平局取最左切点。最后一帧的累计均值才是完整枚举的结果。</MathSteps>

再看开头的疑问。交替排列虽然难，另一些符号只需一次切换就能全中。VC 维问能否覆盖**每一种**标记，这里还给只差一两项的预测记分。对正负一预测，得分等于 $1-2\times$ 错误比例，因此也能从平均最少错几张来理解它。

## 3. 输入重复时，为什么连任意函数也未必拿到满分 {#duplicates}

把四张卡的输入换成 1、1、3、3，仍然每张独立抛硬币。前两张若符号相反，同一个确定性函数只能给它们相同预测，一对一错刚好抵消。

```text
读数 [1, 2, 3, 4] 复杂度 [0.375, 0.59375, 0.84375, 1.0]
读数 [1, 1, 3, 3] 复杂度 [0.375, 0.4375, 0.5, 0.5]
读数 [2, 2, 2, 2] 复杂度 [0.375, 0.375, 0.375, 0.375]
```

![三组四张卡的精确经验复杂度对照表。输入全部相同时，常数、向右阈值、单区间和任意函数四行都等于 0.375。](/math-for-llms/figures/rademacher-complexity.svg)

沿着最下面一行手算。每一对相同输入有一半机会符号一致，函数可以两张都猜对，贡献 2 分。另一半机会相反，贡献零。两对合计期望为 2 分，除以四张卡，得到 0.5。

若四张卡输入完全相同，所有类在这批数据上都只剩下全正和全负。令 $J$ 表示正号个数，挑多数一边就能得到 $|2J-4|/4$。全同号有两局，三比一有八局，二比二有六局。所以均值为 $(2+8/2)/16=0.375$。

这里没有改变任何一类在整个输入空间上的 VC 维，变化来自当前样本。若再把输入样本本身也按总体分布反复重抽并平均，才得到期望拉德马赫复杂度

$$
\mathfrak R_n(\mathcal F)=
\mathbb E_{S\sim\mathcal D^n}[\widehat{\mathfrak R}_S(\mathcal F)].
$$

## 4. 枚举太贵时，先给一个上界 {#massart}

样本量一大，$2^n$ 局就打不完了。假设在当前样本上只出现 $M$ 个不同的函数值向量，构成集合 $V$，每个向量的二范数至多为 $A$。Massart 有限类引理给出

$$
\widehat{\mathfrak R}_S(\mathcal F)
\le\frac{A\sqrt{2\ln M}}n.
$$

证明只需跟踪一个向量的随机得分。对任意 $\lambda>0$，独立符号使指数矩可以逐项相乘。

$$
\mathbb E_\sigma e^{\lambda\langle\sigma,v\rangle}
=\prod_i\cosh(\lambda v_i)
\le e^{\lambda^2\|v\|_2^2/2}.
$$

令 $T=\max_{v\in V}\langle\sigma,v\rangle$。用 Jensen 不等式把期望移进指数，再把最大的指数项放宽成所有指数项之和，得到

$$
e^{\lambda\mathbb E T}\le\mathbb E e^{\lambda T}
\le M e^{\lambda^2 A^2/2}.
$$

两边取对数再除以 $\lambda$，右端变成 $(\ln M)/\lambda+\lambda A^2/2$。让两项相等，再除以样本数，就得到所列上界。若只有一个向量，其得分期望直接为零。

四点阈值类有 $M=5$，每个向量的长度是 $\sqrt4=2$，代入得到约 0.89706，比精确值 0.59375 大。这里可以数当前样本上的向量，因为这一步只对**固定样本之后新抛的硬币**取期望。

也可以随机抽一些符号局来估计。下面每轮抽 512 组，使用种子 7、17、27。每个种子下四类函数共用同一批符号。报告三轮均值和最小、最大估计值。

```text
常数  均值 0.37598  范围 0.35938 至 0.40137
阈值  均值 0.58203  范围 0.57129 至 0.59570
区间  均值 0.84017  范围 0.83496 至 0.84570
自由  均值 1.00000  范围 1.00000 至 1.00000
```

阈值类的三轮平均约为 0.582。范围描述这三次计算的波动，不能当作置信区间。更大的函数类若只用训练算法找一个高分解，算到的分数可能低于真正的上确界。把这种近似最大值直接当成复杂度上界，会让保证失去依据。

## 5. 无穷多个线性打分函数怎样算 {#linear}

固定一批向量 $x_i$，只允许权重满足 $\|w\|_2\le B$。线性函数 $f_w(x)=w^\top x$ 的有符号总分可以写为 $w^\top\sum_i\sigma_i x_i$。对给定符号，最好的权重沿着向量和的方向取满长度，向量和为零时所有权重得分都为零。因此

$$
\widehat{\mathfrak R}_S(\mathcal F)
=\frac Bn\mathbb E_\sigma\left\|\sum_i\sigma_i x_i\right\|_2
\le\frac Bn\sqrt{\sum_i\|x_i\|_2^2}.
$$

最后一步先把长度的平均放宽成均方根。展开平方后，只要 $i\ne j$，就有 $\mathbb E[\sigma_i\sigma_j]=0$，全部交叉项消失。若每个输入长度至多为 $L$，进一步有 $BL/\sqrt n$。

这解释了上一节的间隔项。固定标签 $y_i\in\{-1,1\}$ 后，乘以 $y_i$ 只会翻转相应的随机符号。分段线性的间隔损失是 $1/\gamma$-Lipschitz 的。收缩引理允许我们用打分类的复杂度乘上这个变化率来控制损失类的复杂度。必要时先减去损失在零点的值，固定平移在符号期望中会消掉。

若在冻结的文本表示上拟合一层打分头，公式里虽没有显式写向量维度，特征长度和允许的权重范数却都可能随维度改变。若看过同一批标签才挑选编码器，分析单个固定表示上的打分头也会遗漏表示选择的代价。

## 6. 随机硬币怎样进入真实风险 {#symmetrize}

把对象换成损失函数类 $\mathcal G=\{z\mapsto\ell(h,z):h\in\mathcal H\}$，此时一条输入是完整记录 $z=(x,y)$。简记 $Pg$ 为总体平均，$P_Sg$ 为样本平均。再想象一份独立、同样大小的影子样本 $S'$。因为 $Pg=\mathbb E_{S'}P_{S'}g$，有

$$
\mathbb E_S\sup_g(Pg-P_Sg)
\le \mathbb E_{S,S'}\sup_g(P_{S'}g-P_Sg).
$$

右边允许看完两份样本再选函数，因此只会更大。接下来给每一对 $(Z_i,Z'_i)$ 抛一枚硬币，决定要不要交换。两份样本独立同分布，交换后联合分布不变，差值却可以逐项写成随机正负号乘原差值。

$$
\begin{aligned}
&\mathbb E_{S,S',\sigma}\sup_g
\frac1n\sum_i\sigma_i(g(Z'_i)-g(Z_i))\\
&\qquad\le 2\mathfrak R_n(\mathcal G).
\end{aligned}
$$

最后把两份样本拆开，各自取上确界。两项的期望相同，因为符号取反后分布不变。这一步叫**对称化**，也解释了系数 2 的来历。

对预先确定、满足通常可测性条件的函数类，若损失在 $[0,1]$ 内，替换一条记录最多让最大泛化差距变化 $1/n$，经验复杂度也至多变化 $1/n$。对这两个量分别用有界差分不等式，各留 $\delta/2$ 的失败预算，就得到以至少 $1-\delta$ 的概率同时对所有 $h$ 成立的一个版本。

$$
R(h)\le\widehat R_S(h)+2\widehat{\mathfrak R}_S(\mathcal G)
+3\sqrt{\frac{\ln(2/\delta)}{2n}}.
$$

系数 3 来自一次控制泛化差距、两倍控制经验复杂度。对正负一标签与预测，0–1 损失恰好是 $(1-yh(x))/2$。常数项在期望中消掉，$-y_i$ 可吸收进符号，故损失类经验复杂度是预测类的一半。四张卡的 0.59375 要先做这一步换算。即便换算正确，四个样本的置信项仍然可能超过 1，小实验的价值在于让每一步都能核对。

::: warning 常见误区
- 随机符号是额外引入的探针。用真实标签训练后得到的准确率回答的是另一个问题。
- 输入重复时，每张卡仍独立抛硬币。相同输入必须给出相同预测，这正是分数下降的原因。
- 复杂度取决于函数值的尺度。把打分乘十会让相应复杂度乘十，即使分类结果完全没变。
:::

## 本章结论

本章从“昨天全对，明天错多少”出发。PAC 写清失败事件，VC 维数清能实现的标记，偏差与方差拆开重复训练的误差，泛化界为筛选候选付出代价，拉德马赫复杂度又把样本的具体形状带回分析。

这些问题都围绕既定数据来源下的新预测。若值班员主动改变报警流程，接下来收集到的记录也可能随之改变。下一章从一次检索决策出发，区分“观察到某个选择”与“主动指定这个选择”。

## 检查理解

<details><summary>1 · 为什么不能先对每个固定函数的得分求期望，再比较谁最高？</summary>

每个固定函数的有符号平均得分期望都为零。先看符号再选函数，才能度量按这批符号调整预测的能力。

</details>

<details><summary>2 · 只有一个固定函数时，按本节定义复杂度是多少？</summary>

为零。即便它在某一局得了负分，所有符号平均后也会抵消。若在定义中加绝对值，结论会改变。

</details>

<details><summary>3 · 四张卡中只错一张，得分是多少？</summary>

三张各加 1，一张扣 1，合计 2，除以 4 得 0.5。

</details>

<details><summary>4 · 向右阈值的平均最高分为 0.59375，对应平均最少错几张？</summary>

得分为 $1-2k/4$，其中 $k$ 是该局最少错误数。取平均后解得 $2(1-0.59375)=0.8125$ 张。

</details>

<details><summary>5 · 若任意函数遇到两个相同输入和另外两个互异的新输入，复杂度是多少？</summary>

重复的一对平均贡献 1 分，两个单独输入都可拿满分，共 3 分。除以 4 得 0.75。

</details>

<details><summary>6 · 为什么线性类的范数上界随样本数按平方根缩小？</summary>

独立符号使不同项的内积在期望中消失。每项长度有界时，向量和的均方根至多按 $\sqrt n$ 增长，再除以 $n$。

</details>

<details><summary>7 · 阈值预测类在四个互异点上的 0–1 损失类经验复杂度是多少？</summary>

在正负一编码下为 $0.59375/2=0.296875$。这里把预测类的复杂度换成了损失类的复杂度。

</details>

<details><summary>8 · 把符号抽样次数从五百提高到五万，能缩小真实评估集太小带来的置信项吗？</summary>

不能。更多硬币只能帮助估计给定样本的复杂度。置信项里的 $n$ 是独立数据记录数。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/21-Statistical-Learning-Theory/05-Rademacher-Complexity/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/21-Statistical-Learning-Theory/05-Rademacher-Complexity/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/21-Statistical-Learning-Theory/05-Rademacher-Complexity/exercises.ipynb)。
- Bartlett 与 Mendelson，[Rademacher and Gaussian Complexities: Risk Bounds and Structural Results](https://www.jmlr.org/papers/v3/bartlett02a.html)。
- 站内回顾：[21.2 增长函数](./vc-dimension.md#growth) · [21.4 间隔与范数](./generalization-bounds.md#complexity)。

下一节：[22.1 结构因果模型](./structural-causal-models.md)。
