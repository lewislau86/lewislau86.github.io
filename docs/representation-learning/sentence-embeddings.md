---
title: "第 15 章：句向量与语义对比学习"
description: "实现共享句向量投影与双向对比损失，对固定意图文档做留出问法检索。"
pageClass: representation-learning-course
prev:
  text: 第 14 章 · 大模型内部的上下文表征
  link: /representation-learning/contextual-representations
next:
  text: 第 16 章 · 领域语义与表征适配
  link: /representation-learning/domain-adaptation
---

# 第 15 章：句向量与语义对比学习

<a href="/representation-learning/notebooks/sentence-embeddings.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/sentence-embeddings.md)

[全书目录](./index.md#book-contents) · [上一章](./contextual-representations.md) · [实验 notebook](./notebooks/sentence-embeddings.md)

::: tip 本章学习目标
- 区分预训练语言模型的池化输出和经过句子级目标训练的向量。
- 实现共享双编码器与批内正负例损失。
- 同时记录候选集合、语义标签、冻结范围和留出检索指标。

**前置：** [第 14 章](./contextual-representations.md)的掩码池化与[第 9 章](./contrastive-learning.md)的对比目标。

**实践方式：** [已执行 notebook](./notebooks/sentence-embeddings.md)与[实验环境](./setup.md#language-labs)。使用固定版本英文 BERT-tiny，CPU 即可；首次下载约 17.8 MB 权重，缓存后可离线运行。
:::

语言模型知道很多词，直接取均值却未必能把问题排到正确答案前面。我们把任务缩小到十二种服务意图：问题是“我忘记登录密码”，候选文档是“重置密码”。让这两类句子进入同一空间，能否改善未参与训练的问法？

<RepresentationLearningMap active="sentence-embeddings" />

::: info 实验与代码范围
正文片段导入自<a href="/representation-learning/code/sentence-embeddings.py" download>完整独立脚本</a>，notebook 从脚本生成。第 13～14 章为固定预训练检查点的机制检查，第 15～17 章报告三个训练初始化的均值与范围。小型英文模型和人工编写文本用来检查机制与流程，尚未验收中文、生产流量或大参数模型。
:::


## 入门例子：一个编码器调用两次

有两个问题 q₁、q₂，分别对应两篇文档 d₁、d₂。共享双编码器表示：用**同一套参数**先编码问题，再编码文档；两条调用路径的梯度汇总到同一套投影参数。文档向量可以提前算好缓存，问题到来时再算问题向量。

设两问题对两文档的分数矩阵为 $\begin{bmatrix}2&0\\0&2\end{bmatrix}$，每行沿对角线是正例。问题到文档看每一行，文档到问题看每一列，这就是双向目标。只训练投影时，上下文编码器保持原样，学习的是怎样组合已有信息来比较句子。

若三个问题的正确文档分别排第 1、2、6，Recall@1 为 1/3，Recall@3 为 2/3，未截断 MRR 为 $(1+1/2+1/6)/3=5/9$。先在 notebook 核对，再把第三个名次改为 3，观察哪个指标变化。候选数量与相关性标注必须随分数一起报告。

## 1. 双编码器先独立编码，再比较

问题 $q$ 和文档 $d$ 各自经过编码器，得到可以单独缓存的向量。本章共享同一个冻结 BERT 与线性投影：

$$
h(s)=\operatorname{MaskedMean}(\operatorname{BERT}(s)),\qquad
z(s)=\operatorname{normalize}(Wh(s)),\quad W\in\mathbb R^{64\times128}.
$$

可训练参数只有 8,192 个，BERT 权重保持不变。投影是句向量编码系统的一部分，但不改变 token 内部的上下文交互；它适合用来隔离句子级训练目标的作用。

Sentence-BERT 研究了孪生编码结构的句向量；SimCSE 则包括利用 dropout 构造视图的无监督设置及监督设置。本章用人工问题—意图配对训练共享投影，是受监督的检索教学实验，没有实现 SimCSE 的 dropout 方案或论文完整配方。

## 2. 先拆分问题，再训练

人工编写 12 个意图：密码、丢失卡片、转账、退款、发票、删除账户、机票、酒店、行李、意面、面包、米饭。每个意图有一条规范文档和六种问题。

| 内容 | 数量 | 使用范围 |
| --- | --- | --- |
| 每意图前 3 个问题 | 共 36 | 对比训练 |
| 每意图第 4 个问题 | 共 12 | 记录验证，不选参 |
| 每意图最后 2 个问题 | 共 24 | 留出检索评估 |
| 规范文档 | 共 12 | 训练目标与检索候选库共享 |

所有方法使用相同候选文档。这个设置检验已知意图的未见问法，规范文档确实在训练中出现过；它不检验未见文档或开放世界问题。

文本和意图标注直接写在完整脚本的 `fixtures` 区域，不取外部排行榜。问法由作者编写，独立句子之间可能共享明显词项；数据摘要保存在结果 JSON。预训练模型的数据污染状况没有进一步确认。

## 3. 每个批次一意图一问题

给定 $B=12$ 个问题与对应文档，形成相似度矩阵 $S_{ij}=z(q_i)^\top z(d_j)/\tau$，取 $\tau=0.1$。对角线是已知正例，其余候选是本任务定义的负例。

$$
\mathcal L=\frac12\left[
-\frac1B\sum_i\log\frac{e^{S_{ii}}}{\sum_j e^{S_{ij}}}
-\frac1B\sum_j\log\frac{e^{S_{jj}}}{\sum_i e^{S_{ij}}}
\right].
$$

每个批次恰好每个意图选一种训练问法，避免把同意图的两个问题错误地互当负例。不同意图之间仍可能相关，比如退款与发票；本实验规定每个问题只有一个相关文档，这个标签口径需要随业务重新审查。

<<< @/public/representation-learning/code/sentence-embeddings.py#training

训练固定为 200 次更新、Adam 0.003、每批 12 对。批次计划种子 1510 预先选择每个意图的三种问法之一，初始化种子为 11、22、33。三次训练共享同一批次计划和固定 BERT 特征，最后一步作为结果，不依据测试挑选种子或检查点。

## 4. 让基线和训练向量进入同一检索

基线使用 BERT 最后层内容均值归一化；适配版本使用上面的共享投影再归一化。对问题矩阵和文档矩阵作乘法即可精确搜索，按文档固定 ID 稳定处理并列。

<<< @/public/representation-learning/code/sentence-embeddings.py#experiment

每个问题只有一个相关意图文档，因此 Recall@1 等于第一名命中比例；Recall@3 是相关文档进入前三的比例；MRR 是全部 12 个候选中相关文档名次倒数的平均。这里的 MRR 没有截断，和第 17 章的 MRR@5 口径不同。

<<< @/public/representation-learning/outputs/sentence-embeddings.txt

![共享投影在固定候选库的留出问题上提高了平均 Recall@1 与 MRR，三个初始化仍有明显范围。](/representation-learning/figures/sentence-embeddings-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/sentence-embeddings-experiment.svg)

冻结均值的 Recall@1 为 0.542，训练投影的均值为 0.625，范围 0.542～0.708；MRR 从约 0.689 到均值 0.772。至少一个种子的第一名命中与基线相同，不能将平均改善写成每次都提高。

基线是一个固定检查点；它没有三次随机训练。图中的单点与三次初始化范围需要分别理解。候选仅有 12 个，24 条留出问题也不足以支持大规模系统的准确率承诺。

## 5. 训练什么，评估什么

共享投影成本很低，能调整已有信息的度量；如果任务要求理解编码器未保留的关系，单个线性变换可能无能为力。继续微调最后几层或全部编码器可以增加容量，也会改变计算成本与遗忘风险。

真正扩展训练时，优先检查意图标签、多相关文档、近重复问题与难负例。越相似的负例越需要核对是否其实也相关；“模型觉得难”不代表标签正确。

交付时把 BERT revision、分词、掩码池化、投影权重、归一化、最大长度一起版本化。若改动投影，文档向量必须重算；把旧文档投影与新问题投影混用，会改变相似度的含义。


## 实验补充：观察语义表征前后

![固定输入在编码或适配前后的实际向量与相似度。](/representation-learning/figures/sentence-embeddings-before-after.svg)

[打开前后对照原图](/representation-learning/figures/sentence-embeddings-before-after.svg)

两图使用相同顺序的 24 个留出问题与 12 篇规范文档，展示共享投影训练前后的余弦矩阵。两图使用相同的 −1～1 色阶。每个意图有两个测试问法，理想相关单元沿对应列形成两行条带。候选文档训练可见，示例投影固定种子 11；矩阵仅辅助定位混淆，完整效果仍由三初始化 Recall 与 MRR 判断。

完整脚本 `before_after` 与 `plotting` 区域给出数据提取和绘图代码，可在 notebook 中交互检查。

## 本章结论

句向量需要与使用方式相匹配的目标。本章在冻结 BERT 上训练共享投影，改善了这组已知意图的未见问法检索；它说明目标可以调整向量空间，也保留了种子波动、候选规模和标注口径的限制。

::: warning 常见误区
人工问题—文档配对是监督信息。规范文档训练可见，因此这是未见问法而非未见语料测试。近义问题进入负例前要核对标签；投影改变后要同时更新文档向量。
:::

## 检查理解

1. 冻结 BERT 后训练投影，为什么仍算句子表征适配？

   <details><summary>参考答案</summary>

   最终交付的是归一化投影后的向量，训练改变了问题与文档的比较空间；但其能力受冻结特征限制。

   </details>

2. 为什么每批只放同一意图的一种问法？

   <details><summary>参考答案</summary>

   本章的对角线交叉熵默认只有一个正例。放入同意图多个问题会让有效正例出现在负例位置，需另用多正例目标或掩码处理。

   </details>

3. 检索库规范文档在训练出现过，怎样准确描述留出？

   <details><summary>参考答案</summary>

   问题文本按预先约定留出，但意图与规范文档已知。它测试新问法检索，不能作为未见类别或未见文档的结果。

   </details>

## 参考资料

- Reimers and Gurevych, [Sentence-BERT](https://arxiv.org/abs/1908.10084)，孪生编码结构与句子表征。
- Gao et al., [SimCSE](https://arxiv.org/abs/2104.08821)，句向量对比学习与不同监督设置。
- [Sentence Transformers：训练概览](https://sbert.net/docs/sentence_transformer/training_overview.html)，扩展训练流程时的参考；本章直接使用 PyTorch。
- [BERT-tiny 模型卡与来源](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)，固定提交 `6f75de8b…`；模型卡标注英文、MIT，介绍紧凑 BERT 的来源。

继续阅读：[第 16 章：领域语义与表征适配 →](./domain-adaptation.md)。
