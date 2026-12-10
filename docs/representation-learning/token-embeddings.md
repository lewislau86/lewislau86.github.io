---
title: "第 13 章：词元与嵌入空间"
description: "从固定分词器和嵌入表出发，检查子词、词向量近邻与平均池化丢失的词序。"
pageClass: representation-learning-course
prev:
  text: 第 12 章 · 展开优化与白盒 Transformer
  link: /representation-learning/unrolled-white-box-models
next:
  text: 第 14 章 · 大模型内部的上下文表征
  link: /representation-learning/contextual-representations
---

# 第 13 章：词元与嵌入空间

<a href="/representation-learning/notebooks/token-embeddings.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/token-embeddings.md)

[全书目录](./index.md#book-contents) · [上一章](./unrolled-white-box-models.md) · [实验 notebook](./notebooks/token-embeddings.md)

::: tip 本章学习目标
- 区分字符、词元、ID、输入嵌入与上下文隐藏状态。
- 运行固定分词器，读取嵌入表并计算近邻。
- 用角色互换例子检查静态均值能保留什么。

**前置：** [第 2 章](./geometry-and-similarity.md)的余弦相似度；张量查表可补读 [TinyLLM 的嵌入章节](../tinyllm/embeddings-and-output.md)。

**实践方式：** [已执行 notebook](./notebooks/token-embeddings.md)与[实验环境](./setup.md#language-labs)。使用固定版本英文 BERT-tiny，CPU 即可；首次下载约 17.8 MB 权重，缓存后可离线运行。
:::

“the buyer paid the seller”和“the seller paid the buyer”用了同一组词，付款方向却相反。如果把每个词的向量取平均，模型还能区分吗？第三部分从这个可以直接计算的问题开始，再进入上下文、句子与检索。

<RepresentationLearningMap active="token-embeddings" />

::: info 实验与代码范围
正文片段导入自<a href="/representation-learning/code/token-embeddings.py" download>完整独立脚本</a>，notebook 从脚本生成。第 13～14 章为固定预训练检查点的机制检查，第 15～17 章报告三个训练初始化的均值与范围。小型英文模型和人工编写文本用来检查机制与流程，尚未验收中文、生产流量或大参数模型。
:::


## 入门例子：先看文本怎样变成一张表

`bank` 先被分词器映射成一个整数 ID，再按 ID 读取嵌入表的一行。ID 只表示行号：ID 200 不表示比 ID 100 “多一倍语义”。嵌入行由预训练学得，本章只读取已有参数，不重新训练它。

![文本先分词与查表，再经过上下文编码与池化得到可比较的句向量。](/representation-learning/figures/reader-language-levels.svg)

**怎么读这张图：** 查表后，每个 token 各有一个向量；上下文层允许词元交换信息；池化才把整句汇总为一个向量。词表 logits 则是预测各词元分数的另一条输出，不是句向量。

先运行 notebook 中三行假想嵌入表的查表示例，把整数列表变成二维张量，核对 ID 变更到底换了哪一行；再到本章固定模型的 `lookup` 区域，看真实的词元、ID 和 128 维向量。假想查表帮助理解接口，真实 bank 的 ID 以 tokenizer 输出为准。

## 1. 从文字到向量，有三道接口

分词器先把文本映射为一串词元 ID，嵌入表再把 ID 映射成向量：

$$
s\xrightarrow{\text{tokenizer}}(i_1,\ldots,i_T),\qquad
E\in\mathbb R^{V\times d},\quad X_t=E[i_t].
$$

$V$ 是词表大小，$d$ 是向量维数。一次查表输出 $[B,T,d]$；它尚未把整句话压成一个向量。同一个 ID 每次读取相同的行，所以单独的输入嵌入不能随句子区分 bank 的银行与河岸含义。

字符、词元和自然语言词并不一一对应。WordPiece 可以把不常见词拆成多个子词；这会改变序列长度、截断位置和后续池化的权重。中文文本使用英文词表时还可能落入未知词，编码器接收的内容已经发生损失。

| 对象 | 形状或含义 | 当前是否依赖其他词 |
| --- | --- | --- |
| 词元 ID | 整数序列 $[B,T]$ | 分词可能依赖原文本，ID 本身不是语义向量 |
| 输入词嵌入 | 查表得到 $[B,T,d]$ | 同一 ID 取同一向量 |
| 位置／类型嵌入 | 编码位置与句段 | 编码结构，但尚未做上下文交互 |
| 上下文隐藏状态 | Transformer 层输出 $[B,T,d]$ | 取决于掩码允许的其他位置 |
| 句向量 | 经池化／投影得到 $[B,d']$ | 信息取决于编码器、训练目标和聚合方式 |

## 2. 固定模型，也固定分词器

本部分使用 `prajjwal1/bert-tiny`：2 个 Transformer 编码层、隐藏维数 128、词表 30,522。它是紧凑的英文预训练 BERT，适合在 CPU 上看机制；后面讨论大模型接口时会明确架构差异。

固定的是完整提交 `6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837`，并分别校验 `config.json`、`vocab.txt` 与 `pytorch_model.bin` 的 SHA-256。首次运行下载到用户缓存，以后只读校验通过的文件。模型权重不打进本站下载包；来源和许可见章末模型卡。

<<< @/public/representation-learning/code/token-embeddings.py#model

`get_input_embeddings()` 返回模型实际使用的查表层；不从其他模型拼一份词表。分词器、大小写规则、特殊词元与权重属于同一个输入契约。`eval()` 关闭训练期 dropout，冻结权重保持本章为单次机制检查。

## 3. 先看真实切分，再看近邻

<<< @/public/representation-learning/code/token-embeddings.py#lookup

程序记录每个例子的文本、词元和 ID。`contextual` 被拆成 `context` 与 `##ual`；`liquidity microstructure` 拆得更细。中文“流动性 风险”在这个词表下变成未知词，无法据此检验中文金融语义。

静态近邻只在输入嵌入矩阵中计算，先逐行归一化，再按余弦排序；排除 bank 自己。结果里既有 deposit、banking 等相关词，也有 shelf。近邻反映预训练后查表空间的关系，不能把每一项自动解释成严格同义词。

这里没有计算频率与相似度的统计相关性。实际语料频率会影响词表和训练机会，但要验证频率效应，需要额外语料计数与受控实验，不能凭这几个近邻补出一个结论。

## 4. 平均为什么会丢掉角色方向

对词嵌入取平均：

$$
z(s)=\frac1T\sum_{t=1}^T E[i_t].
$$

若两句话的词元多重集合相同，这个函数对排列不变，付款人与收款人的角色变化会被擦除。浮点求和顺序可以留下极小数值误差，但那不提供可靠的词序编码。

<<< @/public/representation-learning/code/token-embeddings.py#order

完整脚本还把两句话送过同一个 BERT，比较最后层内容词元的均值。上下文编码可以引入顺序信息，但池化后的余弦仍约为 0.999175：有顺序机制并不等于已经形成适合关系方向判别的句向量空间。

<<< @/public/representation-learning/outputs/token-embeddings.txt

![输入嵌入的近邻与角色互换句子的余弦；上下文均值仍对两句给出很高相似度。](/representation-learning/figures/token-embeddings-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/token-embeddings-experiment.svg)

左图只比较静态词向量，右图比较句子的两种表示。它们来自一个固定检查点，没有训练重复或语义基准评分。不要把右图极小的余弦变化理解成模型已经理解付款关系。

## 5. 嵌入表怎样进入工程系统

保存向量时至少记录分词器与模型版本、是否小写化、特殊词元、最大长度、选取层、池化和归一化。更换任意一项，旧向量与新向量的相似度都需要重新验收。

新增领域词元时还要匹配扩展后的嵌入矩阵。只把一个长词加入词表，不会自动给新行赋予专业语义；它改变了输入接口，也引入需要训练的新参数。

对生成式大模型，输入词嵌入与用于预测词表的输出矩阵还可能共享权重。即便共享，当前位置的隐藏状态、词表 logits 和输入词向量仍承担不同职责，交付句向量时不能互换。


## 实验补充：观察语义表征前后

![固定输入在编码或适配前后的实际向量与相似度。](/representation-learning/figures/token-embeddings-before-after.svg)

[打开前后对照原图](/representation-learning/figures/token-embeddings-before-after.svg)

两句分别为银行存款与河岸语境。上排对照同一组词元查表与最后一层上下文状态，仅展示前 16 个维度；每张热图单独标注数值范围，不可按颜色跨层比较大小。下排画 bank 的完整 128 维向量：查表时两条线完全重合，上下文层后不同。坐标不对应手工命名概念，变化本身也不证明词义理解或分类准确率。

完整脚本 `before_after` 与 `plotting` 区域给出数据提取和绘图代码，可在 notebook 中交互检查。

## 本章结论

分词决定模型能接收哪些符号，查表给每个 ID 一个固定起点。词向量近邻与句子语义之间还隔着上下文、聚合与任务目标；角色互换实验把这种差距显式展示出来。

::: warning 常见误区
未知词已经丢失的文本信息无法靠池化补回。静态近邻含相关性而非同义保证。对顺序不变的均值表示，不能期待稳定恢复谁对谁做了什么。
:::

## 检查理解

1. 为什么同一个 bank ID 的静态向量无法单独区分两种词义？

   <details><summary>参考答案</summary>

   查表只以 ID 为索引，两种句子读同一行。差异需要由后续允许交互的上下文位置产生。

   </details>

2. 把两个句子的平均向量比较到小数点后很多位，能弥补词序丢失吗？

   <details><summary>参考答案</summary>

   不能。数学上的聚合对排列不变；浮点求和误差不是可依赖的角色编码。

   </details>

3. 换成支持中文的分词器，是否能直接复用这里的权重？

   <details><summary>参考答案</summary>

   不能随意替换。ID 与嵌入行的对应必须匹配模型；通常应选择匹配的中文或多语言模型，或完整设计并训练新的接口。

   </details>

## 参考资料

- Devlin et al., [BERT](https://arxiv.org/abs/1810.04805)，双向上下文预训练与输入表示。
- [BERT-tiny 模型卡与来源](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)，固定提交 `6f75de8b…`；模型卡标注英文、MIT，介绍紧凑 BERT 的来源。
- [Transformers 4.57.3：BERT 接口](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/bert)，输入、嵌入与隐藏状态的定义。

继续阅读：[第 14 章：大模型内部的上下文表征 →](./contextual-representations.md)。
