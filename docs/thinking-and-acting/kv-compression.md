---
title: "第 1.10 章：推理时的 KV 缓存压缩——量化、淘汰与跨层共享"
description: "不改模型结构、在部署时直接压缩 KV 缓存的三类做法：量化（KIVI、KVQuant）、按重要性淘汰 token（H2O、SnapKV、PyramidKV）、跨层共享（CLA、YOCO、MiniCache）。把它们当成三种不同的前提来读，并在 Qwen2.5-0.5B 上真的压缩缓存，看“回忆上下文里的一首诗”什么时候还做得到、什么时候和没见过一样。"
pageClass: tinyllm-course
---

# 第 1.10 章：推理时的 KV 缓存压缩——量化、淘汰与跨层共享

[全书总览](./index.md) · 上一章：[1.9 混合架构](./hybrid-attention.md) · 下一章：[1.11 以 KV 缓存为中心的推理系统](./kv-serving.md)

::: tip 本章学习目标
读完后，你能说出三类推理时 KV 压缩各自依赖的前提：量化假设“每个 token 都要，只是精度有富余”，淘汰假设“注意力是稀疏的、重要性可以预先判断”，跨层共享假设“相邻层的 KV 差不多”；能解释 KIVI 为什么把 K 按通道、V 按 token 量化；能说清 SnapKV 一类“按问题挑 token”的方法为什么在多轮对话里会失效；还能说出 2025–2026 年生产系统实际采用的是哪几种。

**前置：** 读过[第 1.0 章 §8](./attention-math.md)（KV 缓存的大小与解码为什么慢）和[第 1.4 章](./mqa-gqa-mla.md)（训练时就定下的缓存结构）。量化的基本做法见 [TinyLLM 第 30 章](/tinyllm/quantization)。

**实践方式：** 对照 [KIVI](https://arxiv.org/abs/2402.02750)、[H2O](https://arxiv.org/abs/2306.14048)、[SnapKV](https://arxiv.org/abs/2404.14469)、[SCBench](https://arxiv.org/abs/2412.10319)、[CLA](https://arxiv.org/abs/2405.12981) 阅读。配套代码 <a href="/thinking-and-acting/code/kv-compression.py" download>kv-compression.py</a> 需要 `torch safetensors tokenizers huggingface_hub`，会下载 Qwen2.5-0.5B（约 1GB；国内可以从 ModelScope 下载 `model.safetensors` 和 `tokenizer.json`，用环境变量 `QWEN_DIR` 指向所在目录），4 核 CPU 全部算完约 6 分钟，结果有缓存、可以分几次跑。
:::

<ThinkingActingMap :active="0" label="本章：1.10 推理时的 KV 压缩" />

第 1.4 章讲的 GQA、MLA，是训练之前就决定好的缓存结构。可是大多数时候，我们拿到的是一个已经训练好的模型，只能在部署时想办法。第 1.0 章 §8 那张图把 KV 缓存写成几个因子的乘积，部署时能动的有三个：**字节数**（量化）、**序列长度**（只留一部分 token）、**层数**（让几层共用一份）。

2023 到 2024 年，这三个方向各出了一批论文，标题里的数字一个比一个漂亮：2 位量化无损，只留 20% 的 token 无损，缓存再省一半无损。这一章把它们当成三种不同的**前提**来读：每一类方法都押了一个关于注意力的假设，而“无损”只在这个假设成立的场景里成立。

## 0. 三分钟补齐：本章的实验

用 Qwen2.5-0.5B（24 层，14 个 query 头、2 个 KV 头，2024 年的 GQA 模型）读一段约 480 个 token 的上下文：10 首验证集里的唐诗，末尾是第 4 首诗的第一句，相当于用户的第一个问题。预填充到这里结束，然后**压缩缓存**。之后做两件事：

- **第一次提起**：续写第 4 首诗的其余部分。上下文里有原文，照着缓存抄就行。
- **第二次提起**：给出第 9 首诗的第一句，续写其余部分。压缩缓存的时候，还不知道会问这一首。

只在续写的部分算损失。完整缓存下，模型几乎是逐字照抄；如果那首诗不在上下文里，模型只能自己猜：

::: info 本章代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/kv-compression.py" download>kv-compression.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/kv-compression.py)）。前向照 Qwen2 的结构自己写（与 transformers 的结果核对过，最大差 2e-4），这样可以在“预填充之后、续写之前”改动缓存。输出来自 torch 2.14.1+cpu。
:::

<<< @/public/thinking-and-acting/code/kv-compression.py#model

<<< @/public/thinking-and-acting/code/kv-compression.py#data

```text
6 个样本，上下文平均 476 个 token
完整缓存：第一次提起 0.034，第二次提起 0.008；上下文里没有这首诗时 4.107
```

0.034 对 4.107：这个任务完全靠缓存里的原文。下面每一种压缩，都看它把这两个数推向哪一边。

我们一开始用的是第 1.6 章的 Pythia-160M，很快发现它不适合：它中间几层的注意力分数大到上万（第 1.6 章的巨大激活），连 INT8 量化 K 都会让结果明显变差，这是那个模型的特殊问题，不代表今天的模型。换成 Qwen2.5-0.5B 以后，量化的表现和论文报告的规律一致。

## 1. 量化：每个 token 都要，只是精度有富余

### 论证

KIVI（Liu 等，ICML 2024）的贡献不在“量化 KV”本身，而在于先量了 KV 的分布（§3）。它在 Llama-2-13B 上发现：**K 有少数几个通道特别大，V 没有明显的离群通道**。由此得出一个看起来反直觉的做法：

- **K 按通道量化**：每个通道单独定范围。离群值只影响它所在的那个通道，不会把同一个 token 里其他通道的精度拖下来。
- **V 按 token 量化**：V 的误差最终要乘上注意力权重求和，按 token 量化的误差对输出的影响小得多（论文表 2：约小 15 倍）。

再加两个细节：K 按通道需要攒够一组 token（论文取 32 个）才能算范围，最近的 token 先用全精度存着（残差窗口，论文取 128）；量化用非对称的最小值—步长。结果是 2 位量化，在 LongBench 上平均 44.27，全精度 44.52。

KVQuant（Hooper 等，NeurIPS 2024）走得更远：在旋转位置编码**之前**量化 K（旋转会把成对的通道混在一起，破坏离群通道的结构），每层用非均匀的数值格式，再把约 1% 的离群值单独存成全精度。它在 RULER 上和 KIVI 正面比较：3 位的 KVQuant 53.65，KIVI-2 39.78，全精度 56.40。论文的批评是，KIVI 擅长保住上下文的“尾巴”，对需要用到整个上下文的任务帮助有限。

### 在 Qwen2.5-0.5B 上

先看 K、V 的分布：

<<< @/public/thinking-and-acting/code/kv-compression.py#quant

```text
K 每个头里最大通道的均方根是中位通道的 4.2 倍，V 只有 2.2 倍（各层中位数）
INT8，K、V 都按 token      第一次提起 0.029  第二次提起 0.009
INT4，K、V 都按 token      第一次提起 0.549  第二次提起 0.514
INT4，KIVI（K 按通道）       第一次提起 0.054  第二次提起 0.009
INT2，K、V 都按 token      第一次提起 7.044  第二次提起 6.523
INT2，KIVI（K 按通道）       第一次提起 0.884  第二次提起 0.638
INT2，KIVI，最近 32 个不量化   第一次提起 0.919  第二次提起 0.559
```

![左：KV 量化对回忆的影响，INT8 无损，INT4 按 token 0.55、KIVI 0.05，INT2 按 token 7.04、比没见过这首诗还差，KIVI 0.88；右：只留一部分 token 时三种淘汰方法的损失，第一次提起的那首诗在留下 50% 时就已经接近没见过](/thinking-and-acting/figures/kv-compression-results.svg)

**怎么读这张图：** 左图纵轴是对数坐标，黑色虚线是完整缓存，红色点线是“上下文里根本没有这首诗”。高过红线，说明量化后的缓存不只是没用，还在误导模型。

和 KIVI 报告的规律一致：

- **INT8 无损。** 8 位也是今天生产系统最常用的 KV 量化（生产里用的是 FP8，见下文）。
- **INT4 时，量化方向决定成败。** 按 token 量化损失 0.549，把 K 改成按通道，降到 0.054，差 10 倍。Qwen2 的 K 投影带偏置，离群通道更明显（4.2 倍对 V 的 2.2 倍）。
- **INT2 按 token 是灾难**（7.04，比完全没见过还差），KIVI 把它拉回 0.88：还能大致照抄，但已经明显不如 INT4。

最后一行的残差窗口在这里没帮上忙：我们要回忆的诗在上下文前部，不在最近 32 个 token 里。KIVI 论文说残差窗口对数学推理这类生成任务“至关重要”（GSM8K 上，带残差窗口的 2 位 KIVI 是 12.74，全精度 13.50，去掉窗口掉到 5.76），那是因为推理时最近生成的内容最常被回看；它保护的是尾巴，不是全文，这正是 KVQuant 的那句批评。

### 后来

**生产系统选了浮点，而不是整数。** vLLM、SGLang、TensorRT-LLM 的 KV 量化主流都是 FP8（按张量或按头一个缩放系数），需要手动打开，NVIDIA 在 2025 年底给 Blackwell 加了 NVFP4 的 KV 缓存。DeepSeek 从 V3.2 起把 MLA 潜在向量里不带位置的 512 维存成 FP8，带 RoPE 的 64 维保留 BF16“以保证精度”，V4 沿用同样的思路（维度划分有所调整），这和 KVQuant“位置编码会破坏量化”的论证是同一个方向。KIVI 式的 2 位整数没有进入主流推理引擎。

**2 位在长推理上不够。** PM-KVQ（ICLR 2026）报告，DeepSeek-R1-Distill-Llama-70B 在 AIME 2024 上全精度 69.14%，用 KIVI 把缓存量化到 2 位后降到 51.88%：几千 token 的思维链会把每一步的量化误差累积下来。

## 2. 淘汰：注意力是稀疏的，重要的 token 可以预先判断

### 论证

淘汰类方法的前提是一组观察：注意力非常稀疏，大部分权重集中在少数 token 上。分歧在于“怎样提前知道哪些 token 重要”：

| 方法 | 怎样挑 | 依赖的前提 |
| --- | --- | --- |
| StreamingLLM（2023） | 开头几个 + 最近的窗口 | 汇聚 + 局部性（第 1.6 章） |
| H2O（NeurIPS 2023） | 预填充时累计被关注得最多的“重要 token”，加最近的窗口 | 累计注意力呈幂律分布；过去重要，将来也重要 |
| SnapKV（NeurIPS 2024） | 用提示词最后一段（“观察窗”，通常就是用户的问题）对前文的注意力投票，再池化 | 生成时关注的位置，在生成之前就能从问题看出来 |
| PyramidKV（2024） | 同 SnapKV，但浅层多留、深层少留 | 注意力随深度从分散走向集中 |

论文的成绩都很漂亮：H2O 说留 20% 的缓存几乎无损，SnapKV 在 LongBench 上只留 1024 个 token 就接近全量，PyramidKV 说 12% 的缓存就够。

### 在 Qwen2.5-0.5B 上

三种方法的实现都按 KV 组来挑（GQA 下一组 KV 被 7 个 query 头共用，只能整组留或整组丢）：

<<< @/public/thinking-and-acting/code/kv-compression.py#evict

```text
留  50% 的 token  StreamingLLM  第一次提起 3.961  第二次提起 0.016
留  50% 的 token  H2O           第一次提起 3.354  第二次提起 0.015
留  50% 的 token  SnapKV        第一次提起 2.635  第二次提起 2.143
留  25% 的 token  StreamingLLM  第一次提起 3.931  第二次提起 0.015
留  25% 的 token  H2O           第一次提起 3.749  第二次提起 4.099
留  25% 的 token  SnapKV        第一次提起 3.347  第二次提起 3.984
留  10% 的 token  StreamingLLM  第一次提起 3.960  第二次提起 4.143
留  10% 的 token  H2O           第一次提起 3.925  第二次提起 4.151
留  10% 的 token  SnapKV        第一次提起 3.546  第二次提起 4.141
```

结果和论文的“无损”差得很远：**只丢掉一半的 token，第一次提起的那首诗就基本找不回来了**（最好的 SnapKV 2.635，没见过是 4.107）。第二次提起的那首诗在上下文末尾附近，StreamingLLM 和 H2O 的“最近窗口”恰好留住了它；SnapKV 把预算都花在第一个问题上，反而把它丢了。

SnapKV 明明看到了问题（第 4 首诗的第一句），为什么还是找不回？看它留下了什么：

<<< @/public/thinking-and-acting/code/kv-compression.py#evict-why

```text
留 50%：StreamingLLM  第 4 首的第一句留下  0.0%，其余部分留下  0.0%
留 50%：H2O           第 4 首的第一句留下 60.1%，其余部分留下 25.9%
留 50%：SnapKV        第 4 首的第一句留下 74.5%，其余部分留下 21.7%
```

问题“床前明月光”在上下文里匹配到的是那首诗的**第一句**；可是续写要照抄的是**后面几句**，问题本身并不关注它们。SnapKV 的观察窗投票选中了第一句（74.5%），后面的部分只留下五分之一。论文自己也意识到这个风险：池化就是为了让被选中的位置带上左右邻居，免得模型“只取回电话号码的国家代码，然后编出其余部分”（§4.3）。但池化的核只有 7 个 token 宽，一首诗的后几句有二三十个 token。**问题关注的位置，不等于回答需要的位置。**

这个实验的边界：上下文只有约 480 个 token，任务是逐字照抄，对淘汰最不友好；论文的 LongBench 多是问答和摘要，答案往往只依赖原文的一小段。所以我们的结果不说明这些方法在它们的评测上不成立，只说明它们的前提（重要的 token 少、而且能提前判断）在“需要原文”的任务上会失效。

### 后来：多轮对话推翻了“提前判断”

SCBench（Li 等，Microsoft，ICLR 2025）专门检验这一点。真实部署里，KV 缓存会被多轮对话、多个请求反复使用（第 1.11 章的前缀缓存）；压缩的时候，后面的问题还没来。它在 8 个模型上测了 13 种长上下文方法，结论很直接：

> 少于 O(n) 显存的方法在多轮场景里吃亏……重要的 KV 在一轮之内是稳定的，但在不同的问题之间变化很大。（笔者译）

Llama-3.1-8B 的多轮平均分：全量 48.7；只留 1/32 时，StreamingLLM 15.5，SnapKV 20.9，PyramidKV 21.0；KIVI（1/8 的预算，不是等预算的比较）32.0。这正好对应我们的“第二次提起”：一轮之内 SnapKV 的前提成立，跨轮就不成立了。

另外几项后续工作补全了这个图景：Yuan 等（EMNLP 2024 Findings）发现 H2O 在 7 位密钥检索上 100% 是个假象（前几位在淘汰之前就生成了），换成 64 位密钥就降到 35%，而 KIVI-2 位还有 91%；Gao 等（MLSys 2025）发现，放进带分页注意力的真实推理引擎里，淘汰类方法的加速大多消失，而且输出平均变长 1.55 到 1.76 倍。KVzip（NeurIPS 2025）换了一个思路：不看问题，而是让模型“复述上下文”，按复述时每个 KV 被用到的程度打分，挑出与问题无关的重要 token，代价是额外的计算量约为一次标准预填充的两倍。

## 3. 跨层共享：相邻层的 KV 差不多

### 论证

CLA（Brandon 等，NeurIPS 2024）让相邻两层共用一份 K、V：第 2 层不再算自己的 K、V，直接用第 1 层的。在从头训练的 1B 和 3B 模型上，它在 MQA 的基础上再把缓存减半，困惑度几乎不变；相同缓存大小下，比单纯减少 KV 头好 0.2 到 0.5。YOCO（Sun 等，NeurIPS 2024）更彻底：前一半层用滑动窗口之类的固定大小缓存，后一半层全部读同一份全局 KV，于是预填充时可以在中间“提前退出”，1M 上下文的预填充快了 71.8 倍。

这些都是**训练出来的**。“不训练直接用”的代表是 MiniCache：它观察到中后部相邻层的 KV 方向很相似，把两层的 KV 按方向插值合并，再单独存各自的长度。

### 在 Qwen2.5-0.5B 上：不训练就共享

最粗暴的试法：让一部分层直接借用上一层的缓存。

<<< @/public/thinking-and-acting/code/kv-compression.py#share

```text
后一半的奇数层借用上一层             第一次提起 0.977  第二次提起 0.657（缓存省 25%）
所有奇数层借用上一层               第一次提起 7.397  第二次提起 7.510（缓存省 50%）
```

只在后一半层这么做，损失从 0.034 涨到 0.977，回忆已经明显受损；所有奇数层都借，模型就彻底坏了（7.4，比没见过还差）。相邻层的 KV 并不“差不多”到可以直接互换，模型必须在训练时就学会和别的层共用。MiniCache 也只在中后部合并，而且保留了每层自己的长度信息；它报告的 5 倍压缩里还叠加了 4 位量化，单靠合并只有约 1.25 倍。

### 后来：跨层共享进了生产，但都是训练出来的

- **Character.AI（2024）**：多查询注意力 + 大部分层用 1024 的局部窗口 + 相邻层共用 KV，缓存缩小 20 倍以上。
- **Apple 端侧模型（2025）**：约 30 亿参数的模型按 5:3 分成两段，后一段的所有层直接用前一段最后一层的 KV，缓存少 37.5%。
- **Gemma 3n（2025）**：中间层的 KV 直接给上面所有层用，预填充比 Gemma 3 4B 快约 2 倍。

后两个例子和 YOCO 一样：上面的层只读下面生成的 KV，预填充时上面的层可以跳过提示词，所以首 token 时间也一起变快了。Character.AI 是相邻层两两共用，每一层仍要处理提示词，省的只是缓存。

## 4. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| K 有离群通道、应按通道量化；V 应按 token | KIVI §3 | KVQuant 进一步在旋转前量化；本章在 Qwen2.5 上 INT4 差 10 倍 | 应验 |
| 2 位 KV 几乎无损 | KIVI 表 3、表 4 | 长推理（AIME）上明显掉分；需要全文的任务（RULER）掉得多 | 限于短输出、尾部任务 |
| KV 量化值得做 | KIVI、KVQuant | 生产系统普遍用 FP8，Blackwell 上 FP4；DeepSeek 存 FP8、保护 RoPE 维度 | 应验，以浮点格式 |
| 注意力稀疏，留 20% 无损 | H2O §5 | 64 位密钥降到 35%；真实引擎里加速消失、输出变长 | 被大幅修正 |
| 生成前就能看出哪些 token 重要 | SnapKV §3 | 一轮之内成立；多轮、多请求不成立（SCBench）；问题关注的位置不等于回答需要的位置（本章） | 部分成立 |
| 相邻层的 KV 可以共享 | CLA、YOCO、MiniCache | 训练出来的共享进了 Character.AI、Apple、Gemma 3n；不训练直接共享在本章明显受损 | 训练时成立 |

一句话总结三类方法的命运：**量化保留了所有 token，只丢精度，所以最稳，进了生产；跨层共享改了结构，要训练，进了一部分生产模型；淘汰在单轮评测里最漂亮，在多轮和真实引擎里最脆弱，主要停留在研究和工具库里。**

## 5. 和这本书的关系

Agent 的会话是本章实验里“第二次提起”的放大版：同一份上下文（系统提示、工具说明、前几轮的工具输出）会被反复使用几十次，每一轮问的东西都不一样，而且常常要逐字引用前面的内容（文件路径、订单号、报错行）。对 Agent 来说，**依赖“提前知道问题”的淘汰几乎不可用**，量化和结构上的压缩（GQA、MLA、混合架构）才是可靠的省法。

更大的省钱空间在系统层面：既然同一段前缀会被反复使用，那就算一次、存起来、反复读，这是下一章的内容。

::: warning 常见误区
- **“KV 量化到 2 位是无损的。”** 只在短输出、主要依赖上下文尾部的任务上近似成立；需要全文的检索、几千 token 的推理链上会明显掉分。
- **“K、V 用同一种量化方式就行。”** K 有离群通道，按 token 量化会把整个 token 的精度拖下来；本章 INT4 按 token 比按通道差 10 倍。
- **“SnapKV 看到了问题，就能留下回答需要的 token。”** 问题关注的是匹配的位置，回答需要的常常是它后面的内容；跨轮的问题它更是看不到。
- **“只留 20% 的 token 就够了。”** 这依赖“重要 token 少且可预知”；需要逐字引用或多轮使用的场景里，被丢掉的就是丢了。
- **“相邻层的 KV 很像，直接共用就行。”** 不训练直接共用，本章只在后一半层做就明显受损；生产里的跨层共享都是训练出来的。
:::

## 本章结论

推理时的 KV 压缩有三条路，各押一个前提。量化假设每个 token 都要、只是精度有富余：KIVI 发现 K 有离群通道，按通道量化 K、按 token 量化 V，在 Qwen2.5-0.5B 上让 INT4 几乎无损（0.054 对按 token 的 0.549），INT2 从灾难（7.04）拉回可用（0.88）。生产系统采用了这条路，但用的是 FP8、FP4 这类浮点格式。

淘汰假设注意力稀疏、重要的 token 可以提前判断。在需要回忆原文的任务上，只丢一半 token 就几乎找不回来；SnapKV 留下了问题匹配到的第一句（74.5%），却丢了回答要抄的后几句（只留 21.7%）。SCBench 在 8 个模型上证实，这类方法在一轮之内成立、跨轮失效。

跨层共享假设相邻层的 KV 相似。不训练直接共用会明显受损；训练出来的共享（CLA、YOCO）进了 Character.AI、Apple、Gemma 3n 的模型。对反复使用同一段上下文的 Agent 来说，量化和结构上的压缩可靠，依赖提前知道问题的淘汰不可靠。

## 检查理解

1. KIVI 为什么把 K 按通道量化、V 按 token 量化？本章的哪组数字支持这一点？

   <details><summary>参考答案</summary>

   K 有少数几个特别大的离群通道，按 token 量化时，一个 token 的量化范围被离群通道撑大，其余通道的精度被拖下来；按通道量化把离群值的影响限制在它自己的通道里。V 没有明显的离群通道，而且 V 的误差要乘上稀疏的注意力权重求和，按 token 量化对输出的影响更小。本章 Qwen2.5-0.5B 的 K 最大通道是中位通道的 4.2 倍，V 只有 2.2 倍；INT4 时按 token 量化损失 0.549，K 改为按通道后 0.054。

   </details>

2. 本章中 SnapKV 看到了“第 4 首诗的第一句”这个问题，为什么还是续写不出那首诗？

   <details><summary>参考答案</summary>

   SnapKV 用问题对上下文的注意力来投票。问题“某句诗”在上下文里匹配到的是那首诗的第一句，所以第一句被留下了 74.5%；可续写要照抄的是后面几句，问题本身并不关注它们，只留下了 21.7%。池化只把选中位置的左右几个 token 带上，覆盖不了一首诗的后几句。问题关注的位置，不等于回答需要的位置。

   </details>

3. SCBench 的结论“重要的 KV 在一轮之内稳定、在不同问题之间变化很大”，对 Agent 部署意味着什么？

   <details><summary>参考答案</summary>

   Agent 会把同一段上下文（系统提示、工具说明、前几轮输出）在几十轮里反复使用，每一轮的问题都不同。按当前问题挑 token 的淘汰方法，压缩时只能看到当时的问题，后面的轮次需要的 token 很可能已经被丢掉，而且丢了就找不回来。所以 Agent 场景应优先用保留全部 token 的量化，或训练时就定下的结构压缩（GQA、MLA、混合架构），再配合前缀缓存。

   </details>

4. 为什么跨层共享在生产里都是训练出来的，而不是在已有模型上直接用？

   <details><summary>参考答案</summary>

   已训练的模型里，每一层的 K、V 是按自己的投影矩阵学出来的，相邻层并不能直接互换。本章让后一半的奇数层借用上一层的缓存，回忆损失就从 0.034 涨到 0.977；所有奇数层都借，模型彻底失效。CLA、YOCO、Character.AI、Apple、Gemma 3n 都是从训练开始就让层共用 KV，模型学会了在共享的 KV 上工作。

   </details>

5. 生产系统为什么普遍选 FP8 而不是 KIVI 式的 2 位整数？

   <details><summary>参考答案</summary>

   FP8 自带指数，动态范围大，对离群值不敏感，用一个按张量或按头的缩放系数就够，误差小到可以默认开启，硬件也原生支持；2 位整数需要分组、按通道、残差窗口等一系列处理，内核复杂，而且在长推理和需要全文的任务上会掉分。用一半显存换几乎无损，比用八分之一显存换有风险的精度更适合作为默认。

   </details>

## 参考资料

- Liu 等，[KIVI: A Tuning-Free Asymmetric 2bit Quantization for KV Cache](https://arxiv.org/abs/2402.02750)，ICML 2024。重点：§3、表 2–4。
- Hooper 等，[KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization](https://arxiv.org/abs/2401.18079)，NeurIPS 2024。重点：§3、表 1、表 4（“1000 万上下文”是显存估算，不是精度结果）。
- Zhang 等，[H2O: Heavy-Hitter Oracle for Efficient Generative Inference of Large Language Models](https://arxiv.org/abs/2306.14048)，NeurIPS 2023。
- Li 等，[SnapKV: LLM Knows What You are Looking for Before Generation](https://arxiv.org/abs/2404.14469)，NeurIPS 2024；Cai 等，[PyramidKV](https://arxiv.org/abs/2406.02069)，2024。
- Li 等，[SCBench: A KV Cache-Centric Analysis of Long-Context Methods](https://arxiv.org/abs/2412.10319)，ICLR 2025。
- Kim 等，[KVzip: Query-Agnostic KV Cache Compression with Context Reconstruction](https://arxiv.org/abs/2505.23416)，NeurIPS 2025。
- Yuan 等，[KV Cache Compression, But What Must We Give in Return?](https://arxiv.org/abs/2407.01527)，EMNLP 2024 Findings；Gao 等，[Rethinking Key-Value Cache Compression Techniques for Large Language Model Serving](https://arxiv.org/abs/2503.24000)，MLSys 2025。
- Brandon 等，[Reducing Transformer Key-Value Cache Size with Cross-Layer Attention](https://arxiv.org/abs/2405.12981)，NeurIPS 2024；Sun 等，[You Only Cache Once](https://arxiv.org/abs/2405.05254)，NeurIPS 2024；Liu 等，[MiniCache](https://arxiv.org/abs/2405.14366)，NeurIPS 2024。
- [PM-KVQ](https://arxiv.org/abs/2505.18610)，ICLR 2026——2 位 KV 在长推理上的问题。
- Apple，[Apple Intelligence Foundation Language Models Tech Report 2025](https://arxiv.org/abs/2507.13575)；Character.AI，[Optimizing AI Inference at Character.AI](https://research.character.ai/optimizing-inference/)，2024。
- 本章代码：<a href="/thinking-and-acting/code/kv-compression.py" download>kv-compression.py</a>；数据 `scripts/data/thinking-acting/kv-compression.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only kvc`。

[返回全书总览](./index.md) · 上一章：[1.9 混合架构](./hybrid-attention.md) · 下一章：[1.11 以 KV 缓存为中心的推理系统](./kv-serving.md)
