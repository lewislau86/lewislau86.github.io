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

## 前沿论文

已成文的[第 31 章](./frontier-research.md)集中介绍六组研究；其[参考资料](./frontier-research.md#references)列出论文、版本、日期和作者代码入口。

## 引用与实验怎样区分

- 讲论文的方法或结果时，链接到原始研究，写明该结果的实验条件。
- 给出本书的实验建议时，直接标注“待实现”或“待验证”。
- 记录自己的结果时，提供可运行代码、环境和原始输出。
- 大段转载、翻译、图片与代码复用，在使用前核对各自许可；本书默认独立组织正文和配图。

资料入口核对日期：2026 年 12 月 9 日。

继续阅读：[实验环境与代码下载 →](./setup.md) · [第 31 章：前沿研究](./frontier-research.md)
