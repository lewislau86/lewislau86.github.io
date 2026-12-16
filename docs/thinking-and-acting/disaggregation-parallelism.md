---
title: "第 5.12 章：PD 分离之后——宽专家并行、注意力与前馈层分离和确定性推理"
description: "预填充与解码分离是第一刀。2025 年 DeepSeek 公开的方案把解码的专家并行铺到 144–320 张卡上，配冗余专家和双微批重叠，每台 H800 节点每秒输出约 1.48 万个 token；两个月后 SGLang 在 96 张 H100 上复现。机架级互连（GB200 NVL72、CloudMatrix384）让专家并行留在一个超节点里，DeepSeek 2026 年的 DeepInfer 预填充只用 2–8 路、解码用 64–128 路。第二刀是把注意力和前馈层拆到不同的机器上（MegaScale-Infer、Step-3），但 2026 年的 FastAFD 在 NVL72 上只比调好的宽专家并行快 1.17 倍，另两项研究找不到稳健的优势。第三笔账是数值一致性：批不变的内核从 2025 年慢 34%–61%，到 2026 年在 DeepSeek-V4-Flash 的快速内核上保持 91% 的吞吐、做到训练和推理逐位一致。"
pageClass: tinyllm-course
---

# 第 5.12 章：PD 分离之后——宽专家并行、注意力与前馈层分离和确定性推理

[全书总览](./index.md) · 上一章：[5.11 连续批处理与调度](./batching-scheduling.md) · 下一章：[6.1 ReAct](./react.md)

::: tip 本章学习目标
读完后，你能说清 MoE 模型的解码为什么要把专家并行铺得很宽、预填充为什么反而要窄；能复述 DeepSeek 2025 年公开的推理系统的部署方式和关键数字，以及它在开源框架和新硬件上的演变；能解释“注意力与前馈层分离”（AFD）押的前提，以及 2026 年的研究为什么说“看情况”；能说清拆分和动态组批为什么让输出依赖别的用户、批不变性怎样从一个研究问题变成推理引擎的开关；并能用“自由与代价”概括这一章。

**前置：** [第 1.11 章](./kv-serving.md) §4–5（Splitwise、DistServe、Mooncake 和传 KV 的代价）、[第 2.3 章](./moe-architecture.md)（MoE 的结构）、[第 1.0 章](./attention-math.md) §6（all-to-all 就是跨卡的转置）。训推不一致和 Thinking Machines 的实验见[第 5.3 章](./rlvr-algorithms.md) §5–6。

**实践方式：** 对照 [DeepSeek-V3 技术报告](https://arxiv.org/abs/2412.19437) §3.4、[DeepSeek 推理系统概览](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md)、[MegaScale-Infer](https://arxiv.org/abs/2504.02263)、[FastAFD](https://arxiv.org/abs/2611.07149) 阅读。本章没有实验；DeepInfer 的代码级细节见《从 Strata 学推理系统》专栏的[宽专家并行](/strata-inference/deepinfer/wide-ep)、[三段分离与 72 小时 KV 缓存](/strata-inference/deepinfer/pd-kv)和[批次不变与确定性采样](/strata-inference/deepinfer/determinism)。
:::

<ThinkingActingMap :active="4" label="本章：5.12 PD 分离之后" />

[第 1.11 章](./kv-serving.md)读了第一刀：Splitwise（ISCA 2024）把预填充和解码放到不同的机器上，吞吐 1.4 倍同时成本低 20%；DistServe（OSDI 2024）按 goodput 分别搜索两边的并行方式，多服务 7.4 倍的请求；Mooncake（FAST 2025）把集群的内存和 SSD 组成 KV 缓存池，“用更多的存储换更少的计算”。这一章接着往下读：拆开以后，每一段可以单独选并行方式，MoE 模型的解码于是走向了很宽的专家并行；再往下，有人把同一层里的注意力和前馈层也拆开；而每拆一次，都多付一份通信、均衡和数值一致性的账。

## 1. DeepSeek 的模板：分离加宽专家并行

### 论证

MoE 模型的每个 token 只激活少数几个专家（[第 2.3 章](./moe-architecture.md)）。解码时一步的 token 本来就少，再分散到几百个专家上，每个专家只分到几个 token：读一遍专家权重，只干一点点活，受带宽限制得厉害。办法是让很多卡组成一个专家并行（EP）组，**注意力按数据并行**（每张卡处理自己的一批请求），**专家按编号切开**（每张卡只放几个专家）。组里所有卡的 token 通过 all-to-all 汇集到对应的专家上，每个专家的批就变大了；卡越多，每张卡要读的专家权重越少。

预填充正相反：一步有上万个 token，每个专家分到的批已经够大，专家并行窄一点反而通信少、负载好均衡。PD 分离以后，两段可以各选各的宽度，这正是分离的价值所在。

### 证据：论文版与生产版

DeepSeek-V3 的技术报告（2024 年 12 月，§3.4）给出的部署：

- **预填充**最小单元 4 台机器、32 张卡：注意力 4 路张量并行加 8 路数据并行，MoE 32 路专家并行。
- **解码**最小单元 40 台机器、320 张卡：注意力 4 路张量并行加 80 路数据并行，MoE 320 路专家并行，每张卡只放一个专家，另有 64 张卡放冗余专家和共享专家。
- **冗余专家**：按线上统计找出负载高的专家，定期（例如每 10 分钟）复制到别的卡上，预填充放 32 个冗余专家。
- **双微批重叠**：一个微批做注意力和 MoE 计算时，另一个微批做 all-to-all 的分发和合并，把通信藏在计算后面。

两个月后，DeepSeek 在开源周第 6 天发布的推理系统概览给出了生产版本，和论文不完全一样：预填充 32 路专家并行、4 台机器；**解码 144 路专家并行、18 台机器**，每张卡放 2 个路由专家加 1 个共享专家。概览还给了一组少见的线上数字（2025 年 2 月 27–28 日的 24 小时，全部是 H800）：

- 峰值 278 台、平均约 227 台机器；
- 输入 6080 亿个 token，其中 **56.3% 命中了硬盘上的 KV 缓存**；输出 1680 亿个 token；
- 每台机器预填充约每秒 7.37 万个输入 token（含缓存命中），解码约每秒 1.48 万个输出 token；
- 按每卡每小时 2 美元计，一天成本约 8.7 万美元；如果全部按 R1 的价格收费，理论收入约 56.2 万美元，**理论成本利润率 545%**（实际收入低得多：V3 更便宜、网页和 App 免费、夜间有折扣）。

### 后来

这套方案成了公开的模板。SGLang 团队两个月后（2025 年 5 月）在 12 台、96 张 H100 上复现：PD 分离、大规模专家并行、DeepEP 通信库、DeepGEMM、专家负载均衡、双批重叠，2000 个 token 的输入下每台机器每秒 5.23 万个输入 token、2.23 万个输出 token，相同资源下输出吞吐是普通张量并行的 5 倍，折合每百万输出 token 约 0.2 美元。DeepEP（专家并行的 all-to-all 内核）本身也在迭代：V2 起改用 NCCL Gin 后端，V2.6 加入冗余专家规划。

## 2. 硬件移动了边界：专家并行进超节点

跨机器的专家并行，每一层都要做两次 all-to-all，走的是机器之间的 InfiniBand，比机内的 NVLink 慢得多。2025 年出现的机架级系统把几十上百张卡用同一种高速互连连起来（NVIDIA GB200 NVL72 是 72 张卡，华为 CloudMatrix384 是 384 张昇腾 NPU），专家并行可以整个放在一个“超节点”里。

- SGLang 在 GB200 NVL72 上（2025 年 9 月），注意力用 FP8、MoE 用 NVFP4，每张卡每秒预填充 2.6 万个、解码 1.34 万个 token，分别是 H100 的 3.8 倍和 4.8 倍。
- vLLM 与 Meta、NVIDIA 在 GB200 上（2026 年 2 月）做到每卡每秒预填充 2.62 万、解码 1.01 万个 token，比 H200 快 3–5 倍。用到的技巧包括：MoE 的 all-to-all 也用 NVFP4 传，通信量是 FP16 的四分之一；预填充反而**缩到 2 张卡**，把权重卸载到内存，减半专家并行的通信。
- 华为 CloudMatrix384 跑 DeepSeek-R1，每个 NPU 预填充每秒 6688 个 token、解码 1943 个（TPOT 50 ms 以内）。

DeepSeek 自己 2026 年开源的 DeepInfer（服务 V4.1 Flash）体现了这个变化：预填充在普通 8 卡机器上，专家并行只开 2 到 8 路，显存放得下就行（组小一些，负载更好均衡、NVLink 流量更少）；解码在 64 到 128 卡的超节点里，专家并行开到 64 到 128 路，卡够就取最大；最小的高效单元是 64 张预填充卡加 64 张解码卡。和 V3 时代相比，**专家并行不再跨机器，而是留在一个高速互连域里**。

## 3. 再拆一刀：注意力与前馈层分离

### 论证

宽专家并行下，每张卡上同时有注意力（受 KV 读取和显存容量限制）和专家（受专家权重读取限制），两者对硬件的要求不同。注意力与前馈层分离（Attention–FFN Disaggregation，AFD）押的是：**同一层里这两部分也应该放到不同的机器上**。注意力机器只放注意力和 KV，不放专家权重，显存可以全部给 KV，批就能开得更大；专家机器只放专家，可以选更便宜、算力更强的卡。每一层的激活在两组机器之间来回传。

难点是通信：每一层都要传两次，必须藏在计算后面。

### 证据

- **MegaScale-Infer**（字节跳动，2025 年 4 月）：把一批切成几个微批，像乒乓球一样在注意力和专家机器之间轮流传，计算和通信重叠；自己写了一个 M2N 通信库，吞吐是 NCCL 的 4.2 倍。每卡吞吐最高 1.90 倍；异构部署（H20 跑注意力、L40S 跑专家）时每美元吞吐 1.7 倍。不同版本的论文数字略有不同。
- **Step-3**（阶跃星辰，2025 年 7 月）：把注意力结构（MFA）和 AFD 一起设计。Hopper 上 4K 上下文、FP8、不用 MTP，TPOT 50 ms 以内时每卡每秒解码 4039 个 token，同样设置下 DeepSeek-V3 是 2324 个；它只用 32 张卡（2 个注意力实例加 2 个前馈实例）组成一个解码实例，DeepSeek-V3 论文里是 320 张。为了让三段流水线每段都在约 16.6 ms 内算完，网络必须在 272 微秒内把一层的数据传完。
- **xDeepServe**（华为云，2025 年 8 月起）在 CloudMatrix384 上把推理拆成注意力、前馈、MoE 几种单元，峰值每颗昇腾 910C 每秒解码约 2400 个 token（TPOT 约 50 ms）。

### 争论：什么时候划算

2026 年的几项研究给 AFD 泼了冷水：

- **FastAFD**（UCSD Hao AI Lab，2026 年 11 月）在 GB200 NVL72 上，把 AFD 和**调好的** vLLM 宽专家并行比：Qwen3 上最多快 1.17 倍，Qwen3.5 上 1.16 倍，MiniMax-M2.5 上持平。它把收益拆成一个式子：AFD 的加速 = 批大小的收益（注意力机器不放专家权重，批更大）× 重叠的收益 − 拆分的代价（分给专家的那部分卡）。这个模型预测 AFD 的吞吐误差在 3% 以内。
- Hadidi 的 **“Should You Split Decode?”**（2026 年 11 月）用他提出的 SiliconForge 模型，在 4 类模型、4 类加速器、2 种互连上比较，按每千瓦的 SLO goodput 算，**找不到稳健的 AFD 优势**，大多数情况下普通的 PD 分离更好；AFD 领先最多的情况，是因为它恰好能多塞进一个预填充副本。
- 另一项分析（arXiv 2602.09721）把屋顶线模型扩展到通信，发现在普通集群上有一个“死区”：加更多的前馈实例也提高不了利用率，因为机器之间的带宽封顶了；AFD 只在超节点级的带宽、专家较粗、稀疏度较低时才划算。
- 正面的结果也有：OpWeave（CMU 等，2026 年 9 月）把 AFD 推广到“算子级的分离”，用解析的成本模型选拆法，服务成本最多降低 1.78 倍（同构）和 1.89 倍（异构）。

这场争论的结论和[第 5.10 章](./speculative-decoding.md)的投机解码很像：机制没错，收益取决于瓶颈在哪、比较的基线调得多好。拆之前先算“批的收益”和“拆的代价”，部署之后保留重新调整各池大小的能力。

## 4. 两条较小的线

**编码也拆出去。** 多模态模型的视觉编码器和语言模型的需求又不一样。EPD 分离（华为，ICML 2025）把编码、预填充、解码放到三组资源上，峰值显存最多低 15 倍、首 token 时间最多减少 71%。DeepInfer 的生产部署就是“编码、预填充、解码”三段分离，视觉编码器单独用便宜的卡。

**框架和传输库。** 拆分需要一层编排和一层传输。NVIDIA Dynamo（2025 年 3 月）负责 PD 分离、KV 感知路由、在预填充池和解码池之间调配 GPU，传输用 NIXL；llm-d（Red Hat 牵头，2025 年 5 月）基于 Kubernetes 和 vLLM；KV 的传输和存储有 Mooncake 传输引擎和 LMCache。其中几项在[第 1.11 章](./kv-serving.md) §4–5 和[第 5.11 章](./batching-scheduling.md) §6 已经提到。

## 5. 第三笔账：数值一致性

### 论证

连续批处理和分离部署有一个副作用：**你的请求和谁凑在一批、批有多大，取决于别的用户**。Thinking Machines 的 He 等（2025 年 9 月）指出，推理结果不确定的根源不是“并发加浮点”，而是内核缺少**批不变性**：矩阵乘、归一化、注意力的归约顺序会随批大小和分块方式变化，于是同一个请求在不同的批里算出的数有细微差别。在 Qwen3-235B 上温度 0 生成 1000 次，得到 80 种不同的结果。这个实验和它对强化学习的影响，[第 5.3 章](./rlvr-algorithms.md) §5 已经详细读过。这里接着看它怎样从一个研究问题变成推理引擎的功能。

### 证据：代价一路下降

| 时间 | 工作 | 做法 | 代价 |
| --- | --- | --- | --- |
| 2025 年 9 月 | Thinking Machines | 批不变的矩阵乘、归一化、注意力（固定分块大小） | Qwen3-8B 上 26 s → 55 s，优化注意力后 42 s（慢约 61.5%） |
| 2025 年 9 月 | SGLang 确定性模式 | 兼容分块预填充、CUDA Graph、基数树缓存 | 平均慢 34.35% |
| 2025 年 11 月 | vLLM + TorchTitan | 训练和推理逐位一致的 RL，KL 恰好为 0 | RL 运行慢 2.4 倍 |
| 2026 年 10 月 | vLLM（NVIDIA 等） | 不用通用的批不变内核，而是让生产用的快速内核（FP8 DeepGEMM、FP8 KV、稀疏注意力的 Top-K、DeepEP）本身一致 | DeepSeek-V4-Flash 上 100 步逐位一致，保持基线 rollout 吞吐的 91.3% |
| 2026 年 11 月 | Unimatch（上海交大） | 用收集代替相加、用整数加法，消除并行里不满足结合律的归约 | 每步时间是未修改时的 0.98–1.04 倍 |
| 2026 年 12 月 | SamePath | 第一次在 NVIDIA 和 AMD 之间做到 BF16 逐位一致 | 同系列 GPU 上保持 60%–81% 的吞吐，跨厂商最多 55% |

2026 年 10 月 vLLM 那篇博客里的对照很直观：不做一致性的基线，训练和推理之间的 KL 从 0.002 涨到 29.9，奖励掉了回去；一致的运行稳定上升。在一个 NVFP4 的 Nemotron 模型上做 SWE-bench Pro 的 RL，一致的运行分数从 0.56 涨到 0.59，基线从 0.56 掉到 0.22。

### 后来

DeepInfer 的功能列表里已经有“批不变推理”和“确定性采样”两个开关。目标也变了：2025 年是“同一个问题问两次得到同一个答案”，2026 年是“在最快的内核、最复杂的并行方式下，训练和推理逐位一致”。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| MoE 解码要用很宽的专家并行 | DeepSeek-V3 §3.4 | SGLang、vLLM 复现；DeepInfer 解码 64–128 路 | 应验 |
| 专家并行可以跨机器铺开 | DeepSeek-V3（EP320） | 机架级互连出现后，留在一个超节点里 | 被硬件改写 |
| 预填充和解码的宽度应该不同 | DeepSeek 生产版 | 预填充越来越窄（DeepInfer 2–8 路，vLLM 缩到 2 卡） | 应验 |
| 注意力和前馈层也该分开 | MegaScale-Infer、Step-3 | FastAFD 只比调好的宽专家并行快 1.17 倍；另两项研究找不到稳健优势 | 看情况 |
| 推理的不确定来自并发和浮点 | 流行说法 | Thinking Machines：根源是缺少批不变性 | 被修正 |
| 确定性推理必然很慢 | 2025 年的实现（慢 34%–61%） | 2026 年在快速内核上保持 91% 吞吐；Unimatch 约 1.0 倍 | 被超越 |

## 7. 和这本书的关系

本书第 1.1 章说，训练是并行的，生成是串行的。这一章的每一次拆分，都是为了让串行生成的每一段配上最合适的硬件、并行方式和批大小：预填充要算力，解码要带宽，注意力要显存，专家要读权重。拆分换来的是这份自由，付出的是三笔账：传 KV 和激活的**通信**、热门专家和各个池子的**均衡**、以及因为批由别人决定而出现的**数值不一致**。2025–2026 年的论文大多在尝试“拿到自由、少付账”。数值一致这笔账对推理模型尤其重要：强化学习（[第 5.2](./deepseek-r1.md)、[5.3 章](./rlvr-algorithms.md)）要求推理引擎算出的概率和训练框架一致，推理系统的工程选择于是直接影响训练能不能收敛。

::: warning 常见误区
- **“专家并行越宽越好。”** 解码要宽，预填充反而要窄；宽度受互连带宽限制，跨机器时通信代价很高。
- **“DeepSeek 的解码用 320 张卡。”** 那是 V3 技术报告里的最小单元；同期公布的生产部署是 18 台机器、144 路专家并行，2026 年的 DeepInfer 是 64–128 路。
- **“拆得越细越好，AFD 是 PD 分离的下一步。”** 2026 年的对照显示，和调好的宽专家并行相比，AFD 的优势很小或没有；它依赖超节点级的带宽和特定的专家形状。
- **“温度 0 的结果不同，是 GPU 并发的随机性。”** 根源是批组成变化让归约顺序变了；用批不变的内核可以做到逐位可复现。
:::

## 本章结论

预填充与解码分离是第一刀，它让两段可以各选各的并行方式。MoE 模型的解码因此走向很宽的专家并行：DeepSeek-V3 论文里解码单元是 320 张卡，同期的生产部署是 144 路专家并行，配冗余专家和双微批重叠，每台 H800 节点每秒输出约 1.48 万个 token，56.3% 的输入命中硬盘缓存；SGLang 两个月后在 96 张 H100 上复现。机架级互连让专家并行留在一个超节点里，DeepSeek 2026 年的 DeepInfer 预填充只开 2–8 路、解码开 64–128 路。第二刀是注意力与前馈层分离：MegaScale-Infer、Step-3 证明它可行，但 FastAFD 在 NVL72 上只比调好的宽专家并行快 1.17 倍，Hadidi 等的分析找不到稳健优势。第三笔账是数值一致性：批不变性从 2025 年慢 34%–61% 的研究原型，变成 2026 年保持 91% 吞吐、训练和推理逐位一致的引擎功能。

## 检查理解

1. 为什么 MoE 模型的解码要把专家并行铺宽，预填充却要窄？

   <details><summary>参考答案</summary>

   解码一步的 token 很少，分散到几百个专家上，每个专家只分到几个 token，读一遍权重干很少的活，受带宽限制。专家并行越宽，组里所有卡的 token 汇集到同一个专家上，每个专家的批越大；每张卡放的专家越少，每步要读的权重也越少。预填充一步有上万个 token，每个专家的批本来就够大，再铺宽只会增加 all-to-all 的通信和负载不均，所以显存放得下就取最窄。

   </details>

2. FastAFD 把 AFD 的收益写成“批的收益 × 重叠的收益 − 拆分的代价”。分别解释这三项。

   <details><summary>参考答案</summary>

   批的收益：注意力机器不放专家权重，显存全部给 KV，能同时服务更多请求。重叠的收益：通过微批在注意力和专家机器之间轮流传递，计算和通信可以重叠。拆分的代价：一部分 GPU 专门放专家，不再参与注意力；每层的激活要来回传两次。和调好的宽专家并行相比，前两项的空间已经不大，所以 AFD 在 NVL72 上最多只快 1.17 倍。

   </details>

3. 为什么说“分离部署和连续批处理让你的输出依赖别的用户”？2026 年怎样解决这个问题？

   <details><summary>参考答案</summary>

   一个请求在哪一步和哪些请求凑成一批、批有多大，取决于其他用户的到达和长度。内核的归约顺序随批大小和分块方式变化，浮点加法不满足结合律，于是同一个请求在不同的批里算出的结果有细微差别，长生成里会放大成不同的文字。解决办法是让内核批不变：归约顺序与批无关。2025 年的通用实现慢 34%–61%；2026 年 vLLM 让生产用的快速内核本身保持一致，在 DeepSeek-V4-Flash 上保持 91% 的吞吐，Unimatch 用整数加法等方法几乎不损失速度。

   </details>

## 参考资料

- Patel 等，[Splitwise](https://arxiv.org/abs/2311.18677)，ISCA 2024；Zhong 等，[DistServe](https://arxiv.org/abs/2401.09670)，OSDI 2024；Qin 等，[Mooncake](https://arxiv.org/abs/2407.00079)，FAST 2025。
- DeepSeek-AI，[DeepSeek-V3 Technical Report](https://arxiv.org/abs/2412.19437)，2024，§3.4；DeepSeek，[DeepSeek-V3/R1 Inference System Overview](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md)，2025；[DeepEP](https://github.com/deepseek-ai/DeepEP)；[DeepInfer](https://github.com/deepseek-ai/DeepInfer)，2026。
- LMSYS，[Deploying DeepSeek with PD Disaggregation and Large-Scale Expert Parallelism on 96 H100 GPUs](https://lmsys.org/blog/2025-05-05-large-scale-ep/)，2025；[GB200 NVL72 Part II](https://www.lmsys.org/blog/2025-09-25-gb200-part-2/)，2025。
- vLLM，[Driving vLLM WideEP and Large-Scale Serving Toward Maturity on Blackwell (Part I)](https://vllm.ai/blog/2026-02-03-dsr1-gb200-part1)，2026。
- Zuo 等，[Serving Large Language Models on Huawei CloudMatrix384](https://arxiv.org/abs/2506.12708)，2025；[xDeepServe](https://arxiv.org/abs/2508.02520)，2025–2026。
- Zhu 等，[MegaScale-Infer](https://arxiv.org/abs/2504.02263)，2025；StepFun，[Step-3 is Large yet Affordable](https://arxiv.org/abs/2507.19427)，2025。
- [FastAFD](https://arxiv.org/abs/2611.07149)，2026；Hadidi，[Should You Split Decode? Disaggregation Across Future Models and Accelerators](https://arxiv.org/abs/2611.08299)，2026；[AFD 的屋顶线分析](https://arxiv.org/abs/2602.09721)，2026；[OpWeave](https://arxiv.org/abs/2609.14237)，2026。
- Singh 等，[Efficiently Serving Large Multimodal Models Using EPD Disaggregation](https://arxiv.org/abs/2501.05460)，ICML 2025。
- NVIDIA，[Dynamo](https://nvidianews.nvidia.com/news/nvidia-dynamo-open-source-library-accelerates-and-scales-ai-reasoning-models)，2025；Red Hat，[llm-d](https://www.businesswire.com/news/home/20250520692917/en/)，2025。
- He 等，[Defeating Nondeterminism in LLM Inference](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)，2025；LMSYS，[Towards Deterministic Inference in SGLang](https://www.lmsys.org/blog/2025-09-22-sglang-deterministic/)，2025；vLLM，[No More Train-Inference Mismatch](https://vllm.ai/blog/2025-11-10-bitwise-consistent-train-inference)，2025；[Finish RL Training Faster: Bitwise-Consistent, High-Performance, Agent-Driven](https://vllm.ai/blog/2026-10-14-train-inference-consistency)，2026。
- [Unimatch](https://arxiv.org/abs/2611.37869)，2026；[SamePath](https://arxiv.org/abs/2612.11575)，2026；[LLM-42](https://arxiv.org/abs/2601.17768)，2026。

[返回全书总览](./index.md) · 上一章：[5.11 连续批处理与调度](./batching-scheduling.md) · 下一章：[6.1 ReAct](./react.md)
