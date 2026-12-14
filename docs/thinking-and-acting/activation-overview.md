---
title: "第 3.0 章：激活函数导读——SwiGLU 之后还剩什么问题"
description: "2024–2026 年的大模型几乎都用 SwiGLU，激活函数还有什么可研究的？逐个核对约 40 个模型的配置文件：例外只有 Gemma 的 GeGLU、Nemotron 的 ReLU²、Apertus 的 xIELU、Motif 的 PolyNorm；真正的新动向是给 SwiGLU 的正尾封顶（gpt-oss、DeepSeek-V4、Kimi K3）。研究分成三条线：数值稳定、激活稀疏、新形态，本专题各用一章读。"
pageClass: tinyllm-course
---

# 第 3.0 章：激活函数导读——SwiGLU 之后还剩什么问题

[全书总览](./index.md) · 上一章：[2.5 最新架构与未来方向](./architecture-frontier.md) · 下一章：[3.1 正尾与离群值](./activation-stability.md)

::: tip 本章学习目标
读完后，你能说出 2024–2026 年的主流模型在前馈层里实际用的是什么激活、少数例外是谁；能解释“激活函数选哪个”为什么不再是研究热点，而“SwiGLU 的正尾要不要封顶”“能不能利用激活里的零”“新形态到底赢了多少”成了新的问题；并知道本专题后面三章分别读哪些论文、做哪些实验。

**前置：** 读过[第 2.1 章](./block-evolution.md)的第 3 节（门控前馈层与“8/3 倍宽”）。前馈层和激活函数的实现见 TinyLLM [第 8 章](/tinyllm/activations-and-ffn)。

**实践方式：** 本章是导读，表中的每个值都读自各模型在 Hugging Face 上的 `config.json` 或官方代码。后面三章的实验在 <a href="/thinking-and-acting/code/activation-lab.py" download>activation-lab.py</a> 里。
:::

<ThinkingActingMap :active="2" label="本章：3.0 激活函数导读" />

前馈层占了 Transformer 大约三分之二的参数，激活函数是它唯一的非线性。2017 年的原版用 ReLU，GPT 和 BERT 换成 GELU，2020 年 Shazeer 的门控变体（[第 2.1 章](./block-evolution.md)）之后，PaLM、LLaMA 把 SwiGLU 定成了默认。到 2026 年，“该用哪个激活函数”已经很少有人当作主问题来研究。这一专题只看 2024 年以后的工作，旧的历史只在需要时一笔带过。

## 1. 今天的模型实际用什么

下面这张表逐个核对了配置文件里的激活字段，以及 transformers 或官方代码里前馈层怎样计算（“门控”指 $W_\text{down}\,[\,\text{act}(W_\text{gate}x)\odot W_\text{up}x\,]$ 的三矩阵结构）。日期取 Hugging Face 仓库的创建日期，通常比官宣早几天。

| 模型 | 日期 | 配置里的激活 | 门控 | 特别之处 |
| --- | --- | --- | --- | --- |
| Llama 3.1 / Llama 4 | 2024-07 / 2025-04 | `silu` | 是 | — |
| Qwen3 / Qwen3.5 / Qwen4-35B-A3B | 2025-04 → 2026-12 | `silu` | 是 | Qwen3.5 起注意力输出加 sigmoid 门（[第 1.6 章](./attention-sink-gating.md)） |
| DeepSeek-V3 / V3.2 | 2024-12 / 2025-12 | `silu` | 是 | 无截断 |
| **DeepSeek-V4** | 2026-04 | `silu` + `swiglu_limit: 10.0` | 是 | 门的输入 ≤ 10，值截在 ±10，训练全程都开 |
| **gpt-oss** | 2025-08 | `silu` + `swiglu_limit: 7.0` | 是 | 门是 $x\cdot\sigma(1.702x)$，门 ≤ 7，值截在 ±7 再加 1 |
| **MiniMax-M3** | 2026-06 | `swigluoai`，α = 1.702，limit = 7 | 是 | 照搬 gpt-oss 的写法 |
| **Step-3.5-Flash** | 2026-02 | （代码写死 SiLU）逐层 `swiglu_limits` | 是 | 只在最后两层截断，且截在 SiLU 之后 |
| Kimi K2 / K2.5、GLM-4.5–5.3、MiniMax-M2、ERNIE 4.5、OLMo 2/3、Phi-4、SmolLM3 | 2024–2026 | `silu` | 是 | 无截断字段 |
| **Kimi K3 / K3.1、ERNIE 5.5 Flash** | 2026-06 → 2026-11 | `situ`，β = 4 / 25 | 是 | SiTU-GLU：用 $\beta\tanh(\cdot/\beta)$ 给门和值各加平滑上限 |
| Gemma 2 / 3 / 4 | 2024-06 → 2026-03 | `gelu_pytorch_tanh` | 是（GeGLU） | Gemma 3n 的前 10 层另加统计 top-k，95% 置零 |
| **Nemotron-H / Nemotron 3 / 3.5** | 2025-03 → 2026-08 | `relu2` | **否** | 平方 ReLU，专家也只有两个矩阵 |
| **Apertus 8B / 70B** | 2025-09 | `xielu` | **否** | 每层两个可训练系数 |
| **Motif 2 / 3** | 2025-06 → 2026-08 | `poly_norm` | 是 | 门上用 PolyNorm |

约 40 个模型里，绝大多数是 SwiGLU。例外分三类：Gemma 一直用 GeGLU；NVIDIA 的 Nemotron 系列和瑞士的 Apertus 用不带门控的激活（ReLU²、xIELU），为了参数量相同把隐藏层放宽；Motif 用了 PolyNorm。

真正的新动向是 gpt-oss、DeepSeek-V4、MiniMax-M3、Step-3.5、Kimi K3 这几行：**给 SwiGLU 的输出封顶**。2025 年的 gpt-oss 先用硬截断，2026 年的 DeepSeek-V4、MiniMax-M3、腾讯 Hy4 跟进（Hy4 的配置里也有 `swiglu_limit: 10.0`，但它的计算代码没能核实），Kimi K3 把硬截断换成了 tanh 的平滑上限。配置里没有截断字段，并不说明训练代码里没有，表里只能写“配置没有暴露”。

## 2. 为什么还有人研究

“选哪个函数”的答案大体定了，研究转到三个问题上。

**一是数值稳定。** SwiGLU 的输出是两个分支的乘积，$\text{SiLU}(g)\cdot u$。正半轴上 SiLU 近似线性，乘上另一个线性分支，当两者一起变大时输出按平方增长。Fishman 等（2024）在 7B 模型的 FP8 训练里看到，在 1250 亿到 2100 亿 token 之间，个别通道的门向量和值向量迅速对齐，约 2000 亿 token 时输出冒出离群值，训练随之发散。gpt-oss、DeepSeek-V4、Kimi K3 的截断和平滑上限，都是在这条线上给出的工程答案；蚂蚁的 PowLU 和港城大等的 MemGLU 则尝试从函数形状上改。[第 3.1 章](./activation-stability.md)读这条线，并在 Qwen2.5-0.5B 上量离群值、试截断和 FP8。

**二是激活稀疏。** ReLU 系的激活会输出大量恰好为 0 的值，推理时可以跳过对应的计算；SiLU 只在 0 这一点为 0，SwiGLU 几乎没有真正的零。于是有了两条路：把激活换回 ReLU 系（ReLU Strikes Back、ReLU² Wins、Turbo Sparse 的 dReLU），或者不改模型、推理时按幅值把小的值置零（TEAL、Prox）。它们的加速都有一个共同的前提：一次只处理很少的 token。[第 3.2 章](./activation-sparsity.md)读这条线，并量出 batch 变大时这堵墙在哪里。

**三是新形态。** xIELU、PolyNorm 报告了比 SwiGLU 低一点的损失，PowLU、SiTU 报告了更平稳的训练（SiTU 只与硬截断作了定性比较），但几乎所有“胜出”都来自提出者自己，差距在 0.5% 到 2% 之间；唯一的大规模独立比较（NVIDIA 的 nGPT，10 亿到 300 亿参数）里，SwiGLU 反而比 ReLU² 低 0.4% 到 1%。另一边，“门”这个结构正在从前馈层扩散到注意力输出（Gated Attention，[第 1.6 章](./attention-sink-gating.md)）、线性注意力的遗忘门（[第 1.7 章](./linear-attention.md)）和 MoE 的路由打分（[第 2.3 章](./moe-architecture.md)）。[第 3.3 章](./activation-new-forms.md)在唐诗小模型上把 12 种前馈层激活放进同一个对照。

## 3. 本专题读什么

| 章 | 问题 | 主要论文 | 实验 |
| --- | --- | --- | --- |
| [3.1 正尾与离群值](./activation-stability.md) | SwiGLU 的离群值从哪来，截断、平滑上限和换函数各解决了什么 | Massive Activations、Fishman 等（Smooth-SwiGLU）、gpt-oss、DeepSeek-V4、Kimi K3、PowLU、MemGLU | Qwen2.5-0.5B 的离群值、推理时截断、FP8 量化；小模型上看门/值对齐怎样长出来 |
| [3.2 激活稀疏](./activation-sparsity.md) | 能跳过多少计算，代价是什么，为什么只在小 batch 时有用 | ReLU Strikes Back、ReLU² Wins、ProSparse、Turbo Sparse、TEAL、Prox | 小模型上各激活的自然稀疏与按幅值置零；Qwen 上 TEAL 式与 CATS 式置零；batch 与要读的行 |
| [3.3 新形态与门控的去处](./activation-new-forms.md) | 新激活赢了多少、谁在用 | xIELU 与 Apertus、PolyCom、SiTU、PowLU、nGPT 的独立比较、DyT/Derf | 12 种激活、每种 3 个种子、参数量对齐 |

::: warning 常见误区
- **“所有现代大模型都用 SwiGLU。”** 多数是，但 Gemma 用 GeGLU，Nemotron 用不带门控的 ReLU²，Apertus 用 xIELU，Kimi K3 和 ERNIE 5.5 用 SiTU-GLU，Motif 用 PolyNorm。
- **“gpt-oss 用的是标准 SwiGLU。”** 配置里写的是 `silu`，但官方代码里门是 $x\cdot\sigma(1.702x)$（GELU 的 sigmoid 近似），门的上限是 7，值截在 ±7 之后再加 1，模型卡自己也说这个实现“不常规”。
- **“DeepSeek-V4 和 gpt-oss 用的是同一种截断。”** V4 的上限是 10，门就是普通 SiLU，值不加 1。
- **“NVIDIA 用 ReLU² 是为了激活稀疏。”** Nemotron 的各份报告都只列出“squared ReLU”，没有给理由；NVIDIA 自己的 nGPT 论文讨论的是损失和速度。
:::

## 本章结论

2024–2026 年，约 40 个主流模型里绝大多数的前馈层是 SwiGLU；例外是 Gemma 的 GeGLU、Nemotron 的 ReLU²、Apertus 的 xIELU 和 Motif 的 PolyNorm。“换哪个函数”的收益在最近的对照里只有 1% 上下，而且多来自提出者自己，所以研究的重心转到了三件事上：SwiGLU 平方增长的正尾在长时间、低精度训练里制造离群值，于是 gpt-oss、DeepSeek-V4、MiniMax-M3 给它硬截断，Kimi K3 用 tanh 平滑封顶；SwiGLU 几乎没有真正的零，想在推理时跳过计算，要么换回 ReLU 系，要么按幅值置零，而两者都只在一次处理很少 token 时有加速；新形态的报告收益很小，独立的大规模比较还很少。

## 检查理解

1. 打开一个模型的 `config.json`，看到 `"hidden_act": "silu"`，能断定它的前馈层是标准 SwiGLU 吗？

   <details><summary>参考答案</summary>

   不能。`silu` 只说明门用的激活名，还要看两件事：前馈层是不是门控结构（Nemotron 的 `relu2` 就不带门控，Apertus 的 `xielu` 也不带），以及有没有截断之类的修改。gpt-oss 的配置写的也是 `silu`，但代码里门是 $x\cdot\sigma(1.702x)$，门和值都被截断，值还加了 1；DeepSeek-V4 的配置里多了 `swiglu_limit: 10.0`。最可靠的办法是读模型的计算代码。

   </details>

2. 为什么说 2025–2026 年激活函数最明显的变化不是“换了哪个函数”，而是“给 SwiGLU 封顶”？

   <details><summary>参考答案</summary>

   在核对的约 40 个模型里，前馈层仍以 SwiGLU 为主，换成其他函数的只有少数几家，其中 Gemma 的 GeGLU、Nemotron 的 ReLU² 在 2024 年初就已定下，Apertus、Motif 是 2025 年少数小厂的选择。新出现的改动集中在 SwiGLU 本身：gpt-oss（2025）、DeepSeek-V4（2026）、MiniMax-M3、Step-3.5 加硬截断，Kimi K3 和 ERNIE 5.5 用平滑上限。它们针对的是同一个问题：两个分支相乘让输出按平方增长，长时间、低精度训练时会冒出离群值。

   </details>

## 参考资料

- Shazeer，[GLU Variants Improve Transformer](https://arxiv.org/abs/2002.05202)，2020（[第 2.1 章](./block-evolution.md)）。
- Fishman 等，[Scaling FP8 training to trillion-token LLMs](https://arxiv.org/abs/2409.12517)，ICLR 2025。
- OpenAI，[gpt-oss-120b & gpt-oss-20b Model Card](https://arxiv.org/abs/2508.10925)，2025，§2.2 脚注 1；参考实现 [gpt_oss/torch/model.py](https://github.com/openai/gpt-oss/blob/main/gpt_oss/torch/model.py)。
- DeepSeek-AI，[DeepSeek-V4](https://arxiv.org/abs/2606.19348)，2026，§4.2.3。
- Moonshot AI，[Kimi K3 技术报告](https://github.com/MoonshotAI/Kimi-K3/blob/main/k3_tech_report.pdf)，2026，§2.3.2 与附录 B。
- Loshchilov 与 Ginsburg，[Training nGPT](https://arxiv.org/abs/2608.01284)，2026，表 2。
- 各模型配置：Hugging Face 上对应仓库的 `config.json`（Llama 与 Gemma 2/3 的官方仓库需要登录，核对用的是公开镜像）。

[返回全书总览](./index.md) · 上一章：[2.5 最新架构与未来方向](./architecture-frontier.md) · 下一章：[3.1 正尾与离群值](./activation-stability.md)
