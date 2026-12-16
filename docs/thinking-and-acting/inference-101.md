---
title: "第 5.8 章：推理系统 101——一个请求经过的十几项技术"
description: "专题五后半部分的导读。先算一笔账：8B 模型在 H100 上解码一个 token，读权重要约 4.8 ms、算只要约 0.016 ms，批里要凑约 300 个请求才能把算力用满，而 KV 缓存的读取不能在请求之间分摊。然后按“这项技术解决哪一段的什么问题”逐项介绍 KV 缓存、FlashAttention、分页注意力、前缀缓存、连续批处理与分块预填充、量化、KV 压缩、投机解码、预填充与解码分离、并行与 MoE 推理、内核与 CUDA Graph、确定性推理，并给出站内对应章节。"
pageClass: tinyllm-course
---

# 第 5.8 章：推理系统 101——一个请求经过的十几项技术

[全书总览](./index.md) · 上一章：[5.7 幻觉与校准](./hallucination-calibration.md) · 下一章：[5.9 权重与激活量化](./weight-quantization.md)

::: tip 本章学习目标
读完后，你能说清一个请求在推理系统里分成预填充和解码两段、各自卡在算力还是带宽上；能用一台 H100 上的估算说明“为什么要凑批”“为什么 KV 缓存才是长上下文的主要成本”；能说出十几项常见推理技术各自解决哪一段的什么问题；并知道每一项在本站哪一章有机制讲解、哪一章有论文研读。

**前置：** 无。想先看机制的读者可以从 TinyLLM [第 27 章](/tinyllm/generation)、[第 28 章](/tinyllm/inference-efficiency)开始。

**实践方式：** 本章是导读，只做纸面估算，没有实验。专题五的前半部分（5.0–5.7）讲推理**模型**怎样把算力花在生成上；从本章开始的后半部分讲推理**系统**怎样把生成做得又快又便宜。
:::

<ThinkingActingMap :active="4" label="本章：5.8 推理系统 101" />

“推理”在中文里有两个意思。专题五的前八章说的是 reasoning：模型在回答前先想一会儿。这一章开始说的是 inference：把训练好的模型跑起来、对外提供服务。两者关系很紧：推理模型每道题要生成几千个 token（[第 5.0 章](./reasoning-overview.md)），把生成变便宜的那些技术，决定了“多想一会儿”付不付得起。

推理系统的技术名词很多，但它们大多在回答同一个问题：**生成是串行的，每一步都要把整个模型和全部历史读一遍，怎样让这一遍读得更少、读一次干更多的活。**这一章先用一笔账把问题说清，再逐项介绍，最后给出后面四章的阅读路线。

## 1. 一个请求的两段

一个请求进来，系统要做两件性质完全不同的事（TinyLLM [第 28 章](/tinyllm/inference-efficiency)）：

- **预填充（prefill）**：把提示词里的所有 token 一次性送进模型，算出每一层的 K、V，存成 KV 缓存，并得到第一个输出 token。几千个 token 一起算，是一个大的矩阵乘法。
- **解码（decode）**：每次只送进上一步生成的那一个 token，读出全部 KV 缓存做注意力，生成下一个 token。一个回答有多少个 token，就要走多少步。

对应两个用户能感受到的指标：**首 token 时间**（TTFT，主要由预填充决定）和**每 token 时间**（TPOT，由解码的每一步决定）。系统的目标通常写成 **goodput**：在这两个延迟都达标的前提下，每张卡每秒能服务多少请求（TinyLLM 第 28 章 §8；DistServe 给出的定义见[第 5.11 章](./batching-scheduling.md)）。

## 2. 一笔账：解码为什么慢

拿一个 8B 参数的稠密模型、一张 H100 SXM（显存带宽约 3.35 TB/s，BF16 稠密算力约 989 TFLOPS）估算一下。

**解码一步，批大小为 1。** BF16 的权重是 16 GB，每一步都要从显存读一遍，至少要 16 GB ÷ 3.35 TB/s ≈ 4.8 ms；一个 token 的运算量约 $2N=16$ GFLOP，按峰值只要约 0.016 ms。也就是说，这一步里 GPU 的算力只用了约 0.3%，其余时间都在等数据。单个请求的速度上限约每秒 200 个 token，和算力几乎无关，只看带宽。

**凑批。** 同一步里放进 $B$ 个请求，权重仍然只读一遍，运算量变成 $B$ 倍。每读一个字节做的运算（算术强度）大约就是 $B$。H100 的算力与带宽之比约 989 ÷ 3.35 ≈ 295，所以批里要有约 300 个请求，读权重的时间才和算的时间相当。这就是推理系统拼命凑批的原因（[第 1.0 章](./attention-math.md) §7 讲了算术强度的一般形式）。

**但 KV 缓存不能分摊。** 权重是大家共用的，KV 缓存是每个请求自己的。Llama-3.1-8B（32 层、8 个 KV 头、头维度 128）每个 token 的 KV 是 $32\times8\times128\times2\times2$ 字节 = 128 KiB；一个 4K 上下文的请求是 512 MiB，64 个这样的请求是 32 GiB，已经是权重的两倍。解码每一步都要把这些 KV 全部读一遍，而且请求越多、上下文越长，读得越多。所以长上下文、高并发时，主要成本从“读权重”变成了“读 KV”。

**预填充正好相反。** 2048 个 token 一起算，运算量约 33 TFLOP，按峰值约 33 ms；权重只读一遍，几乎完全受算力限制。

把这三条记住，后面的技术就有了坐标：

| 在哪一段 | 卡在哪里 | 对应的思路 |
| --- | --- | --- |
| 解码，读权重 | 带宽 | 凑更大的批；把权重变小（量化）；一次验证多个 token（投机解码） |
| 解码，读 KV | 带宽和显存容量 | 把 KV 变小（GQA/MLA、KV 量化与压缩）；按需分配（分页）；不重复存（前缀缓存） |
| 预填充 | 算力 | 少算（前缀缓存命中就不用算）；注意力少搬中间结果（FlashAttention） |
| 两段混在一起 | 互相拖累 | 分块预填充；把两段放到不同的机器上（PD 分离） |
| 模型放不下一张卡 | 通信 | 张量并行、专家并行；把注意力和前馈层拆开 |

## 3. 逐项介绍

下面每一项只说三件事：它解决什么问题、核心想法是什么、去哪里读。“机制”指 TinyLLM 等书里手写实现的章节，“论文”指本书的研读章节。

### 3.1 KV 缓存

**问题：**不缓存的话，生成第 $t$ 个 token 要把前面 $t-1$ 个 token 全部重算一遍。**想法：**因果注意力里，前面 token 的 K、V 不受后面 token 影响，算一次存起来，以后每步只算新 token 的那一行。代价是显存：KV 缓存随上下文长度和并发数线性增长，上面那笔账里它很快超过了权重。

- 机制：TinyLLM [第 28 章](/tinyllm/inference-efficiency)；为什么能追加、什么时候不能：[第 5.5 章](./thinking-budget.md)
- 论文：[第 1.0 章](./attention-math.md) §8（KV 缓存从何而来）；让 KV 变小的结构改动 MQA、GQA、MLA：[第 1.4 章](./mqa-gqa-mla.md)

### 3.2 FlashAttention

**问题：**朴素的注意力要把 $n\times n$ 的分数矩阵写回显存再读出来，长序列时读写量比运算本身还大。**想法：**用 online softmax 把注意力分块算，分数矩阵只在片上的 SRAM 里出现，结果精确、不是近似。FA2 到 FA4 继续沿着“哪一步成了瓶颈就改哪一步”的思路追着新硬件走。它主要加速预填充和训练；解码时的注意力是“一个 query 读很长的 KV”，另有 split-KV（Flash-Decoding）一类的内核。

- 机制：TinyLLM [第 29 章](/tinyllm/attention-kernels)
- 论文：[第 1.2 章](./flashattention.md)、[第 1.3 章](./flashattention-2-4.md)

### 3.3 分页注意力（PagedAttention）

**问题：**早期系统按最大长度给每个请求预留一整段连续的 KV 显存，大部分没用上，批开不大。**想法：**像操作系统的虚拟内存一样，把 KV 切成固定大小的块，用块表把逻辑位置映射到物理块，用多少分多少。vLLM 靠这一点把吞吐提高了 2 到 4 倍，现在所有主流引擎都这样管理 KV。

- 机制：TinyLLM [第 33 章](/tinyllm/kv-memory) §2–4
- 论文：[第 1.11 章](./kv-serving.md) §1

### 3.4 前缀缓存

**问题：**很多请求的开头一样（系统提示、工具说明、多轮对话的历史），每次都重新预填充是浪费。**想法：**请求结束后不急着释放 KV，按 token 前缀建索引（SGLang 的 RadixAttention 用基数树），新请求命中多长就跳过多长的预填充。对 Agent 来说，前缀命中率几乎是最重要的一个指标；2024 年起它还被写进了各家 API 的价格表。缓存装不下时，可以放到内存、SSD 甚至别的机器上（多级缓存）。

- 机制：TinyLLM [第 33 章](/tinyllm/kv-memory) §5–8；《从 Strata 学推理系统》[第 20 章](/strata-inference/chapters/20-prefix-reuse)
- 论文：[第 1.11 章](./kv-serving.md) §2、§3、§5、§6

### 3.5 连续批处理与分块预填充

**问题：**按请求组批时，一批里先结束的请求要等最慢的那个，新请求也要等整批结束。**想法：**每走一步（一次前向）就重新组批，结束的立刻离开、新来的立刻加入，这叫迭代级调度或连续批处理（Orca，2022）。随之而来的问题是长提示词的预填充会把同一批里正在解码的请求卡住，于是把预填充切成小块、和解码拼在同一步里（分块预填充，Sarathi-Serve）。再往上是调度策略：谁先跑、显存不够时抢占谁、请求发给哪台机器。

- 机制：TinyLLM [第 32 章](/tinyllm/batching)、[第 28 章](/tinyllm/inference-efficiency) §9；《从 Strata 学推理系统》[第 25 章](/strata-inference/chapters/25-scheduler)
- 论文：**[第 5.11 章](./batching-scheduling.md)**（本专题新增）

### 3.6 量化

**问题：**解码一步要读一遍权重，权重越大越慢，也越占显存。**想法：**用更少的比特存权重（有时连激活和 KV 一起），读得少了就快了。难点在少数数值特别大的“离群值”：2022 年以来的方法先是把它们单独拿出来（LLM.int8），再是把难度挪到权重上（SmoothQuant）、按激活挑出重要通道（AWQ）、用二阶信息补偿误差（GPTQ）、用旋转把离群值抹平（QuaRot、SpinQuant）；到 2025–2026 年，硬件直接支持每 16 或 32 个数共用一个缩放因子的 4 位浮点格式（MXFP4、NVFP4），头部模型开始按部署格式训练。

- 机制：TinyLLM [第 30 章](/tinyllm/quantization)；《从 Strata 学推理系统》[第 4 章](/strata-inference/chapters/04-quantization)
- 格式与实现：《[GGUF 量化内幕](/gguf-quant-internals/)》（llama.cpp 的块量化、K-quants、IQ 码本与三值量化）
- 论文：**[第 5.9 章](./weight-quantization.md)**（本专题新增）；KV 缓存的量化见[第 1.10 章](./kv-compression.md) §1

### 3.7 KV 缓存压缩

**问题：**即使用了 GQA，长上下文的 KV 仍然很大。**想法：**三类：量化（K 按通道、V 按 token，INT4 几乎无损）、淘汰（只留重要的 token）、跨层共享（相邻层共用一份 KV）。三类各押了一个前提，在多轮对话里不一定成立。

- 机制：TinyLLM [第 45 章](/tinyllm/kv-compression)
- 论文：[第 1.10 章](./kv-compression.md)；从结构上减少 KV 的稀疏注意力、线性注意力：[第 1.7](./linear-attention.md)、[1.8](./sparse-attention.md)、[1.9 章](./hybrid-attention.md)

### 3.8 投机解码

**问题：**解码一步只产出一个 token，但这一步读权重的时间足够验证好几个 token。**想法：**先用一个便宜的“草稿”猜几个 token，再让大模型一次前向全部验证，按拒绝采样决定接受到哪一个。数学上输出分布和原模型完全相同。四年来的进展几乎都在“草稿看到什么”：独立的小模型、额外的预测头（Medusa）、目标模型的隐藏状态（EAGLE 1–3）、模型自带的多 token 预测头（MTP）、一次前向猜一整块的扩散草稿（DFlash）。争议在于批大了以后收益还剩多少。

- 机制：TinyLLM [第 31 章](/tinyllm/speculative-decoding)；《从 Strata 学推理系统》[第 18](/strata-inference/chapters/18-speculative-decoding)、[19 章](/strata-inference/chapters/19-draft-length)
- 论文：**[第 5.10 章](./speculative-decoding.md)**（本专题新增）；MTP 作为训练目标见[第 2.4 章](./io-and-objectives.md)

### 3.9 预填充与解码分离（PD 分离）

**问题：**预填充受算力限制，解码受带宽限制，放在同一批里会互相拖累，也没法各自选最合适的并行方式和批大小。**想法：**两段放到不同的机器上，预填充完把 KV 通过高速网络传给解码机器。2023–2024 年的 Splitwise、DistServe、Mooncake 提出，2025 年成为生产框架的默认做法。

- 机制：TinyLLM [第 34 章](/tinyllm/inference-optimization)
- 论文：[第 1.11 章](./kv-serving.md) §4–5；之后的进展（宽专家并行、注意力与前馈层分离）：**[第 5.12 章](./disaggregation-parallelism.md)**（本专题新增）
- 工程实例：《从 Strata 学推理系统》专栏 [DeepInfer](/strata-inference/deepinfer/overview)

### 3.10 并行与 MoE 推理

**问题：**模型一张卡放不下，或者一张卡算不够快。**想法：**张量并行把每个矩阵切到几张卡上（每层都要通信）；流水线并行按层切；MoE 模型用专家并行，每张卡放一部分专家，token 通过全互联通信（all-to-all）被送到对应的卡上。2025 年 DeepSeek 公开的方案把解码的专家并行铺到上百张卡，之后又出现了把注意力和前馈层放到不同机器上的 AFD。

- 机制：[第 1.0 章](./attention-math.md) §5–6（张量并行与 all-to-all）；MoE 结构：[第 2.3 章](./moe-architecture.md)；单机上的专家缓存：《从 Strata 学推理系统》[第 10](/strata-inference/chapters/10-moe)、[12 章](/strata-inference/chapters/12-expert-cache)
- 论文：**[第 5.12 章](./disaggregation-parallelism.md)**；工程实例：Strata 专栏[宽专家并行](/strata-inference/deepinfer/wide-ep)

### 3.11 内核、算子融合与 CUDA Graph

**问题：**解码一步的每个算子都很小，启动内核和 Python 调度的开销会占掉相当一部分时间；把中间结果写回显存再读出来也浪费带宽。**想法：**把相邻的小算子融合成一个内核；把一整步的内核序列录成 CUDA Graph 一次启动；调度器提前一步准备下一批的数据，让 CPU 和 GPU 重叠。2025 年 vLLM V1 和 SGLang 的提速有相当一部分来自这里，而不是新的算法。

- 机制：TinyLLM [第 29 章](/tinyllm/attention-kernels) §7；《从 Strata 学推理系统》[第 15 章](/strata-inference/chapters/15-gpu-kernels)
- 论文：[第 5.11 章](./batching-scheduling.md) §5（调度器的 CPU 开销）

### 3.12 确定性推理

**问题：**温度为 0，同一个提示跑 1000 次也会得到不同的结果；强化学习里，推理引擎和训练框架算出的概率对不上。**想法：**根源是内核的归约顺序随批大小变化（缺少批不变性）。让矩阵乘、归一化、注意力的归约顺序与批无关，结果就逐位可复现，代价是一部分速度。2026 年它已经是推理引擎的一个开关，研究的重点变成了“在最快的内核上做到一致”。

- 论文：[第 5.3 章](./rlvr-algorithms.md) §5–6（训推不一致）；之后的进展：**[第 5.12 章](./disaggregation-parallelism.md)** §5
- 工程实例：Strata 专栏[批次不变与确定性采样](/strata-inference/deepinfer/determinism)

还有两类本专题不展开：结构化输出与工具调用的解析（《从 Strata 学推理系统》[第 23 章](/strata-inference/chapters/23-token-to-api)），以及在一台电脑上跑大模型时的 CPU 与 GPU 协作（同书[第 13](/strata-inference/chapters/13-cpu-gpu)、[14 章](/strata-inference/chapters/14-pinned-memory-dma)）。

## 4. 叠起来：2026 年的一次部署

单独看每一项都不难，难在它们叠在一起时互相影响。以 DeepSeek 2026 年开源的推理框架 DeepInfer（服务 V4.1 Flash）和它的部署问答为例，一个请求大致这样走：

1. **查缓存。** KV 缓存存在专用的 SSD 存储集群（3FS）上，保留几天；命中的前缀直接读回来，不用重算（前缀缓存加多级缓存）。
2. **预填充。** 在普通的 8 卡机器上跑，专家并行只开 2 到 8 路，显存放得下就行。注意力是稀疏的（[第 1.8 章](./sparse-attention.md)），专家权重是 4 位浮点（[第 5.9 章](./weight-quantization.md)）。
3. **传 KV、解码。** KV 传给解码节点；解码在 64 到 128 卡的超节点里用宽专家并行，把很多请求的 token 汇到同一个专家上凑出大批；草稿模块一次猜 5 个 token，按置信度决定验证几个（投机解码加调度）。
4. **多模态请求**还要先过一个单独的视觉编码阶段，所以它实际上是“编码、预填充、解码”三段分离。

开源代码带了这些做法要用的大部分引擎功能，但 KV 缓存系统、三段分离的衔接和数据并行的负载均衡都没有开源。把这张图和第 2 节的表对照：每一步都在减少某一段的读写，或者让某一段的批更大。具体的数字和取舍见 Strata 专栏[三段分离与 72 小时 KV 缓存](/strata-inference/deepinfer/pd-kv)、[DSpark 投机解码与零开销调度](/strata-inference/deepinfer/spec-sched)和[第 5.12 章](./disaggregation-parallelism.md)。

## 5. 后面四章读什么

站内已经有成熟内容的方向（KV 缓存、FlashAttention、分页、前缀缓存、KV 压缩、PD 分离的第一代论文）不再重复。后面四章补的是此前没有论文研读、或者 2025–2026 年变化很大的方向：

- **[5.9 权重与激活量化](./weight-quantization.md)**：从 LLM.int8 到 NVFP4。离群值问题的三代解法；为什么旋转在 MXFP4 上有用、在 NVFP4 配就近舍入时反而有害；从“训练完再量化”到“按部署格式训练”。
- **[5.10 投机解码](./speculative-decoding.md)**：从拒绝采样到块扩散草稿。草稿的四代演变；MLSys 2026 那篇“性能还是幻觉”量出来的批大小效应；2026 年的进展为什么集中在调度上。
- **[5.11 连续批处理与调度](./batching-scheduling.md)**：从 Orca 到尾延迟。调度的单位从请求、迭代、token 预算一路长到 Agent 程序和集群；指标从吞吐变成 goodput 再变成尾部 goodput。
- **[5.12 PD 分离之后](./disaggregation-parallelism.md)**：宽专家并行、注意力与前馈层分离（AFD）和确定性推理。拆分的单位越来越小，每拆一次都要付通信、均衡和数值一致性的账。

::: warning 常见误区
- **“GPU 越快，解码就越快。”** 小批量的解码几乎只受显存带宽限制，算力再高也用不上；要么凑批，要么少读。
- **“权重是推理的主要显存开销。”** 高并发、长上下文时，KV 缓存很快超过权重，而且它不能在请求之间分摊。
- **“这些优化可以随便叠加，收益相乘。”** 它们会互相影响：批大了投机解码的收益就变小，分块预填充让首 token 变慢，PD 分离要求高速网络。TinyLLM [第 34 章](/tinyllm/inference-optimization)把几项优化逐项开关做过对照。
:::

## 本章结论

一个请求分预填充和解码两段：预填充受算力限制，解码受带宽限制。8B 模型在 H100 上解码，读权重约 4.8 ms、算约 0.016 ms，要凑约 300 个请求才能用满算力；而 KV 缓存是每个请求自己的，长上下文、高并发时它成为主要成本。几乎所有推理技术都可以放进这张图：让权重和 KV 变小（量化、GQA/MLA、KV 压缩），不重复读写（FlashAttention、前缀缓存），把显存用满、把批开大（分页、连续批处理），一步多产出（投机解码），以及按两段的不同特点分开部署（PD 分离、专家并行、AFD）。站内已经覆盖的方向直接链接过去，后面四章补量化、投机解码、调度和 PD 分离之后的论文与 2026 年的新进展。

## 检查理解

1. 解码时批大小从 1 增加到 64，每一步的时间大约怎么变？为什么不是变成 64 倍？

   <details><summary>参考答案</summary>

   读权重的时间几乎不变，因为权重只读一遍、所有请求共用；运算量变成 64 倍，但批为 1 时算力只用了约 0.3%，64 倍后仍远没用满。所以只要 KV 缓存不大，每一步的时间只增加一点点，吞吐接近 64 倍。上下文很长时，每个请求都要读自己的 KV，这部分随批大小线性增长，步长会明显变长。

   </details>

2. 前缀缓存和分页注意力都在管理 KV 缓存，它们解决的问题有什么不同？

   <details><summary>参考答案</summary>

   分页注意力解决“怎么存”：按块分配，不按最大长度预留，减少浪费，让批开得更大。前缀缓存解决“存不存、复用不复用”：请求结束后保留 KV，开头相同的新请求直接复用，省掉预填充的计算。前缀缓存通常建立在分页之上，共享的是同一批物理块。

   </details>

3. 为什么说投机解码和大批量“抢的是同一份资源”？

   <details><summary>参考答案</summary>

   两者都在利用解码时闲置的算力：大批量用它同时算更多请求，投机解码用它一次验证多个猜测的 token。批已经很大、算力接近用满时，再加验证的 token 就要真的花时间，投机解码的收益随之缩小，甚至变成负的。第 5.10 章会看到这方面的实测。

   </details>

## 参考资料

- NVIDIA，[H100 Tensor Core GPU 规格](https://www.nvidia.com/en-us/data-center/h100/)（SXM 版：显存带宽 3.35 TB/s，BF16 稠密约 989 TFLOPS）。
- Yu 等，[Orca](https://www.usenix.org/conference/osdi22/presentation/yu)，OSDI 2022；Kwon 等，[vLLM / PagedAttention](https://arxiv.org/abs/2309.06180)，SOSP 2023；Zheng 等，[SGLang](https://arxiv.org/abs/2312.07104)，2023。
- Leviathan 等，[Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192)，2022。
- Zhong 等，[DistServe](https://arxiv.org/abs/2401.09670)，OSDI 2024。
- DeepSeek，[DeepInfer](https://github.com/deepseek-ai/DeepInfer)，2026（部署问答见 `doc/inference_deployment_qa.md`）。
- He 等，[Defeating Nondeterminism in LLM Inference](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)，Thinking Machines，2025。

[返回全书总览](./index.md) · 上一章：[5.7 幻觉与校准](./hallucination-calibration.md) · 下一章：[5.9 权重与激活量化](./weight-quantization.md)
