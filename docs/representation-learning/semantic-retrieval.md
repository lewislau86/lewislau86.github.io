---
title: "第 17 章：用检索验证语义表征"
description: "固定查询、文档与相关性标注，分开测量截断、切块、投影和候选重排。"
pageClass: representation-learning-course
prev:
  text: 第 16 章 · 领域语义与表征适配
  link: /representation-learning/domain-adaptation
next:
  text: 第 18 章 · 从 L1／L2 数据到预测任务
  link: /representation-learning/market-data-and-targets
---

# 第 17 章：用检索验证语义表征

<a href="/representation-learning/notebooks/semantic-retrieval.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/semantic-retrieval.md)

[全书目录](./index.md#book-contents) · [上一章](./domain-adaptation.md) · [实验 notebook](./notebooks/semantic-retrieval.md)

::: tip 本章学习目标
- 实现稳定排序、父文档聚合与 Recall、MRR、nDCG 的明确口径。
- 在同一候选库区分输入覆盖、表征质量和重排收益。
- 保存逐条失败案例，验证重排无法召回候选外答案。

**前置：** [第 15 章](./sentence-embeddings.md)的句向量训练、[第 16 章](./domain-adaptation.md)的适配与回放。

**实践方式：** [已执行 notebook](./notebooks/semantic-retrieval.md)与[实验环境](./setup.md#language-labs)。使用固定版本英文 BERT-tiny，CPU 即可；首次下载约 17.8 MB 权重，缓存后可离线运行。
:::

假设正确答案都放在长页面末尾，而编码器只能读取开头 64 个 token。换一个更好的投影能挽回吗？如果重排器只看前五名，正确答案排第六又会怎样？本章把检索拆成可以分别测量的步骤。

<RepresentationLearningMap active="semantic-retrieval" />

::: info 实验与代码范围
正文片段导入自<a href="/representation-learning/code/semantic-retrieval.py" download>完整独立脚本</a>，notebook 从脚本生成。第 13～14 章为固定预训练检查点的机制检查，第 15～17 章报告三个训练初始化的均值与范围。小型英文模型和人工编写文本用来检查机制与流程，尚未验收中文、生产流量或大参数模型。
:::


## 入门例子：沿一条查询看完检索流水线

假设页面 D₁ 的答案在第二块，D₂ 是无关页面。查询与 D₁ 两块的相似度为 0.1、0.9，与 D₂ 为 0.6。按父文档最大值聚合，D₁ 得 0.9、D₂ 得 0.6；D₁ 的两个块只让这个页面占一个排名位置。截断若删掉第二块，答案根本没有进入向量，先修切块比先修投影更直接。

完整顺序是：查询 → 编码 → chunk 分数 → 父文档聚合 → 召回候选 → 候选内重排 → 文档指标。一个正确答案没进前五，前五重排就碰不到它。

| 查询 | 正确名次 r | Recall@5 贡献 | MRR@5 贡献 | nDCG@5 贡献 |
| --- | --- | --- | --- | --- |
| q₁ | 1 | 1 | 1 | 1 |
| q₂ | 2 | 1 | 1/2 | $1/\log_2 3$ |
| q₃ | 6 | 0 | 0 | 0 |

分别取三行平均，得到 2/3、1/2、约 0.543643。这里每个查询只有一个相关文档，理想 DCG 为 1；多相关或分级相关时，要对完整理想排名重新计算归一化分母。先在 notebook 把 r=6 改为 4，复算三个指标，再运行后面的真实检索对照。

## 1. 先固定问题、相关性与候选单位

合并前两章的 12 个通用意图与 12 个券商意图，得到 24 条规范文档。每个意图的前 3 个问题用于训练、第四个保留为验证、最后 2 个用于测试：共 72／24／48 个问题。

每个问题只有一个相关父文档，意图 ID 是判断相关性的依据。所有方法面对相同的 24 个父文档；本章不把多个相关 chunk 计作多份相关答案。

文档属于训练中已知的规范文档，本章评价已知意图的新问法。合并候选库后不同领域也相互竞争，所以分数不能与前两章各自 12 候选的分数直接比较。

## 2. 构造一个可检查的长文档失败

每个长页面由相同的通用说明重复八次，最后才放对应的规范答案。编码器最大长度为 64 token。脚本检查截断后的 24 个输入 ID 序列完全相同，保证我们确实构造了答案被截掉的情形。

对照切块将通用说明与规范答案分别编码，再按父文档聚合。这里使用已知句子边界，两块是教学简化；没有实现生产级滑动窗口、标题继承或跨句依赖处理。

词项基线用完整长文档计算 TF-IDF，IDF 只在文档库上拟合，不使用测试查询或相关性标签。它能看到末尾答案，与被截断的稠密整页条件的信息预算不同；这张比较用来定位流程问题，不用于宣称词项编码算法普遍更强。

<<< @/public/representation-learning/code/semantic-retrieval.py#corpus

对照条件依次为：词项全文、BERT 整页均值、投影整页、BERT 分块、投影分块、投影分块后重排。均值与投影的分块条件共享全部 chunk，便于把投影收益与切块收益分开。

## 3. chunk 先回到父文档

对查询 $q$ 与父文档 $D_j$ 的所有块，本章采用最大相似度：

$$
s(q,D_j)=\max_{c\in D_j} z(q)^\top z(c).
$$

最大池化适合“某一局部就能回答”的教学任务；块多的文档也会获得更多高分机会，实际系统应检查长度偏差。聚合后每个父文档只占一个排名位置，才计算本章文档级指标。

设相关文档名次为 $r_i$、查询数为 $N$，单相关条件下：

$$
\operatorname{Recall@}k=\frac1N\sum_i\mathbf1[r_i\le k],\quad
\operatorname{MRR@}k=\frac1N\sum_i\frac{\mathbf1[r_i\le k]}{r_i},
$$

$$
\operatorname{nDCG@}k=\frac1N\sum_i
\frac{\mathbf1[r_i\le k]}{\log_2(r_i+1)}.
$$

这里每条只有一个二元相关文档，理想 DCG 为 1。多相关或等级相关任务要显式计算理想排名，不能照搬这个简式。第 15～16 章使用未截断 MRR，本章报告 MRR@5。

<<< @/public/representation-learning/code/semantic-retrieval.py#metrics

程序用相关名次恰为 1、2、6 的人工分数矩阵核对公式：Recall@5 为 $2/3$，MRR@5 为 $1/2$。并列分数按固定候选 ID 稳定排序，因此整页全部相同的分数是 ID 顺序产生的退化排名，不是模型随机猜测。

## 4. 先召回五个，再重排五个

投影按第 15～16 章的通用训练与回放适配得到。重排器另行训练，输入分别编码的 $q,d$，拼接

$$
[q,d,|q-d|,q\odot d]\in\mathbb R^{512},
$$

交给 $512\to32\to1$ 的 ReLU MLP 打分，参数量 16,449。它是冻结句向量上的配对评分器，没有让两段文本的 token 交互，因此本章不会把它称为 token 交叉编码器。

重排器只使用训练问题和规范文档标签。150 次更新、每次每意图抽一个训练问题，24 个文档形成完整分类目标；Adam 0.003，批次计划种子 1710，初始化种子为 111／122／133。投影种子仍是 11／22／33，三组结果成对报告。

推断时只重排稠密召回前五名。其余候选分数设为负无穷，并检查每条恰好五个有限分数。代码还断言重排前后 Recall@5 相同，防止评价流程偷偷扩大候选。

<<< @/public/representation-learning/code/semantic-retrieval.py#reranking

训练时规范文档可见、使用全部负例；测试时重排只看召回候选。验证集保留但没有用于选参，所有结果来自固定最后一步。该结构用于演示候选范围与排序分工，不是完整生产重排训练配方。

## 5. 六个条件如何解释

<<< @/public/representation-learning/outputs/semantic-retrieval.txt

![正确答案被截断时，训练投影无法改善整页向量；切块恢复信息后再比较投影和前五候选重排。](/representation-learning/figures/semantic-retrieval-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/semantic-retrieval-experiment.svg)

| 条件 | 留出 Recall@1 | 当前能支持的解释 |
| --- | --- | --- |
| TF-IDF 全文 | 0.583 | 完整词项信息是有价值的基线 |
| BERT 整页 | 0.042 | 24 份截断输入相同，退化为并列顺序 |
| 投影整页 | 0.042 | 相同输入无法由共享映射重新区分 |
| BERT 分块 | 0.417 | 答案重新进入可编码范围 |
| 投影分块 | 均值 0.451 | 在相同 chunk 下，投影带来这次平均改善 |
| 前五重排 | 均值 0.486 | 候选覆盖保持不变，第一名排序有所改善 |

投影分块的 Recall@5 均值约为 0.743，重排后仍是 0.743；MRR@5 从约 0.564 到 0.589。TF-IDF 的第一名命中高于本次稠密与重排方案，因此结果没有支持“训练后一定击败词项基线”。

误差线为三个投影／评分器初始化的最小值与最大值；词项与冻结均值是确定性结果，重复显示的相同数值不构成三份独立实验证据。只有 48 条测试问题，也没有显著性或大规模置信区间分析。

## 6. 用逐条错误推动下一次实验

JSON 的 `errors_seed11` 保存查询、相关意图、稠密第一名、重排第一名和相关文档是否进入前五。先分清：输入中没有答案、召回未覆盖、覆盖但排序错误、标签可能含糊。它们对应不同的改动。

以下三条来自实际保存的种子 11 记录，用来说明平均改善没有覆盖所有案例：

| 留出问题 | 相关意图 | 稠密第一名 → 重排第一名 | 相关项在前五？ |
| --- | --- | --- | --- |
| I cannot find my payment card | card | card → withdraw | 是；重排把正确结果排错 |
| reverse the charge for my returned goods | refund | cancel → refund | 是；重排修正排序 |
| find me a seat on a plane | flight | spread → card | 否；候选内重排无法找回 |

这些案例只用于解释本次固定测试。之后若按它们修改模型，应另留新的最终测试集，避免反复对着同一组错误调参。

候选外漏召回应先改输入、候选生成或编码；已覆盖但排序错误才可能由更好的重排器解决。需要词项与语义互补时，可以另设混合召回和融合实验，但本章没有运行相应条件。

交付检索系统还需记录文档版本、切块器、父子映射、模型与投影、索引参数及指标口径。本章是 PyTorch 精确矩阵搜索，没有实现 ANN 索引或线上性能验收；这能先隔离表示与排序，避免把近似索引误差混入当前结论。


## 本章结论

检索把表征放回固定任务：能否覆盖正确文档，能否把它排到前面。截断、切块、投影与重排的收益需要逐项分开；本次重排提高第一名命中，但既无法挽回候选外答案，也没有超过全文词项基线。

::: warning 常见误区
先定义评价单位再聚合 chunk。单相关 nDCG 简式不适用于等级多相关。候选内重排不会增加同一 k 下的覆盖；全文词项与截断向量的信息预算也不同。
:::

## 检查理解

1. 为什么训练好的投影也无法改善本章整页检索？

   <details><summary>参考答案</summary>

   被截断后的所有文档 ID 序列相同，冻结模型和共享投影接收相同输入，无法生成各自答案的信息。

   </details>

2. 重排后 MRR@5 提高，Recall@5 为什么不变？

   <details><summary>参考答案</summary>

   重排只调整原前五候选内部的顺序，相关文档是否在这五个集合中没有变化。

   </details>

3. TF-IDF 第一名更准，可以直接说词项表征全面优于稠密表征吗？

   <details><summary>参考答案</summary>

   不能。候选、输入覆盖和任务均很小且特殊，全文基线还能看到被整页稠密条件截掉的末尾。应报告当前结果，再设计信息与预算更匹配的比较。

   </details>

## 参考资料

- [Sentence Transformers：检索与重排](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)，双编码召回与候选重排的职责。
- [Sentence Transformers：信息检索评估器](https://sbert.net/docs/package_reference/sentence_transformer/evaluation.html#informationretrievalevaluator)，进一步核对指标与相关性输入。
- Thakur et al., [BEIR](https://arxiv.org/abs/2104.08663)，异质任务下评价检索泛化的研究；本章没有执行 BEIR 基准。
- [BERT-tiny 模型卡与来源](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)，固定提交 `6f75de8b…`；模型卡标注英文、MIT，介绍紧凑 BERT 的来源。

继续阅读：[第 18 章：从 L1／L2 数据到预测任务 →](./market-data-and-targets.md)。
