---
title: "第 3 章：低维结构与 PCA"
description: "通过高方差干扰和低方差信号的实验，推导并实现 PCA，分别评估重构与标签可读性。"
pageClass: representation-learning-course
prev:
  text: 第 2 章 · 向量空间、距离与相似度
  link: /representation-learning/geometry-and-similarity
next:
  text: 第 4 章 · 怎样判断表征是否有用
  link: /representation-learning/evaluating-representations
---

# 第 3 章：低维结构与 PCA

<a href="/representation-learning/notebooks/low-dimensional-structure.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/low-dimensional-structure.md)

[全书目录](./index.md#book-contents) · [上一章](./geometry-and-similarity.md) · [下一章](./evaluating-representations.md)

::: tip 本章学习目标
- 从正交投影的重构误差推导 PCA 的保留方差目标。
- 用训练集中心化与 `torch.linalg.svd` 实现编码和重构。
- 分别报告解释方差、测试重构误差与冻结表征的线性探针效果。

**前置：** [第 2 章](./geometry-and-similarity.md)的长度、内积和矩阵形状。

**实践方式：** [notebook 与已执行输出](./notebooks/low-dimensional-structure.md)。使用三个独立数据种子；没有迭代训练或随机初始化网络。
:::

假设一组数据沿某个方向拉得很长，垂直方向却很窄。将它压成一个数时，保留长轴似乎很自然：这样投影回去，平均误差最小。

但如果标签恰好由窄方向的正负决定呢？在运行前先判断：保留超过 99% 的变化量，是否也能保留超过 99% 的分类能力？

<RepresentationLearningMap active="low-dimensional-structure" />

## 入门例子：先手算投影，再理解 PCA

取三个点 $(1,0),(0,1),(-1,-1)$，它们的均值为 $(0,0)$。先不寻找最优方向，只把方向固定成 $w=(1,0)^\top$。编码就是取横坐标，得到 $z=1,0,-1$；重构回二维得到 $(1,0),(0,0),(-1,0)$。第一点没有损失，第二点丢掉纵坐标 1，第三点丢掉纵坐标 −1，逐元素 MSE 为 $2/6=1/3$。

协方差描述各方向怎样共同变化。这三个中心化点的样本协方差是

$$
C=\frac{X^\top X}{3-1}=\begin{bmatrix}1&0.5\\0.5&1\end{bmatrix}.
$$

对角线是横、纵坐标各自的方差，非对角线表示二者共同变化。沿 $(1,1)/\sqrt2$ 的方差为 1.5，沿 $(1,-1)/\sqrt2$ 的方差为 0.5；这些方向和方差分别是特征向量与特征值。保留第一条方向后，逐元素重构 MSE 降到 $1/6$。**PCA 要找的是使平均重构误差更小的方向，标签是否保留还要另外检查。**

<<< @/public/representation-learning/code/low-dimensional-structure.py#walkthrough

**第一遍读法：**先掌握中心化 → 投影 → 重构 → 检查标签。下面第 2～3 节解释为何特征分解或 SVD 能找到这些方向；完整证明可以第二遍再读。SVD 是一种矩阵分解，代码用它直接求主方向，并非在循环里训练神经网络。

第 4 节的岭回归可先理解为“带限制的线性拟合”。设计矩阵 $A$ 的前几列是训练表征，最后一列全为 1，用于学习偏置；$t$ 是映射到 −1/+1 的标签，$P$ 的最后一格为零表示不限制偏置。读者可在 notebook 改用纵轴投影，先预测 MSE，再执行核对。

## 1. 从二维点云看线性子空间

若样本可以近似写成 $x=\mu+Uz+\epsilon$，其中 $U$ 有 $k$ 个正交列、$z\in\mathbb R^k$，那么大部分变化位于一个 $k$ 维线性子空间。编码得到子空间坐标，再由这些坐标重构输入。

PCA 选择的是最适合平方重构误差的子空间。它不需要标签，也不默认知道哪些小幅变化对下游任务更关键。

本章生成两个独立潜在变量：一个标准差为 6，代表高方差干扰；另一个标准差为 0.4，其正负决定标签。平面旋转 45 度后，两者都混合进入观测坐标。

::: info 代码只有一个来源
片段导入自<a href="/representation-learning/code/low-dimensional-structure.py" download>完整脚本</a>。环境见[实验环境](./setup.md)，完整输出见 [notebook](./notebooks/low-dimensional-structure.md)。
:::

<<< @/public/representation-learning/code/low-dimensional-structure.py#data

旋转保持欧氏长度与距离，却让直接丢掉某个字段不再等价于丢掉某个潜在因素。这把问题集中在学习投影方向上。这里的“干扰”由标签定义，而非由方差大小定义。

![高方差主轴与标签分界近乎正交，保留一个主成分时测试分类接近随机，保留两个主成分时明显改善。](/representation-learning/figures/low-dimensional-structure-experiment.svg)

**怎么读这张图：** 左图为第一组数据中，训练集拟合的主方向和 160 个测试点；两条方向线的画图长度人为缩放，仅表示方向，不表示方差。右图汇总三个数据种子，误差棒为最小到最大值；没有用测试标签拟合 PCA。

## 2. 为什么最小重构误差等于最大保留方差

将样本按行排列成 $X\in\mathbb R^{N\times D}$，减去训练均值得 $X_c$。选择 $W\in\mathbb R^{D\times k}$，满足 $W^\top W=I$。编码与重构为：

$$
Z=X_cW,\qquad \hat X=ZW^\top+\mu.
$$

正交投影将每行分成相互垂直的保留部分和残差，因此：

$$
\|X_c-X_cWW^\top\|_F^2
=\|X_c\|_F^2-\|X_cW\|_F^2.
$$

左侧是重构误差，右侧第一项固定。最小化误差就等价于最大化保留坐标的平方和，也就是中心化后的变化量。Frobenius 范数是矩阵所有元素平方和的平方根。

从协方差 $C=X_c^\top X_c/(N-1)$ 出发，目标也可写成最大化 $\operatorname{tr}(W^\top CW)$。解由最大特征值对应的特征向量组成；标签没有出现在目标里。

## 3. 用 SVD 一次完成拟合

令 $X_c=USV^\top$。奇异值按降序排列，$V$ 的前 $k$ 列给出投影方向；对应的样本方差为 $s_j^2/(N-1)$。

PyTorch 返回的第三项为 `Vh`，实数情况下就是 $V^\top$，所以取它的前 $k$ 行，再转置完成编码。

<<< @/public/representation-learning/code/low-dimensional-structure.py#pca

| 对象 | 形状 | 使用方式 |
| --- | --- | --- |
| 训练输入 | $[N,D]$ | 只用它拟合均值和方向 |
| `vh[:k]` | $[k,D]$ | 行为保留方向 |
| 表征 | $[N,k]$ | 中心化输入乘方向转置 |
| 重构 | $[N,D]$ | 表征乘方向，再加训练均值 |

测试样本使用同一个均值和方向。将训练和测试混合做 PCA，再切开评估，会让测试分布参与表示拟合；即使没用标签，也改变了协议。

本章不做逐列标准化，因为要研究原始尺度下的方差目标。标准化后得到另一个加权问题，不能把两种设置的重构误差直接当作同一指标比较。

## 4. 为标签信息再加一个读出

只报告解释方差，仍然不知道标签是否容易读取。我们冻结 PCA，为一维和二维表示各拟合相同形式的线性探针。

为避免把本章变成优化器调参，探针使用带小岭正则的最小二乘解。标签映射到 $\{-1,+1\}$，拟合分数后以零作分类阈值。截距不惩罚，表征标准化只使用训练统计量。

$$
\hat w=(A^\top A+\lambda P)^{-1}A^\top t,\qquad \lambda=10^{-3}.
$$

实现用 `torch.linalg.solve` 求解方程，不显式形成逆矩阵。$P$ 的最后一个对角元素为零，对应不惩罚截距。这是平方损失的线性探针，输出不作概率解释。

<<< @/public/representation-learning/code/low-dimensional-structure.py#probe

它衡量当前表示是否让标签容易线性读取。如果失败，可能是信息已丢失，也可能只是关系不够线性；第 4 章会继续讨论读出方式的影响。

## 5. 同时报告三种指标

训练与测试各 1,024 个样本，数据种子为 100、101、102，测试种子在对应训练种子上加 1,000。每次重新生成数据、拟合 PCA 和探针，所以范围描述数据抽样变化，区别于第 1 章固定数据下的初始化变化。

超参数与维度比较在实验前固定，无验证集选择；没有训练步数、学习率或测试集搜索。输出如下：

<<< @/public/representation-learning/outputs/low-dimensional-structure.txt

第一主成分保留约 99.57% 的训练方差，但测试探针准确率约为 50.49%。保留两维后，探针准确率约为 98.73%。第一种表示很好地保留了大幅变化，却丢掉了定义标签的窄方向。

重构 MSE 是测试样本所有坐标的均方误差，除以样本数和维数。两维 PCA 对二维输入是完整的正交坐标变换，重构到浮点精度内一致；探针仍需从有限样本估计分界，分类准确率不自动等于 100%。

## 6. 实验怎样与理论对上

生成机制中，两轴方差为 $36$ 和 $0.16$，总体第一轴方差比例为 $36/(36+0.16)$，约为 99.56%。有限样本得到的 99.57% 与该机制相符。理论值来自定义的生成分布，和实测统计量分开看。

PCA 方向的正负可能整体翻转：$w$ 和 $-w$ 描述同一子空间。只要编码、解码和探针同步使用，重构与最终效果不受符号选择影响。

大数据时可用近似或增量分解，但它们会引入额外误差与预算约定。本章用小矩阵的完整 SVD 建立正确性基线，扩展时先与它对照。

::: warning 常见误区
- 解释方差是重构口径，不能自动替代标签、检索或未来收益指标。
- 中心化是 PCA 拟合的一部分；测试使用训练均值，不另拟合。
- 散点图只是一种投影观察，读出和留出集才支持任务结论。
:::

## 本章结论

PCA 在明确的平方误差目标下选择线性子空间。这个目标可以精确求解，却可能舍弃小幅度的任务信号。使用降维时，把压缩维度、重构误差和下游效果放在同一份记录里。

## 检查理解

1. 保留两维后重构几乎无误，为什么探针仍会错？

   <details><summary>参考答案</summary>

   保留信息与读出准确恢复决策边界是两件事。探针由有限样本和固定岭回归规则拟合，未必估计出理想分界；数据也包含靠近分界的点。

   </details>

2. 标签改成高方差潜在变量的正负，会发生什么？

   <details><summary>参考答案</summary>

   一个主成分就应保留主要标签信息。仍需按相同协议重跑确认数值；本章不是“PCA 总会丢掉标签”的结论。

   </details>

3. 可以根据测试准确率选择维数，再报告最高值吗？

   <details><summary>参考答案</summary>

   选择维数需要独立验证集或训练内验证，再冻结选择评估未使用的测试集。本章并列报告预先定义的两个设置，没有声称完成部署选择。

   </details>

## 参考资料

- [《深度表征学习的原理与实践》第 2 章](https://ma-lab-berkeley.github.io/deep-representation-learning-book/zh/Ch2.html)：低维结构与 PCA；本章采用样本按行排列的记号。
- [Shlens，A Tutorial on Principal Component Analysis](https://arxiv.org/abs/1404.1100)：PCA 的线性代数推导。
- [PyTorch：linalg.svd](https://docs.pytorch.org/docs/2.11/generated/torch.linalg.svd.html)：返回值、截断维度与数值注意事项。

下一章：[怎样判断表征是否有用 →](./evaluating-representations.md)。把“保留了什么”变成完整的验证协议。
