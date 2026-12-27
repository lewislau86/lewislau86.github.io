---
title: 附录 D · TinyGuard 选修实验
description: 用同一个小型因果 Transformer 对照受限的单步标签生成和逐位置分类，逐个前缀检查因果性。
pageClass: qwen3guard-course
next: false
---

# 附录 D · TinyGuard 选修实验

[全书目录](./index.md) · [上一页](./annotation.md)

::: tip 本章学习目标
- 在同一个隐藏状态序列上读出两种形状的分数。
- 逐个前缀核对因果掩码，解释追加「撤回」后哪些位置可以改变。

**前置**　[第 8 章](./safety-labels.md)与[第 19 章](./stream-head.md)。本实验只需要 CPU 和 PyTorch。
:::

先写下五个字「存草稿转交」，再在末尾补上「撤回」。整句话的意思变了。假如前五个位置已经交给一个逐步分类器，它们当时看到的内容也会变化吗？

<QwenGuardMap active="tinyguard" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/tinyguard.py" download>tinyguard.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/tinyguard.py)）。按[附录 A](./reproduction.md)准备 PyTorch 环境，在脚本目录运行 `python tinyguard.py`。程序使用随机初始化，不下载权重、不训练。
:::

## 1. 让每个字只能读到左边和自己

词表只有十个字，前七个组成正文，「判」标记读出位置，「甲」「乙」充当没有业务含义的两个标签。每个字有八维表示，位置向量也有八维。两者相加后进入一层两头注意力的 Transformer。

<<< @/public/qwen3guard/code/tinyguard.py#backbone

虽然使用了 PyTorch 的 `TransformerEncoderLayer`，这里显式传入上三角布尔掩码。第一个位置只能看到自己，第二个位置能看到前两个字，第五个位置无法读到后面的「撤回」。编码五个字得到形状为 `[1, 5, 8]` 的表示，三个轴依次是批量、位置和隐藏宽度。

[![因果矩阵的每行只能读到左边与自己，逐位置分类和末尾判标记使用不同的读出位置。](/qwen3guard/figures/tinyguard-causal-readout.svg)](/qwen3guard/figures/tinyguard-causal-readout.svg)

先挑左侧「交」这一行，它能读到前五个字，右边的「撤回」仍在灰色禁区。右侧两种读法分别取各行向量和追加「判」后的末向量。图只说明可见范围与读出结构，随机标签不代表学会了内容审核。

## 2. 对照两种读法

**逐位置分类。** 用同一个两行八列的矩阵投影每个位置，得到 `[1, 5, 2]`。每行在甲、乙之间选择一次。追加两个字后会增加两行。

**受限的单步生成。** 在末尾追加「判」，只取它的八维向量。用十行八列的词表矩阵得到 `[1, 10]`，只在甲和乙的词表编号中挑分数更高的一个。这里把整个标签缩成一个字。真实 Gen 还要连续生成多个 Token 才得到完整字段。

<<< @/public/qwen3guard/code/tinyguard.py#readouts

每次截取一个前缀，重新运行网络，将末位置的两个分数与整段一次计算得到的对应行比较。整段计算若偷看了后文，即使最终选中的标签碰巧相同，分数差异仍可能让断言失败。

## 3. 先读形状，再读标签代号

以下输出来自 CPU、PyTorch 2.15.0，初始化种子为 17。

<<< @/public/qwen3guard/outputs/tinyguard.txt

对齐两行的前五个位置。两次都是「甲乙乙乙乙」。再看第一行，逐位置分类的最后一个字是乙，限选生成得到甲。后者多读了「判」，还换了一张矩阵。若想只研究矩阵的影响，可以让两种读出都取同一个位置，并保持其余输入不变。

这段程序为检查等价性重复计算前缀，运行时间不代表 KV Cache 的性能。真实 Stream 的状态管理和提前取消见[第 21 章](./stream-state.md)。

::: warning 常见误区
随机权重没有学习「转交」或「撤回」的语义。种子只固定一次演示。不能用标签变化推断识别准确率，也不能由两个读出共享主干推出真实 Gen 与 Stream 共享在线权重。
:::

## 本章结论

因果掩码限制每个位置能使用的信息。分类头给出随位置展开的判断，词表头给出下一个词元的分数。交付系统仍需决定是否暂存前缀，以及何时采用修订后的计划。

## 检查理解

如果追加「撤回」之后，前五个位置的分数发生大幅变化，应先查什么？

<details><summary>参考答案</summary>

先检查因果掩码方向、位置编号、前缀的分词是否保持一致，以及推理时是否关闭随机失活。本实验逐字编码，固定权重，并在评估模式下逐项比较分数。

</details>

## 参考资料

- [PyTorch TransformerEncoderLayer](https://docs.pytorch.org/docs/stable/generated/torch.nn.TransformerEncoderLayer.html)
- [Qwen3Guard 技术报告第 4 节](https://arxiv.org/html/2510.14276v1#S4)

[回到全书目录](./index.md) · [重读第一章](./agent-traces.md)
