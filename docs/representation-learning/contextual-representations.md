---
title: "第 14 章：大模型内部的上下文表征"
description: "逐层提取上下文向量，比较目标词、CLS 与均值读出，并验证补齐掩码。"
pageClass: representation-learning-course
prev:
  text: 第 13 章 · 词元与嵌入空间
  link: /representation-learning/token-embeddings
next:
  text: 第 15 章 · 句向量与语义对比学习
  link: /representation-learning/sentence-embeddings
---

# 第 14 章：大模型内部的上下文表征

<a href="/representation-learning/notebooks/contextual-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/contextual-representations.md)

[全书目录](./index.md#book-contents) · [上一章](./token-embeddings.md) · [实验 notebook](./notebooks/contextual-representations.md)

::: tip 本章学习目标
- 明确 hidden_states 的层索引、位置与张量形状。
- 正确区分注意力掩码和池化掩码，检查批次补齐不变性。
- 在固定小型任务上比较层和池化，不从天花板结果编造优劣。

**前置：** [第 13 章](./token-embeddings.md)的分词与查表、[第 4 章](./evaluating-representations.md)的冻结探针。

**实践方式：** [已执行 notebook](./notebooks/contextual-representations.md)与[实验环境](./setup.md#language-labs)。使用固定版本英文 BERT-tiny，CPU 即可；首次下载约 17.8 MB 权重，缓存后可离线运行。
:::

同一个 bank 放进两句话，查表向量相同，上下文层却可能不同。现在的问题变成：该取 bank 的位置、开头的 CLS，还是全部词的均值？如果只改变同批另一句话的长度，当前句子的向量也变了，我们测到的还是同一个表示吗？

<RepresentationLearningMap active="contextual-representations" />

::: info 实验与代码范围
正文片段导入自<a href="/representation-learning/code/contextual-representations.py" download>完整独立脚本</a>，notebook 从脚本生成。第 13～14 章为固定预训练检查点的机制检查，第 15～17 章报告三个训练初始化的均值与范围。小型英文模型和人工编写文本用来检查机制与流程，尚未验收中文、生产流量或大参数模型。
:::


## 入门例子：补齐的位置为何还要从均值里去掉

设两个有效词元的向量为 $(1,0)$、$(0,1)$，补齐位置的输出碰巧为 $(9,9)$。正确内容均值是 $(0.5,0.5)$；直接对三行取平均却是 $(10/3,10/3)$。注意力掩码控制模型能读哪些位置，池化掩码控制最终平均哪些位置，二者各司其职。

![注意力可见范围与输出池化位置分别由不同掩码控制。](/representation-learning/figures/reader-language-masks.svg)

**怎么读这张图：** BERT 的内容词元能利用左右语境；因果解码器只利用当前位置及允许的前缀。底部另列内容池化：PAD、CLS、SEP 在本章均不参加内容均值。

| 名称 | 先这样理解 |
| --- | --- |
| CLS / SEP / PAD | 分类汇总起点、句段边界、补齐所用的特殊词元 |
| LayerNorm | 在一个位置的特征维度上调整数值尺度的层 |
| `hidden_states` | 输入嵌入模块和各层输出的集合，每项都有批次、位置、特征三个轴 |
| `pooler_output` | BERT 对 CLS 再作额外变换后的输出，与直接读取 CLS 有别 |

先把 notebook 入门例子的 padding 行改大，正确池化应保持不变。第 14 章实际用两层双向 BERT 检查接口；迁移到生成式大模型时，需重新核对因果可见性、提示模板、有效末位置和层。首遍先读懂这些差别，再运行大参数模型。

## 1. 给每个向量一个准确坐标

一个序列的第 $\ell$ 层表示写成 $H^{(\ell)}\in\mathbb R^{B\times T\times d}$。固定模型后，仍需指定层号、token 位置或聚合方式，才能定义用于比较的向量。

Transformers 的 BERT 在 `output_hidden_states=True` 时返回输入嵌入模块输出和各 Transformer 层输出。这里两层模型共三个索引：

| 索引 | 本实验对应内容 |
| --- | --- |
| 0 | 词嵌入、位置／类型嵌入及 LayerNorm 后的表示 |
| 1 | 第一层 Transformer 输出 |
| 2 | 第二层、也是最后一层输出 |

索引 0 已不是上一章直接读取的原始词嵌入。BERT 的 `pooler_output` 还包含对 CLS 的额外变换；本章 `cls` 明确使用隐藏状态的第 0 个位置，不使用 pooler。

## 2. 两种掩码解决两件事

注意力掩码规定哪些 key 位置可被关注，池化掩码规定最终汇总哪些位置。对 BERT 的有效内容向量，本章用

$$
z=\frac{\sum_t m_t H_t}{\sum_t m_t},\qquad
m_t=\mathbf1[\text{非 padding 且非特殊词元}].
$$

padding key 被屏蔽，并不要求对应 query 的输出也为零；直接 `hidden.mean(1)` 仍会混入这些位置。CLS、SEP 是否参与平均则是另一个选择，本章固定为排除，避免把两种选择混着比较。

<<< @/public/representation-learning/code/contextual-representations.py#pooling

完整脚本先生成 `attention_mask` 与 `special_tokens_mask`，再建立内容掩码；空内容文本直接拒绝。固定模型用 `eval()` 和无梯度推断，防止 dropout 让重复提取产生随机差异。

## 3. 用 bank 小任务检查上下文

人工编写 12 句训练文本与 8 句留出文本，按银行／河岸二分。每句 bank 都在同一个位置；训练集每类 6 句，测试每类 4 句。比较三个层索引下的 bank、CLS、内容均值，另保存未掩码均值的结果。

<<< @/public/representation-learning/code/contextual-representations.py#data

每种表示只用训练集拟合均值、标准差和带偏置岭读出，岭参数固定为 1。模型完全冻结，测试句子没有进入探针拟合，也不按测试结果选择某层。这里没有单独调参验证集，而是预先固定全部选择。

模型在预训练期见过什么无法由这组代码核实，因此“留出”只指本实验的监督读出边界。这也不是跨领域语义理解基准：river、loan 等明显词项足以提供线索。

## 4. 让相同句子与不同长度句子同批

分别单独编码 `the bank approved my loan`，以及把它与更长句子一起编码。内容掩码均值应该只出现微小浮点差异；未掩码均值则会吸收额外补齐位置。

<<< @/public/representation-learning/code/contextual-representations.py#padding

本次最大坐标差约为：正确均值 $8.3\times10^{-7}$，未掩码均值 0.792。脚本对前者检查容差 $10^{-4}$。这是一个可以直接加入编码流水线的性质检查，能够发现与批次组成相关的表示漂移。

## 5. 结果里没有支持的排名就留空

<<< @/public/representation-learning/outputs/contextual-representations.txt

![固定词义探针在层 0 的目标词与 CLS 上为 50%，上下文层为 100%；均值在层 0 已达 100%，任务存在明显词项线索。](/representation-learning/figures/contextual-representations-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/contextual-representations-experiment.svg)

层 0 的 bank 与 CLS 对两类没有上下文差异，读出为 50%；内容均值在层 0 已达到 100%，说明词袋线索就足够。两层上下文的三种读出也都达到 100%，本实验无法据此确定哪个上下文层或池化“最佳”。

右图将实现错误与任务分数分开。一个带 padding 污染的向量可能仍在这个容易任务上拿到满分，所以任务准确率不能取代接口性质检查。

## 6. 迁移到生成式大模型时改变什么

自回归解码器通常带因果掩码：位置 $t$ 的状态只能接触允许的前缀，后面的关键词无法影响前面的目标词。BERT 的 bank 可以利用右侧语境，不能直接把本章结果套到解码器同一位置。

选择最后有效 token 或 EOS 作为句向量时，检查它是否存在、是否进入了模板，左／右 padding 如何处理，以及真正的最后有效索引。对内容均值则继续明确特殊词元和 padding 的排除规则。

统一接口还应记录模型 revision、聊天模板、系统提示、层号、最大长度、数值精度与归一化。做跨层研究时固定这些条件，再在训练／验证集上选择层与池化，最后只评估一次测试集。本章实际执行的是小型双向 BERT，不包含生成式大模型下载或推断。


## 本章结论

上下文表示由模型、层、位置和池化共同定义。小任务能验证状态确实发生上下文交互，却不能决定所有任务的最佳层；补齐不变性则提供独立的工程检查。

::: warning 常见误区
hidden_states[0] 在此包含位置、类型与归一化。注意力屏蔽 padding 不代表均值可以忽略掩码。双向编码器和因果解码器拥有不同可见信息；小样本满分不构成通用语义结论。
:::

## 检查理解

1. 为什么层 0 的 bank 探针是 50%，均值却是 100%？

   <details><summary>参考答案</summary>

   目标词的静态位置与 ID 相同，没有其他词的信息；均值已经汇总 loan、river 等其他词，因此任务可以靠词袋线索完成。

   </details>

2. attention_mask 已传给模型，为什么还要池化掩码？

   <details><summary>参考答案</summary>

   注意力掩码控制 key 的可见性，不保证 padding query 输出为零。聚合时仍需明确排除它们。

   </details>

3. 能否因为本例最后层满分，就固定所有任务只用最后层？

   <details><summary>参考答案</summary>

   没有足够证据。本例小且简单，多层出现天花板；应在更有区分力的验证任务上预先选层，再评价独立测试。

   </details>

## 参考资料

- Devlin et al., [BERT](https://arxiv.org/abs/1810.04805)，双向上下文预训练与输入表示。
- [Transformers 4.57.3：BERT 输出接口](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/bert)，hidden_states 与 pooler_output 的区别。
- [BERT-tiny 模型卡与来源](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)，固定提交 `6f75de8b…`；模型卡标注英文、MIT，介绍紧凑 BERT 的来源。

继续阅读：[第 15 章：句向量与语义对比学习 →](./sentence-embeddings.md)。
