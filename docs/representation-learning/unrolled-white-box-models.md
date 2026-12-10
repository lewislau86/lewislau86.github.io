---
title: "第 12 章：展开优化与白盒 Transformer"
description: "从稀疏编码的近端梯度展开网络，再核对共享投影注意力与编码率梯度的关系。"
pageClass: representation-learning-course
prev:
  text: 第 11 章 · 压缩、信息与编码率
  link: /representation-learning/compression-and-coding
next:
  text: 第 13 章 · 词元与嵌入空间
  link: /representation-learning/token-embeddings
---

# 第 12 章：展开优化与白盒 Transformer

<a href="/representation-learning/notebooks/unrolled-white-box-models.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/unrolled-white-box-models.md)

[全书目录](./index.md#book-contents) · [上一章](./compression-and-coding.md) · [实验 notebook](./notebooks/unrolled-white-box-models.md)

::: tip 本章学习目标
- 从稀疏编码目标推导 ISTA 层，比较固定迭代与可学习展开。
- 用 autograd 核对投影编码率的解析梯度。
- 连接共享投影注意力、稀疏前馈与 CRATE 的白盒设计视角，并检查保证的边界。

**前置：** [第 11 章](./compression-and-coding.md)的 log-det 编码率及基础链式求导；注意力可补读 [TinyLLM](../tinyllm/index.md)。

**实践方式：** [notebook 与已执行输出](./notebooks/unrolled-white-box-models.md)，CPU 合成实验；比较报告 3 个种子的均值与最小／最大值。没有下载预训练模型或使用真实行情。
:::

前面的章节先选目标，再让通用网络去拟合。现在反过来：目标的一个优化步骤，本身能否成为一层网络？先从可以严格核对的 ISTA 开始，再走到 Transformer 式注意力。两组实验分别检查，不把结构相像直接当作定理成立。

<RepresentationLearningMap active="unrolled-white-box-models" />

::: info 代码只有一个来源
正文片段导入自<a href="/representation-learning/code/unrolled-white-box-models.py" download>完整独立脚本</a>。全部 imports、执行输出和 Plotly 交互图见 [notebook](./notebooks/unrolled-white-box-models.md)；安装与整包下载见[实验环境](./setup.md)。
:::


## 入门例子：一个数怎样经过软阈值

软阈值 $\mathcal S_{0.5}$ 把 −2、−0.2、0.8 分别变成 −1.5、0、0.3：小值归零，大值向零收缩。它适合鼓励许多坐标为零，这就是“稀疏”。L1 范数是各坐标绝对值之和。

把字典固定成标量 1、输入固定成 2，目标为 $\tfrac12(z-2)^2+0.5|z|$。从 $z=0$、步长 1 出发，先沿重构梯度走到 2，再做阈值 0.5，得到 1.5。一次“线性更新＋阈值”成为一层；重复五次就能展开为五层。

**第一遍读法：**先读这个数值步骤、第 2 节对照和第 6 节结论。第 3～5 节的编码率梯度、注意力与非负近端属于第二遍。谱范数用于限制合适步长；矩阵微分用于核对更新方向，两者不必在首遍全部推完。

在 notebook 修改阈值，观察输出稀疏性。固定算法的精确更新、把矩阵放开学习的网络、与注意力的结构联系是三层不同主张，下面会分别验证。

## 1. 一个目标怎样变成一层

设输入按行排列为 $X\in\mathbb R^{N\times8}$，字典 $D\in\mathbb R^{8\times12}$ 的列已归一化，稀疏代码为 $Z\in\mathbb R^{N\times12}$。固定字典，最小化

$$
F(Z;X)=\frac1N\sum_i\left[\frac12\|z_iD^\top-x_i\|_2^2+\lambda\|z_i\|_1\right],\quad\lambda=0.1.
$$

光滑部分的逐行梯度为 $(ZD^\top-X)D$。取 $L=\|D\|_2^2$、$\eta=1/L$，近端梯度更新是

$$
Z^{t+1}=\mathcal S_{\eta\lambda}\left(Z^t-\eta(Z^tD^\top-X)D\right),
\quad \mathcal S_a(u)=\operatorname{sign}(u)\max(|u|-a,0).
$$

这就是 ISTA：线性变换后接软阈值。固定目标、固定字典、合适步长时具有下降性质；这里不是泛指所有“像梯度更新”的网络都能下降。

展开括号得到 $\mathcal S_{\eta\lambda}(XW_x+Z^tW_z)$，其中 $W_x=\eta D$、$W_z=I-\eta D^\top D$。把矩阵与阈值变为可学习参数，固定迭代五次，就得到本章 LISTA 风格网络。五层共享参数，阈值用 softplus 保持正数，从 ISTA 参数附近初始化。

<<< @/public/representation-learning/code/unrolled-white-box-models.py#ista

## 2. 比较固定迭代、可学习展开与 MLP

模拟器每行生成 12 维代码，仅两个位置非零，再经字典映射成 8 维观测并加标准差 0.05 的噪声。训练／验证／合成测试为 1024／256／512，数据种子 1211／1212／1213，字典种子 1210。

真实代码仅在测试时用于计算代码 MSE，训练仅最小化上面的稀疏重构能量；这与用真代码监督的其他 LISTA 配方不同。

| 模型 | 推断方式 | 参数 | 本章预算 |
| --- | --- | --- | --- |
| ISTA5 | 固定五步 | 无学习参数 | 不训练 |
| ISTA100 | 固定一百步 | 无学习参数 | 不训练，较长推断参照 |
| learned_ista | 共享参数展开五步 | 252 | 400 次更新 |
| mlp | $8\to32\to12$，ReLU | 684 | 400 次更新 |

训练使用同一批次计划，批次 128，Adam 0.003；批次种子 1220，初始化 11、22、33。验证能量只记录，不调参、不选择检查点。固定更新次数不等于相同 FLOPs、参数量或推断时间，不能把这张表当通用架构性能排名。

<<< @/public/representation-learning/code/unrolled-white-box-models.py#train

五步可学习展开的测试能量约 0.165，低于固定五步约 0.211；固定一百步约 0.154，仍更低。代码 MSE 分别约 0.017、0.059、0.0075。学习可以把有限深度适配到当前数据，但没有超越所有迭代，也没有证明恢复唯一真代码。

固定 ISTA 的每层能量检查为非增；学习后的矩阵不再被约束为原梯度算子，不能沿用相同保证。原始 JSON 保存每个种子的展开层能量，便于逐层核对。

## 3. 从稀疏代码走向 token 的压缩

白盒模型的目标是给层的操作以可检查的含义。CRATE 的稀疏编码率缩减视角，把 token 集合的子空间压缩与坐标稀疏化结合起来。它与上面的标量样本稀疏编码存在联系，但并不是把 ISTA 的字典机械换成注意力就得到完整模型。

令 $Z\in\mathbb R^{n\times d}$ 是 token 集合，$U\in\mathbb R^{d\times p}$ 为列正交子空间，$V=ZU$。本章只检查单个投影编码率

$$
R_U(Z)=\frac12\log\det(I_p+\alpha V^\top V),\qquad
\alpha=\frac{p}{n\varepsilon^2}.
$$

多子空间模型会组合不同投影；这里只用一个 $U$ 保持导数清晰。矩阵微分得到

$$
\nabla_ZR_U=\alpha V(I_p+\alpha V^\top V)^{-1}U^\top.
$$

代码用线性方程求解替代显式求逆，双精度下与 autograd 核对。这是本章可以直接验证的精确关系。

## 4. 共享投影注意力：联系与边界

把 query、key、value 都设为 $V=ZU$，注意力更新写成

$$
A_U(Z)=\operatorname{softmax}\left(\frac{VV^\top}{\sqrt p}\right)VU^\top.
$$

它根据同一投影中的 token 相似性聚合信息，对应 CRATE 风格共享投影注意力的一个教学构件。原论文把注意力与压缩目标的近似优化联系起来；上式中的 softmax 并不等于前节精确梯度中的矩阵逆。学习后的投影、步长、符号与具体参数化都需要核对，不能从外形相似直接推出下降。

本章使用固定随机 $8\times4$ token 和正交 $4\times2$ 投影，比较五次精确梯度下降 $Z\leftarrow Z-0.1\nabla R_U$，以及未训练的正残差 $Z\leftarrow Z+0.1A_U(Z)$。后者特意用于检查“随便接一个正注意力残差就能压缩”的猜测。

## 5. 稀疏前馈为什么会出现 ReLU

对非负代码 $C\ge0$ 的目标

$$
\frac12\|CD^\top-X\|_F^2+\lambda\|C\|_1,
$$

从 $C$ 出发做一步近端更新是

$$
C^+=\operatorname{ReLU}\left(C-\eta(CD^\top-X)D-\eta\lambda\right).
$$

非负约束把带符号软阈值换成单边阈值。它说明某类前馈更新可以对应稀疏化步骤，不能证明任意两层 MLP 都在精确求解这个问题。

教学脚本把注意力后的 token 作为观测和初值，字典用 $I_4$，做一次更新并检查非负性。此时重构梯度为零，操作简化为单边阈值；它只核对机制，未展示学习字典的恢复能力。

<<< @/public/representation-learning/code/unrolled-white-box-models.py#attention

## 6. 结果与可以成立的结论

<<< @/public/representation-learning/outputs/unrolled-white-box-models.txt

![左：稀疏编码测试能量，训练模型范围来自三个初始化种子；右：固定单次 token 实验的投影编码率轨迹，精确下降与未训练正注意力残差分开。](/representation-learning/figures/unrolled-white-box-models-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/unrolled-white-box-models-experiment.svg)

解析梯度与 autograd 的最大误差约为 $2.8\times10^{-17}$，注意力权重每行和为 1，稀疏更新输出非负。右图中精确下降与正注意力残差的轨迹方向不同，直接表明本例不能把后者当成前者。

左图来自三个训练初始化；右图只是固定输入和投影的单次机制检查，不能用它估计架构性能或泛化。这里没有复现 CRATE 的多头、多层图像模型、patch 嵌入、学习后的输出映射、训练配方或 ImageNet 指标。

真正迁移到项目时，先列出目标、一步更新、可学习松弛、仍保留的约束，再对层间目标值与最终任务分别评估。白盒解释要落实到这些可复核的对应关系。


## 本章结论

优化展开把目标、参数与层连接起来。固定 ISTA 给出可检查的下降基线，可学习展开在当前有限深度和数据上降低能量；共享投影注意力与稀疏前馈提供理解白盒 Transformer 的入口，但其近似关系和学习松弛仍要逐项检验。

::: warning 常见误区
可学习矩阵一旦自由变化，原算法的下降保证不会自动保留。注意力形式接近优化步骤，不等于任意参数下精确优化同一目标。教学构件验证与完整论文模型复现需分别记录。
:::

## 检查理解

1. 为什么 ISTA 用 1/L，而学习展开不自动具有同样的保证？

   <details><summary>参考答案</summary>

   固定 ISTA 的矩阵由同一字典和满足条件的步长推导；自由学习后不再保持这些代数关系。

   </details>

2. 较低的稀疏重构能量是否一定对应更低真代码 MSE？

   <details><summary>参考答案</summary>

   不一定。含噪观测、正则化偏差与字典歧义会让两种指标分离，因此本章分别报告。

   </details>

3. 注意力每行权重和为 1，能否证明投影编码率下降？

   <details><summary>参考答案</summary>

   不能。归一化仅描述聚合权重，下降还取决于更新方向、步长、投影与目标之间的关系；本章正残差就是需要单独检查的例子。

   </details>

## 参考资料

- Gregor and LeCun, [Learning Fast Approximations of Sparse Coding](https://icml.cc/2010/papers/449.pdf)，学习优化展开的原始研究。
- Yu et al., [White-Box Transformers via Sparse Rate Reduction](https://arxiv.org/abs/2306.01129)，稀疏编码率缩减与白盒 Transformer。
- [CRATE 作者代码](https://github.com/Ma-Lab-Berkeley/CRATE)，进一步阅读完整模型；本章没有运行其训练工程。
- [《深度表征学习的原理与实践》](https://ma-lab-berkeley.github.io/deep-representation-learning-book/zh/index.html)，结合压缩和展开优化视角阅读，本章正文与实验独立编写。

继续阅读：[第 13 章：词元与嵌入空间 →](./token-embeddings.md)。
