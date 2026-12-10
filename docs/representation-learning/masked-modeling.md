---
title: "第 7 章：掩码建模与上下文学习"
description: "实现带缺失标记的掩码重构，固定测试遮挡比较随机、连续块和掩码比例。"
pageClass: representation-learning-course
prev:
  text: 第 6 章 · 去噪与鲁棒表征
  link: /representation-learning/denoising-representations
next:
  text: 第 8 章 · 预测式表征与潜在空间
  link: /representation-learning/predictive-learning
---

# 第 7 章：掩码建模与上下文学习

<a href="/representation-learning/notebooks/masked-modeling.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/masked-modeling.md)

[全书目录](./index.md#book-contents) · [上一章](./denoising-representations.md) · [实验 notebook](./notebooks/masked-modeling.md)

::: tip 本章学习目标
- 正确遮掉输入中的目标值，并只在隐藏位置计算损失。
- 解释随机掩码、连续掩码与遮挡比例如何改变可用信息。
- 把重构条件与完整输入下的冻结读出分开评估。

**前置：** [第 6 章](./denoising-representations.md)的输入—目标关系与[第 4 章](./evaluating-representations.md)的评估约定。

**实践方式：** [notebook 与已执行输出](./notebooks/masked-modeling.md)，CPU 合成实验；比较报告 3 个种子的均值与最小／最大值。没有下载预训练模型或使用真实行情。
:::

一段序列有十二个观测。如果只遮掉一两个值，旁边可能就有几乎相同的副本；如果整段状态一起消失，模型再大也未必知道答案。我们用三个独立状态、每个状态重复四次的序列，让“上下文中有没有答案”变成能精确检查的条件。

<RepresentationLearningMap active="masked-modeling" />

::: info 代码只有一个来源
正文片段导入自<a href="/representation-learning/code/masked-modeling.py" download>完整独立脚本</a>。全部 imports、执行输出和 Plotly 交互图见 [notebook](./notebooks/masked-modeling.md)；安装与整包下载见[实验环境](./setup.md)。
:::


## 入门例子：四个数的输入、目标与计分位置

原数据为 $(2,4,6,8)$，约定 mask 为 $(0,1,0,1)$，**本章 1 表示隐藏**。把隐藏值填零后，模型接收数值 $(2,0,6,0)$，还要接收 mask，才能区分“缺失”与“真的为零”。真实目标仍是 $(2,4,6,8)$。

若预测为 $(100,3,100,10)$，只在隐藏位置计分，MSE 为 $((3-4)^2+(10-8)^2)/2=2.5$；两个可见位置上的 100 不进入这次损失。逐元素相乘符号 $\odot$ 表示按位置筛选，拼接符号 $[x,m]$ 表示把数值和 mask 一起提供给模型。

先在 notebook 把可见位置预测改成 −100，损失应保持 2.5。提取完整输入的表征时，仍运行同一个编码器，但使用“全部可见”的 mask；这与训练中的随机遮挡条件不同，需要单独评价。后面的组合概率推导是选读，不影响理解这条输入与计分规则。

## 1. 缺失位置也属于输入

本章令 $M_{ij}=1$ 表示隐藏位置。模型实际收到两部分：可见数值和缺失标记，形状是 $[B,12]\to[B,24]$。

$$
\tilde X=(1-M)\odot X,\qquad
Z=f_\theta([\tilde X,M]),\qquad
\mathcal L=\frac{\sum_{ij}M_{ij}(d_\psi(Z)_{ij}-X_{ij})^2}{\sum_{ij}M_{ij}}.
$$

仅把缺失值写成零会混淆两件事：观测值确实为零，以及这个位置没有观测。额外的二值标记让它们可以区分。这里的编码器是固定宽度 MLP，因此仍处理全部位置；它没有实现视觉 MAE 的可见 patch 编码加速，也没有文本语言模型的因果注意力。

只在隐藏位置计分，使复制可见值不能直接降低目标。运行前有两项性质检查：随意改变被遮住的原始数值，模型输入应完全不变；只改变可见位置的预测误差，掩码损失应仍为零。

<<< @/public/representation-learning/code/masked-modeling.py#masks

函数接收原始目标以计算损失，但经过 `model_input` 送入编码器的值已经遮掉。区分这两条数据路径，是检查掩码泄漏的核心。

## 2. 用可计算的序列暴露上下文条件

生成独立标准正态状态 $a,b,c$，每个重复四次，再加标准差 0.05 的独立测量噪声：

$$
x=(a,a,a,a,b,b,b,b,c,c,c,c)+\epsilon,\qquad y=\mathbf1[a>0].
$$

随机遮掉六个位置时，某一整组四个副本都消失的概率为

$$
\frac{\binom82}{\binom{12}6}=\frac{28}{924}\approx3.03\%.
$$

连续遮六个位置则从七种起点 0～6 中均匀采样。第一组四个副本在起点为 0 时全部消失，概率为 $1/7$；不同组的边界位置也使其被整组遮住的概率不同。**遮住相同比例不等于留下同样的信息。**

如果整组 $a$ 没有任何副本可见，独立的 $b,c$ 无法告诉模型其具体值；平方损失下的合理输出接近零。小实验因此能够把恢复失败中的信息不足与优化不足区分开来。

## 3. 比较四种训练条件

| 条件 | 隐藏数 | 变化 |
| --- | --- | --- |
| random25 | 3／12 | 随机位置，较多可见副本 |
| random50 | 6／12 | 随机位置 |
| block50 | 6／12 | 六个连续位置 |
| random75 | 9／12 | 随机位置，信息更少 |

模型统一为编码器 $24\to32\to4$（中间 ReLU）和线性解码器 $4\to12$，共 992 个参数。训练／验证／测试为 1,024／256／512，数据种子 710／711／712；生成器 720 预先建立批次、随机排序分数与块起点。

每种条件使用 500 步、批次 128、Adam 0.005、初始化 11／22／33。不同随机比例从同一位置排序中取前 $k$ 个，较小掩码是较大掩码的子集。每步看到的样本完全相同；隐藏数变化意味着计分位置总量不同，这是实验条件的一部分。

<<< @/public/representation-learning/code/masked-modeling.py#train

验证切分保留但不参与选模，本实验使用固定最终检查点。测试时，生成器 721 产生一套固定 random50 和 block50 掩码，四种模型都在这两套掩码上评估。不能把各自训练分布上的损失直接排成方法榜单。

## 4. 读两种共同测试条件

<<< @/public/representation-learning/outputs/masked-modeling.txt

![同一组随机测试掩码与连续测试掩码下，各训练策略表现不同；连续遮挡的误差整体更高。](/representation-learning/figures/masked-modeling-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/masked-modeling-experiment.svg)

左图对所有模型使用相同 random50 测试遮挡：random50 训练的 MSE 约 0.059，block50 训练约 0.908。右图改用相同 block50 测试遮挡：两种训练的 MSE 分别约 0.505、0.496。误差棒表示三个初始化的范围。

这不是随机掩码“永远优于”块掩码：本数据包含容易局部复制的重复结构，而连续遮挡频繁切断整组信息。换成相邻值相关、远端趋势才有预测力的数据，哪种掩码更有价值，需要重新实验。

完整输入探针先把所有缺失标记设为零，再冻结编码器，用训练标签拟合岭读出。random50 与 block50 的测试准确率均值约为 97.0% 和 77.8%。预训练时学会什么上下文，会影响完整输入时的读出；不过完整输入也是相对于掩码训练的新输入条件，需要单独报告。JSON 还保存遮块输入探针与零预测器的重构基线。

## 5. “上下文”与未来信息的边界

本章把整段输入看作一个可用样本，左右两侧都能帮助补中间。它与大模型提示中的上下文学习并非同一实验：这里明确更新了模型权重，也没有演示 few-shot 提示。

若任务是用时刻 $t$ 之前的盘口预测未来，窗口中的右侧上下文也必须早于 $t$。在训练中让模型看到标签期之后的片段，会改变线上可用信息。掩码不会自动保证时间因果性，允许看到哪些位置应由采样协议决定。


## 本章结论

掩码学习通过限制可见信息建立任务。比例、位置与数据中的依赖结构共同决定难度。本实验说明，统一测试遮挡与下游读出缺一不可。下一章继续改变目标：从补当前片段转向预测未来观测或特征。

::: warning 常见误区
缺失标记不是缺失值的真实答案；零值必须与缺失分开。训练 loss 只在隐藏位置计算。不能把图像 MAE 的最优比例直接移到行情，也不能让自监督窗口越过实际输入截止时刻。
:::

## 检查理解

1. 为什么随机 50% 与连续 50% 不能被当作难度相同？

   <details><summary>参考答案</summary>

   它们保留的依赖关系不同。本数据的连续块更容易遮住同一潜在状态的所有副本；丢掉整组状态后，其他独立状态无法恢复它。

   </details>

2. 若损失对全部位置取平均，会发生什么？

   <details><summary>参考答案</summary>

   模型可以从复制可见位置获得下降，隐藏部分的进展被混入总体指标。可以研究全位置目标，但必须作为另一个条件并分别报告隐藏位置误差。

   </details>

3. 完整输入探针较好，是否说明能直接预测未来收益？

   <details><summary>参考答案</summary>

   尚未说明。当前标签是合成状态符号，未来收益还需要明确时点、期限、时间切分和基线。掩码机制与任务可用信息必须重新核对。

   </details>

## 参考资料

- [He 等，Masked Autoencoders Are Scalable Vision Learners](https://arxiv.org/abs/2111.06377)：掩码图像建模；本章仅保留掩码监督机制。
- [作者 MAE 实现](https://github.com/facebookresearch/mae)：了解可见 patch 编码器与轻量解码器的完整设计。

继续阅读：[第 8 章：预测式表征与潜在空间 →](./predictive-learning.md)。
