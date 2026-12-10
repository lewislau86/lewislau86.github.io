---
title: 参考资料与来源
description: 区分理论参考、PyTorch 实践资料与前沿论文，说明本书怎样使用来源。
pageClass: representation-learning-course
prev:
  text: 实验约定
  link: /representation-learning/experiment-protocol
next:
  text: 实验环境
  link: /representation-learning/setup
---

# 参考资料与来源

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

本书采用独立讲解与实验设计。理论参考帮助组织问题，作者实现帮助核对方法，本书实验只对实际运行和验证过的条件下结论。

## 理论参考

[《深度表征学习的原理与实践》](https://ma-lab-berkeley.github.io/deep-representation-learning-book/zh/index.html)是主要理论参考之一。计划结合其问题视角，讲解低维结构、去噪、压缩、展开优化与表征的一致性；具体对应会在相关章节成文时补充原始章节链接与适用假设。

本站已有的 [TinyLLM](../tinyllm/index.md)可作为张量、嵌入、注意力和训练机制的补充阅读。本书仍围绕表征的目标与评估推进，按需链接基础知识。

## PyTorch 与动手资料

| 来源 | 在本书中的用途 |
| --- | --- |
| [PyTorch 官方教程](https://docs.pytorch.org/tutorials/) | 查阅张量、数据、训练和性能工具的使用方法；具体版本随实验固定 |
| [UvA：SimCLR 动手教程](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial17/SimCLR.html) | 参考对比学习实验怎样连接增强、训练目标与下游评估 |
| [Sentence Transformers 训练示例](https://sbert.net/docs/sentence_transformer/training/examples.html) | 查阅句向量训练、领域适配与语义检索相关实现 |

这些是外部参考入口，本书尚未对其所有代码和依赖作运行验收。使用某段实现时，在对应章节记录具体来源、版本与本地验证范围。

## 第 6～12 章原始研究与代码

| 章节 | 原始研究 | 作者代码或进一步阅读 |
| --- | --- | --- |
| 6 · 去噪 | [Vincent et al., 2010](https://www.jmlr.org/papers/v11/vincent10a.html) | [原书第 3 章](https://ma-lab-berkeley.github.io/deep-representation-learning-book/zh/Ch3.html) |
| 7 · 掩码 | [MAE](https://arxiv.org/abs/2111.06377) | [facebookresearch/mae](https://github.com/facebookresearch/mae) |
| 8 · 预测 | [I-JEPA](https://arxiv.org/abs/2301.08243) | [facebookresearch/ijepa](https://github.com/facebookresearch/ijepa) |
| 9 · 对比 | [SimCLR](https://arxiv.org/abs/2002.05709) | [google-research/simclr](https://github.com/google-research/simclr) |
| 10 · 非对比 | [VICReg](https://arxiv.org/abs/2105.04906) | [facebookresearch/vicreg](https://github.com/facebookresearch/vicreg) |
| 11 · 编码率 | [MCR²](https://arxiv.org/abs/2006.08558) | 原书的压缩视角与章内推导 |
| 12 · 展开与白盒 | [LISTA](https://icml.cc/2010/papers/449.pdf)、[CRATE](https://arxiv.org/abs/2306.01129) | [Ma-Lab-Berkeley/CRATE](https://github.com/Ma-Lab-Berkeley/CRATE) |

正文与合成实验均独立编写。作者仓库提供完整模型的阅读入口，本轮执行的是本书教学脚本。已知坐标教师、向量上的对比损失和单投影注意力分别标明简化条件，不作为论文完整复现。

## 第三部分：语言与语义表示

| 对应内容 | 原始研究或官方实现 |
| --- | --- |
| 分词、输入嵌入、上下文 | [BERT](https://arxiv.org/abs/1810.04805)、[Transformers 4.57.3 BERT 文档](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/bert) |
| 本书实际检查点 | [BERT-tiny 固定提交与模型卡](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)、[紧凑模型预训练研究](https://arxiv.org/abs/1908.08962) |
| 句向量目标 | [Sentence-BERT](https://arxiv.org/abs/1908.10084)、[SimCSE](https://arxiv.org/abs/2104.08821) |
| 领域训练背景 | [Don’t Stop Pretraining](https://arxiv.org/abs/2004.10964)；本书采用另一个检索监督目标 |
| 检索与排序 | [Retrieve & Re-rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)、[BEIR](https://arxiv.org/abs/2104.08663) |

第 13～17 章实际执行固定英文小型 BERT，运行与文件校验见[语言实验环境](./setup.md#language-labs)。句向量和领域实验在冻结特征上训练线性投影；重排是配对嵌入 MLP。没有复现上述论文的完整训练、生产语言模型或公开基准性能。

## 第四部分：时间序列与 L1／L2

| 主题 | 原始资料 |
| --- | --- |
| 消息与盘口字段 | [Nasdaq TotalView-ITCH 5.0 规范](https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/NQTVITCHSpecification.pdf) |
| 最优档 OFI | Cont et al., [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402) |
| 订单簿深度模型 | Zhang et al., [DeepLOB](https://arxiv.org/abs/1808.03668) |
| 时间序列表征 | Yue et al., [TS2Vec](https://arxiv.org/abs/2106.10466)、[作者代码](https://github.com/zhihanyue/ts2vec) |
| 序列接口和切分 | [PyTorch GRU](https://docs.pytorch.org/docs/2.11/generated/torch.nn.GRU.html)、[TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) |

第 18～21 章实际执行的是本地合成快照和小型线性／GRU 实验，没有下载 LOBSTER、复现上述论文训练或验收交易收益。行情字段、接收时刻与时间边界见[行情实验环境](./setup.md#market-labs)。

## 第五部分：其他数据类型的表征

| 章节 | 原始资料与进一步阅读 |
| --- | --- |
| 22 · 视觉 | [digits 数据说明](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)、[DINOv3](https://arxiv.org/abs/2508.10104) |
| 23 · 表格 | [Revisiting Deep Learning Models for Tabular Data](https://arxiv.org/abs/2106.11959) |
| 24 · 图 | [GCN](https://arxiv.org/abs/1609.02907)、[NetworkX Zachary 数据](https://networkx.org/documentation/stable/reference/generated/networkx.generators.social.karate_club_graph.html) |
| 25 · 音频 | [PyTorch 2.11 STFT](https://github.com/pytorch/pytorch/blob/v2.11.0/torch/functional.py)、[wav2vec 2.0](https://arxiv.org/abs/2005.11401) |
| 26 · 多模态 | [CLIP](https://arxiv.org/abs/2103.00020)、[ImageBind](https://arxiv.org/abs/2304.07193) |
| 27 · 动态 | [World Models](https://arxiv.org/abs/1803.10122)、[PlaNet](https://arxiv.org/abs/1811.04551) |

这些论文用于解释概念和后续阅读；本轮实际运行的是本书 CPU 小实验，没有执行其完整预训练或规划任务。数据划分、前后图与定量结果见[第五部分环境](./setup.md#modality-labs)。资料核对日期为 2026-12-10。

## 第六部分：实验与系统工程

| 章节 | 官方资料 |
| --- | --- |
| 28 · 复现 | [PyTorch 2.11 随机性](https://docs.pytorch.org/docs/2.11/notes/randomness.html)、[检查点](https://docs.pytorch.org/tutorials/recipes/recipes/saving_and_loading_a_general_checkpoint.html) |
| 29 · 性能 | [微基准工具](https://docs.pytorch.org/docs/2.11/benchmark_utils.html)、[AMP 与梯度累积](https://docs.pytorch.org/docs/2.11/notes/amp_examples.html)、[CUDA 内存](https://docs.pytorch.org/docs/2.11/notes/cuda.html#cuda-memory-management) |
| 30 · 系统 | [序列化](https://docs.pytorch.org/docs/2.11/notes/serialization.html)、[Faiss 作者教程](https://github.com/facebookresearch/faiss/wiki/Getting-started)、[Python 路径替换](https://docs.python.org/3/library/os.html#os.replace) |

本轮只验收本书 CPU 实验与本地文件流程；未执行 GPU/AMP、Faiss ANN、并发服务或跨平台恢复。资料核对日期：2026-12-10。

## 前沿论文

已成文的[第 31 章](./frontier-research.md)集中介绍六组研究；其[参考资料](./frontier-research.md#references)列出论文、版本、日期和作者代码入口。新增三个机制诊断有独立脚本和已执行 notebook，CKA 另参考 [Kornblith et al.](https://arxiv.org/abs/1905.00414)，不代替六组前沿论文复现。

## 引用与实验怎样区分

- 讲论文的方法或结果时，链接到原始研究，写明该结果的实验条件。
- 给出本书的实验建议时，直接标注“待实现”或“待验证”。
- 记录自己的结果时，提供可运行代码、环境和原始输出。
- 大段转载、翻译、图片与代码复用，在使用前核对各自许可；本书默认独立组织正文和配图。

第 6～21 章新增资料核对日期：2026 年 12 月 10 日；其他入口沿用 12 月 9 日记录。

继续阅读：[实验环境与代码下载 →](./setup.md) · [第 31 章：前沿研究](./frontier-research.md)
