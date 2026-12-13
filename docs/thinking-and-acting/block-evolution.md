---
title: "第 2.1 章：Block 内部的演进——归一化的位置、门控前馈层与并行块"
description: "一个 Transformer Block 里，除了注意力还有什么、这些零件在 2017–2026 年怎样被换掉：Post-LN 为什么要预热、Pre-LN 为什么又把归一化加回子层之后（Gemma、OLMo 2、Peri-LN），RMSNorm 实际快了多少，SwiGLU 的证据与“8/3 倍宽”的来历，并行块的速度与代价，偏置和绑定嵌入的来回。在唐诗小模型上复现 Post-LN 不预热就训不动、门控前馈层的小幅优势。"
pageClass: tinyllm-course
---

# 第 2.1 章：Block 内部的演进——归一化的位置、门控前馈层与并行块

[全书总览](./index.md) · 上一章：[2.0 架构的谱系](./architecture-history.md) · 下一章：[2.2 残差流的新结构](./residual-stream.md)

::: tip 本章学习目标
读完后，你能说出归一化放在子层之后（Post-LN）、之前（Pre-LN）和两边都放（Peri-LN、Gemma 的“pre + post”）各自解决和留下了什么问题，并解释 Post-LN 为什么离不开学习率预热；能说清 RMSNorm、SwiGLU、并行块的原始证据有多大、常被怎样误传；还能读懂 2025–2026 年开源模型配置里的这几个开关。

**前置：** 读过[第 2.0 章](./architecture-history.md)。各个零件的实现和初始化见 TinyLLM [第 8 章](/tinyllm/activations-and-ffn)、[第 9 章](/tinyllm/transformer-block)、[第 10 章](/tinyllm/initialization-and-residuals)、[第 11 章](/tinyllm/normalization)，大规模训练的稳定性见[第 25 章](/tinyllm/large-model-stability)。

**实践方式：** 对照 [Xiong 等 2020](https://arxiv.org/abs/2002.04745)、[Shazeer 2020](https://arxiv.org/abs/2002.05202)、[Peri-LN](https://arxiv.org/abs/2502.02732)、[OLMo 2](https://arxiv.org/abs/2501.00656) 阅读。配套代码是 <a href="/thinking-and-acting/code/arch-lab.py" download>arch-lab.py</a> 的 `--part block`（4 核 CPU 约 40 分钟，结果有缓存）。
:::

<ThinkingActingMap :active="1" label="本章：2.1 Block 内部的演进" />

第 2.0 章的表里，2017 年的原版和 2023 年的 LLaMA 在块内部几乎每个零件都不一样。这一章逐个看这些零件：每一次替换，背后是哪个规模化时暴露的问题、证据有多大，以及到 2026 年是否又被改回去了。

## 0. 一个 Block 的零件

| 零件 | 2017 原版 | 2023 LLaMA 配方 | 2024–2026 的新动向 |
| --- | --- | --- | --- |
| 归一化的位置 | 残差相加之后（Post-LN） | 子层的输入（Pre-LN） | 子层的输出也加一次（Gemma 2/3、OLMo 2、Peri-LN） |
| 归一化 | LayerNorm | RMSNorm | 不变；另加 QK-Norm（第 1.6 章） |
| 前馈层 | ReLU，4 倍宽 | SwiGLU，约 2.7 倍宽 | 宽度比从 2.4 到 8 都有；gpt-oss 给门控激活加截断 |
| 两个子层的排列 | 先注意力，后前馈 | 同左 | 并行块只在 Cohere 等少数模型里保留 |
| 偏置 | 有 | 去掉 | gpt-oss、GLM-4.5 又加回了一部分 |

## 1. 归一化放在哪里

### Post-LN 与预热

2017 年的 Transformer 在残差相加之后做归一化：$x_{l+1} = \text{LN}(x_l + f(x_l))$。它有一个出名的毛病：训练开始时必须用一段很长的**学习率预热**（原文预热 4000 步），否则训不起来。

Xiong 等（ICML 2020）给了一个解释：在初始化时，Post-LN 里**靠近输出的那几层参数的梯度很大**，不随层数减小；而把归一化挪到子层的输入（Pre-LN，$x_{l+1} = x_l + f(\text{LN}(x_l))$），残差流的平方范数随层数线性增长，归一化的雅可比随之缩小，梯度大约按 $1/\sqrt{L}$ 变小，学习率一开始就可以用到最大。证据来自 IWSLT14 德英翻译：Post-LN 不预热，BLEU 只有 8.45，预热 4000 步约 34；Pre-LN 不预热也能训好。BERT 上，Pre-LN 在同样的验证损失上快了约 40%。

两点常被说错：Pre-LN **不是** Xiong 等发明的（tensor2tensor、Baevski 与 Auli、GPT-2 都更早用过），他们的贡献是理论解释和“可以去掉预热”；他们也没有说 Pre-LN 的最终效果更好，只说训练更容易、更快。

### Pre-LN 的代价，以及把归一化加回来

Pre-LN 让子层的输出不经归一化就加进残差流，残差流会越长越大。第 1.6 章在 Pythia 上看到的“巨大激活”（个别维度是中位数的上千倍）就是它的一个后果。2024–2026 年出现了三种“在输出也归一化一次”的做法：

- **Gemma 2/3 的“pre + post”**：每个子层的输入和输出都做 RMSNorm，然后才加回残差流。注意命名：Gemma 说的“post-norm”是**在相加之前**归一化子层的输出，不是 2017 年那种相加之后的 Post-LN；Llama 系代码里的 `post_attention_layernorm` 其实是前馈层的**输入**归一化。
- **OLMo 2 的“重排归一化”**：只归一化输出，不归一化输入，$h = x + \text{RMSNorm}(\text{Attn}(x))$，同时加 QK-Norm。论文说两者单独用都不好，一起用才让梯度范数的“尖峰分数”从 0.108 降到 0.069。
- **Peri-LN**（Kim 等，2025）给了这类做法一个名字和一组对照：在 4 亿、15 亿、32 亿参数、300 亿 token 上，输入输出都归一化的平均分比 Pre-LN 高 1.9 到 2.8 分（例如 32 亿时 58.56 对 56.69），Pre-LN 的多个种子出现梯度尖峰和发散。它的 Post-LN 一栏损失高达 7.46，几乎没训起来，所以不能拿来说明 Post-LN 差多少。

DeepNet（2022）走的是另一条路：保留 Post-LN，但把残差放大、把子层的初始化缩小，训到 1000 层；GLM-130B 用过它，2024 年以后的旗舰开源模型都没有沿用。

### 在唐诗小模型上

8 层（比前面各章的 4 层深一倍）、峰值学习率 3e-3，三种位置各训两个种子，不预热（预热 1 步）和预热 50 步；Post-LN 再按 2017 年的习惯，用学习率 1e-3、不预热和预热 200 步各试一次：

<<< @/public/thinking-and-acting/code/arch-lab.py#block-norm

```text
8 层 post 预热  1 步：验证损失 6.129（6.129～6.129）
8 层 post 预热 50 步：验证损失 6.129（6.129～6.129）
8 层 pre  预热  1 步：验证损失 4.701（4.687～4.715）
8 层 pre  预热 50 步：验证损失 4.581（4.469～4.694）
8 层 peri 预热  1 步：验证损失 4.624（4.618～4.630）
8 层 peri 预热 50 步：验证损失 4.657（4.646～4.669）
8 层 post 学习率 1e-3 预热   1 步：验证损失 6.129（6.129～6.129）
8 层 post 学习率 1e-3 预热 200 步：验证损失 4.653（4.642～4.664）
```

![8 层模型上三种归一化位置的验证损失：Post-LN 在学习率 3e-3 下无论是否预热都停在字频水平 6.13，学习率 1e-3 不预热同样失败，预热 200 步后 4.65；Pre-LN 不预热 4.70、预热 50 步 4.58（两个种子相差很大）；Peri-LN 4.62 与 4.66；右：SwiGLU、GELU、并行块的验证损失](/thinking-and-acting/figures/arch-block.svg)

**怎么读这张图：** 左图灰色虚线是“只按字频猜”的损失 6.127，停在那里就是没训起来；误差线是两个种子的范围。

- **Post-LN 和 Xiong 的描述一模一样。** 学习率 3e-3 时，预热不预热都停在字频水平；降到 1e-3，不预热仍然失败，预热 200 步就能训到 4.653。预热不是锦上添花，而是 Post-LN 能不能训起来的开关。
- **Pre-LN 不预热也能训，但会受影响。** 不预热 4.701，预热 50 步 4.581；后者两个种子差了 0.22（4.469 和 4.694），8 层的 Pre-LN 在这个学习率下对种子很敏感。
- **Peri-LN 最稳。** 预热与否、两个种子之间都只差约 0.01 到 0.03，和论文“方差更均衡、更不容易出尖峰”的方向一致；但在这个规模上，它的最好成绩并不比 Pre-LN 的好种子更好。

实验的边界：每种只有两个种子、600 步；巨大激活和训练后期的梯度尖峰要在大得多的规模上才会出现，这里看到的只是“训不训得起来”和“对种子敏不敏感”。

## 2. RMSNorm：省掉减均值

Zhang 与 Sennrich（NeurIPS 2019）认为 LayerNorm 起作用的是“缩放不变性”，减去均值这一步可以省掉：

$$\text{RMSNorm}(a) = \frac{a}{\sqrt{\tfrac{1}{d}\sum_i a_i^2}} \odot g$$

摘要说运行时间减少 7% 到 64%。这个区间常被简化成“快 64%”，但 63.9% 是只用 6.25% 的输入估计均方根的变体（pRMSNorm），在一个 Theano 的 order-embedding 模型上；**在 Transformer 上只快了 6.9%**，BLEU 和 LayerNorm 持平。今天的融合内核让这个差距更小。它能成为默认，主要是因为“更简单、效果不差”：OLMo 2 的消融也说两者“没有差别”。

## 3. 门控前馈层：SwiGLU

### 论证

Shazeer（2020）在 T5 上比较了一组前馈层：把两层的 $\text{ReLU}(xW)W_2$ 换成带门控的 $(\text{Swish}(xW)\odot xV)W_2$ 等变体。门控版本多一个矩阵，为了参数量相同，隐藏宽度从 3072 缩到 2048，也就是 $\tfrac{2}{3}\times 4d$。这就是“8/3 倍宽”的来历。

| 前馈层 | 6.5 万步困惑度（对数） | 52 万步 | GLUE 平均 | SuperGLUE 平均 |
| --- | --- | --- | --- | --- |
| ReLU（基线） | 1.997 | 1.677 | 83.80 | 72.76 |
| GELU | 1.983 | 1.679 | 83.86 | 72.98 |
| GEGLU | **1.942** | **1.633** | 84.12 | 73.96 |
| SwiGLU | 1.944 | 1.636 | 84.36 | **74.56** |
| ReGLU | 1.953 | 1.645 | **84.67** | 73.66 |

几个常见的误传：困惑度最好的是 GEGLU 而不是 SwiGLU；设置是 T5 的编码器—解码器去噪，不是 decoder-only 语言模型；论文结尾那句名言的原话是“我们不解释这些结构为什么有效，和其他一切一样，把它们的成功归于神的恩典”。

### 后来

- **宽度比不再固定。** PaLM 用 SwiGLU 但保留 4 倍宽；LLaMA 才把它缩到 $\tfrac{2}{3}\times 4$。今天的稠密模型从 2.4 倍（GLM-4.5 的稠密层）到 8 倍（Gemma 2 27B）都有：Llama 3.1 70B 是 3.5，Qwen3-32B 是 5.0。MoE 的专家则很窄（DeepSeek-V3 每个专家只有 0.29 倍宽，第 2.3 章）。
- **ReLU²。** Primer（2021）用架构搜索找到“平方 ReLU”，NVIDIA 的 Nemotron-4、Nemotron-H 用的就是它。
- **截断。** gpt-oss 的“SwiGLU”实际上是 $x\cdot\sigma(1.702x)$，门控分支上限截在 7，线性分支截在 ±7 再加 1；配置文件里写的却是 `silu`。DeepSeek-V4 的配置里也有 `swiglu_limit`。这和第 1.6 章的 QK-Norm、软上限是同一类事：大模型里任何能无限增长的量，最后都被加上了上限。

### 在唐诗小模型上

参数量对齐（SwiGLU 隐藏 344，GELU 隐藏 512），4 层：

<<< @/public/thinking-and-acting/code/arch-lab.py#block-ffn

```text
SwiGLU（LLaMA 配方）   参数 1,047,936  验证损失 4.471（4.457～4.485）
GELU（隐藏 512）       参数 1,043,840  验证损失 4.506（4.497～4.514）
并行块（SwiGLU）        参数 1,047,936  验证损失 4.447（4.433～4.461）
```

SwiGLU 比 GELU 低 0.035，两个种子的范围不重叠；方向和论文一致，幅度也接近论文 6.5 万步时 GELU 与 SwiGLU 的差（0.039）。

## 4. 并行块

GPT-J 和 PaLM 把同一个块里的注意力和前馈层并联：$y = x + \text{Attn}(\text{LN}(x)) + \text{MLP}(\text{LN}(x))$。理由是速度：两个子层的输入矩阵乘法可以合并成一次，张量并行时少一次 all-reduce。PaLM 的原话是“在大规模下训练快了约 15%”，质量上“在 80 亿参数时略有下降，620 亿时没有下降”，5400 亿的“质量中性”是外推出来的，并没有做对照。

在唐诗小模型上，并行块反而略好（4.447 对 4.471，两个种子的范围有少量重叠），没有看到 PaLM 在 80 亿时的下降。速度上，CPU 上不做矩阵合并就没有任何收益。

到 2026 年，并行块只在 Cohere 的 Command 系列（Command A 的报告说“性能相当、吞吐显著提高”）和 Pythia/GPT-NeoX 这一系里保留；Llama 3、Qwen3、DeepSeek、Kimi、gpt-oss、Gemma、OLMo 都是先注意力、后前馈。

## 5. 偏置与绑定嵌入

- **偏置。** PaLM 去掉了所有线性层和归一化的偏置，理由是“大模型训练更稳定”。此后大多数模型都没有偏置，但并非全部：Qwen（2023）和 Qwen2 给 Q、K、V 加了偏置，Qwen3 又去掉、换成 QK-Norm；gpt-oss 在注意力和专家里都有偏置，GLM-4.5 同时有 QKV 偏置和 QK-Norm。
- **输入输出共享词嵌入。** 规律是看词表占参数的比例：小模型（Qwen3 ≤4B、Llama 3.2 1B）、大词表的 Gemma 2/3 和 Command A 共享；大模型（Llama 3.1 8B 以上、DeepSeek-V3、Kimi K2、gpt-oss、OLMo 2）不共享。

## 6. 2026 年的配置一览

| 模型 | 归一化与位置 | 前馈层（宽度比） | QK-Norm | 偏置 | 共享嵌入 |
| --- | --- | --- | --- | --- | --- |
| Llama 3.1 70B | RMSNorm，Pre | SwiGLU（3.5） | 否 | 无 | 否 |
| Qwen3-32B | RMSNorm，Pre | SwiGLU（5.0） | 是 | 无 | 否 |
| DeepSeek-V3 | RMSNorm，Pre（MLA 的潜在向量另有 RMSNorm） | 前 3 层稠密，之后 MoE | 否（MLA） | 无 | 否 |
| gpt-oss-120b | RMSNorm，Pre | 截断的门控激活，MoE | 否 | 有 | 否 |
| Gemma 3 27B | RMSNorm，输入输出都有 | GeGLU（4.0） | 是 | 无 | 是 |
| OLMo 2 32B | RMSNorm，只在输出 | SwiGLU（5.4） | 是 | 无 | 否 |
| GLM-4.5 | RMSNorm，Pre | 前 3 层稠密，之后 MoE | 是 | QKV 偏置 | 否 |

数据来自各模型的技术报告和 Hugging Face 上的配置文件。

## 7. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| Pre-LN 可以去掉预热，训练更快 | Xiong 2020 | 成为默认；本章 Post-LN 不预热训不起来，Pre-LN 可以 | 应验 |
| Pre-LN 就够了 | 2019–2023 的默认 | Gemma 2/3、OLMo 2、Peri-LN 把输出归一化加回来，抑制残差流增长和梯度尖峰 | 被补充 |
| 去掉减均值不影响效果 | RMSNorm | 所有主流开源模型采用；速度收益在 Transformer 上只有约 7% | 应验，收益被夸大 |
| 门控前馈层更好 | Shazeer 2020 | SwiGLU 成为默认；“8/3 倍宽”不再固定；出现截断与 ReLU² | 应验 |
| 并行块更快且质量中性 | PaLM | 大多数模型没有采用；Cohere 保留 | 未成为主流 |
| 去掉偏置更稳定 | PaLM | 大多数采用；gpt-oss、GLM-4.5 加回一部分 | 大体成立 |

## 8. 和这本书的关系

这一章的大部分改动，都是在回答同一个问题：**怎样让训练在更大的学习率、更深的网络、更长的训练里不出事**。预热、Pre-LN、输出归一化、QK-Norm、软上限、截断，都是给某个会无限增长的量加上边界。它们对 Agent 的意义是间接的：今天的模型要训练几十万亿 token、再做长时间的强化学习（专题五），任何一次发散的代价都极高，所以块内部的每个零件都在朝“更稳”的方向演化，哪怕在小模型上看不出收益。

::: warning 常见误区
- **“Pre-LN 是 Xiong 等 2020 年提出的。”** 更早就有人用；他们的贡献是解释 Post-LN 为什么需要预热，并说明 Pre-LN 可以不预热。
- **“Gemma 用的 post-norm 就是 2017 年的 Post-LN。”** Gemma 是在残差相加之前归一化子层的输出，2017 年是在相加之后归一化整个残差流，两者完全不同。
- **“RMSNorm 比 LayerNorm 快 64%。”** 那是另一个变体在一个非 Transformer 模型上的数字；Transformer 上约 7%。
- **“SwiGLU 是 Shazeer 论文里最好的。”** 困惑度最好的是 GEGLU，GLUE 最好的是 ReGLU；SwiGLU 在 SuperGLUE 上最好，而且整体表现稳定。
- **“前馈层的标准宽度是 8/3 倍。”** 那是 LLaMA 的选择；今天的模型从 2.4 到 8 倍都有。
:::

## 本章结论

块内部的演进，大多是在给训练加边界。Post-LN 在初始化时靠近输出的梯度很大，必须预热；把归一化挪到子层的输入（Pre-LN）让训练不预热也能进行，但残差流会越长越大，于是 2024 年以后 Gemma、OLMo 2、Peri-LN 又把归一化加回到子层的输出。RMSNorm 去掉减均值，在 Transformer 上快约 7%、效果相当；门控前馈层在 T5 上降低了困惑度，“8/3 倍宽”是为了参数对齐，今天的宽度比已经各不相同；并行块的速度收益依赖矩阵合并和张量并行，大多数模型没有采用。

在唐诗小模型上，8 层的 Post-LN 在学习率 3e-3 下无论是否预热都训不起来，学习率 1e-3 时不预热失败、预热 200 步成功（4.653）；Pre-LN 不预热也能训（4.701），但对种子敏感；输入输出都归一化的 Peri-LN 对预热和种子都最不敏感。SwiGLU 比参数相同的 GELU 低 0.035，并行块没有带来损失。

## 检查理解

1. 为什么 Post-LN 离不开学习率预热，而 Pre-LN 可以不预热？本章的哪组数字最直接地支持这一点？

   <details><summary>参考答案</summary>

   Xiong 等证明，初始化时 Post-LN 靠近输出的参数梯度很大，而且不随层数减小，一开始就用大学习率会把这些参数推坏；Pre-LN 的残差流随层数增长，归一化把梯度按大约 $1/\sqrt{L}$ 缩小，开始时的梯度更温和。本章 8 层的 Post-LN 在学习率 1e-3 下不预热停在字频水平 6.129，预热 200 步就训到 4.653；Pre-LN 不预热也能训到 4.701。

   </details>

2. Gemma 2/3 的“post-norm”和 2017 年的 Post-LN 有什么不同？为什么 2024 年以后又出现了这类设计？

   <details><summary>参考答案</summary>

   2017 年的 Post-LN 在残差相加之后归一化整个残差流：$\text{LN}(x + f(x))$；Gemma 是在相加之前归一化子层自己的输出：$x + \text{Norm}(f(\text{Norm}(x)))$，残差流本身不被归一化。Pre-LN 让子层的输出不经归一化就加进残差流，残差流会越长越大，出现巨大激活和梯度尖峰；在输出也归一化一次，可以限制每个子层写进残差流的大小，Peri-LN 和 OLMo 2 都报告了更平稳的梯度。

   </details>

3. “8/3 倍宽”是怎么来的？为什么今天的模型不再遵守它？

   <details><summary>参考答案</summary>

   门控前馈层有三个矩阵，普通前馈层只有两个。Shazeer 为了参数量相同，把隐藏宽度从 $4d$ 缩到 $\tfrac{2}{3}\times 4d = \tfrac{8}{3}d$。这只是对照实验里的参数对齐，不是最优值；PaLM 就保留了 4 倍宽。今天的模型按自己的预算和形状单独选宽度比，从 2.4 到 8 都有，MoE 的专家则窄得多。

   </details>

4. PaLM 说并行块“快 15%、质量中性”，为什么大多数后来的模型没有采用？

   <details><summary>参考答案</summary>

   15% 的速度来自把两个子层的输入矩阵乘法合并、并在张量并行时少一次通信，依赖具体的实现和并行方式；质量上 PaLM 自己承认在 80 亿参数时略有下降，5400 亿的“中性”是外推出来的。后来的模型规模大多在几十亿到几千亿之间，又普遍用 MoE（前馈层换成专家，合并的意义变小），所以多数选择了更稳妥的串行结构。

   </details>

## 参考资料

- Xiong 等，[On Layer Normalization in the Transformer Architecture](https://arxiv.org/abs/2002.04745)，ICML 2020。重点：§3、图 3。
- Wang 等，[DeepNet: Scaling Transformers to 1,000 Layers](https://arxiv.org/abs/2203.00555)，2022。
- Kim 等，[Peri-LN: Revisiting Normalization Layer in the Transformer Architecture](https://arxiv.org/abs/2502.02732)，2025；OLMo Team，[2 OLMo 2 Furious](https://arxiv.org/abs/2501.00656)，§3.3；Gemma Team，[Gemma 2](https://arxiv.org/abs/2408.00118)、[Gemma 3](https://arxiv.org/abs/2503.19786)。
- Zhang 与 Sennrich，[Root Mean Square Layer Normalization](https://arxiv.org/abs/1910.07467)，NeurIPS 2019。
- Shazeer，[GLU Variants Improve Transformer](https://arxiv.org/abs/2002.05202)，2020；So 等，[Primer](https://arxiv.org/abs/2109.08668)，2021。
- Chowdhery 等，[PaLM](https://arxiv.org/abs/2204.02311)，2022，§2；Black 等，[GPT-NeoX-20B](https://arxiv.org/abs/2204.06745)，2022；Cohere，[Command A](https://arxiv.org/abs/2504.00698)，2025。
- OpenAI，[gpt-oss model card](https://arxiv.org/abs/2508.10925)，2025，§2。
- 本章代码：<a href="/thinking-and-acting/code/arch-lab.py" download>arch-lab.py</a>（`--part block`）；数据 `scripts/data/thinking-acting/arch-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only arch`。

[返回全书总览](./index.md) · 上一章：[2.0 架构的谱系](./architecture-history.md) · 下一章：[2.2 残差流的新结构](./residual-stream.md)
