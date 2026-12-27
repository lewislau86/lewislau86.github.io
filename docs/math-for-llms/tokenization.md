---
title: "15.1 · 分词原理"
description: "手算三轮 BPE 合并，区分训练和编码，并用同一段原文比较不同分词器的代价。"
pageClass: math-book
outline: 2
---

# 15.1 · 分词原理

[全书目录](./index.md) · [上一节](./convolutional-networks.md) · [术语表](./glossary.md) · [下一节](./embedding-space.md)

::: tip 本章学习目标
手算三轮 BPE 合并，区分训练和编码，并用同一段原文比较不同分词器的代价。

**前置：** [9.1 熵](./entropy.md) · [14.7 生成模型](./generative-models.md)。

**实践方式：** [tokenization.ipynb](/math-for-llms/notebooks/tokenization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/tokenization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

给你三张卡片，依次写着 `abab`、`abab` 和 `abac`。每张卡片单独编码。机器开始只认识 a、b、c 三个符号，允许额外记住三个短串。怎样让它少读几步？

## 1. 从原文到整数序列

分词器把字符串变成词元编号序列，语言模型每一步在大小为 $V$ 的词表上预测一个编号。编号只标识词表中的一项。编号 101 与 102 恰好相邻，无法据此推断它们的含义相近。

先确定最小单位。按字符切分，上面三张卡片一共 12 项。按字节切分，ASCII 样例恰好也是 12 项，但一个汉字在 UTF-8 中常占三个字节。若要求逐字节还原，规范化、保留空格和未知符号的处理都属于编码协议。比如把两个连续空格统一改成一个，后续解码再精确也恢复不了原间距。

## 2. 训练一次字节对编码

这里用字符演示 BPE（Byte Pair Encoding）的合并规则。只在卡片内部统计相邻对。第一张有两次 ab 和一次 ba，第二张相同，第三张有 ab、ba、ac 各一次。合计 ab 五次、ba 三次、ac 一次。把 ab 换成一个符号，三张卡就变成：

| 卡片 | 第一轮 | 第二轮 | 第三轮 |
| --- | --- | --- | --- |
| 1、2 各自 | ab · ab | abab | abab |
| 3 | ab · a · c | ab · a · c | ab · ac |

第二轮，符号对 (ab, ab) 出现两次。第三轮只剩两对并列，脚本按符号对的字典序选 (a, c)。如果改用另一种并列规则，最终长度可能一样，学到的词表却会不同。

## 动手实验 · 按频次逐轮合并相邻符号 {#lab}

从头播放，先猜哪一对会胜出。最后一列是所有卡片合计的长度。程序还会把每张卡片的符号重新拼接，检查原文能否还原。

<MathSteps lesson="tokenization" title="按频次逐轮合并相邻符号">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/tokenization.md)。</MathSteps>

<<< @/public/math-for-llms/code/tokenization.py#model

下面是脚本的实际输出，前四列依次为轮次、合并项、命中次数、总词元数。

```text
1  a+b  5  7
2  ab+ab  2  5
3  a+c  1  4
末轮 [['abab'], ['abab'], ['ab', 'ac']]
```

## 3. 为什么统计次数和节省量要分开

字符串 aaa 里，aa 从下标 0 和 1 各出现一次。两次共用中间那个 a，同一轮只能实际替换一次。若第 $r$ 轮真正替换了 $m_r$ 个互不重叠的符号对，总长度满足

$$
T_R=T_0-\sum_{r=1}^{R}m_r.
$$

本例的三次节省量是 5、2、1，因此剩 4 项。部署时要保存合并优先级。对新文本重新统计并学习，会让同一个编号在训练和推理时对应不同的输入。试把第三张卡换成 ababab，按原规则回放，会先得到三个 ab，再从左到右得到 abab 和 ab。

[![上下括号都命中了 aa，但共用了中间的 a。按从左到右、不重叠的规则处理时，这轮实际只合并一次。](/math-for-llms/figures/tokenization.svg)](/math-for-llms/figures/tokenization.svg)

上下括号都命中了 aa，但共用了中间的 a。按从左到右、不重叠的规则处理时，这轮实际只合并一次。

## 4. 如果先给每个片段一个概率

Unigram 模型给候选片段分配概率。对给定文本的每一种合法切分，先把片段概率相乘，最优切分等价于使对数概率之和最大。记 $F(j)$ 为前 $j$ 个字符的最佳分数：

$$
F(0)=0,\qquad F(j)=\max_{i<j,\ x_{i:j}\in\mathcal V}\{F(i)+\log p(x_{i:j})\}.
$$

记录取得最大值的起点就能回溯。训练时还可以对不同切分求和。WordPiece 常见编码器按位置贪心选最长可用片段，并区分词首和续接位置。SentencePiece 提供直接处理原始文本的工具，可采用 BPE 或 Unigram，两种模型的选择规则仍有差异。

## 5. 更短的序列要付出什么

词表从 3 扩到 6，宽度为 $d$ 的嵌入表多出 $3d$ 个参数。若把三张卡片当作独立样本，不补齐时，完整注意力分数格数从 $4^2+4^2+4^2=48$ 降到 $1^2+1^2+2^2=6$。直接把总长度平方会把跨卡片的交互也算进去。

评测应在未参加词表训练的同一批原文上，分别看中文、英文、代码和数字的每字节词元数、长尾长度与解码还原率。若要比较预测成本，可把整段负对数概率换成每原始字节的比特数，计算方法见 [15.5](./language-model-probability.md)。

::: warning 常见误区
给定的合并表可以压缩这三张卡片。这里没有计入存储词表的字节数，也没有在独立语料上估计压缩率。
:::

## 本章结论

BPE 学习一组有顺序的局部替换。长度由实际发生的非重叠替换决定，比较系统成本时还要核对词表大小、样本边界和补齐策略。

## 检查理解

<details><summary>1 · 若允许相邻卡片跨界合并，多出的两对是什么？</summary>

第一张和第二张都以 b 结束，后继卡片都以 a 开始，因此多出两次 ba。

</details>

<details><summary>2 · 为什么解码后只比较字符总数还不够？</summary>

交换两个字符不会改变长度。要核对每张卡片的内容和边界。

</details>

<details><summary>3 · 把末轮结果补到同一长度，注意力有多少个分数格？</summary>

最长样本为 2，三个样本补齐后共 3 × 2 × 2 = 12 格。屏蔽无效位置未必省掉底层计算。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/01-Tokenization-Math/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/01-Tokenization-Math/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/01-Tokenization-Math/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/tokenization.md) · [打开静态图](/math-for-llms/figures/tokenization.svg)。

[下一节 · 15.2 嵌入空间 →](./embedding-space.md)
