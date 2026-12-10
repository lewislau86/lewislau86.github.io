---
title: "第 22 章：视觉表征：从像素到语义"
description: "区分整图向量、空间特征图和 patch token 的用途。"
pageClass: representation-learning-course
prev:
  text: 第 21 章 · 跨日期、跨资产与市场状态
  link: /representation-learning/temporal-generalization
next:
  text: 第 23 章 · 表格表征：从字段到特征空间
  link: /representation-learning/tabular-representations
---

# 第 22 章：视觉表征：从像素到语义

[全书目录](./index.md#book-contents) · [上一章](./temporal-generalization.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/visual-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/visual-representations.md) · <a href="/representation-learning/code/visual-representations.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 区分整图向量、空间特征图和 patch token 的用途。
- 运行监督训练的小 CNN，观察同一批图片在编码前后的变化。
- 比较冻结读出和检索，解释学习表征没有超过像素基线的结果。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

同一个数字“6”，可以表示成 64 个像素、12 张局部响应图，或 16 维整图向量。它们并不天然按这个顺序越来越好：每次压缩都改变了下游模型容易读取的信息。本章用真实的低分辨率手写数字，先看变化，再检验读出和检索。

<RepresentationLearningMap active="visual-representations" />

## 入门例子：一个卷积输出格子怎样计算

取像素块 $\begin{bmatrix}1&2\\3&4\end{bmatrix}$，卷积核 $\begin{bmatrix}1&0\\0&-1\end{bmatrix}$，不加偏置时该位置输出为 $1-4=-3$。把核移动到其他位置，重复局部加权和，就得到一张响应图；多个核得到多个通道。通道先理解为不同的局部处理结果，尚不等于某个命名概念。

本章第一层用 padding 保持 8×8，再做 2×2 最大池化变成 4×4；第二层产生 12 个通道，所以张量为 `[B,12,4,4]`。展平后每张图有 $12\times4\times4=192$ 个数，再映射成 16 维向量。patch 是一小块图像，ViT 把各 patch 当序列元素处理，路线与本章 CNN 不同。

先在 notebook 核对单个卷积值，翻转核的符号后输出应变为 3。后面的图同时展示两个实际卷积通道及其均值：单通道让你看到不同响应，均值只帮助观察整体空间分辨率，不能替代语义解释。

## 1. 从像素到局部响应，再到整图向量

图像张量通常是 $x\in\mathbb R^{B\times C\times H\times W}$。卷积保留空间位置，得到 $F\in\mathbb R^{B\times D\times h\times w}$；池化或读出再变成整图向量 $z\in\mathbb R^{B\times d}$。ViT 则先把 patch 编成 token。它们的共同问题是：哪些细节可以被汇总，哪些位置必须保留？

| 表征 | 适合的输出 | 需要保留的信息 |
| --- | --- | --- |
| 原始像素 | 简单线性分类、像素误差 | 明确的位置、亮度和尺度 |
| 局部特征图／patch token | 检测、分割、对应点 | 位置与局部内容 |
| 整图向量 | 分类、近邻检索 | 对当前训练目标有用的整体差异 |

把空间特征全局平均会减少位置敏感性，但也可能丢掉布局。局部特征适合定位，不等于自动具有像素级语义；还需要相应标注或评估。本章只训练整图分类，没有检测或分割实验。

## 2. 预训练特征怎样进入工业流程

常见流程是固定图像尺寸、颜色空间和归一化，使用已有视觉编码器提取向量，再做近邻检索、线性探针或微调。检查点对应的裁剪与归一化属于模型输入契约，不能随意替换。相似度与检索库也要按目标业务定义，不能只看示例近邻好不好看。

DINO 系列等自监督模型提供通用视觉特征的研究入口，但预训练数据、计算量和任务与本章不同。为让实验在 CPU 上独立运行，这里从零训练 4,214 参数的 CNN 与分类头，明确使用训练标签，不把它称为自监督或预训练模型复现。

## 3. 动手：先划分，再构造输入

使用 scikit-learn 自带的 digits：1,797 张 8×8 灰度图、10 类，像素除以 16。每类固定打乱后取 100 张训练、30 张验证，剩余测试，共 1,000／300／497。脚本记录完整索引与数据 SHA-256。图片集合互斥；数据没有在本实验使用书写者 ID，因此仅评价图片级留出。

<<< @/public/representation-learning/code/visual-representations.py#data

## 4. 编码器与对照怎样训练

CNN 为两层卷积，第一层后做 2×2 最大池化，得到 `[B,12,4,4]`；展平后映射到 `[B,16]`。训练 350 次、batch 64、Adam 0.003，三初始化共享批次。训练完冻结编码器，三种输入统一拟合固定正则系数的岭分类器；检索用训练图片作库、测试图片作查询，统计最近图片标签是否相同。均值像素和展平像素无需训练，重复记录的三次结果相同，不表示做了三次独立拟合。

<<< @/public/representation-learning/code/visual-representations.py#model

<<< @/public/representation-learning/code/visual-representations.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/visual-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/visual-representations-before-after.svg)

按 A～F 读图：A 是第一张测试数字；B 是同一图片 12 个卷积通道的平均响应；C、D 分别用训练像素、训练 CNN 向量拟合 PCA，再投影相同顺序的测试图片，颜色是已知标签，仅供展示。E、F 是同一张图片的第 0、1 个实际卷积通道，两者共享色阶，可比较数值响应；B 的平均会混合通道，不能当作笔画解释图。

先问 E、F 哪些位置响应不同，再问 D 中局部分组是否意味着分类更好。第二问必须查看下面的高维测试读出：本实验 CNN 没有胜过像素基线。图中英文实验名的对照见[读图指南](./reading-guide.md#reading-plots)。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/visual-representations.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/visual-representations-experiment.svg)

像素岭读出准确率为 0.923541，学习到的 16 维表征为 0.914822，范围 0.897384～0.923541；像素近邻也更好。小 CNN 在此预算下完成了压缩，但没有建立性能优势。图片很小且对齐，原始像素已有强结构；训练目标、压缩、预算与读出方式都可能影响结果，本实验不能单独确定失败原因。

## 6. 接到真实任务时替换什么

接真实图像时先比较一个固定预训练编码器与像素或简单特征基线；分组时隔离同一物体、用户或拍摄序列。整图检索再检查重复图、背景捷径和近邻错误。若业务需要定位，应保留局部输出，并增加定位任务，不能用整图准确率替代。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
特征图更抽象不意味着更正确；二维图更紧凑不意味着检索更好。这里的编码器使用分类标签且从零训练，不能据此推断自监督大模型的效果。
:::

## 本章结论

视觉表征在局部与整体之间取舍。当前监督 CNN 压缩到 16 维，但像素基线更强；是否有用由留出任务决定，局部特征图只提供额外观察。

## 检查理解

1. 为什么不只保留整图向量？

   <details><summary>参考答案</summary>

   分类可能只需要整体信息，分割和检测仍需要位置。汇总后的向量通常无法完整恢复局部对应。

   </details>

2. 图中的激活均值能解释数字语义吗？

   <details><summary>参考答案</summary>

   它只汇总通道响应，混合了正负证据和不同模式，不能识别某个概念；本例也没有做干预验证。

   </details>

3. 像素基线更好，是否说明视觉编码没有意义？

   <details><summary>参考答案</summary>

   只能说明当前图像级划分、模型和预算下未胜出。需要其他任务、数据和预算才能讨论迁移价值。

   </details>

## 参考资料

- [scikit-learn load_digits 与数据来源](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)：公开小图数据及字段说明。
- [DINOv3](https://arxiv.org/abs/2508.10104)：通用视觉与密集特征的进一步研究；本章未运行其模型。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 23 章：表格表征：从字段到特征空间 →](./tabular-representations.md)。
