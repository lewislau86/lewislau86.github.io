---
title: "第 23 章：表格表征：从字段到特征空间"
description: "区分数值变换、类别编码与字段交互。"
pageClass: representation-learning-course
prev:
  text: 第 22 章 · 视觉表征：从像素到语义
  link: /representation-learning/visual-representations
next:
  text: 第 24 章 · 图表征：把关系编码进去
  link: /representation-learning/graph-representations
---

# 第 23 章：表格表征：从字段到特征空间

[全书目录](./index.md#book-contents) · [上一章](./visual-representations.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/tabular-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/tabular-representations.md) · <a href="/representation-learning/code/tabular-representations.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 区分数值变换、类别编码与字段交互。
- 把缺失填补、尺度和未知类别处理限制在训练契约内。
- 用同一读出比较输入编码与学习向量，单列未知类别结果。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

一行表格中的“地区编号”“交易金额”和“缺失”不是同一种数。把它们拼成浮点数不会自动告诉模型哪些距离有意义。我们先规定字段语义，再看人工编码与非线性学习是否改变任务的可读性。

<RepresentationLearningMap active="tabular-representations" />

## 入门例子：一行表格怎样变成模型输入

假设两个数值字段分别为金额 100、未观测值，类别为 B。先用**训练集**均值填第二字段，再用训练均值与尺度标准化；缺失标记为 $(0,1)$。若四个已知类别加一个未知桶，one-hot 有 5 维，两数值＋两标记＋五类别共 9 维；ordinal 用一个数保存类别 ID，总计 5 维。MLP 再把同样的 9 维输入变成 12 维。

设三个类别对应的线性权重行为 $(1,2),(3,4),(5,6)$。B 的 one-hot 为 $(0,1,0)$，乘权重矩阵得到 $(3,4)$，恰好是查表读取 B 行。是否使用独立的 embedding 模块，和“类别是否有自然大小顺序”是两回事。

先在 notebook 改变类别索引，核对查表结果；再解释“真实值恰好等于训练均值”和“缺失后填成训练均值”为何需要缺失标记区分。未知桶保证输入维度固定，但从未激活的类别参数没有该新类别的专属训练信息。

## 1. 表格中的几何来自字段约定

数值字段可以标准化为 $u_j=(x_j-\mu_j)/s_j$，但 $\mu,s$ 必须只由训练范围拟合。长尾金额常需要先做具有业务意义的 log 变换；日期通常需要周期和间隔语义，单纯转成整数不够。

类别 ID 是身份，不能默认 ID 3 与 ID 4 比 ID 3 与 ID 9 更相似。one-hot 不强加顺序；嵌入表把类别变成可学习向量，最终距离由任务信号形成。对 one-hot 输入做第一层线性映射，其类别部分等价于一次查表。

| 字段问题 | 本章处理 | 工业数据还要检查 |
| --- | --- | --- |
| 不同量纲 | 训练均值和标准差 | 长尾、截断、单位变更 |
| 缺失值 | 训练均值填补＋缺失标记 | 缺失是否携带因果或流程信息 |
| 类别字段 | ordinal、one-hot 对照 | 词表版本、稀有类别和未知桶 |
| 非线性交互 | 小 MLP 编码器 | 简单人工交互和树模型基线 |

## 2. 好的编码要服务字段交互

本实验标签由两个潜在数值的乘积与类别偏置共同决定：$y=\mathbf 1[1.3u_1u_2+b_c+\epsilon>0]$。线性模型直接看各字段时不容易表示乘积；MLP 获得了非线性容量。这是有意设置的教学难点，不代表真实表格一定需要神经网络。

工业比较应加入梯度提升树与合理的人工交互，控制调参预算和分组划分。FT-Transformer 等方法研究字段 token 的交互；本章只实现 one-hot 加小 MLP，没有复现完整表格 Transformer。

## 3. 动手：先划分，再构造输入

独立合成 800／200／400 行训练、验证、测试；两个数值字段量级不同，15% 的字段值随机缺失，四个训练类别。测试另出现第五类别，共 54 行，进入明确的未知桶。生成器保留全部观测但不会把未缺失潜变量交给模型。

<<< @/public/representation-learning/code/tabular-representations.py#data

## 4. 编码器与对照怎样训练

ordinal 输入 5 维：标准化数值、两个缺失标记、标量类别 ID；one-hot 输入 9 维；MLP 接收同一 9 维输入，经 24 维隐层编码为 12 维。300 次更新、batch 64、Adam 0.003，三初始化共享批次。三组都使用相同岭读出；MLP 用训练标签先学习，参数量与非线性容量不同。未知桶训练中从未激活，不能声称已学到新类别的专属语义。

<<< @/public/representation-learning/code/tabular-representations.py#model

<<< @/public/representation-learning/code/tabular-representations.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/tabular-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/tabular-representations-before-after.svg)

第一排先看同一批测试行的填补后原始数值曲线，再看用训练统计标准化后的直方图。由于原始字段量级差很大，第二字段在第一张图上接近零；标准化让量纲可比，没有恢复缺失信息。第二排展示字段编码与学习向量的 PCA，颜色为测试标签。两图的轴分别拟合，视觉分群只作辅助。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/tabular-representations.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/tabular-representations-experiment.svg)

测试准确率：ordinal 为 0.765000、one-hot 为 0.787500、学习表征均值为 0.885833，范围 0.870000～0.897500。结果支持当前生成器上非线性交互有用。未知类别的 54 行单独计分，学习表征均值 0.740741；它可利用数值交互，但没有学过该类别偏置。

## 6. 接到真实任务时替换什么

真实表格先按用户、机构或时间隔离，而非盲目按行随机切分。保存字段顺序、单位、缺失规则、词表、统计量和模型版本；上线时未知率、缺失率与数值漂移都应可观测。加入树模型和人工交互后再判断神经表征是否值得部署。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
类别整数不是有序数值。标准化和填补也属于训练。学习组同时增加了非线性容量，当前差异不能归因于“嵌入一定更好”。
:::

## 本章结论

字段约定先决定距离的含义，非线性编码再学习交互。当前合成任务中学习表征有效；未知类别仍需单独评价，工业决策应加入树模型与人工交互对照。

## 检查理解

1. 缺失值填成均值后为何还加标记？

   <details><summary>参考答案</summary>

   均值本身可能是真实观测，标记让模型区分“值恰好在均值”与“未观测”。

   </details>

2. 未知桶能否理解一个从未出现的地区？

   <details><summary>参考答案</summary>

   桶保证接口稳定，但没有该地区的训练监督，只能借助其他字段及已学规律。

   </details>

3. 怎样更公平地判断 MLP 的贡献？

   <details><summary>参考答案</summary>

   增加人工交互与树模型，对齐数据划分、选参协议和计算预算，分别报告性能与成本。

   </details>

## 参考资料

- [Revisiting Deep Learning Models for Tabular Data](https://arxiv.org/abs/2106.11959)：FT-Transformer 与强表格基线。
- [PyTorch 官方实现仓库](https://github.com/yandex-research/rtdl-revisiting-models)：作者模型阅读入口，本章未运行其完整配置。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 24 章：图表征：把关系编码进去 →](./graph-representations.md)。
