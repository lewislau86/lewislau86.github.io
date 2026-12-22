---
title: "9.5 · 费舍尔信息"
description: "从伯努利得分的平方期望推导费舍尔信息，区分期望、观测与经验量，用局部 KL 检查自然梯度在两种坐标下的表现。"
pageClass: math-book
outline: 2
---

# 9.5 · 费舍尔信息

[全书目录](./index.md) · [上一节](./cross-entropy.md) · [术语表](./glossary.md) · [下一节](./floating-point-arithmetic.md)

::: tip 本章学习目标
能用得分计算标量和矩阵信息，说明它与海森矩阵相等的条件，推导 KL 的局部二次近似，并用两套参数坐标核对自然梯度。

**前置：** [9.4 交叉熵](./cross-entropy.md) · [7.2 估计理论](./estimation-theory.md) · [8.3 二阶方法](./second-order-methods.md)。

**实践方式：** [fisher-information.ipynb](/math-for-llms/notebooks/fisher-information)（打开实验室可逐格运行） · <a href="/math-for-llms/code/fisher-information.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

把甲的预测概率从 $0.60$ 调到 $0.61$，再把另一台模型从 $0.98$ 调到 $0.99$。参数都只动了一个百分点，哪一台的输出分布变化更大？

先看乙。第一台给乙的概率从四成降到三成九，第二台却把乙的概率减半。相同的参数位移，对分布的影响可以相差很远。我们想在出发点就估出这种敏感程度，省得每个方向都试走一次。

## 1. 先问一条观察支持往哪边走 {#score}

只看一个固定前缀。设 $Y=1$ 表示甲，$Y=0$ 表示乙，甲的概率为参数 $p$，取值在零和一之间。一次观察的对数似然为

$$
\ell(p;y)=y\ln p+(1-y)\ln(1-p).
$$

对参数求导得到**得分函数**（score function）。它记录提高一点参数时，这条观察的对数似然如何变化。

$$
s_p(y)=\frac{y}{p}-\frac{1-y}{1-p}
=\frac{y-p}{p(1-p)}.
$$

看到甲时得分为正，支持调高 $p$。看到乙时得分为负。在 $p=0.6$ 处，乙比较少见，一次乙给出的反向信号也更强。若由模型自己生成观察，两种方向平均下来恰好抵消。

$$
\mathbb E_p[s_p]=p\frac1p+(1-p)\frac{-1}{1-p}=0.
$$

直接平均得不到强弱，改为平方后再平均。这个二阶矩就是单次观测的费舍尔信息（Fisher information）。在均值为零时，它也是得分的方差。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/fisher-information.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/fisher-information.py" download>下载完整脚本</a>后运行 `python fisher-information.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/fisher-information.py)。
:::

<<< @/public/math-for-llms/code/fisher-information.py#score

```text
得分 +1.666667，-2.500000，信息 4.166667
```

手算可以消掉一个概率因子，得到

$$
F_p=\frac1p+\frac1{1-p}=\frac1{p(1-p)}.
$$

它在 $p=0.5$ 处最小，靠近边界时变大。这个判断依赖于使用概率本身作坐标。稍后换成模型输出的原始分数，会看到完全相反的数值趋势。

## 2. 为什么它也是一条损失曲线的曲率 {#local}

把出发点固定为 $p$，只移动用来打分的模型，令新概率为 $p+d$。在第 9.4 节的交叉熵里减掉不随 $d$ 变化的真实熵，留下以奈特计的 KL。

$$
K(d)=-p\ln(1+d/p)
-(1-p)\ln(1-d/(1-p)).
$$

在 $d=0$ 处，两张分布相同，$K(0)=0$。一阶导数是 $-p/(p+d)+(1-p)/(1-p-d)$，代入零也消失。再求一次导数得 $K''(0)=F_p$。于是

$$
D_{\mathrm{KL}}(P_p\Vert P_{p+d})
=\frac12 F_p d^2+O(d^3).
$$

这说明信息量给出了每单位参数位移在局部引起的二阶代价。拿上一节的六四开和八二开试一下，差了 $0.2$，这个步长足够小吗？

<<< @/public/math-for-llms/code/fisher-information.py#local

```text
步长 0.20：KL 0.1046496，二次项 0.0833333，相对误差 20.37%
步长 0.10：KL 0.0225824，二次项 0.0208333，相对误差 7.75%
步长 0.05：KL 0.0053869，二次项 0.0052083，相对误差 3.32%
步长 0.02：KL 0.0008434，二次项 0.0008333，相对误差 1.20%
步长 0.01：KL 0.0002095，二次项 0.0002083，相对误差 0.58%
```

![从六成出发，步长由 0.20 缩至 0.01，二次近似的相对误差从约两成降到百分之一以内。](/math-for-llms/figures/fisher-information.svg)

图上横向长度表示相对误差，按步长从大到小排列。原始 KL 本身也在变小，只比较绝对差很容易高估近似的精度。代码用 `log1p` 保留小增量，仍要留意极小步长下两个一次项相消所带来的浮点误差。

<MathSteps lesson="fisher-information" title="用两倍 KL 除以步长平方">每走一步都缩小位移。观察说明里的比值如何接近第一格算出的费舍尔信息。</MathSteps>

回到开头，$p=0.98$ 时，$F_p$ 约为 $51.02$，远大于 $0.60$ 处的 $4.17$。但 $0.01$ 已经走掉离右边界的一半距离，可以直接把两组起点和步长代进 `divergence` 检查。

```text
起点 0.60，增加一个百分点：KL 0.0002095 nat
起点 0.98，增加一个百分点：KL 0.0039136 nat
```

第二台模型的实际 KL 约为第一台的十九倍。局部近似的好坏要看位移相对于剩余概率有多大。

## 3. 一份数据上为什么有三种“曲率” {#compare}

一般参数向量记为 $\theta$，得分是列向量 $s_\theta(y)=\nabla_\theta\ln p_\theta(y)$。对归一化条件 $\int p_\theta(y)\,dy=1$ 求一次导数，利用 $\nabla p=p\,s$，得到 $\mathbb E_\theta s=0$。再求一次导数就有

$$
F(\theta)=\mathbb E_\theta[ss^\top]
=-\mathbb E_\theta[\nabla_\theta^2\ln p_\theta(Y)].
$$

这个推导需要能交换求导与积分，典型充分条件包括支撑固定、导数可积并受适当控制。若支撑随参数移动，例如均匀分布在 $[0,\theta]$ 上，忽略积分上限的变化就会出错。

给定一批记录时，有三种常见算法。为使数值可比，下表都按单条观测的尺度写。

| 名称 | 怎么算 | 由谁决定标签权重 |
| --- | --- | --- |
| 期望费舍尔信息 | 对单样本得分外积取期望 | 当前模型 |
| 观测信息 | 负对数似然的海森矩阵取样本平均 | 手中记录 |
| 经验费舍尔矩阵 | 各条样本的得分外积取平均 | 手中记录 |

换到对数几率 $z=\ln[p/(1-p)]$，有 $dp/dz=p(1-p)$，所以 $s_z=y-p$。单条负对数似然对 $z$ 的二阶导数是 $p(1-p)$，与标签无关。把第七章的十六次甲、四次乙放回去，参数仍停在 $p=0.6$。

<<< @/public/math-for-llms/code/fisher-information.py#compare

```text
对数几率：期望 0.240000，观测 0.240000，经验 0.200000
概率坐标：观测 3.472222
```

经验量用的是 $0.8(1-0.6)^2+0.2(0.6)^2=0.20$。模型期望则把第一个权重换回 $0.6$，得到 $0.24$。观测信息这次恰好等于期望值，原因是对数几率坐标下二阶导数与标签无关。换回概率坐标，观测值为 $3.472222$，已经和 $4.166667$ 分开了。

还要区分“逐条平方再平均”和“平均后再平方”。在拟合点上，整批平均梯度可以接近零，逐条梯度却仍然很大。后者才保留单个样本的波动。

## 4. 从一条观察到二十条观察

独立同分布时，对数似然相加，总得分也相加。把总得分平方展开，不同样本的交叉项因独立且均值为零而消失，所以 $n$ 次观察的总信息为 $nF_p$。对任意向量 $v$，还有 $v^\top Fv=\mathbb E[(v^\top s)^2]\ge0$，说明矩阵半正定。参数冗余时，某些方向完全不改变分布，矩阵可以不可逆。

信息量还可以给估计精度划一道界。设 $T$ 对 $p$ 无偏，对 $\mathbb E_p T=p$ 求导，可得 $\mathbb E_p[(T-p)s_{\mathrm{总}}]=1$。由柯西–施瓦茨不等式，

$$
\operatorname{Var}_p(T)\ge\frac1{nF_p}
=\frac{p(1-p)}{n}.
$$

这就是本例的 Cramér–Rao 下界。独立伯努利样本的甲比例恰好达到它。换成有偏的平滑估计量或同一条相关序列，不能原封不动地套这条式子。

```text
20 次独立观测：总信息 83.333333，方差下界 0.012000
```

多参数下可以把同一思路用于不同方向。例如正态模型以均值 $\mu$ 和标准差 $\sigma$ 为参数，两维得分分别为 $(x-\mu)/\sigma^2$ 和 $-1/\sigma+(x-\mu)^2/\sigma^3$。利用中心三阶矩为零、四阶矩为 $3\sigma^4$，得到单样本信息矩阵 $\operatorname{diag}(1/\sigma^2,2/\sigma^2)$。若改用方差作参数，第二个数也要重新换算。

## 5. 换坐标以后，哪一个量保持不变 {#natural}

概率坐标的 $F_p$ 在两端很大，对数几率坐标的 $F_z=p(1-p)$ 却在两端很小。原因是靠近饱和区，同样的分数变化只能推动很小的概率变化。若 $\theta$ 是新参数 $\phi$ 的函数，雅可比矩阵为 $J$，由得分的链式法则得到

$$
F_\phi=J^\top F_\theta J,\qquad
d\theta^\top F_\theta d\theta=d\phi^\top F_\phi d\phi.
$$

保持不变的是同一个分布变化对应的局部长度。这个长度给出 Fisher–Rao 度量。在非退化的参数族上，体积元含有因子 $\sqrt{\det F}$，据此构造的 Jeffreys 先验在光滑可逆换坐标下保持一致。伯努利例子里，密度正比于 $1/\sqrt{p(1-p)}$，归一化后是 $\operatorname{Beta}(1/2,1/2)$。一般模型还得检查能否归一化。

现在想降低样本交叉熵，梯度记为 $g$。在局部 KL 预算 $\frac12d^\top Fd\le\varepsilon$ 内，让一阶变化 $g^\top d$ 尽量小。引入约束乘子可得 $g+\lambda Fd=0$。若 $F$ 正定，下降方向为 $-F^{-1}g$，这就是自然梯度的方向。

<<< @/public/math-for-llms/code/fisher-information.py#natural

```text
概率方向 0.200000，对数几率方向 0.833333
直接更新 0.700000，映回概率 0.694689
```

把第二个方向乘上 $dp/dz=0.24$，正好还原第一个方向。若两边各走半步再换算终点，结果差了一点。两套坐标对同一条切向量的表达一致，沿各自坐标轴直走有限距离时，非线性变换的高阶项就显出来了。把 `eta` 缩小十倍，观察两个终点的差距。

## 6. 在神经网络里，先确认求导对象

大模型无法轻易存下完整信息矩阵。K-FAC 按层近似矩阵块，用较小矩阵的 Kronecker 积表示曲率结构。持续学习中的 EWC 常取旧任务信息矩阵的对角近似，给参数偏离旧值的平方加权。用真实标签估出来的经验量会受样本分布影响，报告时应写清估计方法。数值求解时还常加入阻尼，缓解接近奇异的方向造成的过大更新。

生成模型也常说得分，那里可能指 $\nabla_x\ln p(x)$，求导变量是**输入**。例如 Fisher 散度的一种定义是 $\tfrac12\mathbb E_P\|\nabla_x\ln p-\nabla_x\ln q\|^2$，比较两个密度在相同位置的斜率。对满足正则条件的连续变量以及独立标准高斯噪声 $Z$，de Bruijn 恒等式把 $X+\sqrt t Z$ 的微分熵对噪声方差 $t$ 的导数，联系到输入得分平方范数期望的一半。这里用自然对数，且 $t>0$。它与本节开头对伯努利参数求导的对象不同。

::: warning 常见误区
- 得分均值为零是对当前模型求期望的结论。手头这批记录的平均得分可以偏离零。
- 经验费舍尔矩阵通常不同于损失的海森矩阵。模型期望下的恒等式有正则条件。
- 局部 KL 只保留二阶项，换坐标后的有限步更新也不保证到达同一个终点。
:::

## 本章结论

从六四开的词频出发，熵告诉我们平均要付多少，KL 算出用错概率的代价，互信息量出上文的价值，交叉熵把代价写成训练目标。把新模型一点点移离旧模型，KL 最先留下的二次项就由费舍尔信息决定。它把估计精度和优化步长放到了同一把局部尺度上。

## 检查理解

<details><summary>1 · 看到乙时，为什么概率坐标的得分是负的？</summary>

乙的对数似然为 $\ln(1-p)$，调高甲的概率会让乙更难出现，导数为 $-1/(1-p)$。

</details>

<details><summary>2 · 得分的期望为零，信息为什么可以很大？</summary>

正负得分会在平均时相消。信息取平方再平均，保留波动。

</details>

<details><summary>3 · KL 展开式里为什么没有一次项？</summary>

两张分布重合时 KL 在参数内部取得最小值，对移动参数的一阶导数为零。

</details>

<details><summary>4 · 把 KL 换成比特，公式要改哪里？</summary>

按自然对数定义的 $F$ 保留不动，二次项整体除以 $\ln2$。

</details>

<details><summary>5 · 甲的频率为八成，模型给六成，经验量为什么是 0.20？</summary>

在对数几率坐标下，按数据频率计算 $0.8\times0.4^2+0.2\times0.6^2=0.20$。

</details>

<details><summary>6 · 独立样本数翻四倍，方差下界和标准差下界怎样变？</summary>

总信息翻四倍，方差下界变成四分之一，标准差下界变成一半。

</details>

<details><summary>7 · 费舍尔矩阵半正定，为什么还可能求不了逆？</summary>

若某个非零方向上得分投影恒为零，该方向的二次型为零，矩阵有零特征值。

</details>

<details><summary>8 · 自然梯度在两套坐标下走半步为何有偏差？</summary>

雅可比只描述局部线性变化。有限步映射时还会出现二阶及更高阶的差异。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/05-Fisher-Information/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/05-Fisher-Information/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/05-Fisher-Information/exercises.ipynb)。
- 站内延伸：[7.4 贝叶斯推断](./bayesian-inference.md) · [8.4 约束优化](./constrained-optimization.md)。

下一章：[10.1 浮点运算](./floating-point-arithmetic.md)。目标词的概率舍入成零以后，怎样算出它的负对数概率？
