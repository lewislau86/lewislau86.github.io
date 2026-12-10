---
title: "第 24 章：图表征：把关系编码进去"
description: "理解邻居聚合、归一化和节点向量。"
pageClass: representation-learning-course
prev:
  text: 第 23 章 · 表格表征：从字段到特征空间
  link: /representation-learning/tabular-representations
next:
  text: 第 25 章 · 音频表征：从波形到声音特征
  link: /representation-learning/audio-representations
---

# 第 24 章：图表征：把关系编码进去

[全书目录](./index.md#book-contents) · [上一章](./tabular-representations.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/graph-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/graph-representations.md) · <a href="/representation-learning/code/graph-representations.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 理解邻居聚合、归一化和节点向量。
- 区分传导式标签留出与归纳式新节点测试。
- 比较真实边、无边和错配边，观察关系对学习空间的影响。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

用户之间的联系、物体之间的连接、实体之间的关系，可能比单个样本的字段更有信息。图表征把“邻居是什么”加入编码过程。关键是说清楚模型在训练时能看到哪些节点、哪些边和哪些标签。

<RepresentationLearningMap active="graph-representations" />

## 入门例子：三个节点各向邻居借一点信息

取链 A—B—C，节点数值分别为 1、2、3。邻接矩阵的 AB、BA、BC、CB 为 1，其余为 0。加入自环后，节点也读取自己；三行的度为 2、3、2。对称归一化把每条连接权重设为 $1/\sqrt{d_i d_j}$，其中 $d^{-1/2}=1/\sqrt d$。

![三节点链通过自环保留自身，并沿边汇总邻居信息。](/representation-learning/figures/reader-graph-aggregation.svg)

**怎么读这张图：** 实线代表可见关系，自环代表自身。一次聚合后 A 得到 $1/2+2/\sqrt6\approx1.316497$，B 得到 $1/\sqrt6+2/3+3/\sqrt6\approx2.299660$，C 得到 $2/\sqrt6+3/2\approx2.316497$。随后才进行可训练映射和非线性。

先在 notebook 让 C 的输入变大，一次聚合就会改变 B，暂不会通过两跳改变 A。训练时若允许读取所有节点与边、只隐藏部分标签，称为传导设置；要测新节点则需归纳设置。先问“预测时这些关系已可见吗”，再选择相应协议。

## 1. 消息传递改变了样本的独立性

令 $A$ 是无向邻接矩阵，$X$ 是节点属性。加入自环并做对称归一化：

$$
\widetilde A=A+I,\quad
\widehat A=\widetilde D^{-1/2}\widetilde A\widetilde D^{-1/2},\qquad
H=\operatorname{ReLU}(\widehat A XW_0+b_0),\quad
O=\widehat A HW_1+b_1.
$$

第一层混合一跳邻居信息，第二层再聚合。归一化减少高度节点对数值尺度的支配，自环保留自身。更多层也可能把不同节点混得相似，图连通不等于信息一定有用。

本章节点输入是 34 维身份 one-hot，没有社区字段或答案。无边分支将 $\widehat A$ 换为单位阵，变成同样参数量的节点 MLP；GCN 使用公开结构；错配分支对邻接矩阵的行列做同一置换，节点输入和标签保持原位。它保留整体图形与度序列集合，破坏边与节点身份的对应，不是完全随机图。

## 2. 先声明传导还是归纳

传导设置允许训练时看到待预测节点与它们的边，只隐藏测试标签；归纳设置要求泛化到未见节点或新图。本实验采用前者。测试节点参与无标签消息传播符合设定，不能因此声称模型可处理全新网络。

关系泄漏要结合目标时间判断。例如预测未来欺诈时，事后连出的边不能进入历史图。随机隐藏节点标签也不能模拟未来网络的变化。

## 3. 动手：先划分，再构造输入

使用 NetworkX 随包提供的 Zachary 空手道俱乐部图：34 节点、78 无向边，忽略原始边权。社区标签取 club 属性，仅作目标与展示颜色；输入不含该属性。每类预先固定选 4 个训练节点、2 个验证节点，其余测试，共 8／4／22。小图采用全批次更新，三初始化使用完全相同起点和节点划分。

<<< @/public/representation-learning/code/graph-representations.py#data

## 4. 编码器与对照怎样训练

三组均为 34→8→2、298 个参数，300 次全图前向与训练节点损失，Adam 0.01、weight decay 0.005。只在 8 个训练节点上计算交叉熵，验证和测试标签不进入损失。固定 300 步，没有按测试或验证结果挑选检查点；图结构从一开始对三组的相应分支可见。

<<< @/public/representation-learning/code/graph-representations.py#model

<<< @/public/representation-learning/code/graph-representations.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/graph-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/graph-representations-before-after.svg)

左上是身份 one-hot，右上是公开网络，布局仅为展示，不作为模型特征。第二排为种子 11 的 MLP 和 GCN 节点向量，PCA 仅用 8 个训练节点拟合，再投影全体节点。颜色覆盖所有标签仅便于读图；不是额外训练输入。GCN 混合了邻居，改变的不只是某个节点的特征。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/graph-representations.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/graph-representations-experiment.svg)

22 个测试节点上，MLP 准确率 0.500000，GCN 为 0.954545，错配边均值 0.545455、范围 0.500000～0.636364。本划分中真实关系明显有帮助，但一个节点就影响约 4.55 个百分点；三个初始化相同结果也不能消除划分不确定性。这里没有多划分统计或新图验收。

## 6. 接到真实任务时替换什么

知识图谱、交易网络和用户关系图要明确边方向、权重、时间、关系类型与采样方式。新节点部署时检查是否有可用属性及邻居，身份 one-hot 无法自然扩展；按时间建立子图与负样本，记录边的可见时刻。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
公开全图的标签留出不是新节点泛化。结构可见是否合理取决于任务时间；先检查事后边与标签属性，不能只检查监督损失的索引。
:::

## 本章结论

消息传递把连接关系变成特征来源。本公开小图的真实边有帮助，结论限定在全图可见、少量标签监督的传导设置。

## 检查理解

1. 为什么节点 MLP 在这里很弱？

   <details><summary>参考答案</summary>

   节点只有身份编码，测试身份没有训练标签，缺乏可共享的属性；无边分支无法借助邻居。

   </details>

2. 测试节点参与传播是否泄漏？

   <details><summary>参考答案</summary>

   本章声明传导设置，所以允许其无标签特征和边。若实际部署要求未见节点，则这个评估不足。

   </details>

3. 错配边保留什么、破坏什么？

   <details><summary>参考答案</summary>

   同一置换作用于邻接行列，保留图的同构结构及度序列集合，但与固定节点身份和标签的对应被破坏。

   </details>

## 参考资料

- [Semi-Supervised Classification with Graph Convolutional Networks](https://arxiv.org/abs/1609.02907)：GCN 原始论文。
- [NetworkX karate_club_graph](https://networkx.org/documentation/stable/reference/generated/networkx.generators.social.karate_club_graph.html)：公开图、标签和原始研究来源。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 25 章：音频表征：从波形到声音特征 →](./audio-representations.md)。
