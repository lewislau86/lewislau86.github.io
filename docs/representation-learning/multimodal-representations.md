---
title: "第 26 章：多模态表征：连接不同的数据世界"
description: "区分共享空间对齐、特征融合和跨模态交互。"
pageClass: representation-learning-course
prev:
  text: 第 25 章 · 音频表征：从波形到声音特征
  link: /representation-learning/audio-representations
next:
  text: 第 27 章 · 状态与动态表征：表示变化的系统
  link: /representation-learning/state-and-dynamics
---

# 第 26 章：多模态表征：连接不同的数据世界

[全书目录](./index.md#book-contents) · [上一章](./audio-representations.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/multimodal-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/multimodal-representations.md) · <a href="/representation-learning/code/multimodal-representations.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 区分共享空间对齐、特征融合和跨模态交互。
- 实现小型图像—名称原型对齐并检查配对关系。
- 分开评价两个检索方向，辨别已知类别匹配与零样本识别。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

图片向量和文字向量维度相同，并不意味着它们可以直接比较。多模态学习需要一个说明“谁和谁相关”的信号。本章把手写数字与英文名称连接起来，观察正确配对与错误配对如何改变相似度矩阵。

<RepresentationLearningMap active="multimodal-representations" />

## 入门例子：十个可学习原型是一座小桥

如果图像和类别原型都在单位圆上，就能按点积寻找最接近的原型。类别原型的作用接近归一化分类权重；本章把它显式作为可检索的向量，方便观察配对怎样形成空间。

| 本章的小实验 | 真正的图文编码系统 |
| --- | --- |
| 名称 ID 查表得到十个原型 | 文本编码器读取实际字符、词元与句子 |
| 只学习已知十类对应关系 | 能否处理新描述取决于训练与留出验证 |
| 图片检索名称，也能反向检索图片 | 两个方向仍需分别定义候选和相关性 |

497 张测试图各检索 10 个名称时，有 497 次查询；10 个名称各检索 497 张图时，只有 10 次查询，而且任一同类图都算成功。先在 notebook 用两张图和两个名称核对两个方向的分母；即便两边都满分，也只说明这套已知对应关系。对新句子和未见类别的能力，需要真正文本编码与新的评价。

## 1. 对齐、融合、交互分别解决什么

对齐让不同模态在一个可比较空间中靠近；融合将多个模态共同作为预测输入；交互模型让一方的 token 读取另一方，通常更贵但能细致匹配。双编码器适合预计算候选向量，交互模型适合少量候选的精细评分。

本实验使用归一化的图像向量 $z_i$ 与名称向量 $t_c$：

$$
s_{ic}=\frac{z_i^\top t_c}{\tau},\qquad
\mathcal L=-\frac1B\sum_i\log\frac{\exp(s_{i,y_i})}{\sum_{c=0}^{9}\exp(s_{ic})},\quad \tau=0.1.
$$

每个名称对应一个可学习类别原型。它是图像到已知名称的监督原型对齐，不是逐图片—逐句子的完整 CLIP 双向批次损失。同类图片共享一个正原型，避免把同类图片互相当负例。

## 2. 十个名称还不是自然语言

名称编码器是 `nn.Embedding(10,16)`，英文拼写只作为展示标签。模型没有读取字符、词序或解释句，不能理解“细长、倾斜的数字”这样的新文本，也没有见过新类别。

CLIP 使用自然语言编码器与大量图片—文本配对，将这种对齐扩展到开放语义任务。ImageBind 等工作进一步研究多个模态的连接。本章借小实验解释配对监督，未下载这些模型，也不声称复现其零样本能力。

## 3. 动手：先划分，再构造输入

digits 每类 100／30／其余的图片级划分，1,000／300／497，与视觉章采用各自预先声明的固定划分种子。十个英文名称训练可见，测试只留出图片。错误配对在训练图片之间打乱名称标签，保留类别计数；不能只把十个名称全局重命名，因为那仍是可完整学会的一一映射。

<<< @/public/representation-learning/code/multimodal-representations.py#data

## 4. 编码器与对照怎样训练

图像 64→32→16，名称 10×16 查表，两侧 L2 归一化、温度 0.1。正确配对与打乱配对从同一权重开始，350 次更新、batch 64、Adam 0.003，三个初始化共享样本批次；随机组不训练。测试图片检索十个名称，另用十个名称检索 497 张未见图片，任何同类图片均算相关。验证集记录但不用于选参。

<<< @/public/representation-learning/code/multimodal-representations.py#model

<<< @/public/representation-learning/code/multimodal-representations.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/multimodal-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/multimodal-representations-before-after.svg)

第一排的行是图片真实类别，列是名称；每个单元格是该类全部测试图片与名称原型的平均余弦。左图为训练前，右图为正确配对训练后，同一批测试图片、种子 11。两图统一使用 −1～1 色阶。矩阵对角线变明显，说明本任务的对应关系更容易读出；原始矩阵也保存在 JSON。第二排展示像素与对齐图像向量的 PCA。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/multimodal-representations.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/multimodal-representations-experiment.svg)

图像到名称 top-1：随机均值 0.128102，正确配对 0.966465，范围 0.961771～0.971831，打乱配对 0.065728。名称到图片只有十个查询，正确配对均为 1.000000，分母很小且名称训练可见。结果说明配对质量决定对齐的语义，不是开放自然语言或未见类别的零样本证据。

## 6. 接到真实任务时替换什么

真实跨模态检索先确认配对单位、重复样本和一对多相关性。固定模型的图像预处理、文本 tokenization、归一化和温度。分别记录每个检索方向的候选库、相关性标签与 Recall@K；再分析文字中的主体、关系、属性是否被模型保留。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
把名字换成整数原型只建立十类关联，没有学习自然语言组合语义。候选库、查询数和相关性定义必须随指标报告；两个检索方向不是同一个分母。
:::

## 本章结论

共享空间依赖稳定的配对监督。已知名称原型能匹配未见图片，但不等于理解开放语言；双向检索必须各自说明候选与分母。

## 检查理解

1. 为什么只打乱名称的全局编号不能作为错误配对对照？

   <details><summary>参考答案</summary>

   一一置换仍保持每类所有图片对应同一原型，模型可以学会这套新编号；样本级错配才破坏图像与名称的稳定关联。

   </details>

2. 文本到图片满分有多强？

   <details><summary>参考答案</summary>

   这里只有十个训练可见名称，每个检索到任意同类测试图片即成功，不能与大规模文本检索榜单直接比较。

   </details>

3. 怎样扩展到新句子检索？

   <details><summary>参考答案</summary>

   使用真正的文本编码器和具有语言变化的配对数据，明确训练与测试的类别、对象及句式边界，再设计双向相关性评估。

   </details>

## 参考资料

- [CLIP](https://arxiv.org/abs/2103.00020)：自然语言监督的视觉表示与原始训练目标。
- [ImageBind](https://arxiv.org/abs/2304.07193)：多种模态的联合嵌入研究。
- [digits 数据说明](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)：本实验公开图片来源。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 27 章：状态与动态表征：表示变化的系统 →](./state-and-dynamics.md)。
