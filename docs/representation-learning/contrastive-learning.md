---
title: "第 9 章：对比学习：什么应该靠近"
description: "实现双视图 NT-Xent，检查增强、温度和投影头对冻结读出的影响。"
pageClass: representation-learning-course
prev:
  text: 第 8 章 · 预测式表征与潜在空间
  link: /representation-learning/predictive-learning
next:
  text: 第 10 章 · 非对比学习与表征坍塌
  link: /representation-learning/noncontrastive-learning
---

# 第 9 章：对比学习：什么应该靠近

<a href="/representation-learning/notebooks/contrastive-learning.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/contrastive-learning.md)

[全书目录](./index.md#book-contents) · [上一章](./predictive-learning.md) · [实验 notebook](./notebooks/contrastive-learning.md)

::: tip 本章学习目标
- 从正样本索引写出完整的双视图对比目标。
- 区分编码器表征和投影头输出的评估。
- 用保留或破坏任务语义的增强，检验相似度指标的边界。

**前置：** [第 2 章](./geometry-and-similarity.md)的余弦相似度和[第 4 章](./evaluating-representations.md)的冻结探针。

**实践方式：** [notebook 与已执行输出](./notebooks/contrastive-learning.md)，CPU 合成实验；比较报告 3 个种子的均值与最小／最大值。没有下载预训练模型或使用真实行情。
:::

两次观察同一个对象，编码器应该给出相近向量。但怎样才算“同一个对象”？图像裁剪、句子改写或盘口扰动，都在替模型决定什么可以忽略。本章先把这项决定显式写出来，再用一个失败的增强检查它。

<RepresentationLearningMap active="contrastive-learning" />

::: info 代码只有一个来源
正文片段导入自<a href="/representation-learning/code/contrastive-learning.py" download>完整独立脚本</a>。全部 imports、执行输出和 Plotly 交互图见 [notebook](./notebooks/contrastive-learning.md)；安装与整包下载见[实验环境](./setup.md)。
:::


## 入门例子：用四个向量看清正负配对

取两个原样本 A、B，各生成两种视图，顺序为 A₁、B₁、A₂、B₂。暂令 A 的两个向量都是 $(1,0)$，B 的两个都是 $(0,1)$，温度为 1。相似度表为：

| 锚点\\候选 | A₁ | B₁ | A₂ | B₂ |
| --- | --- | --- | --- | --- |
| A₁ | 自身排除 | 0 | **1：正例** | 0 |
| B₁ | 0 | 自身排除 | 0 | **1：正例** |
| A₂ | **1：正例** | 0 | 自身排除 | 0 |
| B₂ | 0 | **1：正例** | 0 | 自身排除 |

第一行在三个有效候选中把 A₂ 当正确答案，概率为 $e/(e+1+1)$，损失为 $-\log(e/(e+2))\approx0.551445$。分母必须包含正例，才表示“正确候选在所有有效候选中的份额”。一般 B 个样本时，配对编号为 $(i+B)\bmod2B$。

<<< @/public/representation-learning/code/contrastive-learning.py#walkthrough

先预测把温度从 1 改成 0.5 后损失怎么变，再在 notebook 入门单元运行：本例正例已经最相似，损失会减小；错配或难负例下不能沿用“越小越好”的结论。完整训练先用编码器得到 $h$，再经投影头得到 $z$ 计算损失；下游探针读取哪个向量，要与训练投影分开记录。

## 1. 正样本由增强定义

令 $t_1,t_2$ 是独立采样的增强，$h=f_\theta(t(x))$ 是编码器表征，$z=\operatorname{normalize}(g_\psi(h))$ 是投影头输出。对比损失作用在 $z$，下游读出可以使用 $h$；两者不要混用名称。

一个原始批次有 $B$ 个样本，两种视图合起来共 $2B$ 个向量。对锚点 $i$，令 $p(i)$ 为同一原始样本的另一视图，采用

$$
\ell_i=-\log\frac{\exp(z_i^\top z_{p(i)}/\tau)}
{\sum_{k\ne i}\exp(z_i^\top z_k/\tau)},\qquad
\mathcal L=\frac1{2B}\sum_i\ell_i.
$$

分母排除自己，包含正样本。若先放第一组视图、再放第二组，正样本索引就是 $(i+B)\bmod 2B$。脚本用对角线负无穷排除自己，再交给交叉熵；不必手算指数后相除。还用人工单位向量检查：正确配对的损失应小于错位配对。

温度 $\tau$ 缩放相似度差异。较小温度让高相似的竞争者得到更大权重，也会放大错误配对或伪负样本的影响。它不是“越小越好”的旋钮。

## 2. 先声明哪些信息允许被擦除

输入有八维：前两维是状态，后六维是放大三倍的独立干扰；下游标签为 $y=\mathbf1[x_1>0]$。两个视图都给状态加少量噪声，并独立重采样干扰。

- **保留语义：** 两个视图共享状态，只重采样干扰。
- **破坏语义：** 连第一维状态也分别重采样，配对已不再保证标签一致。

第二种增强仍然拥有“来自同一行”的索引，却失去了任务所需的共同信息。这就是我们要检验的错误。

<<< @/public/representation-learning/code/contrastive-learning.py#views

训练、验证、合成测试分别为 1024、256、512 行，数据种子为 910、911、912。表示训练不使用标签；冻结读出只使用前 256 个训练样本的标签。验证读出仅记录，不参与选参或检查点选择。

编码器为 $8\to32\to8$ 的 ReLU 网络，投影头为 $8\to8\to8$。每个条件训练 400 次、原始批次 64，Adam 学习率 0.003。数据批次和两组噪声由种子 920 预生成；初始化用 11、22、33。对照改变增强类型或温度，其他条件固定，均取最后一步。

## 3. 完整损失与训练

<<< @/public/representation-learning/code/contrastive-learning.py#train

正样本拉近只约束一半问题；其他样本参与分母，鼓励区分实例，防止常数表示轻易满足目标。但不同实例可能具有相同的下游类别：对本章二分类而言，它们是语义上的伪负样本。实例判别目标与类别判别目标存在差异。

一个批次提供的竞争者数量受批次大小影响。本章固定批次，仅比较上述两个因素，不能据此推断大批次的收益或某个温度已经充分收敛。

## 4. 正样本很近，仍可能没有任务信息

<<< @/public/representation-learning/code/contrastive-learning.py#probe

读出用训练统计量标准化特征，再解固定岭参数的线性最小二乘分类器；编码器与投影头分别评估，不反传更新它们。正样本余弦统一在种子 921 生成的保留语义测试视图上测量，包括使用破坏语义增强训练的模型。这样各条件共享同一测试输入。以下是独立合成测试集、三个初始化种子的均值与范围：

<<< @/public/representation-learning/outputs/contrastive-learning.txt

![增强与温度对编码器读出和共同测试视图正样本相似度的影响；误差线为三个初始化种子的最小值到最大值。](/representation-learning/figures/contrastive-learning-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/contrastive-learning-experiment.svg)

保留语义、温度 0.1 时，编码器读出约为 0.947；破坏语义后降至约 0.590，而正样本余弦仍达到约 0.977。模型成功对齐了增强保留的内容，这些内容却不足以预测我们定义的标签。单独监控正样本相似度会漏掉这个失败。

温度 0.5 的读出均值更低、种子范围更宽；这只说明当前预算与配方下的结果。投影输出的探针也不总与编码器一致，因此交付向量前，要记录使用的是哪个输出、是否归一化。

## 5. 放到实际数据里怎么检查

先从标签语义反推增强。文本删词可能删掉否定，图像裁剪可能移除目标；对未来收益任务，时间打乱、价位交换或改写订单流方向，也可能改变预测信息。不能因为训练标签没有参与，就认为增强天然安全。

工程实验至少保存正样本构造、负样本范围、温度、批次大小、编码器与投影头版本，同时报告冻结读出。这里实现的是向量上的 SimCLR 风格教学目标，没有复现其图像增强、ResNet、训练规模或 ImageNet 性能。


## 实验补充：观察处理前后的数据

![原始数据与处理后的特征，来自脚本实际保存的同一批实验记录。](/representation-learning/figures/contrastive-learning-before-after.svg)

[打开前后对照原图](/representation-learning/figures/contrastive-learning-before-after.svg)

前三张图使用同一批测试样本，依次展示原始输入、保留内容的增强训练后、故意破坏任务信号的增强训练后。最后一张直接画首个样本的原始通道与两个增强视图，帮助检查“增强到底改掉了什么”。学习模型固定为种子 11。

涉及 PCA 的坐标轴只在训练特征拟合，不同空间各自拟合，不能跨图直接比较距离。二维图只展示部分信息，效果仍由留出指标核验。绘图代码已放入完整脚本与可下载 notebook 的 `plotting` 区域。

## 本章结论

对比学习把“应当相近”的判断变成可优化目标，但这个判断来自数据配对和增强。当前实验中，破坏任务状态仍能获得很高的正样本相似度，因此训练目标和冻结任务必须一起检查。

::: warning 常见误区
正样本来自同一条原始记录，不保证仍共享目标语义。高余弦不保证下游准确率。投影头为训练目标服务，交付向量时必须另行比较。
:::

## 检查理解

1. 为什么分母要排除锚点自己，却包含正样本？

   <details><summary>参考答案</summary>

   自己与自己的相似度是没有判别价值的恒等项；正样本则是交叉熵希望从其余候选中识别出的正确项。

   </details>

2. 更换投影头后，为什么要分别测量 h 与 z？

   <details><summary>参考答案</summary>

   投影头可能调整或丢弃信息以满足对比目标。训练空间表现良好，不代表同一输出最适合下游读出。

   </details>

3. 同类实例互为负样本就一定不能训练吗？

   <details><summary>参考答案</summary>

   不一定；实例区分仍可能学到可迁移结构。但它与下游类别语义存在冲突，需要通过负例设计及留出评估检查，不能仅由损失下降判断。

   </details>

## 参考资料

- Chen et al., [SimCLR：A Simple Framework for Contrastive Learning of Visual Representations](https://arxiv.org/abs/2002.05709)，增强组合、投影头和对比目标的原始研究。
- [SimCLR 作者实现](https://github.com/google-research/simclr)，用于进一步核对完整图像训练配方；本章没有运行该仓库。

继续阅读：[第 10 章：非对比学习与表征坍塌 →](./noncontrastive-learning.md)。
