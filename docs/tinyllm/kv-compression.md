---
title: "第 45 章：KV 缓存压缩：量化、淘汰与跨层共享"
description: "不改 KV 缓存的放法、改它存什么：K、V 用更少的位数存（按 token 还是按通道），每个 query 只看一部分 key（最近窗口、StreamingLLM、H2O），或者让两层共用一份（跨层共享，要从头训练）。在第 12 章的模型上逐项试，看每一种省了多少字节、付出多少损失。"
pageClass: tinyllm-course
---

# 第 45 章：KV 缓存压缩：量化、淘汰与跨层共享

[课程总览](./index.md) · [上一章](./llm-agent-interaction.md) · [下一篇：附录 A](./incidents.md)

::: tip 本章学习目标
能解释为什么 K 和 V 应该用不同的方式分组量化，写出 KIVI 式“K 按通道、V 按 token、攒满一组才量化”的注意力，并在 INT4、INT2 下和按 token 量化比较；能用注意力掩码模拟三种淘汰策略（只留最近、StreamingLLM、H2O），说清预算变小时为什么最近的 token 最要紧；能从头训练一个跨层共享（CLA）的模型，和同样省一半缓存的 GQA 比较，并说明为什么不训练直接共享会坏掉；还能把几种做法叠起来算每个 token 的缓存字节。

**前置：** [第 28 章](./inference-efficiency.md)的 KV cache 与缓存字节数，[第 30 章](./quantization.md)的量化公式和 KV cache 量化，[第 6 章](./self-attention.md)的 GQA，[第 33 章](./kv-memory.md)的分页与前缀缓存。

**实践方式：** [kv-compression.ipynb](/tinyllm/notebooks/kv-compression)（也可以直接运行 <a href="/tinyllm/code/kv-compression.py" download>kv-compression.py</a>），CPU 约 100 秒（大部分是训练 4 个小模型），需要 PyTorch 和 `tokenizers`。论文的论证和在 Qwen2.5-0.5B 上的实验见《思考与行动之间》[第 1.10 章](/thinking-and-acting/kv-compression)。
:::

<TinyLLMMap active="kv-compression" />

## 问题：缓存还是太大

[第 33 章](./kv-memory.md)解决了“怎么放”：分页让浪费只剩最后一块，前缀缓存让开头相同的请求共用块。可每个 token 的 KV 本身有多大，分页管不了。[第 28 章](./inference-efficiency.md)的公式

$$\text{每个 token 的缓存} = 2 \times \text{层数} \times \text{KV 头数} \times \text{每头维度} \times \text{每个数的字节}$$

里，第 6 章的 GQA 动的是“KV 头数”，第 30 章的 KV 量化动的是“每个数的字节”。这一章把这三类部署时的办法逐项试一遍：

- **量化**：每个数的字节更少。第 30 章已经试过按 token 量化到 INT8、INT4，这一章看 K、V 该不该用同一种分组，以及 INT2 还能不能用。
- **淘汰**：只留一部分 token。每个 query 最多看 b 个 key，看挑哪些最好。
- **跨层共享**：层数项变小，两层共用一份 K、V。

::: info 本章代码从哪里来
本章所有代码都在一个文件里：<a href="/tinyllm/code/kv-compression.py" download>kv-compression.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/code/kv-compression.py)）。下面的代码块都是从这个文件里直接截取的片段，所以单独复制一段可能缺少 `import` 或前面定义的变量；想自己运行，请下载完整文件，`python kv-compression.py` 从头跑到尾即可。notebook 版本也由同一个文件生成，可以[在线查看](/tinyllm/notebooks/kv-compression)，或[在 Colab 中直接运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/kv-compression.ipynb)。正文引用的输出来自 torch 2.14.1+cpu、tokenizers 0.23.3。本章只做模拟：报告验证损失和字节数，不报告速度。
:::

## 1. 研究对象：基线模型和两种“缓存减半”的结构

模型是第 12 章的配置（d=128、4 层、4 个头、词表 4096、上下文 64，训练 300 步），和第 30 章只差一处写法：把 `qkv` 拆成 `q` 和 `kv` 两个线性层，再加两个开关，`kv_heads`（GQA）和 `share`（这一层直接用上一层的 K、V，即跨层注意力 CLA）。每层的注意力都经过全局函数 `ATTN(层号, q, k, v)`，量化和淘汰都在这里插入，模型本身不动。

<<< @/public/tinyllm/code/kv-compression.py#model

基线训练 2 个种子；所有比较都报告“压缩后的验证损失减去原模型的”，两个种子取平均。

<<< @/public/tinyllm/code/kv-compression.py#eval

```text
验证集 191 段 × 64 个 token；基线验证损失 种子 0：5.6376  种子 1：5.5646
```

## 2. K 和 V 长得不一样

第 30 章把 K、V 都按“每个 token、每个头一组”量化：一组 32 个数共用一个范围。如果某几个通道（每头 32 维中的某几维）在所有 token 上都特别大，它们就会把同一个 token 里其他通道的量化精度拖下来。先量一下：

<<< @/public/tinyllm/code/kv-compression.py#outliers

```text
第 0 层：K 最大通道 / 中位通道  1.4 倍   V  1.7 倍
第 1 层：K 最大通道 / 中位通道  3.2 倍   V  2.2 倍
第 2 层：K 最大通道 / 中位通道  2.5 倍   V  1.8 倍
第 3 层：K 最大通道 / 中位通道  1.9 倍   V  1.7 倍
```

中间两层的 K 有明显更大的通道，V 平得多。这和 KIVI 论文在 Llama-2 上看到的规律方向一致，只是小模型的离群程度弱得多（Qwen2.5-0.5B 上是 4.2 倍对 2.2 倍，见《思考与行动之间》第 1.10 章）。K 加了 RoPE，但 RoPE 只旋转、不改变每对通道的模长，所以投影产生的大通道对，旋转后仍然大。

## 3. 量化：K 按通道、V 按 token

KIVI 的做法是：**K 按通道**量化（每个通道、每一组 token 算最小值和步长），离群通道只影响它自己；**V 按 token** 量化，因为 V 的误差最终要乘上注意力权重求和，按 token 分组的误差影响更小。K 按通道要先攒够一组 token 才能算范围，所以没攒满的那一组先存全精度（**残差窗口**）：对位置 $t$ 的 query，已经攒满的组读量化后的值，最后那个没攒满的组读原值。论文每组 32 个、残差窗口 128 个；本章上下文只有 64，组和窗口都取 16。为了分清“分组”和“残差窗口”各自的作用，再加一行对照：K 仍按 token 量化，但同样保留残差窗口。两种分组都用第 30 章的非对称量化（最小值 + 步长）。

[![K 的量化组沿通道跨 token，V 的组沿 token 跨通道；已经攒满的组量化，未满的尾部保持原值。](/tinyllm/figures/kivi-groups-window.svg)](/tinyllm/figures/kivi-groups-window.svg)

怎么读这张图：上半图每行是 token、每列是通道，色块表示共用最小值和步长的一组数，不是激活热力图。下半图按本章组大小 16 取一个已见 39 个 token 的前缀：前 32 个量化，尾部 7 个保留原值，未来 token 不参与范围计算。

<<< @/public/tinyllm/code/kv-compression.py#quant

```text
INT8 按 token       验证损失 +0.0000
INT4 按 token       验证损失 +0.0009
INT4 KIVI          验证损失 +0.0003
INT2 按 token       验证损失 +0.0799
INT2 按 token + 残差窗口 验证损失 +0.0187
INT2 KIVI          验证损失 +0.0094
```

[![左：KV 量化后验证损失的增量，INT8 为 0，INT4 两种做法都在 0.001 以内，INT2 按 token 多 0.080，加上残差窗口 0.019，KIVI 0.009；中：每个 query 只能看 32、16、8 个 key 时三种淘汰方法的损失增量，预算 8 时 H2O 最差；右：缓存减半的三种做法，训练出来的 CLA 和 GQA 只多 0.01，不训练直接借用上一层多 0.705](/tinyllm/figures/kv-compress-results.svg)](/tinyllm/figures/kv-compress-results.svg)

**怎么读这张图：** 三个小图的纵轴都是“比原模型多出的验证损失”，越低越好，但刻度不同：左图最高 0.08，右图最高 0.7。

- **INT8、INT4 都几乎无损**，按 token 还是按通道差别在 0.001 以内。这个模型的离群通道不强，INT4 还有足够的余量。
- **INT2 时差别出来了，而且两个设计都有功劳**：按 token 多出 0.080；只加上残差窗口，降到 0.019；再把 K 改成按通道分组（完整的 KIVI），降到 0.009。残差窗口贡献了约 4 倍，分组又贡献了约 2 倍。

残差窗口的作用这么大，和本章的上下文短有关：每个 query 最近的 0～15 个 key 是全精度的，64 个 token 里这占了相当大的比例，最前面的 15 个 query 甚至一个量化的 key 都看不到。上下文长到几千时，窗口占的比例小得多，分组的作用会更突出。分组的作用来自第 2 节的大通道：2 位只有 4 个可用的值，按 token 分组时，同一个 token 里的大通道撑大了范围，小通道的精度就被拖下来；按通道分组时，每个通道有自己的范围。第 1.10 章在 Qwen2.5-0.5B 的回忆任务上（离群通道更强），INT4 就已经看到按 token 与 KIVI 相差 10 倍。

## 4. 淘汰：每个 query 只能看 b 个 key

量化保留了所有 token，只丢精度；淘汰反过来，保留精度、只留一部分 token。在完整的前向里用掩码模拟：位置 $t$ 的 query 最多看 b 个 key，三种挑法：

- **只留最近**：滑动窗口，看最近的 b 个；
- **StreamingLLM**：开头 2 个，加最近的 b−2 个（开头的 token 常常是注意力汇聚，第 1.6 章）；
- **H2O**：最近的 b/2 个，加上“此前被关注得最多”的 b/2 个（按前面各个 query 的完整注意力累计，不含当前 query 自己）。

[![相同缓存预算分别给最近位置、开头加最近位置，以及累计高分加最近位置，名额的分配不同。](/tinyllm/figures/kv-eviction-rules.svg)](/tinyllm/figures/kv-eviction-rules.svg)

怎么读这张图：从左到右是从旧到新的前缀。色块画的是规则示意，高分位置不代表实验中实际测出的索引。预算固定时，保留开头或累计高分就会减少最近窗口的名额；本章用完整前向的每个 query 掩码比较，未模拟不可逆的在线淘汰。

<<< @/public/tinyllm/code/kv-compression.py#evict

```text
每个 query 最多看 32 个 key：最近 +0.010  StreamingLLM +0.011  H2O +0.001
每个 query 最多看 16 个 key：最近 +0.013  StreamingLLM +0.015  H2O +0.024
每个 query 最多看  8 个 key：最近 +0.040  StreamingLLM +0.084  H2O +0.350
```

先说清预算的含义：位置 $t<b$ 的 query 本来就不超预算，所以“最多看 32 个”时平均每个 query 仍能看到 84% 的 key，“最多看 8 个”时平均 38%，只有最后的位置才真的只剩八分之一。

- **预算宽松时 H2O 最好**：最多看 32 个时，H2O 只多 0.001，另两种多 0.01。前面的 query 关注过的 token，后面的 query 多半也用得上。
- **预算一紧就反过来**：最多看 16 个时 H2O 已经比只留最近差（0.024 对 0.013）；只留 8 个时多出 0.350，是只留最近（0.040）的 9 倍。H2O 只把 4 个名额给最近的 token，另外 4 个给了累计分数最高的；累计分数偏向较早的位置（越早的 token 被越多的 query 看过），这些 token 对预测下一个字帮助不大。StreamingLLM 的 2 个开头名额也一样：这个小模型没有长出第 1.6 章那种首位汇聚，验证段又是从一首诗的中间切开的，开头的 token 没有特殊作用。对这个只看 64 个 token、主要靠前几个字预测下一个字的唐诗模型来说，最近的 token 最要紧。

这不说明 H2O 不好，而是说明淘汰的效果取决于“重要的 token 能不能提前判断”。[第 1.10 章](/thinking-and-acting/kv-compression)在长上下文、需要原文的任务上看到了更极端的结果：丢掉一半 token，模型就找不回要回忆的那首诗了。

## 5. 跨层共享：要训练出来

最后一个因子是层数。CLA 让相邻两层共用一份 K、V：第 1、3 层不算自己的 K、V，直接用第 0、2 层的。先试一下“不训练，直接借用”，再从头训练一个 CLA 模型，和同样省一半缓存的 GQA（每层 2 组 K、V）比较：

[![基线四层各存四组 K/V，GQA 每层只存两组，CLA 的两层借用上一层；后两种都把独立缓存组数减半。](/tinyllm/figures/kv-head-layer-sharing.svg)](/tinyllm/figures/kv-head-layer-sharing.svg)

怎么读这张图：小块只数独立存储的 K/V：GQA 减少每层的组数，CLA 减少需要独立保存 K/V 的层数。CLA 箭头朝向提供缓存的上一层，各层仍有自己的 Q。缓存组数一样，并不代表训练方式或模型行为一样。

<<< @/public/tinyllm/code/kv-compression.py#share

```text
基线（每层 4 组 K、V）         参数 1,311,360  每个 token 缓存 1024 个数  验证损失 5.6376
CLA：第 1、3 层共享上一层       参数 1,245,824  每个 token 缓存 512 个数  验证损失 5.6471
GQA：每层 2 组 K、V         参数 1,245,824  每个 token 缓存 512 个数  验证损失 5.6477
不训练，直接借用上一层         每个 token 缓存 512 个数  验证损失比基线 +0.7053（2 个种子平均）
```

- **不训练直接借用，模型坏掉了**：多出 0.705，比本章任何一种量化、淘汰都差得多。每一层的 K、V 是按它自己的投影矩阵学出来的，第 1 层的 query 根本不认识第 0 层的 key。
- **训练出来的 CLA 和 GQA 几乎一样**：都只比基线（种子 0）多约 0.01，远小于本章两个基线种子之间的差距（0.073），可以看作没有可测的差别。两者每个 token 都只缓存 512 个数，也都少了约 6.5 万个参数。

论文里的 CLA（Brandon 等，2024）在 1B、3B 的模型上得到类似的结论：在 MQA 的基础上再把缓存减半，困惑度几乎不变。生产里采用跨层共享的模型（Character.AI、Apple 的端侧模型、Gemma 3n）也都是从训练开始就这样设计的。

## 6. 叠起来算账

三类方法可以叠加：结构上的共享（训练时定下）乘以部署时的量化。按“每个 token、每个头一组”，每组再存一个最小值和一个步长（各 2 字节）算：

<<< @/public/tinyllm/code/kv-compression.py#bytes

```text
本章模型：BF16   2.00 KiB  INT8   1.12 KiB  INT4   0.62 KiB  跨层共享 + INT4   0.31 KiB
Llama 3 8B：BF16 128.00 KiB  INT8  66.00 KiB  INT4  34.00 KiB  跨层共享 + INT4  17.00 KiB
```

按 Llama 3 8B 的形状、假设从头训练成跨层共享的模型，每个 token 从 128 KiB 降到 17 KiB，同样的 KV 显存能放下约 7.5 倍的上下文。本章模型每头只有 32 维，每组的范围开销占比更高，INT4 只省到原来的 31%；每头 128 维的大模型能省到 27%。KIVI 的 K 是每个通道、每 16 个 token 一组，开销更大：INT2 时最小值和步长平摊下来每个数多 2 位，K 实际约占 4 位；残差窗口里的全精度 token 也没算在这张表里。

## 动手实验

1. **分组大小。** 把 `kivi` 的 `group` 从 16 改成 8 和 32，INT2 的损失怎样变化？组越小，范围越准，但每组要多存的最小值和步长也越多，按第 6 节的公式算一下 INT2、组大小 8 时每个数实际占几位。
2. **反过来分组。** 写一个“K 按 token、V 按通道”的版本，和 KIVI 比较。哪一个更差？为什么？
3. **H2O 的名额分配。** 把 H2O 里“最近”的比例从一半改成四分之三，重跑预算 8 和 16。预算紧时多给最近的 token，能不能追上“只留最近”？
4. **CLA 的位置。** 把共享的层从 (1, 3) 改成 (2, 3)（后两层都用第 1 层的 K、V），重新训练。缓存一样大，损失呢？

<!-- real-model:start -->

## 在真实模型里

transformers 里的 KV 缓存压缩是几种可替换的缓存层：`QuantizedCache` 按 KIVI 的思路量化，滑动窗口层只留最近的 token，Gemma 3n 在模型结构里让上面的层直接用下面某一层的 K、V。下表的链接都指向 Hugging Face transformers 的固定版本 `v5.21`，精确到行。读代码时可以先跳过缓存、掩码、并行这些工程细节，只看和本章对应的那几行。

| 本章的零件 | 真实代码 | 对照要点 |
| --- | --- | --- |
| 量化缓存的入口 | [`QuantizedCache`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/cache_utils.py#L2067-L2150) | `backend` 选 `quanto`、`hqq` 或 `fp8`；`nbits`、`axis_key`、`axis_value`、`q_group_size`、`residual_length` 五个参数对应本章的位数、按哪一维分组、每组多大和“最近一段先不量化” |
| 全精度的残差窗口 | [`QuantizedLayer.update`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/cache_utils.py#L779-L820) | 新来的 K、V 先接在全精度的 `self.keys` 后面，攒到 `residual_length`（默认 128）个，再和旧的量化部分一起重新量化；和本章 KIVI“攒满一组再量化”的写法同一个思路。注意文档写明 K、V 默认都按同一个轴分组，“与论文不同”，要复现 KIVI 得自己设 `axis_key`、`axis_value` |
| FP8 缓存 | [`Fp8QuantizedLayer`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/cache_utils.py#L964-L1031) | 整个张量一个缩放因子，量成 `float8_e4m3fn`；不需要残差窗口，所以直接继承 `BaseQuantizedLayer`，生产系统的 KV 量化主流就是 FP8（《思考与行动之间》第 1.10 章） |
| 只留最近的 token | [`DynamicSlidingWindowLayer`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/cache_utils.py#L195-L312) | 缓存的长度到 `sliding_window` 就不再增长，旧的 token 被丢掉，相当于本章淘汰实验里的“只留最近” |
| 跨层共享的层 | [`Gemma3nTextAttention.__init__`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/models/gemma3n/modeling_gemma3n.py#L1163-L1209) | 最后 `num_kv_shared_layers` 层是共享层：`is_kv_shared_layer` 为真时不再有自己的 K、V 投影，记下要借用哪一层（同类型的最后一个非共享层） |
| 借用上一层的 K、V | [`Gemma3nTextAttention.forward`](https://github.com/huggingface/transformers/blob/v5.21/src/transformers/models/gemma3n/modeling_gemma3n.py#L1211-L1270) | 共享层直接从 `shared_kv_states` 取那一层存下的 K、V，也不往缓存里写；和本章 CLA 的 `share=True` 一样，这是训练时就定下的结构，不能拿一个普通模型直接改 |

想在本机看源码，可以先 `pip install transformers`，再用 `python -m inspect transformers.models.llama.modeling_llama:LlamaMLP` 这样的命令打印出任意一个类。

<!-- real-model:end -->

## 本章结论：TinyLLM 的选择 {#tinyllm-choice}

TinyLLM 的推理服务在需要省缓存时，**先用 INT8 量化 KV**（真实 GPU 上用 FP8），几乎没有代价；要到 4 位以下时，**K 按通道、V 按 token**，并保留最近一段全精度。**不用按重要性淘汰 token 作为默认**，只在上下文远超训练长度、又不需要逐字回看时考虑滑动窗口一类的做法。如果从头训练新模型、又要省更多缓存，**在训练时就定下 GQA 或跨层共享**，不在已经训练好的模型上直接改。

为什么：本章 2 个种子上，INT8 无损，INT4 两种分组都在 0.001 以内；INT2 按 token 多出 0.080，加上残差窗口 0.019，KIVI 0.009。淘汰在预算宽松时代价约 0.01，最多看 8 个 key 时 H2O 多出 0.350，代价取决于重要 token 能不能提前判断，换一种负载就要重新量。缓存减半时，训练出来的 CLA 和 GQA 只比基线多约 0.01，不训练直接借用上一层多 0.705。

实验边界：上下文只有 64 个 token，残差窗口的作用被放大了，长上下文上的规律可能不同；淘汰用完整注意力的分数来挑（H2O 的累计分数），真实系统在解码时逐步决定，而且被淘汰的 token 就永远没了；量化是假量化，不报告速度，也没有算反量化的开销；CLA、GQA 只训练了 1 个种子，差别远小于种子之间的差距；模型的离群通道比大模型弱得多，INT4 的差别在这里看不出来。

::: warning 常见误区
- **K、V 用同一种分组就行。** K 有更大的通道，按 token 分组时它们会把同一个 token 里其他通道的精度拖下来；本章 INT2、同样保留残差窗口时，K 按通道比按 token 好约 2 倍。
- **KV 量化到 2 位是无损的。** 本章按 token 的 INT2 多出 0.080，比把缓存减半的 CLA 还差得多；即使是 KIVI，INT2 也比 INT4 差一个数量级。
- **H2O 一定比只留最近的好。** 预算宽松时是；预算紧时，它分给累计分数的名额偏向较早、帮助不大的 token，本章最多看 8 个时比只留最近差 9 倍。
- **相邻层的 K、V 差不多，可以直接共用。** 不训练直接借用，本章多出 0.705；跨层共享必须从训练开始。
:::

## 检查理解

1. 为什么 KIVI 要等一组 16 个 token 攒满了才量化 K？如果直接用整组（包括还没出现的 token）的最小值和最大值，会有什么问题？

   <details><summary>参考答案</summary>

   K 按通道量化时，范围由一组 token 在这个通道上的最小值和最大值决定，必须先有这些 token。真实的解码是一个一个 token 生成的，组没攒满时还不知道后面的值。如果在模拟时直接用整组的范围，位置 $t$ 的 query 读到的 key 就带上了“未来 token”的信息（它们决定了量化的步长），这在真实推理里不可能发生。所以本章对每个 query 只让已经攒满的组读量化值，最后那组读原值，和 transformers 的 `residual_length` 是同一个思路。

   </details>

2. 本章 INT4 时按 token 和 KIVI 差不多，INT2 时（都保留残差窗口）K 按通道比按 token 好约 2 倍。为什么位数越少，分组方式越重要？

   <details><summary>参考答案</summary>

   量化的误差约为“组内的范围 ÷ 可用的值的个数”。INT4 有 16 个值，即使一组里有一个大通道把范围撑大了，步长仍然够细，其他通道的误差不大；INT2 只有 4 个值，范围被大通道撑大以后，其他通道的值只能落进很少几个格子，误差大得多。按通道分组让每个通道有自己的范围，大通道不再拖累别的通道。

   </details>

3. 预算只剩 8 个 key 时，H2O 为什么比只留最近差这么多？

   <details><summary>参考答案</summary>

   H2O 把一半名额（4 个）给最近的 token，另一半给累计注意力最高的 token。累计注意力是“此前各个 query 分给它的注意力之和”，越早的 token 被越多的 query 看过，分数越容易高，所以这 4 个名额偏向较早的位置。对这个主要靠前几个字预测下一个字的模型来说，最近的 4 个 token 不够用，较早的 token 又帮不上多少忙。只留最近时，8 个名额全给了最近的 token。

   </details>

4. CLA 和 GQA 都把缓存减半，为什么生产里两者常常叠加使用，而不是二选一？

   <details><summary>参考答案</summary>

   两者减的是公式里不同的因子：GQA 减少每层的 KV 头数，CLA 减少需要存 K、V 的层数，所以可以相乘。CLA 的论文就是在 MQA（KV 头数为 1）的基础上再把缓存减半。本章两者单独使用时损失都只多约 0.01；叠加以后每个 token 只剩四分之一的缓存，代价要重新量。部署时再叠加 INT8 或 FP8 量化，又能减一半。

   </details>

## 参考资料

- [KIVI: A Tuning-Free Asymmetric 2bit Quantization for KV Cache，Liu 等，ICML 2024](https://arxiv.org/abs/2402.02750)
- [H2O: Heavy-Hitter Oracle for Efficient Generative Inference of Large Language Models，Zhang 等，NeurIPS 2023](https://arxiv.org/abs/2306.14048) · [StreamingLLM：Efficient Streaming Language Models with Attention Sinks，Xiao 等，ICLR 2024](https://arxiv.org/abs/2309.17453)
- [Reducing Transformer Key-Value Cache Size with Cross-Layer Attention（CLA），Brandon 等，NeurIPS 2024](https://arxiv.org/abs/2405.12981)
- 《思考与行动之间》[第 1.10 章：推理时的 KV 缓存压缩](/thinking-and-acting/kv-compression)（论文的论证、SnapKV 与多轮对话、在 Qwen2.5-0.5B 上的实验）、[第 1.11 章：以 KV 缓存为中心的推理系统](/thinking-and-acting/kv-serving)

到这里，TinyLLM 课程的 45 章全部结束。接着可以读[附录 A：真实大模型事故簿](./incidents.md)，回到[课程总览](./index.md)，或者去《思考与行动之间》读这些技术背后的论文。
