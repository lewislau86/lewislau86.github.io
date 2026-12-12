---
title: "第 1.4 章：KV 缓存瘦身——MQA、GQA 与 MLA"
description: "把 MQA、GQA、MLA 三篇工作当成一条论证链来读：解码为什么受显存带宽限制，“共用 K、V”和“压缩 K、V”各自证明了什么、没证明什么；在唐诗模型上做参数对齐的对照、复现 GQA 的转换配方并补上它没做的“从头训练”对照，验证 MLA 的矩阵吸收，再用真实模型的配置算一笔解码账。"
pageClass: tinyllm-course
---

# 第 1.4 章：KV 缓存瘦身——MQA、GQA 与 MLA

[全书总览](./index.md) · 上一章：[1.3 FlashAttention 2–4](./flashattention-2-4.md) · 下一章：[1.5 位置编码与长上下文](./rope-yarn.md)

::: tip 本章学习目标
读完后，你能用 MQA 论文的那个比值解释逐 token 解码为什么受显存带宽限制；能说出 MQA、GQA、MLA 各自用什么办法缩小 KV 缓存（共用、分组共用、低秩压缩），以及各自的证据边界；能说明 MLA 的“矩阵吸收”为什么成立、RoPE 为什么会破坏它、解耦 RoPE 怎样补救；还能用“每读 1 字节做多少运算”这把尺子比较 GQA 和 MLA 在今天 GPU 上的取舍。

**前置：** 读过[第 1.2 章 §7](./flashattention.md)（解码时注意力回到受显存带宽限制）。KV 缓存是什么、为什么能省掉重复计算，见 [TinyLLM 第 28 章](/tinyllm/inference-efficiency)；GQA 的实现见 [TinyLLM 第 6 章](/tinyllm/self-attention)。

**实践方式：** 对照 [MQA](https://arxiv.org/abs/1911.02150)（Shazeer 2019）、[GQA](https://arxiv.org/abs/2305.13245)（Ainslie 等 2023）、[DeepSeek-V2](https://arxiv.org/abs/2405.04434) §2.1 与附录 D 阅读。实验代码 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a> 需要 `torch`，`python attention-lab.py --part kv` 在 4 核 CPU 上约 25 分钟（5 种注意力 × 3 个种子，外加转换实验；中断后重跑会接着算）。
:::

<ThinkingActingMap :active="0" label="本章：1.4 MQA、GQA 与 MLA" />

第 1.2 章结尾留了一个反例：FlashAttention 解决了训练时的搬运问题，但逐 token 解码时，查询只有一个，每生成一个 token 都要把整个 KV 缓存从显存读一遍。这时注意力重新变成纯粹的搬运问题，而且搬的东西随上下文线性增长。

这一章读三篇回答这个问题的工作。它们的思路一脉相承：既然每一步都要读 K、V，那就让 K、V 变小。MQA（2019）让所有头共用一组 K、V；GQA（2023）退一步，分组共用；MLA（2024）换了个方向，不减少组数，而是把 K、V 压缩进一个低维向量。读的时候要追问两件事：省下来的是什么，付出的又是什么。

## 0. 三分钟补齐：KV 缓存有多大

每生成一个 token，模型都要用到前面所有 token 在每一层的 K 和 V。把它们存下来就是 KV 缓存，每个 token 要存

$$
2 \times \text{层数} \times \text{KV 头数} \times \text{每头维度}
$$

个数。Llama 3.1 405B 有 126 层、8 组 K、V、每头 128 维，BF16 下每个 token 约 516KB；一条 128K 的上下文就是约 68GB，几乎占满一张 80GB 的 H100，还没算模型权重。[TinyLLM 第 28 章 §5](/tinyllm/inference-efficiency)按这个公式算过一张表，第 33 章讲了怎样分页管理这些缓存。

本章的实验模型每层 8 个 query 头、每头 16 维。四种做法每层每个 token 缓存的数量如下：

![8 个 query 头、每头 16 维时，每个 token 每层的缓存：MHA 8 组 K、V 共 256 个数；GQA-2 两组共 64 个；MQA 一组共 32 个；MLA 只缓存 64 维潜在向量和 8 维共享位置 key，共 72 个](/thinking-and-acting/figures/kv-cache-layouts.svg)

**怎么读这张图：** 上面一排是 query 头，它们只在当前步用一次，不缓存。下面是要缓存的东西：MHA 每个头一组 K、V；GQA 几个头共用一组；MQA 所有头共用一组；MLA 存的根本不是 K、V，而是一个压缩向量，用的时候再“解压”。

## 1. MQA：解码慢在哪里

### 论证

Shazeer 的论文篇幅很短，只有一个作者，没有发表在会议上，核心是 §2.4.1 的一笔账。设 batch 为 $b$，序列长 $n$，模型宽 $d$，头数 $h$。逐 token 解码时，整个序列的注意力计算量是 $\Theta(bnd^2)$，而要读的显存是 $\Theta(bn^2d + nd^2)$：每一步都要把已有的 K、V 全部读一遍。两者之比是

$$
\Theta\!\left(\frac{n}{d} + \frac{1}{b}\right).
$$

论文的原话是：当 $n \approx d$ 或 $b \approx 1$ 时，这个比值接近 1，“显存带宽成为主要的性能瓶颈”。$1/b$ 好办，加大 batch 就行（显存够的话）；$n/d$ 来自“每一步重新读入 K、V”，难办。

MQA 的办法是去掉 K、V 的“头”这一维，只保留 query 的多头。比值变成

$$
\Theta\!\left(\frac{1}{d} + \frac{n}{dh} + \frac{1}{b}\right).
$$

论文说这“把讨厌的 $n/d$ 缩小了 $h$ 倍”。注意它没有消除 $n/d$，只是除以了头数。

这一章把这个比值反过来用：**每从显存读 1 字节 KV，能做多少次运算**，即算术强度。MHA 的解码注意力约为 1，GQA 是每组的 query 头数，MQA 是全部头数。第 5 节会用它比较今天的模型。

### 证据

WMT14 英译德（2.1 亿参数的编码器—解码器，表 1、表 2）：

| 注意力 | 开发集 ln(PPL) | 测试 BLEU（束宽 4） | 解码每 token（TPUv2 微秒） |
| --- | --- | --- | --- |
| 多头 | **1.424** | 28.4 | 46 |
| 多查询（MQA） | 1.439 | **28.5** | **3.8** |
| 多头，1 头 | 1.518 | — | — |
| 多头，8 头但每头 16 维 | 1.513 | — | — |

*表：摘自 MQA 论文表 1、表 2。多查询模型把前馈层从 4096 加宽到 5440，使参数量相同。*

解码快了约 12 倍，质量“比基线稍差，但比所有减少头数或维度的做法都接近基线”。第二组对照很关键：同样缩小 K、V，直接减头或减维度伤得多，**共用比削减好**。

证据的边界也很清楚：模型只有 2 亿参数，只测了翻译和语言模型的困惑度；计时时为了固定形状，K、V 都补齐到 128，每一步耗时相同。论文没有讨论训练稳定性，这一点三年半后被 GQA 的附录补上了。

## 2. GQA：从 MHA 转过来，以及一个没做的对照

### 论证

GQA 论文的两个主张写在摘要里：一是用原预训练算力的 5% 把已有的 MHA 模型“继续训练”（uptrain）成 MQA；二是折中的分组查询注意力（GQA）“质量接近 MHA，速度接近 MQA”。

**转换配方**（§2.1）：每组的 K、V 投影矩阵取组内各头的**平均**，“比只取一个头或随机初始化都好”，再按原配方继续训练原训练步数的一小部分（$\alpha = 0.05$）。

**为什么大模型更该用 GQA**（§2.2）：头数随模型变大而增加，MQA 从 $h$ 组一下砍到 1 组，砍得越来越狠；另外张量并行时，那唯一的一组 K、V 要在每张卡上复制一份，GQA 让每张卡分到自己的组，省掉这份浪费。

### 证据

T5-XXL 上的结果（表 1，平均分是摘要、翻译、问答七个任务的平均）：

| 模型 | 每个样本的推理时间 | 平均分 |
| --- | --- | --- |
| MHA-Large | 0.37 | 46.0 |
| MHA-XXL | 1.51 | **47.2** |
| MQA-XXL（转换后继续训练） | **0.24** | 46.6 |
| GQA-8-XXL（转换后继续训练） | 0.28 | 47.1 |

*表：摘自 GQA 论文表 1。时间一栏的单位，表头与图 3 的坐标轴写法不一致，这里只比较相对大小。*

GQA-8 比 MHA 快约 5.4 倍，平均分只低 0.1。消融（图 4–6）显示：平均转换最好，取一个头其次，随机最差；GQA 转换后不训练就已经可用，MQA 必须继续训练；分组从 1 加到 8，时间只多一点，再多就贵了，所以选 8。

论文自己的局限一节写了三条，中间那条最值得注意：“我们没有把 GQA-XXL 和从头训练的同等模型比较，所以不知道继续训练和从头训练孰优孰劣。”附录 A 另外记录了 MQA 的训练不稳定：从头训练的 T5-Large MQA 在预训练中损失频繁跳升，到长输入任务上微调时直接发散。

### 在唐诗模型上补这个对照

::: info 本章代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/attention-lab.py)），它是专题一 1.4–1.9 章共用的实验文件。输出来自 torch 2.14.1+cpu，4 线程。模型与 TinyLLM 第 12 章的主线相同（RMSNorm、SwiGLU、RoPE），按字建模，4 层、宽 128、上下文 128，每次训练 600 步、每步 32 × 128 个字（约把 69 万字的训练集读 3.5 遍），在 3.8 万字的验证集上评估；所有模型读同一组 batch，种子只决定初始参数。
:::

先把五种注意力放在同一个模型里。注意力的写法拆成两步：`project` 给出 q、k、v，`attend` 负责旋转、打分和加权求和，后面几章的流式、稀疏评估都会复用这个拆分：

<<< @/public/thinking-and-acting/code/attention-lab.py#attention

五个变体。除了 MHA、GQA-2、MQA、MLA，还按 MQA 论文的思路加一个对照：直接把头数减到 2，让缓存和 GQA-2 一样大。缓存省下的参数加回前馈层，使总参数量相同：

<<< @/public/thinking-and-acting/code/attention-lab.py#kv-variants

<<< @/public/thinking-and-acting/code/attention-lab.py#kv-results

```text
MHA          每层每 token 缓存 256 个数  参数 1,047,936  验证损失 4.466（4.440～4.506）
GQA-2        每层每 token 缓存  64 个数  参数 1,047,936  验证损失 4.468（4.455～4.490）  比 MHA +0.002（-0.016～+0.019）
MQA          每层每 token 缓存  32 个数  参数 1,048,448  验证损失 4.499（4.473～4.525）  比 MHA +0.034（-0.032～+0.074）
MLA          每层每 token 缓存  72 个数  参数 1,047,680  验证损失 4.461（4.448～4.469）  比 MHA -0.005（-0.058～+0.026）
小 MHA（2 头）   每层每 token 缓存  64 个数  参数 1,047,936  验证损失 4.462（4.447～4.474）  比 MHA -0.004（-0.031～+0.012）
```

![左：MHA、GQA-2、MQA、MLA、两头 MHA 的验证损失，三个种子的范围互相重叠；右：从训练好的 MHA 转换成 GQA-2 后继续训练，按头平均和取第一个头相近，随机初始化最差，MQA 次之，都没有追上从头训练 600 步的 GQA-2](/thinking-and-acting/figures/kv-lab-results.svg)

**怎么读这张图：** 左图每一列是一个变体，竖条是三个种子的范围，短横线是平均。右图横轴从第 600 步开始，是在训练好的 MHA 上继续训练的步数；虚点横线是从头训练 600 步的 GQA-2。

左图的结论很干脆：**在这个规模上，五种注意力分不开。** 缓存从 256 降到 32，损失的差别都在种子之间的波动以内；MQA 平均高 0.034，但三个种子里有一个反而更好。连“直接减到 2 个头”这个在 MQA 论文里明显吃亏的对照也和 MHA 一样。这说明唐诗语言模型在 4 层、宽 128 时，注意力的容量根本不是瓶颈，**这个实验分辨不出 DeepSeek-V2 附录 D 在 70 亿参数、难基准上看到的差距**（第 3 节）。它能说明的只是：在注意力容量不受限的地方，缩小 KV 缓存几乎没有代价。

然后照 GQA 的配方做转换：

<<< @/public/thinking-and-acting/code/attention-lab.py#kv-uptrain

```text
GQA-2，平均           0 步 6.285   30 步 4.826   60 步 4.622  120 步 4.511
GQA-2，取第一个头        0 步 6.136   30 步 4.728   60 步 4.627  120 步 4.532
GQA-2，随机初始化        0 步 6.421   30 步 5.227   60 步 4.920  120 步 4.694
MQA，平均             0 步 6.355   30 步 5.099   60 步 4.826  120 步 4.622
MHA，不转换，继续训练       0 步 4.466   30 步 4.474   60 步 4.456  120 步 4.430
```

三点观察：

- **排序和论文一致的部分：** 随机初始化最差，MQA 比 GQA-2 难恢复。
- **和论文不一致的部分：** 刚转换完，平均（6.285）反而不如取第一个头（6.136），继续训练 120 步后两者相近，逐个种子看互有胜负。论文比较转换方式的图 4 是 T5-Large 全部头并成 1 组、继续训练 5% 之后的结果；这里是 8 个头并成 2 组，还比较了刚转换完的时刻。每组 4 个头的内容差别大，取平均损失的信息未必少。
- **论文没做的对照：** 转换后继续训练 120 步（原训练量的 20%，比论文的 5% 多），总共 720 步，GQA-2 是 4.511；从头训练 600 步的 GQA-2 是 4.468，更好，而且用的算力更少。同样的 720 步给 MHA，是 4.430。

这个结果的边界要说清楚：我们的预训练只有 600 步，模型训练得还很不充分；继续训练的学习率与调度是我们自己选的。论文的场景是“手上已经有一个花了几百万美元训练的 MHA 模型”，从头训练根本不是选项，那时 5% 的算力换 5 倍解码速度当然划算。我们的实验只能说明：**在可以从头训练的时候，转换不是免费的**；这也正是论文局限一节承认没有回答的问题。后来的开源模型大多直接从头训练 GQA。

## 3. MLA：不共用，而是压缩

### 论证

DeepSeek-V2 的 §2.1 换了一个方向。MQA、GQA 都是减少 K、V 的组数，代价是表达能力；MLA 保留每个头独立的 K、V，但规定它们都由一个低维向量“解压”出来：

$$
c_t^{KV} = W^{DKV} h_t,\qquad k_t^{C} = W^{UK} c_t^{KV},\qquad v_t^{C} = W^{UV} c_t^{KV}.
$$

缓存里只存 $c_t^{KV}$，DeepSeek-V2 取 $d_c = 512$，是每头维度的 4 倍。

关键在下一句：推理时，“$W^{UK}$ 可以并进 $W^{Q}$，$W^{UV}$ 可以并进 $W^{O}$，甚至不用把 key 和 value 算出来”。因为 $q^\top k = q^\top W^{UK} c = (W^{UK\top} q)^\top c$：先把 query 变到 $d_c$ 维，直接和缓存的 $c$ 打分；输出一侧同理。

可是 RoPE 会破坏这一点。RoPE 要在 query 和 key 上各乘一个与位置有关的旋转矩阵，于是 $q^\top R_m^\top R_n W^{UK} c$ 中间夹着一个随当前位置变化的矩阵，论文说“矩阵乘法不满足交换律”，$W^{UK}$ 并不进去，就得为所有前缀 token 重新算 key。补救办法是**解耦 RoPE**：另开一小段维度专门携带位置（每头 $d_h^R = 64$ 维 query，所有头共用一个 64 维 key），只在这一段上做旋转；内容部分不旋转，照样吸收。每个 token 的缓存是 $d_c + d_h^R = 576$ 个数。

论文表 1 的比较：

| 注意力 | 每个 token 的 KV 缓存（元素数） | 论文的能力评价 |
| --- | --- | --- |
| MHA | $2n_hd_hl$ | 强 |
| GQA | $2n_gd_hl$ | 中 |
| MQA | $2d_hl$ | 弱 |
| MLA | $(d_c + d_h^R)l \approx \tfrac92 d_hl$ | **更强** |

*表：摘自 DeepSeek-V2 表 1。$l$ 为层数；表注说 MLA 的缓存相当于 2.25 组的 GQA，“性能却强于 MHA”。*

### 吸收是精确的

在训练好的 MLA 模型上，用两种写法算第一层的注意力，一种解压出每个头的 k、v，一种只用缓存的 $c$：

<<< @/public/thinking-and-acting/code/attention-lab.py#kv-absorb

```text
MLA 吸收前后：注意力分数最大差 7.6e-06，输出最大差 6.7e-08；每个 token 只需缓存 64 + 8 = 72 个数
```

差别都在 float32 的舍入量级。这里能吸收，正是因为位置信息只走了那 8 维的 $k^R$；内容部分从头到尾没有旋转。

### 证据和它的边界

“MLA 强于 MHA”这个结论，全部依据是附录 D.2 的表 9：

| | 小 MoE：MHA | 小 MoE：MLA | 大 MoE：MHA | 大 MoE：MLA |
| --- | --- | --- | --- | --- |
| 激活参数 | 2.5B | 2.4B | 25.0B | 21.5B |
| 每 token KV（元素数） | 110.6K | 15.6K | 860.2K | 34.6K |
| BBH | 37.9 | 39.0 | 46.6 | **50.7** |
| MMLU | 48.7 | 50.0 | 57.5 | **59.0** |
| C-Eval | **51.6** | 50.9 | 57.9 | 59.2 |

*表：摘自 DeepSeek-V2 表 9（节选）。小模型训练 1.33T token，大模型 420B token。*

要注意三件事：每个配置只有一次训练，没有误差范围；两边的激活参数不相等；论文里没有在相同 KV 预算下比较 MLA 和 GQA。附录 D.1 另有一张表（7B 稠密模型）：MHA 在 MMLU 上 45.2，GQA-8 是 41.2，MQA 是 37.9，MHA 明显领先。

另外，摘要里“KV 缓存减少 93.3%、生成吞吐提高到 5.76 倍”比较的是整个 DeepSeek-V2 系统（MLA + MoE + FP8 权重 + 平均 6 位的 KV 缓存量化）对 DeepSeek 67B 稠密模型，不是单独替换注意力的消融。

后来的证据更谨慎。DeepSeek-V3 的报告把措辞改成了 MLA 的性能“与标准 MHA 相当”。GLM-5（2026）做了少见的同条件对照：在 Muon 优化器下，576 维潜在缓存的 MLA“比不上 8 组的 GQA”（BBH 48.9 对 53.3），调整优化器的处理方式后才缩小差距。我们的玩具实验在这一点上没有分辨力：MLA、MHA、GQA-2 都在误差范围内。

## 4. 用 2026 年的眼光核对：作者的判断

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 解码受显存带宽限制，比值是 $n/d + 1/b$ | MQA §2.4.1 | 成为推理优化的标准框架；PagedAttention、Flash-Decoding、KV 量化都从这里出发 | 应验 |
| 共用 K、V 比削减头数或维度好 | MQA 表 1 | GQA、MLA 都沿着“保留 query 多头”走；本章实验在小规模上看不出差别 | 应验，但需要足够大的模型才看得出 |
| MQA 质量损失可以接受 | MQA §4.2 | GQA 附录 A 报告训练不稳定；DeepSeek-V2 附录 D.1 在 7B 上 MQA 明显落后 | 被修正为 GQA |
| 用 5% 算力把 MHA 转成 GQA，接近从头训练 | GQA §2.1、局限 | 论文自己没比较；本章在小规模上转换不如从头训练；主流模型直接从头训练 GQA | 适用于“已有模型”的场景 |
| 8 组是好的折中 | GQA 图 6 | Llama 2 70B、Llama 3、Qwen3、GLM-4.5、MiniMax-M2、gpt-oss 大多取 8 组（Qwen3-235B 取 4 组） | 应验 |
| MLA 的缓存相当于 2.25 组 GQA，性能强于 MHA | DeepSeek-V2 表 1、表 9 | DeepSeek-V3 改称“相当”；GLM-5 发现同条件下不如 GQA-8；Kimi K2、Mistral Large 3、GLM-5 等仍采用 MLA | 缓存优势应验，“更强”未被独立复现 |
| RoPE 与低秩压缩不兼容，需要解耦 | DeepSeek-V2 §2.1.3 | DeepSeek-V3、Kimi K2 沿用；Kimi Linear、Kimi K3 的 MLA 层干脆不用位置编码（NoPE），位置交给线性注意力层 | 应验，后来有人绕开 |

## 5. 解码账：共用和压缩在 GPU 上不一样

省缓存不是唯一的目标。第 1 节那个比值的另一面是：每读 1 字节 KV，能做多少次运算。用各模型官方配置算一遍：

<<< @/public/thinking-and-acting/code/attention-lab.py#kv-real

```text
Llama 2 70B（GQA-8）             每 token KV    327.7 KB   解码时算术强度    8.0 FLOPs/字节
Llama 3.1 405B（GQA-8）          每 token KV    516.1 KB   解码时算术强度   16.0 FLOPs/字节
Qwen2.5 72B（GQA-8）             每 token KV    327.7 KB   解码时算术强度    8.0 FLOPs/字节
Qwen3 235B-A22B（GQA-4）         每 token KV    192.5 KB   解码时算术强度   16.0 FLOPs/字节
假想：Llama 3.1 405B 用 MHA        每 token KV   8257.5 KB   解码时算术强度    1.0 FLOPs/字节
DeepSeek-V3（MLA，128 头）         每 token KV     70.3 KB   解码时算术强度  241.8 FLOPs/字节
Kimi K2（MLA，64 头）              每 token KV     70.3 KB   解码时算术强度  120.9 FLOPs/字节
```

![横轴是每 token 的 KV 缓存，纵轴是解码时注意力每读 1 字节 KV 做多少次运算；GQA 模型在 8 到 16，假想的 MHA 版 Llama 3.1 405B 为 1，DeepSeek-V3 的 MLA 约 242、Kimi K2 约 121，接近 H100 约 295 的拐点](/thinking-and-acting/figures/kv-decode-intensity.svg)

**怎么读这张图：** 越往左，缓存越小；越往上，读进来的每个字节被用得越充分。红色虚线是 H100 的“拐点”：峰值算力除以显存带宽，约 295。在它下面，GPU 在等数据；在它上面，GPU 在等计算。

GQA 模型都挤在 8 到 16，离拐点还远，解码仍然是在等显存。MLA 吸收以后，每个 query 头都要和 576 维的潜在向量打分、对 512 维加权求和，运算量大了，读的数据却是所有头共用的一份，算术强度约是头数的 1.9 倍。DeepSeek-V3 的 128 个头把它推到约 242，已经接近拐点。

这解释了两个看起来奇怪的设计选择：

- **Kimi K2 把头数从 128 减到 64。** 论文说，在 128K 上下文下，头数从 64 加到 128 会让推理 FLOPs 增加 83%，验证损失却只改善 0.5%–1.2%。在 MLA 里，KV 缓存与头数无关，解码的计算量却与头数成正比；头数多了，解码就从“等显存”变成“等计算”。
- **GLM-5 抱怨 MLA 的解码要做 576 维的点积**，比 GQA 的 128 维贵，于是改用每头 256 维、头数减少三分之一的变体。

所以，“MLA 比 GQA 省缓存”和“MLA 比 GQA 快”是两回事。Zadouri、Strauss 与 Dao（2025）还指出另一层：张量并行时，MLA 的潜在向量在每张卡上都要复制一份；4 路张量并行下，每张卡上 MLA 和 GQA-8 的缓存差不多大。

## 6. 和这本书的关系

第 1.1 章说，训练是并行的，生成是串行的。这一章的三篇论文都只关心生成这一半：它们几乎不改变训练的成本，省下来的全部是逐 token 解码时的显存和带宽。

这一半的分量越来越重。推理模型（专题三）一次回答要生成几万个 token，Agent（专题四到六）把几十轮工具调用的结果都留在上下文里，KV 缓存决定了一张卡能同时服务多少个这样的请求。下一步的思路已经不是“每个 token 少存一点”，而是“有些 token 不存”：滑动窗口（1.6、1.9）、线性注意力的固定大小状态（1.7），以及沿序列方向压缩和挑选的稀疏注意力（1.8）。DeepSeek-V4 的配置里已经没有了 MLA 的 `kv_lora_rank`，改为在序列方向上压缩，这是第 1.8 章的内容。

::: warning 常见误区
- **“MQA 消除了解码的带宽瓶颈。”** 论文原话是把 $n/d$ 缩小了 $h$ 倍，没有消除；GQA 模型的解码算术强度也只有 8 到 16，仍然受带宽限制。
- **“GQA 论文证明了转换和从头训练一样好。”** 论文明确说没有做这个比较；本章在小规模上看到转换不如从头训练。
- **“MLA 是一种低秩近似，会丢信息。”** 低秩是结构约束，不是事后近似：模型从头按这个结构训练；推理时的矩阵吸收是精确的。
- **“MLA 比 MHA 强。”** 依据只有 DeepSeek-V2 表 9 的单次训练、激活参数不等的对比；V3 自己改称“相当”，GLM-5 的同条件对照不如 GQA-8。
- **“KV 缓存越小，解码越快。”** MLA 用更多计算换更小的缓存，头数多时会从受带宽限制变成受计算限制；张量并行下它的缓存优势也会缩小。
:::

## 本章结论

三篇工作沿同一条线走：MQA 用一笔账指出逐 token 解码受显存带宽限制，比值是 $n/d + 1/b$，于是让所有头共用一组 K、V，解码快了约 12 倍、质量略降；GQA 退回到分组共用，并给出把 MHA 转成 GQA 的配方，8 组时比 MHA 快约 5 倍、质量几乎不降；MLA 不再减少组数，而是把 K、V 压进一个 576 维的向量，靠矩阵吸收在推理时直接使用它，用解耦 RoPE 绕开位置编码对吸收的破坏。

在唐诗模型上，五种注意力在参数对齐后分不开，说明在注意力容量不受限的规模上缩缓存几乎没有代价，也说明这个规模分辨不出论文里的质量差距。GQA 的转换配方能用，随机初始化最差，但转换后继续训练没有追上从头训练，这是论文自己承认没有回答的问题。MLA 的吸收精确到浮点舍入。

用真实模型的配置算解码账，GQA 的算术强度在 8 到 16，MLA 可以到 120 到 240，接近 H100 的拐点：前者省缓存靠共用，仍在等显存；后者省缓存靠压缩，开始等计算。这就是为什么 2026 年 GQA 和 MLA 各有一批模型采用，而下一步的方向已经转向“不存所有 token”。

## 检查理解

1. MQA 论文说它把 $n/d$ 缩小了 $h$ 倍。为什么是缩小而不是消除？剩下的部分来自哪里？

   <details><summary>参考答案</summary>

   逐 token 解码时，每一步仍要读入整个序列的 K、V，只是从 $h$ 组变成 1 组，读的量除以 $h$，比值从 $n/d$ 变成 $n/(dh)$。只要序列足够长，这一项仍然会增长；另外 $1/d$（读写激活）和 $1/b$（权重只能在 batch 内摊薄）两项也还在。

   </details>

2. 本章实验里，五种注意力的验证损失分不开，连“只用 2 个头”都和 8 个头一样。这能说明 MQA、GQA 没有代价吗？

   <details><summary>参考答案</summary>

   不能。它只说明在 4 层、宽 128 的唐诗语言模型上，注意力的容量不是瓶颈，所以缩小 KV 缓存看不出代价。连 MQA 论文里明显吃亏的“减少头数”也没有吃亏，说明这个实验的分辨力不够。论文里的差距出现在更大的模型和更难的任务上，例如 DeepSeek-V2 附录 D.1 的 7B 模型，MMLU 上 MHA 45.2、GQA-8 41.2、MQA 37.9。

   </details>

3. GQA 论文的转换配方在本章实验里表现如何？“转换后继续训练”和“从头训练 GQA”哪个更好？这个结论适用于什么场景？

   <details><summary>参考答案</summary>

   随机初始化最差，平均和取一个头相近（刚转换时取一个头更好），MQA 比 GQA-2 难恢复。转换后继续训练 120 步（总共 720 步）的 GQA-2 是 4.511，不如从头训练 600 步的 4.468。结论只适用于可以从头训练的场景，而且我们的预训练很短；论文针对的是已经有一个昂贵的 MHA 模型、不可能重训的情况。

   </details>

4. 为什么 RoPE 会让 MLA 的矩阵吸收失效？解耦 RoPE 怎样解决？

   <details><summary>参考答案</summary>

   吸收依赖 $q^\top W^{UK}c = (W^{UK\top}q)^\top c$。加上 RoPE 后变成 $q^\top R_m^\top R_n W^{UK} c$，中间的旋转矩阵随 key 的位置变化，$W^{UK}$ 不能预先并进 query，只能为每个前缀 token 重新解压出 key。解耦 RoPE 另开一小段维度（每头 query 64 维、所有头共用一个 64 维 key）专门携带位置并做旋转，内容部分不旋转，仍可吸收；缓存变成 $d_c + d_h^R$。

   </details>

5. Kimi K2 为什么把注意力头数从 DeepSeek-V3 的 128 减到 64？用本章的“算术强度”解释。

   <details><summary>参考答案</summary>

   在 MLA 里，KV 缓存只有一份潜在向量，与头数无关；但吸收之后每个 query 头都要和 576 维的潜在向量做点积、对 512 维加权求和，解码的计算量与头数成正比。算术强度约为头数的 1.9 倍，128 个头约 242 FLOPs/字节，已接近 H100 的拐点，再多就变成受计算限制。Kimi K2 的论文报告，128K 上下文下头数从 64 加到 128 让推理 FLOPs 增加 83%，验证损失只改善 0.5%–1.2%，不划算。

   </details>

## 参考资料

- Shazeer，[Fast Transformer Decoding: One Write-Head is All You Need](https://arxiv.org/abs/1911.02150)，2019。重点：§2.3.1、§2.4.1、§3.1、表 1–3。
- Ainslie 等，[GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/abs/2305.13245)，EMNLP 2023。重点：§2、表 1、图 4–6、局限、附录 A。
- DeepSeek-AI，[DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model](https://arxiv.org/abs/2405.04434)，2024。重点：§2.1、表 1、附录 D 表 8–9。
- DeepSeek-AI，[DeepSeek-V3 Technical Report](https://arxiv.org/abs/2412.19437)，2024；Zhao 等，[Insights into DeepSeek-V3: Scaling Challenges and Reflections on Hardware for AI Architectures](https://arxiv.org/abs/2505.09343)，2025——每 token KV 的对比表。
- Kimi Team，[Kimi K2: Open Agentic Intelligence](https://arxiv.org/abs/2507.20534)，2025——§2.3 头数的取舍。
- GLM Team，[GLM-5](https://arxiv.org/abs/2602.15763)，2026——§2.1 MLA 与 GQA 的对照。
- Zadouri、Strauss 与 Dao，[Hardware-Efficient Attention for Fast Decoding](https://arxiv.org/abs/2505.21487)，2025——MLA 的张量并行问题与 GLA。
- Meng 等，[TransMLA](https://arxiv.org/abs/2502.07864)，2025；Ji 等，[MHA2MLA](https://arxiv.org/abs/2502.14837)，ACL 2025——把已有模型转成 MLA。
- TinyLLM [第 28 章：推理效率](/tinyllm/inference-efficiency)、[第 33 章：KV 显存管理](/tinyllm/kv-memory)。
- 本章代码：<a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（`--part kv`）；实验汇总 `scripts/data/thinking-acting/attention-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only kv`。

[返回全书总览](./index.md) · 上一章：[1.3 FlashAttention 2–4](./flashattention-2-4.md) · 下一章：[1.5 位置编码与长上下文](./rope-yarn.md)
