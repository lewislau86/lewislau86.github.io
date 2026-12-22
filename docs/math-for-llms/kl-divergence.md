---
title: "9.2 · KL 散度"
description: "用两本甲乙码表推导 KL 散度，从支撑集、方向和链式法则追到知识蒸馏、变分推断及带参考策略的奖励优化。"
pageClass: math-book
outline: 2
---

# 9.2 · KL 散度

[全书目录](./index.md) · [上一节](./entropy.md) · [术语表](./glossary.md) · [下一节](./mutual-information.md)

::: tip 本章学习目标
能根据采样来源确定 KL 的方向，证明非负性，处理零概率，分解序列上的额外开销，并推导奖励约束下的最优策略。

**前置：** [9.1 熵](./entropy.md) · [7.2 估计理论](./estimation-theory.md)。

**实践方式：** [kl-divergence.ipynb](/math-for-llms/notebooks/kl-divergence)（打开实验室可逐格运行） · <a href="/math-for-llms/code/kl-divergence.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

甲实际占六成，你却给了它八成概率。第一条消息恰好是甲。用你的码表只需付 $-\log_2 0.8$ 比特，比用真实概率还省。那为什么大家都说，偏离真实分布会多花空间？

先别急着换码表。留下这张便宜的账单，等乙也来结算。

## 1. 哪个分布决定出现次数 {#direction}

沿用上一节的理想码长，暂时忽略取整。真实分布为 $P=(0.6,0.4)$，模型为 $Q=(0.8,0.2)$。看到 $x$ 时，多付的比特数是两个负对数之差。

$$
\Delta(x)=-\log_2 q(x)+\log_2 p(x)
=\log_2\frac{p(x)}{q(x)}.
$$

甲省下约 $0.415$ 比特。乙的概率被砍掉一半，每次都要多付整整一比特。假如一百次里正好有六十次甲、四十次乙，甲合计省下约 $24.9$ 比特，乙合计多付 $40$ 比特。摊到每次，多付约 $0.151$ 比特。

**先写抽样分布，再写用来打分的分布。** 用第一个分布做期望，就得到 Kullback–Leibler 散度，也叫相对熵。

$$
D_{\mathrm{KL}}(P\Vert Q)
=\sum_{x:p(x)>0}p(x)\log_2\frac{p(x)}{q(x)}.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/kl-divergence.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/kl-divergence.py" download>下载完整脚本</a>后运行 `python kl-divergence.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/kl-divergence.py)。
:::

<<< @/public/math-for-llms/code/kl-divergence.py#divergence

```text
甲 -0.249022，乙 +0.400000 bit
正向 0.150978，反向 0.132030 bit
```

第一行已经乘上了真实占比。若真的换成从 $Q$ 采样，再拿 $P$ 计费，比例要倒过来，权重也要换成八二开。反向的结果依然为正，数值却不同。只写“模型与参考的 KL”容易歧义，最好把两者的顺序、采样来源和对数底都写出来。

## 2. 把一个概率压到零 {#support}

把模型给甲的概率从 $0.5$ 一路升到 $1$。在 $0.6$ 处两张码表相同。再往右走，甲越来越便宜，乙每次付出的代价却没有上限。

![模型给乙的概率趋近零，正向散度持续增长，反向散度趋近有限值。](/math-for-llms/figures/kl-divergence.svg)

图中两列共用同一把比特尺。最后一行的无穷大单独标记。反向是在模型分布下采样，当它只生成甲时，只需算 $\log_2(1/0.6)$。

<MathSteps lesson="kl-divergence" title="把八二开继续推向确定预测">选到模型给甲 0.99 的一帧，先猜下一帧两种方向各会怎样变化，再走最后一步。</MathSteps>

离散情形只需检查三类格子。

| 真实概率 | 模型概率 | 正向贡献 |
| --- | --- | --- |
| 零 | 任意 | 零，这一项不进入期望 |
| 正 | 正 | 用对数差计算，可以为负 |
| 正 | 零 | 正无穷，模型排除了实际可能发生的结果 |

一般写作 $P\ll Q$，即 $Q$ 认为不可能的事件，$P$ 也认为不可能。有限词表上，这足以保证 KL 有限。连续情形把和换成 $\int p\log(p/q)$，还得检查尾部积分。把概率下限强行截到某个小数会改变被评估的模型，若有意做平滑，需要重新归一化并报告规则。

## 3. 为什么便宜的格子永远抵不过全部账单

换成自然对数证明，最后除以 $\ln2$ 就能回到比特。设 $S$ 为 $p>0$ 的那些格子，先假设在这些格子上 $q$ 也为正。因为 $-\ln u$ 是严格凸函数，用 Jensen 不等式把平均移到对数里面。

$$
\begin{aligned}
D_{\mathrm{nat}}(P\Vert Q)
&=\mathbb E_P[-\ln(q/p)]\\
&\ge -\ln \mathbb E_P[q/p]\\
&=-\ln\sum_{x\in S}q(x)\ge0.
\end{aligned}
$$

最后一步常被漏掉。假如 $Q$ 还给 $S$ 之外留了质量，那么和会小于一。要两次都取等号，先得让 $q/p$ 在 $S$ 上恒定，再让 $Q$ 的质量全部落在 $S$ 上。归一化迫使比例为一，恰好就是 $P=Q$。

也可以从几何上看。在单纯形内部取 $F(p)=\sum p_i\ln p_i$。把 $F$ 在 $q$ 处的一阶切平面从 $F(p)$ 减去，常数项靠 $\sum_i(p_i-q_i)=0$ 抵消，剩下的就是以奈特计的 KL。这样的差叫 Bregman 散度，换一个切点会改变结果。它没有普通距离的对称性，一般也不满足三角不等式。

这还解释了上一节的编码下界。前缀码长度为 $\ell_i$，令 $Z=\sum_i2^{-\ell_i}\le1$，取 $q_i=2^{-\ell_i}/Z$。平均码长等于 $H(P)+D_{\mathrm{KL}}(P\Vert Q)-\log_2 Z$，后两项都非负。

## 4. 两位都猜八二开，损失会翻倍吗 {#chain}

真实序列继续按上一节的转移表生成。模型不看上文，每一位都给甲八成概率。两位的边缘分布都是六四开，直觉上或许会把单次的 $0.151$ 乘二。检查一下。

$$
\begin{aligned}
D(P_{XY}\Vert Q_{XY})&=D(P_X\Vert Q_X)\\
&\quad+\sum_x p(x)D(P_{Y\mid x}\Vert Q_{Y\mid x}).
\end{aligned}
$$

做法和熵的链式法则一样，把联合概率比分成边缘比和条件比。关键在第二项，条件散度必须按真实上文加权。

<<< @/public/math-for-llms/code/kl-divergence.py#chain

```text
首位 0.150978，次位 0.336255，合计 0.487232 bit
```

甲后面本来就是八二开，模型这时猜得完全正确。乙后面真实概率是三七开，它却仍猜八二开。后一种上文只占四成，已经足以让次位比首位多付约 $0.1853$ 比特。下一节会证明，这个差额正好是两个位置的互信息。

链式法则还说明，丢掉 $Y$ 后只比较 $X$，散度不会变大。若两套分布再经过同一个随机处理过程，给定输入后的处理规则完全一样，条件散度为零。对输入、输出联合分布先保留两者，再丢掉输入，就得到**数据处理不等式**。把词元合并成大类，很可能遮住原先类别内部的分歧。

## 5. 训练时究竟该往哪边算

给定固定训练数据，经验分布写作 $\hat P$。展开平均负对数似然，

$$
-\frac1n\sum_i\ln q_\theta(x_i)
=H_{\mathrm{nat}}(\hat P)+D_{\mathrm{nat}}(\hat P\Vert Q_\theta).
$$

第一项不随参数变。因此对离散数据做最大似然，等价于最小化从经验分布指向模型的 KL。第七章的二十次抽样里甲出现十六次，经验分布确实偏好八二开。这个最优值只回答训练样本上的问题。

知识蒸馏时把老师分布作为 $P$，学生作为 $Q$。正向 KL 会直接惩罚学生漏掉老师赋予明显质量的答案。反向 KL 由学生自己加权，更在意自己常输出的答案是否落在老师给低分的地方。若学生只能用一个窄峰逼近两个相隔很远的峰，反向目标可能只选其中一个。若学生能精确表示老师，两种方向的全局最优解相同。

变分推断里还会遇到连续分布。令 $P$、$Q$ 为均值 $\mu_p,\mu_q$、标准差 $\sigma_p,\sigma_q$ 的一维高斯。代入对数密度，利用 $\mathbb E_P[(X-\mu_q)^2]=\sigma_p^2+(\mu_p-\mu_q)^2$，得到

$$
D_{\mathrm{nat}}(P\Vert Q)=
\ln\frac{\sigma_q}{\sigma_p}+
\frac{\sigma_p^2+(\mu_p-\mu_q)^2}{2\sigma_q^2}-\frac12.
$$

把 $Q$ 换成标准正态，得到 VAE 中常见的 $\tfrac12(\mu_p^2+\sigma_p^2-1-\ln\sigma_p^2)$。对角高斯逐维相加。若编码器对每个输入都直接给出先验，这项可以降到零，同时潜变量也不再携带输入信息。重建质量和 KL 项要一起看。

## 6. 奖励越高，策略就该越确定吗 {#policy}

考虑只有两个动作的策略。参考分布 $R$ 仍为六四开，甲奖励一，乙奖励零。希望增加平均奖励，同时限制偏离参考策略的程度。下面改用自然对数，$\beta>0$。

$$
J(\pi)=\mathbb E_\pi[r]-\beta D_{\mathrm{nat}}(\pi\Vert R).
$$

把奖励移进对数，令 $Z=\sum_a R(a)e^{r(a)/\beta}$，再把权重除以 $Z$。

$$
\pi^*(a)=\frac{R(a)e^{r(a)/\beta}}{Z},
\qquad
J(\pi)=\beta\ln Z-\beta D_{\mathrm{nat}}(\pi\Vert\pi^*).
$$

于是非负性直接给出最优解。这里允许在参考支撑上自由选择分布，真实模型还受参数共享、采样和优化误差约束。代码先减去最大奖励，同一个缩放因子会在归一化时消掉。

<<< @/public/math-for-llms/code/kl-divergence.py#tilt

```text
最优策略给甲 0.917243，目标差 0.033537
```

目标差比较的是最优策略和八二开策略。把 `beta` 从 `0.5` 改成 `2`，奖励比值从 $e^2$ 降到 $e^{1/2}$，甲的概率应该回落。若参考策略把某个动作排除，有限的奖励再高也无法让这个公式给它正概率。

## 7. 只想比较两张分布时

若希望两个方向地位相同，可以取中点 $M=(P+Q)/2$，再平均 $D(P\Vert M)$ 和 $D(Q\Vert M)$，得到 Jensen–Shannon 散度。因为 $m_i\ge p_i/2$ 且 $m_i\ge q_i/2$，用比特计时上界为一。即使支撑完全分离，也可以计算。

```text
JS 0.034852 bit，总变差 0.200000
```

总变差 $\mathrm{TV}=\frac12\sum_i|p_i-q_i|$ 则表示单个事件概率之差的最大绝对值。实验还核对了 Pinsker 不等式 $2\mathrm{TV}^2\le D_{\mathrm{nat}}(P\Vert Q)$。若手里是以比特计的 KL，先乘 $\ln2$ 再代入。

::: warning 常见误区
- KL 的逐项贡献有正有负，证明非负性针对完整期望。
- 把两边对调时，分母、分子与采样权重一起换。只把对数取反得到的是原数的相反数。
- 实验中的码长按理想负对数计算，真正的文件大小还取决于编码器和额外元数据。
:::

## 本章结论

先决定从哪里采样，再问谁来打分。用八二开去描述六四开，每位多付约 $0.151$ 比特。对有记忆的序列，第二位还要承担忽略上文的代价。相同的分解也能用来理解蒸馏方向和参考策略约束。

## 检查理解

<details><summary>1 · 甲的贡献为负，程序是不是算反了？</summary>

甲被模型分配了更高的概率，用模型码表更便宜。完整期望仍然非负。

</details>

<details><summary>2 · 模型把乙概率设成零，哪一边发散？</summary>

真实分布给乙正概率，从真实分布指向模型的 KL 发散。反向不会抽到乙。

</details>

<details><summary>3 · 为什么 Jensen 证明中还要看支撑之外的质量？</summary>

若 $Q$ 在 $P$ 的支撑之外仍有质量，$\mathbb E_P[q/p]$ 就小于一，无法取等。

</details>

<details><summary>4 · 模型第二位改用真实条件分布，联合 KL 剩多少？</summary>

两行的条件散度都归零，只剩首位约 $0.150978$ 比特。

</details>

<details><summary>5 · 怎样用两组高斯检查公式的方向？</summary>

令两者均值相同、标准差分别为一和二。正向得到 $\ln2-3/8$，反向得到 $3/2-\ln2$，单位是奈特。

</details>

<details><summary>6 · 为什么最大似然不用先求真实分布的熵？</summary>

固定数据后，经验熵对模型参数是常数。优化经验交叉熵就能找到同一组最优参数。

</details>

<details><summary>7 · 给两个奖励都加十会改变最优策略吗？</summary>

两个未归一化权重会同乘 $e^{10/\beta}$，归一化后结果不变。

</details>

<details><summary>8 · 两个分布完全不重叠，JS 是多少？</summary>

中点在各自支撑上恰好给一半概率，每个方向都付一比特，平均也是一比特。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/02-KL-Divergence/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/02-KL-Divergence/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/09-Information-Theory/02-KL-Divergence/exercises.ipynb)。
- 站内延伸：[8.4 约束优化](./constrained-optimization.md) · [8.8 正则化方法](./regularization.md)。

下一节读 [9.3 互信息](./mutual-information.md)，把联合表和打乱顺序后的独立表放在一起。
