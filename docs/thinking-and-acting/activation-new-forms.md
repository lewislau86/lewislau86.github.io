---
title: "第 3.3 章：新形态与门控的去处——xIELU、PolyNorm、PowLU 与 SiTU"
description: "2024–2026 年提出的新激活（xIELU、PolyNorm、PowLU、SiTU、MemGLU）各押了什么、报告赢了多少、谁真的在用；唯一的大规模独立比较（NVIDIA nGPT，10 亿到 300 亿参数）里 SwiGLU 比 ReLU² 低 0.4% 到 1%。在唐诗小模型上把 12 种前馈层激活放进同一个参数对齐的对照，每种 3 个种子：多数与 SwiGLU 相差不到 0.02，PolyNorm 和 ReLU² 明显更低、GELU 更高。门控本身则在往注意力输出、线性注意力和 MoE 路由扩散。"
pageClass: tinyllm-course
---

# 第 3.3 章：新形态与门控的去处——xIELU、PolyNorm、PowLU 与 SiTU

[全书总览](./index.md) · 上一章：[3.2 激活稀疏](./activation-sparsity.md) · 下一章：[专题四：4.0 Scaling Law 导读](./scaling-law-overview.md)

::: tip 本章学习目标
读完后，你能说出 2024–2026 年几种新激活的公式和它们各自想解决的问题，分清“提出者报告的收益”和“独立比较的结果”，知道哪些真的进了生产模型；能读懂本章 12 种激活的对照，说清小规模实验能说明什么、不能说明什么；并知道“门”这个结构正在从前馈层扩散到哪里。

**前置：** 读过[第 3.0 章](./activation-overview.md)，最好也读过[第 3.1 章](./activation-stability.md)（PowLU、SiTU 的来历）。参数对齐和“8/3 倍宽”见[第 2.1 章](./block-evolution.md)。

**实践方式：** 对照 [xIELU](https://arxiv.org/abs/2411.13010) 表 2、[PolyCom](https://arxiv.org/abs/2411.03884) 表 1、[Training nGPT](https://arxiv.org/abs/2608.01284) 表 2 阅读。配套代码是 <a href="/thinking-and-acting/code/activation-lab.py" download>activation-lab.py</a> 的 `--part compare`（4 核 CPU 约 1 小时，结果有缓存）。
:::

<ThinkingActingMap :active="2" label="本章：3.3 新形态与门控的去处" />

## 1. 怎么比才算数

比较激活函数有三个容易踩的坑。一是**参数量**：门控激活多一个矩阵，要把隐藏层缩到 2/3 才公平（[第 2.1 章](./block-evolution.md)）；反过来，不带门控的激活要放宽到 1.5 倍。二是**谁来比**：提出新激活的论文几乎总是赢，差距多在 0.5% 到 2%，而基线的学习率、宽度往往是为 SwiGLU 调的，新激活是否另调过并不总写明。三是**规模**：小模型上的排序可能在大模型上翻过来。下面每一种都按这三点看。

## 2. 2024–2026 年的几种新形态

**xIELU**（Huang 与 Schlag，2024）先设计梯度再积分：正半轴 $\alpha_p x^2 + x/2$，像 ReLU² 那样平方增长；负半轴 $\alpha_n(e^x-1-x)+x/2$，梯度可以是负的。两个系数每层可训练。在 1.1B 和 3B、1250 亿 token 上，它两个规模都赢过 SwiGLU（1.1B 时 ReLU² 和 xIPReLU 也赢过 SwiGLU，3B 只比了这两种）：3B 时损失 2.258 对 2.273（表 2），下游各项互有胜负、整体“相当”。它不带门控，所以隐藏层放宽到 1.5 倍；PyTorch 实现“低于理论速度”，需要专门的 CUDA 内核。瑞士的 **Apertus**（2025）是唯一采用它的生产模型：1.5B、1000 亿 token 的消融里，单把 SwiGLU 换成 xIELU，损失从 2.037 降到 1.997，是所有单项改动里最大的。常被引用的“少用 30% 到 40% 的 token”是 xIELU、AdEMAMix 优化器、QK-Norm、WSD 调度、Goldfish 损失**合在一起**的效果。

**PolyNorm**（Zhuo 等，ICLR 2025）把 $x$、$x^2$、$x^3$ 各自按均方根归一化后加权求和，系数可训练，论文还证明了这类多项式组合在逼近论上的最优速率。1B 稠密模型、2500 亿 token 上损失 2.17 对 SwiGLU 的 2.19，6 项平均高 1.21 分；OLMoE 结构的 MoE 上 2.39 对 2.41。论文自己提醒，阶数越高，低精度下越容易溢出。韩国 Motif Technologies 的 Motif 2/3 采用了它，用法是放在门上：$\text{PolyNorm}(g)\cdot u$。

**PowLU、SiTU、MemGLU** 都是在给 SwiGLU 的正尾设限，[第 3.1 章](./activation-stability.md)已经读过：PowLU 的门涨到约 5.3 后回落，蚂蚁自己的 Ling 模型仍用 SiLU；SiTU 用 tanh 给门和值封顶，Kimi K3、ERNIE 5.5 已经采用，但没有单独的消融；MemGLU 让门在两端都趋于 0，只在 3000 万参数以下验证过。

**KAN 式的可学习激活**还没走进语言模型。Kolmogorov–Arnold Transformer（ICLR 2025）只做了视觉任务（ImageNet 分类、COCO 检测、ADE20K 分割）；2026 年一篇专门测小语言模型的工作结论是，2.86 亿参数的 KAN 版本仍低于 SwiGLU 基线，“没有一致的质量或延迟优势”。

## 3. 唯一的大规模独立比较

NVIDIA 的 Loshchilov 与 Ginsburg（2026）在训练归一化 Transformer（nGPT）时，为了和 Nemotron 3 对齐，比较了 SwiGLU 与平方 ReLU：

| 规模 | token | SwiGLU | ReLU² | ReLU² 高出 |
| --- | --- | --- | --- | --- |
| 1B | 880 亿 | 1.9863 | 1.9946 | 0.42% |
| 7B | 3100 亿 | 1.6732 | 1.6849 | 0.69% |
| 14B | 5600 亿 | 1.5626 | 1.5772 | 0.92% |
| 30B | 1 万亿 | 1.4537 | 1.4682 | 0.99% |

（表中是训练损失，规模指混合 Mamba-2/Transformer MoE 的总参数；论文还有 2B、4B 两档，差距分别是 0.63%、0.50%；验证损失的差距为 0.38% 到 0.94%。）SwiGLU 的优势总体随规模**变大**，但不是单调的，代价是最多慢 5%。作者按“1% 的损失约等于 20% 到 25% 的预训练算力”折算，认为 SwiGLU 净赚 15% 到 20%，于是把它定为 nGPT 的默认。要注意这是在 nGPT 这种每层都归一化的特殊结构里，标准 Transformer 是否同样如此，没有验证。耐人寻味的是，NVIDIA 自己的 Nemotron 3 仍在用 ReLU²。

## 4. 在唐诗小模型上：12 种激活

4 层、宽 128、600 步，门控激活隐藏层 344、不带门控的 512，参数量相差不到 0.4%；每种 3 个种子，batch 顺序相同，种子只决定初始参数：

<<< @/public/thinking-and-acting/code/activation-lab.py#acts

```text
激活                             参数  验证损失（3 个种子）            比 SwiGLU     恰为 0      峰度     最大/中位
SwiGLU                  1,047,936  4.464（4.457～4.473）       +0.000     0.0%    98.4       240
GeGLU                   1,047,936  4.451（4.446～4.453）       -0.013     0.0%   100.0       363
ReGLU                   1,047,936  4.465（4.437～4.488）       +0.001    77.0%   132.3       105
dReLU                   1,047,936  4.503（4.460～4.572）       +0.039    85.3%   167.0        74
SwiGLU（gpt-oss 截断）      1,047,936  4.446（4.435～4.464）       -0.018     0.0%    93.5       336
SwiGLU（V4 截断）           1,047,936  4.462（4.452～4.473）       -0.002     0.0%    97.3       254
SiTU-GLU                1,047,936  4.468（4.456～4.485）       +0.005     0.0%    73.1       173
PowLU                   1,047,936  4.458（4.432～4.489）       -0.005     0.0%    97.3       319
GELU                    1,043,840  4.509（4.494～4.530）       +0.046     0.0%    25.6        42
ReLU²                   1,043,840  4.403（4.382～4.443）       -0.061    76.7%   191.8       225
xIELU                   1,043,848  4.464（4.450～4.478）       +0.001     0.0%   181.7       274
PolyNorm                1,043,856  4.373（4.359～4.382）       -0.091     0.0%   207.2       388
```

![12 种前馈层激活在唐诗小模型上的验证损失（3 个种子的平均与范围）：PolyNorm 4.373 与 ReLU² 4.403 明显低于 SwiGLU 4.464，GELU 4.509 与 dReLU 4.503 更高，其余与 SwiGLU 相差不到 0.02](/thinking-and-acting/figures/act-compare.svg)

**怎么读这张表：** “恰为 0”是 down 输入里恰好为 0 的比例（[第 3.2 章](./activation-sparsity.md)）；“峰度”衡量尾巴有多重，正态分布是 3；“最大/中位”是最大值与非零值中位数之比，各层取最大。

- **大多数分不出来。** GeGLU、ReGLU、两种截断、SiTU、PowLU、xIELU 与 SwiGLU 的差都在 ±0.02 以内；除 GeGLU（三个种子都略好于 SwiGLU，差 0.013）外，范围互相重叠。两种截断在这个规模上很少触发（[第 3.1 章](./activation-stability.md)）。
- **两个明显的赢家：PolyNorm（−0.091）和 ReLU²（−0.061）。** 三个种子里最差的一次都好于 SwiGLU 最好的一次。它们都有平方以上的项、峰度也最高（207、192）；但同样有平方项、峰度 182 的 xIELU 与 SwiGLU 持平，所以这不足以解释差距。
- **明显的输家是 GELU（+0.046）。** 三个种子都差于 SwiGLU，和[第 2.1 章](./block-evolution.md)的结果一致（那里差 0.035）。dReLU 平均 +0.039，但主要来自一个种子（4.572），另两个与 SwiGLU 接近；它把值分支的负半边也丢掉了，训练也最不稳定。

这些数能说明什么，要和第 3 节放在一起看。在 100 万参数、600 步的规模上，ReLU² 明显好于 SwiGLU；在 10 亿到 300 亿参数的 nGPT 上，结论正好相反，而且差距随规模扩大。Primer 当年也是在小规模的架构搜索里发现 ReLU² 的。小模型、短训练偏爱“增长快”的激活，可能和学习率、训练步数都有关；PolyNorm 这么大的领先也可能部分来自可训练系数和这里的学习率配合得好。所以本章的对照只说明：**在这个规模上，激活的选择能差到 0.1 左右，多数新形态与 SwiGLU 分不出来**；它不能用来给大模型选激活。

## 5. 门控的去处

“选哪个激活”的空间越来越小，“在哪里加门”反而越来越多。

- **注意力输出的门。** Gated Attention（Qiu 等，Qwen 团队；[第 1.6 章](./attention-sink-gating.md)）在注意力输出之后加一个各头独立、逐元素的 sigmoid 门：15B 总参数的 MoE 上，困惑度从 6.026 降到 5.761（每头只用一个标量的版本是 5.792），MMLU 从 58.79 升到 60.82，延迟增加不到 2%；把门的激活换成 SiLU 反而差一点（5.822）。它获得了 NeurIPS 2025 最佳论文，已经进入 Qwen3-Next、Qwen3.5、Qwen3.8（配置里的 `attn_output_gate`）和 ERNIE 5.5。
- **线性注意力的遗忘门。** Mamba-2、Gated DeltaNet 用一个随输入变化的门决定旧状态留多少（[第 1.7 章](./linear-attention.md)），Qwen3-Next 的 Gated DeltaNet 输出端还有一个门控的 RMSNorm。
- **MoE 的路由打分。** DeepSeek-V3 把 V2 的 softmax 换成 sigmoid，V4 又换成 $\sqrt{\text{softplus}(\cdot)}$；Kimi K2、GLM-5、MiniMax-M2 等都用 sigmoid（[第 2.3 章](./moe-architecture.md)）。
- **用逐点非线性替代归一化。** DyT（Zhu 等，CVPR 2025）用 $\gamma\tanh(\alpha x)+\beta$ 替换 LayerNorm，在 LLaMA 7B 到 70B、2000 亿 token 上与 RMSNorm **持平**（7B、13B 的损失还高 0.01），而且要按规模调 $\alpha$ 的初值；后续的 Derf（2025）在语言模型上只做了 GPT-2 124M。到 2026 年，没有一个生产模型采用。

这些改动的共同点是：用一个 sigmoid 或 tanh 形状的乘法因子，让模型自己决定某条通路放多少信息过去。SwiGLU 的“门”只是其中最早被普遍接受的一个。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 门控前馈层更好 | Shazeer 2020 | 约 40 个主流模型绝大多数用 SwiGLU；nGPT 的独立比较里 SwiGLU 胜过 ReLU²，差距随规模扩大 | 应验 |
| ReLU² 简单而有效 | Primer 2021 | Nemotron 系列一直使用；但在 nGPT 的 1B–30B 比较中落后 SwiGLU | 小规模成立，大规模存疑 |
| xIELU 优于 SwiGLU | Huang 与 Schlag 2024 | Apertus 采用；没有第三方复现 | 待验证 |
| PolyNorm 优于 SwiGLU | PolyCom 2024 | Motif 采用；没有第三方复现 | 待验证 |
| 给 SwiGLU 封顶能稳住训练 | Step-3.5-Flash、DeepSeek-V4（2026）；截断最早见于 gpt-oss（2025），但它没给理由 | MiniMax-M3、Hy4 跟进，Kimi K3 改为平滑上限；原理“没有充分理解” | 被广泛采用 |
| 门控可以用到注意力上 | Gated Attention 2025 | Qwen3.5、Qwen3.8、ERNIE 5.5 采用 | 应验 |
| 归一化可以换成 tanh | DyT 2025 | 只持平，没有生产采用 | 未成为主流 |

## 7. 和这本书的关系

这一专题的三章合起来看，激活函数的研究已经从“找一个更好的曲线”变成了三个工程问题：怎样让它在长时间、低精度的训练里不出事（[第 3.1 章](./activation-stability.md)），怎样在推理时利用它的零（[第 3.2 章](./activation-sparsity.md)），以及门放在哪里最划算（本章）。这和规模定律（专题四）的视角是一致的：按 nGPT 的折算，0.5% 的损失差约相当于 10% 的预训练算力，所以大厂愿意为它做大规模对照；而小规模实验的排序，必须经过这样的对照才能算数。

::: warning 常见误区
- **“xIELU 让 Apertus 少用了 30% 到 40% 的 token。”** 那是五项改动合在一起的效果；xIELU 单独的贡献是 1.5B 消融里损失从 2.037 降到 1.997。
- **“ReLU² 和 SwiGLU 一样好。”** 1–1.5B 的几项比较里接近，但 nGPT 在 1B–30B 上发现 SwiGLU 一直更好，差距总体从 0.42% 扩大到 0.99%。
- **“小模型上赢了，大模型上也会赢。”** 本章 100 万参数上 ReLU² 比 SwiGLU 低 0.061，正好和 nGPT 的大规模结论相反。
- **“DyT 让 LLaMA 更好。”** DyT 原文的 LLaMA 结果是持平，7B、13B 的损失还高 0.01。
- **“KAN 已经能用在大语言模型上。”** 现有证据只到 2.86 亿参数，而且是负面的。
:::

## 本章结论

2024–2026 年提出的新激活里，xIELU（Apertus 采用）和 PolyNorm（Motif 采用）报告了比 SwiGLU 低约 0.02 的损失，PowLU、SiTU、MemGLU 主要在给正尾设限，KAN 还没有走进语言模型；所有“胜出”都来自提出者自己。唯一的大规模独立比较（nGPT，10 亿到 300 亿参数）里，SwiGLU 比 ReLU² 低 0.4% 到 1%，差距总体随规模扩大。与此同时，门控在往注意力输出（Gated Attention，已进入 Qwen3.5、ERNIE 5.5）、线性注意力的遗忘门和 MoE 的路由打分扩散；用 tanh 替换归一化的 DyT 只做到持平。

在唐诗小模型的 12 种激活对照里（参数对齐、每种 3 个种子），多数新形态与 SwiGLU 相差不到 0.02；PolyNorm（−0.091）和 ReLU²（−0.061）明显更低，GELU（+0.046）明显更高，dReLU 平均高 0.039 但主要来自一个种子。ReLU² 在这里的领先与 nGPT 的大规模结论相反，说明小规模的排序不能直接拿来给大模型选激活。

## 检查理解

1. 本章的小模型上 ReLU² 比 SwiGLU 低 0.061，nGPT 却发现 SwiGLU 在 1B 到 30B 上一直更好。两个结论矛盾吗？该信哪个？

   <details><summary>参考答案</summary>

   不矛盾，它们是不同条件下的测量。本章是 100 万参数、600 步、按字建模的唐诗，nGPT 是 10 亿到 300 亿参数、880 亿到 1 万亿 token，而且差距随规模扩大，说明排序本身就依赖规模。要给大模型选激活，应该看接近目标规模的对照；小规模实验能说明的是“在这个设置下差别有多大”，以及作为大规模实验之前的筛选。nGPT 本身也有边界：它是在每层都归一化的特殊结构里比较的。

   </details>

2. 为什么说 xIELU 让 Apertus“少用 30% 到 40% 的 token”是一个被误用的数字？

   <details><summary>参考答案</summary>

   Apertus 技术报告里，这个数字来自把 xIELU、AdEMAMix 优化器、QK-Norm、WSD 调度和 Goldfish 损失五项改动合在一起的 3B 消融：合并后的配方用少 30% 到 40% 的 token 达到基线的损失。xIELU 单独的贡献只在 1.5B 的单项消融里有：损失从 2.037 降到 1.997。把合并效果归给一项改动，是读消融表时常见的错误。

   </details>

3. Gated Attention、线性注意力的遗忘门、MoE 的 sigmoid 路由有什么共同点？它们和 SwiGLU 有什么关系？

   <details><summary>参考答案</summary>

   它们都用一个随输入变化、形状像 sigmoid 或 tanh 的乘法因子，决定某条通路放多少信息过去：Gated Attention 决定每个头的输出放多少，遗忘门决定旧状态留多少，路由打分决定每个专家的输出权重。SwiGLU 的门 $\text{SiLU}(g)$ 是同一个想法用在前馈层的隐藏通道上。2024 年以后，“选哪个激活”的收益越来越小，而“在哪里加门”带来了新的收益，例如 Gated Attention 在 15B MoE 上把困惑度从 6.026 降到 5.761。

   </details>

## 参考资料

- Huang 与 Schlag，[Deriving Activation Functions Using Integration](https://arxiv.org/abs/2411.13010)（xIELU），2024。重点：表 2–3。
- Swiss AI，[Apertus](https://arxiv.org/abs/2509.14233)，2025，表 1、表 3–4。
- Zhuo 等，[Polynomial Composition Activations: Unleashing the Dynamics of Large Language Models](https://arxiv.org/abs/2411.03884)（PolyCom），ICLR 2025。重点：表 1–3。
- Loshchilov 与 Ginsburg，[Training nGPT](https://arxiv.org/abs/2608.01284)，2026，表 2。
- Yang 与 Wang，[Kolmogorov-Arnold Transformer](https://arxiv.org/abs/2409.10594)，ICLR 2025；Alves 与 Vicente，[Kolmogorov–Arnold Networks for Small Language Models](https://arxiv.org/abs/2607.15525)，2026。
- Qiu 等，[Gated Attention for Large Language Models](https://arxiv.org/abs/2505.06708)，NeurIPS 2025 最佳论文，表 1。
- Zhu 等，[Transformers without Normalization](https://arxiv.org/abs/2503.10622)（DyT），CVPR 2025，表 4、表 10；Chen 等，[Stronger Normalization-Free Transformers](https://arxiv.org/abs/2512.10938)（Derf），2025。
- So 等，[Primer](https://arxiv.org/abs/2109.08668)，NeurIPS 2021。
- 本章代码：<a href="/thinking-and-acting/code/activation-lab.py" download>activation-lab.py</a>（`--part compare`）；数据 `scripts/data/thinking-acting/activation-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only act`。

[返回全书总览](./index.md) · 上一章：[3.2 激活稀疏](./activation-sparsity.md) · 下一章：[专题四：4.0 Scaling Law 导读](./scaling-law-overview.md)
