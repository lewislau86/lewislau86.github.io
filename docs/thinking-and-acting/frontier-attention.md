---
title: "第 1.13 章：前沿变体速览——差分注意力、遗忘门、sigmoid 与测试时训练"
description: "2024–2026 年改动注意力本身的几条路线：差分注意力（DIFF）、遗忘门注意力（FoX）、sigmoid 注意力，以及把“记忆”变成在线学习的 TTT、Titans、ATLAS。每条路线押了一个什么判断，证据有多大，谁真的被采用了；在唐诗小模型上把三种变体和基线放在一起训练，看它们在训练长度和更长的上下文上各是什么表现。"
pageClass: tinyllm-course
---

# 第 1.13 章：前沿变体速览——差分注意力、遗忘门、sigmoid 与测试时训练

[全书总览](./index.md) · 上一章：[1.12 归纳头、检索头与有效上下文](./induction-retrieval-heads.md) · 下一章：[专题二：2.0 架构的谱系](./architecture-history.md)

::: tip 本章学习目标
读完后，你能说出差分注意力、遗忘门注意力、sigmoid 注意力各自想修 softmax 注意力的哪个毛病，证据来自多大的模型；能把 TTT、Titans、ATLAS 放到第 1.7 章“状态如何更新”的谱系里；还能说出一个变体能不能进入生产，最关键的条件是什么。

**前置：** 读过[第 1.5 章](./rope-yarn.md)（位置编码与外推）、[第 1.6 章](./attention-sink-gating.md)（汇聚与“什么都不看”）和[第 1.7 章](./linear-attention.md)（线性注意力的状态更新）。

**实践方式：** 对照 [DIFF Transformer](https://arxiv.org/abs/2410.05258)、[Forgetting Transformer](https://arxiv.org/abs/2503.02130)、[Sigmoid Attention](https://arxiv.org/abs/2409.04431)、[TTT](https://arxiv.org/abs/2407.04620)、[Titans](https://arxiv.org/abs/2501.00663) 阅读。配套代码是 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a> 的 `--part frontier`（4 核 CPU 约 25 分钟，复用第 1.4 章的基线）。
:::

<ThinkingActingMap :active="0" label="本章：1.13 前沿变体速览" />

前面的章节里，被改动的大多是注意力“外面”的东西：怎样算得快（1.2–1.3），存得少（1.4、1.10），看得远（1.5），稀疏地看（1.8），或者换成别的层（1.7、1.9）。softmax 注意力本身的公式

$$o_i = \sum_j \frac{\exp(q_i\cdot k_j/\sqrt d)}{\sum_{j'} \exp(q_i\cdot k_{j'}/\sqrt d)}\, v_j$$

从 2017 年起几乎没变。这一章看几条直接改这个公式的路线。它们都发表在 2024–2025 年，都在中小模型上报告了漂亮的结果。到 2026 年底，只有一条被开源模型以改造后的形式采用。

## 0. 本章的实验

和第 1.4 到 1.9 章一样，用 4 层、约 105 万参数的唐诗模型（上下文 128，训练 600 步，3 个种子），只换注意力的写法：

- **差分注意力**：q、k 各拆成两半，算两张 softmax 图，相减（§1）。
- **sigmoid 注意力**：把 softmax 换成逐元素的 sigmoid，加偏置 $-\log n$（§3）。
- **遗忘门注意力（FoX）**：不用位置编码，打分时加上一个由输入决定的衰减项（§2）。另加一组“softmax、不用位置编码”做对照。

除了训练长度上的验证损失，还在 512 的长度上评估（训练时没见过这么长），并记录残差流的最大值。实现都在 `Attention.attend` 和 `attend_diff` 里，各约 10 行。

<<< @/public/thinking-and-acting/code/attention-lab.py#frontier

```text
softmax（基线，RoPE）     参数 1,047,936  验证损失 4.466（4.440～4.506）  长度 512：5.774  注意力 logit 最大  37.7  残差流最大  38.4
差分注意力（RoPE）          参数 1,048,128  验证损失 4.602（4.584～4.612）  长度 512：5.788  注意力 logit 最大  56.6  残差流最大  27.8
sigmoid 注意力（RoPE）    参数 1,047,936  验证损失 4.514（4.496～4.532）  长度 512：8.036  注意力 logit 最大  34.3  残差流最大  23.9
softmax，无位置编码        参数 1,047,936  验证损失 4.887（4.872～4.902）  长度 512：5.407  注意力 logit 最大   9.6  残差流最大  51.2
遗忘门注意力 FoX（无位置编码）    参数 1,052,064  验证损失 4.670（4.657～4.693）  长度 512：4.644  注意力 logit 最大  59.2  残差流最大  39.4
```

![左：长度 128 上，基线 4.47 最好，差分 4.60，sigmoid 4.51，无位置编码 4.89，FoX 4.67；长度 512 上，基线 5.77，差分 5.79，sigmoid 8.04，无位置编码 5.41，FoX 4.64；右：残差流最大绝对值，差分 27.8、sigmoid 23.9 低于基线 38.4](/thinking-and-acting/figures/frontier-lab-results.svg)

**怎么读这张图：** 左图每组两根柱子，蓝色是训练长度，橙色是 4 倍长度。橙色比蓝色高得越多，说明模型越不能外推。

先说结论：**在训练长度上，没有一种变体赢过基线**（第 1.4 章已经发现，这个规模的模型区分不出注意力的细微差别）；**到了 4 倍长度，只有 FoX 没有变差**，甚至比它自己在 128 上还好一点。下面逐个看。

## 1. 差分注意力：两张注意力图相减

### 论证

DIFF Transformer（Ye 等，微软与清华，ICLR 2025 口头报告）的出发点是一个观察：Transformer 会把相当一部分注意力分给无关的上下文，论文称之为“注意力噪声”。在一个检索任务里，基线分给答案的注意力只有 0.03 到 0.09，分给噪声的有 0.49 到 0.54。

它的做法借鉴降噪耳机：把 q、k 各拆成两半，算两张 softmax 注意力图，用第一张减去 $\lambda$ 倍的第二张，

$$\text{DiffAttn}(X) = \big(\text{softmax}(Q_1K_1^\top/\sqrt d) - \lambda\,\text{softmax}(Q_2K_2^\top/\sqrt d)\big)V$$

两张图里共有的“噪声”相互抵消。$\lambda$ 是可学习的标量（每层一个），每个头的输出还要过一次 RMSNorm 再乘 $(1-\lambda_\text{init})$。头数减半，保持参数量和计算量与基线相同；V1 通过多次调用（或稍加修改的）FlashAttention 实现。

### 证据

- **缩放效率**：6.8B 的 DIFF 约等于 11B 的 Transformer（62.2% 的参数），160B token 约等于 251B token（63.7% 的数据）。论文概括为“约 65%”。
- **多针检索**（4K 上下文）：6 根针时 DIFF 0.85，Transformer 0.55。
- **激活离群值**：注意力 logit 的最大值从 318.0 降到 38.8，隐藏状态从 3608.6 降到 1688.2；4 位量化的 DIFF 约等于 6 位的 Transformer。
- **代价**：训练吞吐低 6% 到 12%；需要从头训练。消融里，去掉每头的 RMSNorm，DIFF 因训练不稳定变得比基线还差（3.122 对 3.087）。

### 在唐诗小模型上

验证损失 4.602，比基线差 0.14，超出种子之间的范围；4 倍长度上和基线一样差。和论文一致的只有一点：**残差流的最大值从 38.4 降到 27.8**，方向与论文“激活离群值更少”相同。一个可能的原因是规模：我们的每头只有 16 维，拆成两半后每张图只有 8 维的 q、k，表达能力损失比大模型（每头 128 维）严重得多。

### 后来

- **作者自己改了设计。** 2026 年初的 DIFF V2（没有论文，只有 GitHub 代码和博客）去掉了每头的 RMSNorm，理由是它“可能在大规模预训练后期导致不稳定”；$\lambda$ 从每层共享的标量改成按 token、按头投影出来的 sigmoid 值；改为增加额外的 $Q_2$ 头，从而“不需要自定义内核”。
- **对机制的重新解释。** 2025 年的一篇分析认为，收益主要来自“负的注意力权重”带来的表达能力，以及头之间冗余的减少，而不是“噪声抵消”。
- **被采用，以改造后的形式。** Motif 系列开源模型从 Motif-2.6B 起使用差分注意力，Motif-2-12.7B 改为分组差分注意力（信号头与噪声头 4:1），2026 年 8 月的 Motif 3（总参数 314B 的 MoE）把它和 MLA 结合；论文在约 10B 参数的对照实验里报告，达到同样的损失比单纯的 MLA 少用 9.2% 的训练 token。这是本章几条路线里唯一有公开报告的大规模采用。

## 2. 遗忘门注意力（FoX）：数据决定的 ALiBi

### 论证

Forgetting Transformer（Lin 等，Mila，ICLR 2025）把第 1.7 章线性注意力里的**遗忘门**搬回 softmax 注意力：每个头、每个位置算一个门 $f_t=\sigma(w^\top x_t+b)$，打分时加上从 $j$ 到 $i$ 之间所有门的对数之和：

$$s_{ij} = q_i\cdot k_j/\sqrt d + \sum_{l=j+1}^{i}\log f_l$$

门接近 1 时几乎不遗忘，接近 0 时把更早的内容压下去。论文指出，ALiBi 就是门固定为常数的特例，所以 FoX 是“数据决定、可学习的 ALiBi”。它默认**不用任何位置编码**；实现上只需要存 $\log f$ 的前缀和 $c_i$，在 FlashAttention 的每个块里算 $c_i-c_j$，几乎不增加开销。

### 证据

在 760M 参数、48B token、训练长度 16K 的设置下：长上下文语言建模在训练长度内外都好于 Transformer；大海捞针在训练长度内几乎全对，而 Mamba-2、HGRN2、DeltaNet 在训练长度内就表现不好；短上下文的下游任务平均 50.88 对 50.39。代价是训练吞吐（27K 对 30K token/s）。作者自己说明，优势随训练长度增大而增大，随模型变大而缩小。

### 在唐诗小模型上

这是本章最清楚的一组结果：

- 训练长度 128 上，FoX（4.670）不如带 RoPE 的基线（4.466），但比同样不用位置编码的 softmax（4.887）好得多：遗忘门确实提供了有用的位置信息。
- 到了 512，基线涨到 5.774（RoPE 在没见过的位置上失效，第 1.5 章），FoX 是 **4.644**，比它在 128 上还低：更长的上下文对它是额外的信息，而不是没见过的角度。

### 后来

后续工作利用遗忘门做剪枝：门已经把很早的 token 压到几乎为零，这部分注意力就不必算，softmax 注意力的计算量和访存减少约 70%，训练吞吐提高 10% 到 40%。到 2026 年底，没有找到采用 FoX 的公开模型。注意不要把它和第 1.6 章 Qwen3-Next 的“输出门”、第 1.9 章混合模型里线性层的遗忘门混为一谈，那些是不同位置的门。

## 3. sigmoid 注意力：不再归一

### 论证

第 1.6 章说过，注意力汇聚的根源是 softmax 要求每行加起来等于 1。Apple 的 Ramapuram 等（ICLR 2025）直接去掉这个约束：

$$o_i = \sum_j \sigma(q_i\cdot k_j/\sqrt d + b)\, v_j,\qquad b = -\log n$$

偏置 $b=-\log n$ 让每个权重在初始化时约为 $1/n$，和 softmax 的均匀分布对齐。论文的贡献主要在“怎样让它训得稳”：大的初始注意力范数是关键问题，需要这个偏置、配合 ALiBi 或 RoPE，语言模型上还需要 QK-Norm 和对注意力输出再加一次归一化。它还写了一个 FlashSigmoid 内核，在 H100 上推理内核比 FlashAttention-2 快 17%（端到端推理约快 8%）。

### 证据

视觉、语音任务上与 softmax 持平；语言模型上，1B（长度 2048）持平，7B（长度 4096、加输出归一化）平均 59.6 对 59.0。论文自己承认，1B 在长度 4096 时出现过梯度尖峰和轻微的差距。

### 在唐诗小模型上

训练长度上 4.514，和基线差不多；残差流最大值最低（23.9），没有 softmax 那种“必须分出去”的压力。但 512 长度上损失**飙到 8.036**，所有变体里最差。原因就在那个偏置：$-\log n$ 是按训练长度 128 设的，评估时 key 变成 512 个，每个位置的权重总和大约变成原来的 4 倍，输出的尺度整个变了。softmax 会自动按 key 的数量归一，sigmoid 不会，长度一变，偏置就得跟着变。

### 后来

没有找到用 sigmoid 注意力替换 softmax 的公开大模型。sigmoid 在生产里出现的位置是**门**：Qwen3-Next 的输出门、Motif 3 按 token 计算的 $\lambda$ 和输出门都是 sigmoid（研究里 DIFF V2 的 $\lambda$、FoX 的遗忘门也是），它们控制的是“放多少”，而不是“分给谁”。

## 4. 测试时训练：把记忆变成在线学习

第 1.7 章的线性注意力、DeltaNet 把上下文压进一个固定大小的状态矩阵，状态的更新规则就是一步在线学习。2024 年起，有一条路线把这个观点推到底：**状态就是一个小网络的权重，每读一个 token，就用梯度下降训练它一步**。

- **TTT**（Sun 等，ICML 2025）：隐藏状态是权重 $W$，每个 token 做一步 $W_t=W_{t-1}-\eta\nabla\ell(W_{t-1};x_t)$，损失是自监督的重建误差。TTT-Linear 在批量梯度下降时就是线性注意力；DeltaNet 等于小批量为 1、去掉归一化和残差的 TTT-Linear。实验在 125M 到 1.3B 之间：Transformer 的困惑度在 32K 内一直下降，Mamba 在 16K 后停住，TTT 继续下降。作者坦言系统实现“充其量是初步的”。
- **Titans**（Behrouz 等，Google，NeurIPS 2025）：记忆是一个多层 MLP，更新时带“惊讶度”动量和遗忘门；记忆是线性的、并去掉动量时，就是门控 DeltaNet（第 1.7 章）。三种组合方式中，记忆作为上下文（MAC）在 16K 的单针检索（针是单词的 S-NIAH-W）上 95.2，同一列的 TTT、Mamba2、DeltaNet 都是 0。摘要说能扩展到“超过 2M”的上下文，依据只是 BABILong 上的一张图。
- **ATLAS**（2025）把在线更新换成对最近一段窗口的优化，报告在 BABILong 1000 万长度上准确率超过 80%；**Nested Learning / HOPE**（NeurIPS 2025）把整个模型看成多层嵌套的优化问题，1.3B 上困惑度 14.39 对 Titans 15.60、Transformer++ 17.92。
- **TTT-E2E**（2025 年 12 月）走了另一条路：滑动窗口 Transformer 在测试时继续用下一个 token 预测训练自己，3B 参数时“随上下文长度的扩展方式与完整注意力相同”，128K 时比完整注意力快 2.7 倍。

需要冷静看的地方：这些结果大多来自 1.3B 以下的模型，基线常由作者自己训练，或者直接借用别的论文的数字；“Titans Revisited”（2025）独立复现后发现，因为分块处理，Titans 并不总能赢过已有的基线（它的神经记忆确实稳定地好于纯注意力）。到 2026 年底，没有公开模型采用这条路线；把 Titans 和 Gemini 联系起来的说法没有出处。

## 5. 其他值得知道的几个

| 名字 | 一句话 | 证据规模 | 被采用 |
| --- | --- | --- | --- |
| Multi-Token Attention（Meta，COLM 2025） | 打分图上做二维卷积，让一个注意力权重同时看几个 q、k | 880M，105B token | 无；作者说与优化过的注意力内核“目前不兼容” |
| Tensor Product Attention（NeurIPS 2025） | Q、K、V 由上下文相关的低秩张量积构成，只缓存因子，KV 缓存“减少一个数量级” | 353M | 无 |
| Stick-breaking attention（ICLR 2025） | 最近的 key 先分份额，自带近因偏好，可代替 softmax + RoPE | 1B、3B，1T token | 无；吞吐比 FlashAttention-2 低约 29% |
| Selective Attention（Google，ICLR 2025） | 不加参数，让前面的 token 屏蔽后面不再相关的 token | — | 无 |

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 两张注意力图相减能抵消噪声，约 65% 的参数或数据就够 | DIFF | V2 去掉了每头归一化、改了 $\lambda$；机制被重新解释；Motif 系列采用改造版；本章小模型上更差，只看到残差峰值降低 | 部分应验，以改造后的形式进入开源模型 |
| 数据决定的遗忘门可以代替位置编码，并改善长度外推 | FoX | 有利用门做剪枝的后续；无公开模型采用；本章 4 倍长度上唯一没有变差 | 证据成立，未被采用 |
| 不归一化的 sigmoid 可以替代 softmax，并且更快 | Apple | 无替换 softmax 的公开模型；sigmoid 作为门被广泛采用；本章看到偏置与长度绑定的问题 | 未被采用 |
| 把状态换成在线训练的网络，长上下文更好 | TTT、Titans、ATLAS | 1.3B 以下的结果；独立复现发现不总赢；无公开模型 | 待验证 |

最值得记住的规律有两条。

**第一，内核兼容性几乎决定了能不能被采用。** 进入生产的改动（QK-Norm、输出门、Motif 采用的分组差分注意力）都能直接复用 FlashAttention；Multi-Token Attention 自己承认不兼容，Gemma 2 的软上限当年和 FlashAttention 不兼容、后来被换掉（第 1.6 章），TTT-MLP 有访存问题，这些都没有扩散开。一个变体的数学再漂亮，如果要为它重写一遍第 1.2、1.3 章的内核，大厂就很难为它付出这个成本。

**第二，变体的收益大多在小模型、作者自己的基线上测得。** DIFF 的作者自己在 V2 里推翻了 V1 的两个设计；Titans 的独立复现打了折扣。读这一类论文时，先找“谁训练的基线”和“最大的模型有多大”。

## 7. 和这本书的关系

这一章是专题一的收尾。回头看，注意力在 2017 年之后真正被大规模采用的改动，几乎都没有动 softmax 公式本身：FlashAttention 改的是计算顺序，GQA、MLA 改的是 K、V 怎么存，RoPE、YaRN 改的是位置怎么写进 q、k，稀疏注意力改的是看哪些 key，混合架构改的是哪些层用注意力，QK-Norm 和输出门是在公式外面加的保险。公式本身之所以难改，是因为整个生态（内核、推理引擎、量化、KV 缓存管理，第 1.10、1.11 章）都建立在它上面。

下一个专题看注意力之外的架构：Block 内部、残差流、MoE、输入输出与训练目标。

::: warning 常见误区
- **“差分注意力在所有规模上都更好。”** 论文的缩放曲线从 830M 到 13B；本章每头只有 16 维的小模型上反而更差。作者自己在 V2 里也修改了设计。
- **“sigmoid 注意力不用归一，所以长度无关。”** 偏置 $-\log n$ 和长度绑定；本章训练长度 128、评估长度 512 时，损失从 4.51 飙到 8.04。
- **“FoX 去掉了位置编码，所以位置信息丢了。”** 遗忘门本身就是一种由数据决定的位置偏置，等价于可学习的 ALiBi；本章它比同样不用位置编码的 softmax 好 0.2，在 4 倍长度上远好于 RoPE 基线。
- **“Titans 已经用在 Gemini 里了。”** 没有任何公开资料支持这个说法；Gemini 3 的模型卡描述的是稀疏 MoE Transformer。
- **“论文里好用的变体，换进现有模型就能拿到收益。”** 这些变体都要从头训练，大多还需要专门的内核；收益常在作者自己的小模型上测得。
:::

## 本章结论

改动 softmax 注意力公式本身的几条路线里，差分注意力用两张图相减来抵消“注意力噪声”，在 830M 到 13B 的缩放曲线上报告了约 65% 的参数效率和更少的激活离群值，经作者修改后的版本被 Motif 系列开源模型采用；遗忘门注意力把线性注意力的遗忘门搬进 softmax，相当于可学习的 ALiBi，长度外推明显更好；sigmoid 注意力去掉归一化约束、写出了更快的内核，但没有被用来替代 softmax，sigmoid 在生产中只作为门出现；TTT、Titans、ATLAS 把状态变成在线训练的网络，结果大多来自 1.3B 以下的模型，尚待独立验证。

在唐诗小模型上，训练长度上没有一种变体赢过 RoPE 基线；4 倍长度上，FoX 的损失（4.64）反而低于它在训练长度上的值，RoPE 基线涨到 5.77，sigmoid 因为偏置与长度绑定涨到 8.04；差分和 sigmoid 注意力的残差流峰值更低。能否进入生产，最关键的条件是能不能复用现有的注意力内核。

## 检查理解

1. 差分注意力为什么要把头数减半？如果不减半，和基线的比较会有什么问题？

   <details><summary>参考答案</summary>

   每个差分头要算两张注意力图，需要两份 q、k（各一半维度）和一份两倍宽的 v。头数减半，参数量和计算量才与基线相同。不减半的话，差分模型多出一倍的注意力参数和计算，收益可能只是来自更大的模型，无法归因到“相减”这个机制。本章的实现也是在相同参数量下比较的（1,048,128 对 1,047,936）。

   </details>

2. 为什么说 FoX 是“数据决定、可学习的 ALiBi”？本章哪组结果最能说明遗忘门提供了位置信息？

   <details><summary>参考答案</summary>

   ALiBi 在打分上加一个随距离线性增长的固定惩罚；FoX 加的是两个位置之间所有遗忘门的对数之和，门固定为常数时就退化为 ALiBi，门由输入决定时惩罚的大小随内容变化。本章同样不用位置编码的 softmax 验证损失 4.887，加上遗忘门后 4.670，差的就是位置信息；在 4 倍长度上，FoX 4.644，而 RoPE 基线 5.774。

   </details>

3. sigmoid 注意力在本章 4 倍长度上表现最差。请从公式解释原因，并说明 softmax 为什么没有这个问题。

   <details><summary>参考答案</summary>

   sigmoid 注意力的权重 $\sigma(s+b)$ 彼此独立，偏置 $b=-\log n$ 按训练长度 $n=128$ 设定，使每个权重初始约为 $1/n$、总和约为 1。评估时 key 变为 512 个，每个位置的权重总和大约变成 4 倍，输出尺度随之放大，后面的层没见过这样的输入。softmax 的分母会随 key 的数量自动归一，总和始终为 1。

   </details>

4. TTT 和第 1.7 章的 DeltaNet 是什么关系？

   <details><summary>参考答案</summary>

   两者都把上下文压进一个矩阵状态，每读一个 token 更新一次。TTT 把这个更新明确写成“对一个自监督重建损失做一步梯度下降”；当学习的网络是线性的、小批量为 1、去掉归一化和残差时，这一步更新正好是 DeltaNet 的增量规则。TTT-MLP、Titans 把线性的状态换成多层 MLP，记忆的容量更大，但也更难高效实现。

   </details>

5. 为什么说内核兼容性几乎决定了一个注意力变体能不能被采用？

   <details><summary>参考答案</summary>

   训练和推理的效率都建立在高度优化的注意力内核上（FlashAttention 系列、推理引擎的分页注意力等）。能直接复用这些内核的改动（QK-Norm、输出门、DIFF V2 这样的差分注意力）几乎没有额外的工程成本；需要改内核的改动（软上限、Multi-Token Attention、TTT-MLP）要为训练、推理、量化、KV 缓存管理重写一整套实现，收益又多在小模型上测得，很难说服大规模训练去承担这个成本。

   </details>

## 参考资料

- Ye 等，[Differential Transformer](https://arxiv.org/abs/2410.05258)，ICLR 2025；[DIFF V2](https://github.com/microsoft/unilm/tree/master/Diff-Transformer/Diff-Transformer-V2)，2026；Kong 等，[Understanding Differential Transformer Unchains Pretrained Self-Attentions](https://arxiv.org/abs/2505.16333)，NeurIPS 2025；Motif Technologies，[Motif 3](https://arxiv.org/abs/2608.09119)，2026。
- Lin 等，[Forgetting Transformer: Softmax Attention with a Forget Gate](https://arxiv.org/abs/2503.02130)，ICLR 2025；[Adaptive Computation Pruning for the Forgetting Transformer](https://arxiv.org/abs/2504.06949)，COLM 2025。
- Ramapuram 等，[Theory, Analysis, and Best Practices for Sigmoid Self-Attention](https://arxiv.org/abs/2409.04431)，ICLR 2025。
- Sun 等，[Learning to (Learn at Test Time): RNNs with Expressive Hidden States](https://arxiv.org/abs/2407.04620)，ICML 2025；Tandon 等，[End-to-End Test-Time Training for Long Context](https://arxiv.org/abs/2512.23675)，2025。
- Behrouz 等，[Titans: Learning to Memorize at Test Time](https://arxiv.org/abs/2501.00663)，NeurIPS 2025；[ATLAS](https://arxiv.org/abs/2505.23735)，2025；[Nested Learning](https://arxiv.org/abs/2512.24695)，NeurIPS 2025；Di Nepi 等，[Titans Revisited](https://arxiv.org/abs/2510.09551)，2025。
- Golovneva 等，[Multi-Token Attention](https://arxiv.org/abs/2504.00927)，COLM 2025；Zhang 等，[Tensor Product Attention Is All You Need](https://arxiv.org/abs/2501.06425)，NeurIPS 2025；Tan 等，[Scaling Stick-Breaking Attention](https://arxiv.org/abs/2410.17980)，ICLR 2025；Leviathan 等，[Selective Attention Improves Transformer](https://arxiv.org/abs/2410.02703)，ICLR 2025。
- 本章代码：<a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（`--part frontier`）；数据 `scripts/data/thinking-acting/attention-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only frontier`。

[返回全书总览](./index.md) · 上一章：[1.12 归纳头、检索头与有效上下文](./induction-retrieval-heads.md) · 下一章：[专题二：2.0 架构的谱系](./architecture-history.md)
