---
title: "第 11 章：压缩、信息与编码率"
description: "用量化和 log-det 编码率区分压缩失真、任务信息与类别相关的空间结构。"
pageClass: representation-learning-course
prev:
  text: 第 10 章 · 非对比学习与表征坍塌
  link: /representation-learning/noncontrastive-learning
next:
  text: 第 12 章 · 展开优化与白盒 Transformer
  link: /representation-learning/unrolled-white-box-models
---

# 第 11 章：压缩、信息与编码率

<a href="/representation-learning/notebooks/compression-and-coding.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/compression-and-coding.md)

[全书目录](./index.md#book-contents) · [上一章](./noncontrastive-learning.md) · [实验 notebook](./notebooks/compression-and-coding.md)

::: tip 本章学习目标
- 区分量化失真、经验符号熵和任务读出。
- 用稳定的 log-det 运算计算编码率与编码率缩减。
- 检查尺度、分组标签和单位如何影响解释。

**前置：** [第 3 章](./low-dimensional-structure.md)的低维取舍和[第 10 章](./noncontrastive-learning.md)的协方差谱。

**实践方式：** [notebook 与已执行输出](./notebooks/compression-and-coding.md)，CPU 合成实验；比较报告 3 个种子的均值与最小／最大值。没有下载预训练模型或使用真实行情。
:::

压缩看起来是把数据变小，但表征学习更关心留下什么。一个几乎不影响平均重构误差的小坐标，可能决定标签；一个很大的向量空间，也可能只是把所有数乘了十。本章用两个独立实验拆开这些问题。

<RepresentationLearningMap active="compression-and-coding" />

::: info 代码只有一个来源
正文片段导入自<a href="/representation-learning/code/compression-and-coding.py" download>完整独立脚本</a>。全部 imports、执行输出和 Plotly 交互图见 [notebook](./notebooks/compression-and-coding.md)；安装与整包下载见[实验环境](./setup.md)。
:::


## 入门例子：先算 1 bit，再看二维 log-det

八个离散符号中，A 出现四次、B 出现四次，各占一半，经验熵为 $-\tfrac12\log_2\tfrac12-\tfrac12\log_2\tfrac12=1$ bit。若八个全为 A，熵为零。它描述符号分布的不确定性；实际文件还要存码表、长度等信息。自然对数下同一熵为 $\log2$ nats，单位发生了变化。

量化步长取 0.5 时，0.1、0.6、1.1 分别变为 0、0.5、1。小差异可能被合并；若标签靠这些差异区分，码率变小也可能损害任务。

对角矩阵 $M=\operatorname{diag}(2,3)$ 的行列式为 $2\times3=6$，$\log\det M=\log2+\log3$。可以把它看作两个正交方向尺度乘积的对数，帮助理解后面的体积类比。真实公式中加入单位阵与精度参数，衡量的是指定的二阶统计代理。

**第一遍读法：**完成量化、熵和任务取舍的例子，再看两组实验；第 3～4 节 log-det 与编码率缩减推导可回读。notebook 入门单元会核对上述数值，可把 A/B 频数改为 7/1，先预测熵如何变化。

## 1. 三种“信息量”不要混成一个数

| 量 | 本章怎样计算 | 不能直接解释为什么 |
| --- | --- | --- |
| 失真 | 量化前后的逐元素 MSE | 下游任务损失 |
| 经验符号熵 | 训练集各坐标离散频率的边际熵之和，bits | 实际文件字节数或联合熵 |
| log-det 编码率 | 固定精度参数的二阶统计代理，nats | 精确码长或估计出的互信息 |

真实有损编码通常考虑码率与失真之间的权衡。学习表征还需要声明下游任务；没有标签或其他任务假设，压缩目标不会自动知道什么“值得保留”。

本章不训练编码器，而是直接构造表示，分别检查量化与空间几何。三个种子改变独立生成的数据，不是模型初始化；这与前几章的三次训练比较口径不同。

## 2. 小能量坐标可能决定标签

生成三维输入 $x=(3a,0.25b,0.05c)$，其中 $a,b,c$ 独立标准正态，标签 $y=\mathbf1[b>0]$。高方差第一维不含标签，标签来自尺度更小的第二维。

对每个量化步长 $q$ 使用

$$
Q_q(x)=q\operatorname{round}(x/q).
$$

步长为 0.125、0.5、2。每个数据种子生成训练 1024 行和独立合成测试 512 行，同一数据的三种量化共享输入和标签。探针在量化后的训练表示上拟合，测试时也使用相同步长；标准化统计只取训练集。

经验符号熵由量化后的训练频数计算：$\sum_j -\sum_v p_j(v)\log_2p_j(v)$。没有实现熵编码器，不统计元数据、码表、有限块或文件头开销，也没有估计坐标间联合依赖。

<<< @/public/representation-learning/code/compression-and-coding.py#experiments

量化步长增大，经验熵减少，测试读出从约 0.897 降至约 0.471。粗量化把第二维大量变为零，丢掉了符号。整体 MSE 的上升是否“可接受”，需要由任务决定，不能只观察占能量最多的坐标。

## 3. 从 log-det 看表示分布

令每行一个样本，$Z\in\mathbb R^{n\times d}$，定义

$$
R(Z,\varepsilon)=\frac12\log\det\left(I_d+\frac{d}{n\varepsilon^2}Z^\top Z\right).
$$

这里采用自然对数，单位为 nats；$\varepsilon=0.5$。这是本章采用的编码率代理，不是上一节的 bits。$Z^\top Z$ 未中心化，包含均值影响，不能直接叫中心化协方差。

给定类别或分组 $\Pi$，使用硬分组形式

$$
\Delta R=R(Z,\varepsilon)-\sum_k\frac{n_k}{n}R(Z_k,\varepsilon).
$$

直觉是让总体空间丰富，同时使各组内部更集中。MCR² 以编码率缩减组织学习目标；本章仅检查该量对已知几何的响应，没有训练 MCR² 编码器。

<<< @/public/representation-learning/code/compression-and-coding.py#rate

代码使用 `torch.linalg.slogdet`，避免先求行列式再取对数。正定矩阵的符号应该为正；旋转检查采用正交矩阵，不能把一般线性变换也视为不变。

## 4. 同样范数，不同类别结构

构造 512 个二维样本，类别均衡，比较三种结构：

- **orthogonal：** 类别 0 在 $\pm e_1$，类别 1 在 $\pm e_2$；每个样本单位范数。
- **shared：** 两类都分布于 $\pm e_1$，与标签无关，仍保持单位范数。
- **collapsed：** 全零，作为退化参照。

每个数据种子还打乱类别标签并保持类别数量。已知分组下，正交结构的 $\Delta R\approx0.510826$；共享方向与全零均为零。正交结构打乱标签后，两个组都覆盖总体结构，缩减量接近零，有限样本仍有小残差。

对正交结构可手算：总体 $R=\log5$，每类 $R_k=\log3$，所以 $\Delta R=\log(5/3)$。它验证了代码，却没有证明所有实际数据都会形成这类结构。

把向量统一放大也会提高总体 $R$。脚本验证这一点，同时验证正交旋转保持 $R$。因此非零结构比较固定范数；全零是专门的退化参照。若将此目标用于训练，还需明示尺度约束和分组来源。

## 5. 两组实际结果

<<< @/public/representation-learning/code/compression-and-coding.py#probe

以下为数据种子 1100、1101、1102 的均值与最小／最大值，没有训练更新：

<<< @/public/representation-learning/outputs/compression-and-coding.txt

![量化步长与测试读出，以及已知分组和打乱分组的编码率缩减；范围来自三个数据种子。](/representation-learning/figures/compression-and-coding-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/compression-and-coding-experiment.svg)

量化实验回答“去掉多少细节会损伤这个标签”；几何实验回答“给定分组是否对应不同子空间”。两个问题共享压缩视角，但实验和单位独立。不能由某个 log-det 数值推断当前模型保留了多少比特的语义。

分组标签并非免费信息：如果训练时直接使用真实类别，目标就使用了监督；使用聚类或增强配对时则要记录分组误差。把标签作为评估工具与把标签用于训练，要在实验记录中明确区分。


## 本章结论

压缩要同时声明失真度量与保留任务。本章展示了小能量标签被粗量化擦除，以及编码率缩减对已知类别子空间的响应。第 12 章继续追问：能否让网络层对应这些目标的优化步骤？

::: warning 常见误区
经验边际熵之和不是实际压缩文件大小。自然对数的编码率不是 bits，更不是自动得到的互信息。编码率受尺度与分组影响，不能脱离约束进行排名。
:::

## 检查理解

1. 量化后 MSE 很小，为什么分类仍可能显著下降？

   <details><summary>参考答案</summary>

   平均平方误差按数值能量计权；标签可以依赖一个能量很小但符号关键的坐标。

   </details>

2. 为什么必须报告编码率中的 epsilon 和向量尺度？

   <details><summary>参考答案</summary>

   两者共同决定二阶矩阵的相对放大。尺度变化可能提高编码率，却没有增加可用语义。

   </details>

3. 打乱类别后编码率缩减接近零说明什么？

   <details><summary>参考答案</summary>

   在这里的几何与样本量下，分组不再对应不同子空间。它不是任意数据上独立性或因果关系的证明。

   </details>

## 参考资料

- Yu et al., [Learning Diverse and Discriminative Representations via the Principle of Maximal Coding Rate Reduction](https://arxiv.org/abs/2006.08558)，编码率缩减的目标与理论条件。
- [《深度表征学习的原理与实践》](https://ma-lab-berkeley.github.io/deep-representation-learning-book/zh/index.html)，结合原书的压缩视角理解目标；本章实验独立设计。

继续阅读：[第 12 章：展开优化与白盒 Transformer →](./unrolled-white-box-models.md)。
