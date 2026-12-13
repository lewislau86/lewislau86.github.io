---
title: "第 1.6 章：注意力汇聚与门控——attention sink 与 Gated Attention"
description: "把 StreamingLLM、“汇聚何时出现”、巨大激活和 Qwen 的门控注意力当成一条论证链来读：模型为什么把大量注意力倒给第一个 token，这对流式推理意味着什么，“让注意力可以什么都不看”有哪几种做法；在 Pythia-160M 上复现汇聚、巨大激活和窗口注意力的崩溃，再在唐诗小模型上看汇聚长不出来时会落在哪里。"
pageClass: tinyllm-course
---

# 第 1.6 章：注意力汇聚与门控——attention sink 与 Gated Attention

[全书总览](./index.md) · 上一章：[1.5 位置编码与长上下文](./rope-yarn.md) · 下一章：[1.7 线性注意力与状态空间](./linear-attention.md)

::: tip 本章学习目标
读完后，你能说出注意力汇聚（attention sink）是什么、StreamingLLM 用它解释了窗口注意力为什么会崩、又怎样只留 4 个 token 就修好；能用 softmax 必须归一这一点解释汇聚的来历，并说出 Gu 等人发现的出现条件；能比较几种“让注意力可以什么都不看”的做法（汇聚 token、softmax 加一、可学习的分母偏置、输出门），说清门控注意力的证据和边界；还能说出这个机制在 2025–2026 年的模型里出现在哪里，以及注意力 logit 失控时 QK-Norm、软上限、QK-Clip 各在哪里下手。

**前置：** 读过[第 1.5 章](./rope-yarn.md)。巨大激活与数值问题的工程故事见 [TinyLLM 附录：数值问题](/tinyllm/incidents-numerics)。

**实践方式：** 对照 [StreamingLLM](https://arxiv.org/abs/2309.17453)（arXiv v4）、[When Attention Sink Emerges](https://arxiv.org/abs/2410.10781)（arXiv v2）、[Massive Activations](https://arxiv.org/abs/2402.17762)（arXiv v2）、[Gated Attention for LLMs](https://arxiv.org/abs/2505.06708)（arXiv v1）阅读。本章有两份代码：<a href="/thinking-and-acting/code/attention-sink.py" download>attention-sink.py</a> 在预训练好的 Pythia-160M 上做实验（需要 `torch safetensors tokenizers huggingface_hub`，第一次运行下载约 330MB，约 2 分钟）；<a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a> 的 `--part sink` 在唐诗小模型上比较三种注意力（约 10 分钟，复用第 1.4 章的基线），`--part numerics` 比较大学习率下的 QK-Norm 与软上限（约 15 分钟）。
:::

<ThinkingActingMap :active="0" label="本章：1.6 注意力汇聚与门控" />

第 1.4 章的思路是“每个 token 少存一点”。还有一个更直接的办法：只留最近的若干个 token，旧的直接扔掉，这就是滑动窗口。按理说，如果模型主要靠附近的上下文，窗口应该很好用。

2023 年，MIT 和 Meta 的研究者把这个办法用在 Llama-2-13B 上，结果困惑度从 5 涨到 5000 以上：一旦扔掉最开头的几个 token，模型就崩了。可那几个 token 往往只是文章开头的一个普通字词，内容上无关紧要。

这一章从这个现象出发，读四年里的几篇工作。它们合起来回答三个问题：模型为什么盯着开头；这个习惯是怎么长出来的；以及要不要、怎样把它“治好”。

## 0. 三分钟补齐：注意力不能“不看”

softmax 的输出加起来恒等于 1。一个注意力头即使在当前位置没有什么可做，也必须把这 1 份注意力分给某些 key。Bondarenko 等（2023）把这叫作注意力头想要“什么都不做”（no-op）：最省事的办法，是把注意力集中到一个几乎不携带信息、value 也很小的 token 上，这样加权求和的结果接近零，残差流不受影响。

这个“垃圾桶”需要满足一个条件：对所有位置都可见。在因果注意力里，只有序列开头的 token 能被后面每一个 token 看到。这就是注意力汇聚通常出现在第一个 token 上的原因。

## 1. StreamingLLM：窗口为什么会崩

### 论证

论文（Xiao 等，ICLR 2024）的观察（图 2）是：Llama-2-7B 除了最底下两层，“在所有层、所有头上都大量关注第一个 token”。解释写成一个式子：

$$
\mathrm{softmax}(x)_i = \frac{e^{x_i}}{e^{x_1} + \sum_{j=2}^{N} e^{x_j}},\qquad x_1 \gg x_j .
$$

窗口注意力把第一个 token 踢掉，相当于从分母里拿走了“相当大的一部分”，剩下的注意力分布整个变了形。

论文把这些 token 叫作**注意力汇聚**（attention sink），并强调它们起作用靠的是**位置**而不是内容：表 1 把 Llama-2-13B 的前 4 个 token 换成换行符，困惑度只从 5.40 变到 5.60。

办法是 StreamingLLM：KV 缓存永远保留最开头的 4 个 token，再加上最近的一个窗口；位置编号按“在缓存里的序号”重新分配，于是可以一直生成下去。

### 证据

| 证据 | 结果 |
| --- | --- |
| 表 1（Llama-2-13B，PG-19 第一本书 6.5 万 token） | 只留窗口（0+1024）困惑度 5158；留 4 个开头（4+1020）5.40 |
| 表 2（PG-19 拼接的 40 万 token） | Llama-2-7B：只留窗口 3360，留 1 个 11.88，留 4 个 9.59；Pythia-12B：21.62 → 11.95（1 个已经足够） |
| 图 5 | Llama-2、Falcon、Pythia、MPT 共十个模型，流式生成到 400 万 token 困惑度都保持稳定 |
| 图 10 | 比“滑动窗口 + 重算”每 token 快最多 22.2 倍 |
| 表 3（1.6 亿参数，从头预训练） | 预训练时每个样本前加一个可学习的汇聚 token，只留它一个就够（18.01）；softmax 分母加 1 的“零汇聚”只部分有效 |

为什么一般需要 4 个而不是 1 个？论文的解释是：Llama-2 的 `<s>` 是在切块之前加的，大多数训练样本的第 1 个位置其实是一个随机的 token，模型没有一个固定的起始 token 可依赖，于是把汇聚分摊到开头几个位置上。

论文的附录 A 写得很清楚它**不能**做什么：StreamingLLM“不扩展模型的上下文窗口，也不增强长期记忆”；附录 C 的表 7 里，一旦答案落在缓存之外，准确率就是 0。“无限长度的流式生成”指的是不崩，不是记得住。

## 2. 在 Pythia-160M 上复现

我们自己训练的小模型长不出这种汇聚（第 3 节会解释为什么），所以这一节换成一个真正预训练过的模型：EleutherAI 的 Pythia-160M，在 Pile 上训练了约 3000 亿个 token，StreamingLLM 的表 2 也用过这个系列。为了能随意改注意力掩码，代码不调用 transformers，而是照 GPT-NeoX 的结构自己写前向（并行残差、只有前四分之一维度做旋转），和 transformers 的结果在损失上相差 $10^{-5}$ 量级：

::: info 本节代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/attention-sink.py" download>attention-sink.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/attention-sink.py)）。输出来自 torch 2.14.1+cpu。数据仍是本站的唐诗验证集；Pythia 主要在英文上训练，绝对损失没有意义，我们只比较同一模型在不同条件下的变化。
:::

<<< @/public/thinking-and-acting/code/attention-sink.py#model

<<< @/public/thinking-and-acting/code/attention-sink.py#data

```text
验证集唐诗 37,835 字 → 62,262 个 Pythia token；取 8 条 × 1024 个 token
整段注意力（每个 token 能看到前面所有 token）的损失：4.112
```

### 汇聚和巨大激活

每一层把多少注意力分给第 1 个 token，同时记下残差流里最大的那个数在哪里：

<<< @/public/thinking-and-acting/code/attention-sink.py#sink-by-layer

```text
第  0 层：分给第 1 个 token 的注意力  0.0%   残差流最大值   11.4（中位数 0.23，在第  9 个 token '，' 的第 393 维）
第  1 层：分给第 1 个 token 的注意力  0.1%   残差流最大值   38.0（中位数 0.26，在第 85 个 token '\n' 的第 393 维）
第  2 层：分给第 1 个 token 的注意力  0.1%   残差流最大值  109.7（中位数 0.30，在第 85 个 token '\n' 的第 393 维）
第  3 层：分给第 1 个 token 的注意力  1.6%   残差流最大值  271.6（中位数 0.34，在第 36 个 token '\n' 的第 393 维）
第  4 层：分给第 1 个 token 的注意力 13.8%   残差流最大值  284.3（中位数 0.34，在第 36 个 token '\n' 的第 393 维）
第  5 层：分给第 1 个 token 的注意力 10.3%   残差流最大值  290.0（中位数 0.40，在第 36 个 token '\n' 的第 393 维）
第  6 层：分给第 1 个 token 的注意力 12.4%   残差流最大值  293.5（中位数 0.41，在第 36 个 token '\n' 的第 393 维）
第  7 层：分给第 1 个 token 的注意力 10.2%   残差流最大值  296.4（中位数 0.49，在第 36 个 token '\n' 的第 393 维）
第  8 层：分给第 1 个 token 的注意力  2.5%   残差流最大值  284.3（中位数 0.47，在第 36 个 token '\n' 的第 393 维）
第  9 层：分给第 1 个 token 的注意力  4.3%   残差流最大值  233.0（中位数 0.54，在第 36 个 token '\n' 的第 393 维）
第 10 层：分给第 1 个 token 的注意力  6.6%   残差流最大值  132.4（中位数 0.64，在第 85 个 token '\n' 的第 393 维）
第 11 层：分给第 1 个 token 的注意力  1.3%   残差流最大值   29.4（中位数 2.11，在第  0 个 token '�' 的第 393 维）
```

![左：Pythia-160M 第 4 到 7 层分给第 1 个 token 的注意力约 10% 到 14%，残差流最大值在第 3 层后升到约 270 到 296；右：整段注意力损失 4.05，只留最近 128 个 token 时升到 9.09，另留开头 1 个 token 即回到 4.19](/thinking-and-acting/figures/sink-pythia.svg)

**怎么读这张图：** 左图蓝柱是每层分给第 1 个 token 的注意力。位置 64 以后，每个 query 至少能看到 65 个 key，均匀分配时第 1 个 token 最多分到约 1.5%；第 4 到 7 层的 10%–14% 是这个上限的 7 到 9 倍。红线是残差流的最大值，右图下一小节再看。

两个现象都和论文一致：

- **汇聚在中间层。** 第 0 到 3 层几乎不看第 1 个 token（最多 1.6%），从第 4 层开始突然变成十几个百分点，和 StreamingLLM 图 2 “除了最底下两层”的描述同一个形状。
- **巨大激活在换行符上。** 第 3 层以后，残差流里出现约 290 的数，而中位数只有 0.3 到 0.5，相差约 1000 倍；它们永远在第 393 维，几乎都落在换行符上。这正是 Sun 等（2024）描述的“巨大激活”：出现在固定的维度、固定的几类 token（起始 token、第一个句号或换行符）上，在前几层突然出现、在中间层保持不变。顺带一提，用 transformers 默认的 FP16 加载这个模型，第 4 层以后的输出全是 NaN，这类数值问题正是[第 1.3 章](./flashattention-2-4.md)讨论 FP8 时担心的离群值。

### 汇聚认的是位置

<<< @/public/thinking-and-acting/code/attention-sink.py#sink-what

```text
原样（一个普通的字）                 第 6 层分给第 1 个 token 的注意力 12.4%
第 1 个 token 换成换行符          第 6 层分给第 1 个 token 的注意力 62.6%
第 1 个 token 换成随机 token     第 6 层分给第 1 个 token 的注意力 11.2%
去掉前 100 个 token（换一个字当开头）   第 6 层分给第 1 个 token 的注意力 13.1%
```

第 1 个位置上放什么都行：普通的字、随机 token、换一个字当开头，第 6 层都分给它约 11%–13%。换成换行符时一下涨到 62.6%：换行符本来就是这个模型的“汇聚候选”，巨大激活就长在它身上，放到第 1 个位置上，两个条件叠在一起。

### 窗口注意力的崩溃

序列长度 1024 不超过 Pythia 的训练长度 2048，所以不必重新编号位置，用一个注意力掩码就能精确模拟“踢掉旧 KV”：每个 token 只能看见最近 128 个 token，再加上最开头的 $n$ 个。

<<< @/public/thinking-and-acting/code/attention-sink.py#sink-stream

```text
整段注意力      位置 128 之后的损失 4.052
0+128      位置 128 之后的损失 9.092
1+128      位置 128 之后的损失 4.187
2+128      位置 128 之后的损失 4.187
4+128      位置 128 之后的损失 4.178
8+128      位置 128 之后的损失 4.177
```

只留窗口，损失从 4.05 涨到 9.09，困惑度涨了一百多倍；多留开头 1 个 token，就回到 4.19，和整段注意力只差 0.13。这里 1 个就够了，和论文表 2 里 Pythia-12B 那一行一样（Llama-2 需要 4 个，原因见上一节）。

最后一个对照有点出人意料：

<<< @/public/thinking-and-acting/code/attention-sink.py#sink-ablate

```text
谁都不许看第 1 个 token：损失 4.053（原来 4.052）；第 6 层分给第 2 个 token 的注意力 13.0%
```

如果从头到尾谁都看不见第 1 个 token，模型毫发无损：第 2 个 token 立刻顶替上来，拿到 13%。窗口注意力的问题不在于“丢了第 1 个 token”，而在于**每个 query 能看到的“开头”不一样**：对位置 500 来说，窗口里最早的是位置 373，它在计算时并不是谁的汇聚。汇聚的本质是“所有人都看得见的那个最早的位置”。

## 3. 汇聚是怎么长出来的

### 论证

Gu 等（ICLR 2025）把汇聚当作一个现象来研究：在 6000 万参数的 LLaMA 式模型上逐项改动训练设置，看汇聚什么时候出现。结论是：汇聚在“有效优化、足够数据”之后出现。

| 改动 | 结果 |
| --- | --- |
| 训练进程（§4） | 汇聚在第 1000 到 2000 步之间出现（每步约 100 万 token）；学习率越小，出现越晚、越弱 |
| 数据量（§5） | 训练数据从 50 亿 token 减到 5000 万，汇聚消失，模型过拟合 |
| 第 1 个 token 随机化（§5） | 汇聚仍在（27%）；把前两个都随机化，汇聚挪到第 2 个位置 |
| 位置编码（§7.1） | 不用位置编码、绝对位置、RoPE、ALiBi 都有汇聚 |
| 注意力的形式（§7.4） | 不归一化的 sigmoid 注意力几乎没有汇聚（0.44%），一直到 10 亿参数都是如此；**归一化**的 sigmoid 注意力照样有汇聚（30%） |

最后一行是关键：汇聚的根源不是 softmax 本身，而是**归一化**，即“注意力必须加起来等于 1”这个约束。他们还发现，汇聚的作用很像 key 上的一个偏置：它存放多余的注意力分数，对 value 的计算几乎没有贡献。

Sun 等的“巨大激活”提供了另一面：把那几个巨大的数置零，Llama-2-7B 的困惑度变成无穷大；换成它们的平均值，几乎不变。它们是“固定但关键的偏置项”。

### 在唐诗小模型上：汇聚落在哪里

本站的小模型（第 1.4 章的基线，3 个种子）一共只看了约 250 万个字。在 Gu 等的默认设置（6000 万参数、学习率 4e-4）下，汇聚在约 10 亿到 20 亿个 token 之后出现，我们差了将近三个数量级。量一下：

::: info 本节代码
下面的代码块截取自 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（`--part sink`、`--part numerics`），模型结构见[第 1.4 章 §2](./mqa-gqa-mla.md)。
:::

<<< @/public/thinking-and-acting/code/attention-lab.py#sink-variants

<<< @/public/thinking-and-acting/code/attention-lab.py#sink-measure

```text
[诗] 普通 softmax   验证损失 4.466（4.440～4.506）  首位  0.2%  “。”与<bos> 34.7%  额外  0.0%  M-Act  25.1
[诗] 汇聚分数（gpt-oss） 验证损失 4.456（4.436～4.469）  首位  0.2%  “。”与<bos> 30.5%  额外  1.1%  M-Act  22.7
[诗] 输出门（G1）      验证损失 4.489（4.477～4.497）  首位  0.3%  “。”与<bos> 30.3%  额外  0.0%  M-Act  18.1
[去标点] 普通 softmax   验证损失 6.181（6.154～6.218）  首位  0.6%  “。”与<bos>  0.0%  额外  0.0%  M-Act  17.3
（参照：验证集里“。”与 <bos> 占全部字的 10.4%）
```

先看第一行和最后一行：

- **第一个位置上没有汇聚。** 分给窗口第 1 个字的注意力只有 0.2%，和均匀分配差不多。把标点和 `<bos>` 都去掉，只剩一串汉字，也只有 0.6%。
- **注意力集中到了句号和 `<bos>` 上。** 它们只占全部字的 10.4%，却拿走了 34.7% 的注意力。这和 Bondarenko 等在 BERT 里看到的“离群值集中在分隔符上”、Sun 等在 Llama-2-7B 里看到的“巨大激活落在第一个句号或换行符上”是同一类现象：在窗口里随处可见、本身信息量低的 token，是天然的落脚点。

不过，句号在唐诗里不全是“垃圾桶”：它标出了一联的结束，下一个字在一联里的位置要靠它来数。所以这 34.7% 里有多少是汇聚、多少是正常的结构信息，在这个设定下分不开。我们能确定的只是：**汇聚长在哪里，取决于数据里有没有“稳定出现、自己没什么信息”的 token，以及模型训练得够不够久**。

## 4. 让注意力可以“什么都不看”

如果汇聚只是“必须归一化”逼出来的权宜之计，那就给注意力一个合法的出口。几年里出现了几种做法：

| 做法 | 出处 | 效果 |
| --- | --- | --- |
| softmax 分母加 1（“零汇聚”） | Miller 博客（2023），没有实验；StreamingLLM 表 3 的 Zero Sink | 只部分有效：模型仍依赖其他开头 token；Sun 等发现它也去不掉巨大激活 |
| 预训练时加一个可学习的汇聚 token | StreamingLLM §3.3 | 流式时只留它一个就够；不影响零样本成绩 |
| 可学习的 key 偏置（value 为 0） | Gu 等表 4 | 汇聚完全转移到偏置上（第 1 个 token 的汇聚率 0.00%） |
| 每头一个可学习的分母偏置 | gpt-oss 模型卡（2025）：“使注意力可以完全不关注任何 token” | Softpick 论文的 3.4 亿参数对照中（阈值 ε=0.2），汇聚率从 48% 降到 19%，只去掉了一部分 |
| 注意力输出乘一个门 | Bondarenko 等（2023，为了量化）；Qiu 等（2025） | 见下文 |

本站小模型里的“汇聚分数”就是 gpt-oss 的做法。它只拿走了 1.1% 的注意力，句号上的集中从 34.7% 降到 30.5%：在一个本来就没有大汇聚的模型里，这个出口用得很少。

### 门控注意力：论证

Qwen 团队的这篇论文（NeurIPS 2025 最佳论文）做了一件看似简单的事：在 1.7B 稠密模型和 15B MoE（激活 2.54B）上，系统地比较三十多种“在注意力里加一个门”的位置和形式。最好的是 **G1**：在缩放点积注意力（SDPA）的输出上，逐头、逐维乘一个由当前 token 决定的 sigmoid 门

$$
Y' = Y \odot \sigma(XW_\theta),
$$

$X$ 是进入注意力之前的（归一化后的）隐藏状态。

论文给出两条解释：

- **非线性。** 每个头的 $W_V$ 和 $W_O$ 连乘起来，是一个秩不超过头维度的线性映射；GQA 让多个头共用 $W_V$，这个低秩问题更严重。在两者之间插一个非线性的门，增加了表达能力。
- **稀疏。** 训练出来的门大多小于 0.5，平均只有 0.116；门由 query 决定，相当于让每个 query 自己过滤掉不相关的上下文。这样注意力就不必把多余的份额倒进汇聚里。

### 证据

| 证据 | 基线 | G1 门 |
| --- | --- | --- |
| MoE 15A2B，4000 亿 token：困惑度 / MMLU / GSM8K（表 1） | 6.026 / 58.79 / 52.92 | **5.761 / 60.82 / 55.27** |
| 同一设置，分给第 1 个 token 的注意力（表 4、图 2） | 46.7% | **4.8%** |
| 同一设置，各层残差流最大值的平均（表 4） | 1053 | **94** |
| 1.7B 稠密，48 层，1 万亿 token，大 batch、大学习率（表 2） | **发散** | 正常训练，困惑度 7.078 |
| 长上下文：YaRN 扩到 128K 后的 RULER（表 5） | 31.65 | **58.82** |

几个对照很有说服力：把参数加到同样多的其他做法（更多 KV 头、更多 query 头、更多专家）都没有这么大的提升；把门换成与输入无关的常数，提升小得多；只做逐头（而不是逐维）的门，只多 160 万参数，就拿回了大部分收益。

表 4 还有一个值得注意的拆分：把门放在 value 之后（G2）或多个头共用一个门，巨大激活一样大幅下降，汇聚却还在（约 30%）。论文的结论是：**巨大激活并不是汇聚的前提**。这修正了 Sun 等的因果解释。

证据的边界：每个配置只有一次训练，没有误差范围；MoE 的消融都在 4000 亿 token，只有 1.7B 稠密模型训练到 3.5 万亿（摘要把两者写在一起）；论文的局限一节承认没有严格的理论解释汇聚怎样影响长上下文的泛化。

### 在唐诗小模型上

回到上面的表：输出门让残差流最大值从 25.1 降到 18.1（约 28%），和论文的方向一致；句号上的注意力只从 34.7% 降到 30.3%；验证损失反而高了 0.023（三个种子的范围有重叠）。在一个没有大汇聚、也没有训练不稳定的小模型上，门能改善的东西本来就很少。论文的收益出现在 4000 亿 token、汇聚已经吃掉 46.7% 注意力的模型上，我们的实验没有能力检验那个区间。

## 5. 另一种失控：注意力 logit 的数值稳定

汇聚是模型“没事可做”时的习惯，注意力还有一种更危险的失控：**分数本身越长越大**。$q\cdot k/\sqrt d$ 一旦长到几千上万，softmax 就退化成 one-hot，梯度几乎消失，训练随之发散。这条线索和汇聚、巨大激活一样，都在讨论“注意力分数的尺度由谁来管”。

### 论证：从“归一化 q、k”到“裁剪权重”

| 年份 | 谁 | 问题 | 做法 |
| --- | --- | --- | --- |
| 2023 | ViT-22B（Dehghani 等） | 约 8B 参数时训练几千步后发散，注意力 logit 超过 50000 | 打分前对 q、k 各做 LayerNorm（QK-Norm） |
| 2023 | Wortsman 等 | 小模型在大学习率下复现同样的失控；logit 超过 1e4 的运行全部发散 | QK-Norm（另用 z-loss 管输出 logits） |
| 2024 | Gemma 2 | 同上 | 软上限 $s \mapsto 50\tanh(s/50)$（最终输出用 30） |
| 2024–25 | OLMo 2、Gemma 3、Qwen3 | 同上 | 改用 QK-Norm（Gemma 3 的原话是“用 QK-norm 取代 Gemma 2 的软上限”） |
| 2025 | Kimi K2 | Muon 优化器下 logit 更容易爆（中等规模实验很快超过 1000）；MLA 推理时不显式存每头的 K，用不了 QK-Norm | QK-Clip：每步更新后，某个头的最大 logit 超过 $\tau=100$，就按比例缩小它的 $W_q$、$W_k$ |
| 2026 | GLM-5 | MLA + Muon | Muon Split：按头分别正交化，不再裁剪 |
| 2026 | DeepSeek-V4 | 同上 | 对 q 和唯一的压缩 KV 头直接做 RMSNorm，明确说不用 QK-Clip |

Wortsman 等给出的机制是：logit 增长来自 q、k 的**长度**变大，而不是方向更对齐；logit 对参数的大小是二次的，所以学习率一大就容易越界，而且模型越大，越界的学习率越小。三种做法管的位置不同：QK-Norm 在打分之前把 q、k 拉回固定尺度；软上限只在打分之后把结果压进 $\pm c$；QK-Clip 直接改权重本身。Kimi K2 的论文对软上限的批评是：它截住的是 logit，可截之前的点积照样能无限增长。

### 在唐诗小模型上

同样的 4 层模型，把峰值学习率从默认的 3e-3 调大到 3e-2 和 1e-1（[TinyLLM 第 25 章](/tinyllm/large-model-stability)用另一个代理模型做过更细的扫描，这里补上软上限一组）：

<<< @/public/thinking-and-acting/code/attention-lab.py#numerics

```text
不做处理    学习率 0.003  验证损失 4.446   注意力 logit 最大绝对值    37.0
不做处理    学习率 0.03   验证损失 5.215   注意力 logit 最大绝对值  2115.9
不做处理    学习率 0.1    验证损失 5.627   注意力 logit 最大绝对值 17041.8
QK-Norm 学习率 0.003  验证损失 4.447   注意力 logit 最大绝对值     7.7
QK-Norm 学习率 0.03   验证损失 4.523   注意力 logit 最大绝对值    24.5
QK-Norm 学习率 0.1    验证损失 4.544   注意力 logit 最大绝对值    33.0
软上限 50  学习率 0.003  验证损失 4.446   注意力 logit 最大绝对值    39.7
软上限 50  学习率 0.03   验证损失 4.681   注意力 logit 最大绝对值   491.2
软上限 50  学习率 0.1    验证损失 5.010   注意力 logit 最大绝对值  6193.1
```

![左：学习率从 3e-3 调到 1e-1，不做处理时验证损失从 4.45 坏到 5.63，QK-Norm 只到 4.54，软上限 5.01；右：注意力 logit 最大绝对值，不做处理时从 37 涨到 17042，QK-Norm 压在 33，软上限截之前仍有 6193](/thinking-and-acting/figures/numerics-lab-results.svg)

**怎么读这张图：** 右图是对数坐标；软上限那条线记录的是截之前的值，softmax 实际看到的都在 50 以内。

三组结果正好对应上表的三种思路：

- **不做处理**：学习率调到 0.1，最大 logit 从 37 涨到 17042，验证损失从 4.446 坏到 5.627。一个 100 万参数的模型就能复现 ViT-22B 的现象，这正是 Wortsman 等的论点。
- **QK-Norm**：同样的学习率下，最大 logit 只有 33，损失 4.544，几乎不受学习率影响；默认学习率下和不做处理一样（4.447 对 4.446）。它的价值是拓宽能用的学习率范围，不是让最佳点更好。
- **软上限**：比不做处理好（5.010 对 5.627），但不如 QK-Norm；记录的是软上限之前的值，最大仍有 6193。softmax 看到的分数被截在 50 以内，可 q、k 本身照样在长大，这正是 Kimi K2 那句批评。软上限还有一个工程代价：它要在内核里、softmax 之前多做一步，Gemma 2 发布时与 FlashAttention 不兼容（Hugging Face 的发布博客），到 2026 年 transformers 还因为 SDPA 路径悄悄忽略软上限而专门移除了这类模型的 SDPA 支持。QK-Norm 发生在内核之前，没有这个负担。

QK-Clip 的出现说明这个问题没有一劳永逸的答案：换了优化器（Muon）、换了注意力结构（MLA），默认做法就可能失效，得重新找一个能下手的位置。Kimi K2 报告，15.5 万亿 token 的预训练里，前 7 万步有 12.7% 的头至少被裁过一次，之后所有头的最大 logit 自己回落到 100 以下，裁剪不再触发，全程没有一次损失尖峰。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 汇聚源于 softmax 必须归一，出现在第一个 token 上，靠的是位置不是内容 | StreamingLLM §3.1、表 1 | Gu 等确认根源是归一化；本章在 Pythia 上看到把开头换成随机 token 或别的字，汇聚基本不变 | 应验 |
| 保留 4 个开头 token 就能流式生成到几百万 token | StreamingLLM | 被推理框架广泛采用；但只是不崩，答案在缓存外时准确率为 0（附录 C） | 应验，限于“不崩” |
| 将来的模型应当在预训练时加一个汇聚 token | StreamingLLM §3.3 | gpt-oss 用每头一个可学习的分母偏置实现了同样的“出口” | 以另一种形式应验 |
| 巨大激活是固定的偏置，和汇聚互为表里 | Sun 等 §3–4 | 门控注意力的 G2 让巨大激活大幅下降（1053→125），汇聚却还在；2026 年的工作认为两者同时出现主要是 pre-norm 结构的副产品 | 被修正 |
| 汇聚在足够的训练后才出现，根源是归一化 | Gu 等 | 本章小模型训练量少三个数量级，没有长出首位汇聚 | 与本章一致 |
| 输出门让模型“没有汇聚”、训练更稳、长上下文更好 | Qiu 等 | Qwen3-Next、Qwen3.5 的全局注意力层采用输出门；Kimi Linear 在 KDA 层加了低秩输出门，Kimi K3 的 MLA 层称为 Gated MLA；2026 年有工作发现门去掉了一类汇聚却增加了另一类 | 被生产采用，“无汇聚”需要限定 |
| 注意力 logit 失控可以靠 QK-Norm 解决 | ViT-22B、Wortsman 等 | Gemma 3、OLMo 2、Qwen3 采用；MLA + Muon 下失效，出现 QK-Clip（Kimi K2）、Muon Split（GLM-5）、对压缩 KV 直接归一化（DeepSeek-V4）；本章小模型上 QK-Norm 把 0.1 学习率下的最大 logit 从 17042 压到 33 | 应验，但随优化器和结构换做法 |

还有一种相反的看法值得记下：Barbero 等（2025）认为汇聚是有用的，它防止深层网络里信息被过度混合。如果是这样，门控注意力“去掉汇聚”不是治病，而是给了模型一个更好的办法来做同一件事：不必找一个 token 当垃圾桶，可以直接把不需要的输出关掉。

## 7. 和这本书的关系

一个连续工作几小时的 Agent，上下文迟早要超出模型的窗口。StreamingLLM 说明了一件事：只要不打乱模型的“注意力账本”，扔掉中间的 token 不会让模型崩溃；但它同时提醒，不崩不等于记得。被踢出窗口的东西就是没了，要找回来，得靠外部记忆（专题六）或者第 1.8 章那种“按需把旧 token 挑回来”的稀疏注意力。

汇聚也把前几章串了起来：它造成的巨大激活是低精度（第 1.3 章的 FP8）要对付的离群值；Qwen 的门控实验里，没有汇聚的模型在 YaRN 扩展后的长上下文上好得多（第 1.5 章）；第 1.9 章的混合架构里，那几层必须保留的全局注意力，正是今天加门最多的地方。

::: warning 常见误区
- **“注意力汇聚是第一个 token 的内容很重要。”** 换成随机 token 汇聚照旧；谁都不许看第 1 个 token 时，第 2 个立刻顶上。它认的是“所有人都看得见的最早位置”。
- **“StreamingLLM 让模型拥有无限长的上下文。”** 它让模型在无限长的输入上不崩，但窗口外的信息就是丢了，答案在缓存外时准确率为 0。
- **“汇聚是 softmax 特有的。”** Gu 等发现归一化的 sigmoid 注意力同样有汇聚，不归一化才没有。
- **“去掉巨大激活就去掉了汇聚。”** 门控注意力论文里，有的门去掉了巨大激活，汇聚却还在。
- **“软上限把 logit 截在 50 以内，问题就解决了。”** 它截的是 softmax 看到的分数，q、k 本身照样在长大；本章 0.1 学习率下截之前的最大值仍有 6193，损失也明显差于 QK-Norm。
- **“小模型上门控没用，说明论文夸大了。”** 本章的小模型训练量少三个数量级，没有长出大汇聚，门能改善的东西本来就少；这只说明效果依赖规模，不构成反证。
:::

## 本章结论

注意力汇聚来自一个简单的约束：注意力必须加起来等于 1。一个头没事可做时，只能把注意力倒给某个对所有人都可见、本身信息量又低的 token，于是开头的 token 成了垃圾桶。StreamingLLM 用它解释了窗口注意力为什么会崩，并发现保留几个开头 token 就能稳定地流式生成。在 Pythia-160M 上，这些现象都能复现：中间层把 10%–14% 的注意力给第 1 个 token；只留窗口时损失从 4.05 涨到 9.09，多留 1 个开头就回到 4.19；换掉开头的内容，汇聚不变；巨大激活约是中位数的 1000 倍，固定落在换行符的同一维上。

汇聚要经过足够的训练才长出来。本站的小模型只看了约 250 万个字，第一个位置上没有汇聚，注意力转而集中到句号和 `<bos>` 上（占 10.4% 的字拿走 34.7% 的注意力）。

“让注意力可以什么都不看”有好几种做法，从 softmax 加一、汇聚 token，到 gpt-oss 的分母偏置和 Qwen 的输出门。门控注意力在 15B MoE 上把第 1 个 token 的注意力从 46.7% 降到 4.8% 并改善困惑度，在 1.7B 稠密模型上还让大学习率训练不再发散、YaRN 外推后的长上下文明显更好，已被 Qwen、Kimi 的混合模型采用；在本站的小模型上，它只降低了残差流的最大值，这个规模看不到论文的主要收益。

注意力分数的尺度还会以另一种方式失控：学习率一大，q、k 越长越大，logit 涨到上万，softmax 退化。小模型上就能复现（0.1 学习率时最大 logit 17042）；QK-Norm 把它压在 33，软上限只截住了 softmax 看到的值。2025 年起，QK-Norm 成了默认做法，而 MLA 与 Muon 的组合又催生了 QK-Clip、Muon Split 和对压缩 KV 直接归一化。

## 检查理解

1. 为什么注意力汇聚通常出现在序列的第一个 token 上，而不是某个随机位置？

   <details><summary>参考答案</summary>

   softmax 要求每一行的注意力加起来等于 1，一个头没事可做时也必须把注意力分出去，最好分给一个几乎不贡献 value 的 token。这个 token 要对所有位置都可见；在因果注意力里，只有开头的 token 能被后面每一个 token 看到。所以训练中模型学会把多余的注意力倒给开头。本章在 Pythia 上把第 1 个 token 换成随机 token，汇聚几乎不变，说明它认的是位置。

   </details>

2. 本章发现“谁都不许看第 1 个 token”时模型几乎不受影响，但“只留最近 128 个 token”时损失翻倍。这两个结果怎样统一？

   <details><summary>参考答案</summary>

   汇聚的本质是“所有 query 都看得见的最早位置”。谁都看不见第 1 个 token 时，第 2 个 token 成了所有人都看得见的最早位置，立刻接替汇聚（拿到 13%）。窗口注意力则让每个 query 看到的最早位置都不同，窗口里最早的那个 token 计算时并不是汇聚，模型没有地方倒多余的注意力，分布整个变形。多留 1 个开头 token，就恢复了一个所有人都看得见的落脚点。

   </details>

3. Gu 等发现，不归一化的 sigmoid 注意力几乎没有汇聚，而归一化的 sigmoid 注意力有。这说明了什么？

   <details><summary>参考答案</summary>

   汇聚的根源不是 softmax 的指数形式，而是“注意力必须加起来等于 1”的归一化约束。只要要求归一，没事可做的头就必须把份额分给某处；不归一化时，所有分数都可以很小，头可以真正地“什么都不做”。各种“出口”设计（分母加 1、可学习的偏置、输出门）都是在保留 softmax 的同时绕开这个约束。

   </details>

4. 门控注意力论文里，G2（门放在 value 之后）让巨大激活大幅下降，却没有去掉汇聚。这对 Sun 等的解释意味着什么？

   <details><summary>参考答案</summary>

   Sun 等把巨大激活解释为汇聚背后的固定偏置，两者互为表里。G2 的结果说明两者可以分开：巨大激活降下来了，第 1 个 token 上的注意力仍约 30%。论文据此认为巨大激活不是汇聚的前提。后来的工作进一步认为两者同时出现主要是 pre-norm 结构的副产品。

   </details>

5. 在本站的唐诗小模型上，输出门只让残差流最大值下降，损失没有改善。为什么这不能当作门控注意力无效的证据？

   <details><summary>参考答案</summary>

   门控注意力的主要收益来自去掉大汇聚、稳定大规模训练和改善长上下文。论文的基线把 46.7% 的注意力给了第 1 个 token，训练量是 4000 亿 token；本站模型只训练了约 250 万个字，第一个位置上根本没有汇聚，也没有训练不稳定，门能改善的东西本来就很少。这只说明收益依赖规模和训练量。

   </details>

6. Kimi K2 为什么不用 QK-Norm，而要发明 QK-Clip？DeepSeek-V4 为什么又不需要 QK-Clip？

   <details><summary>参考答案</summary>

   QK-Norm 要对每个头的 q、k 做归一化，而 Kimi K2 用的 MLA 在推理时不显式算出每个头的 K（缓存的是压缩后的潜在向量，K 被吸收进别的矩阵），没有地方放这一步；于是改为在每步更新后检查每个头的最大 logit，超过 100 就按比例缩小这个头的 $W_q$、$W_k$。DeepSeek-V4 的注意力结构把压缩后的 KV 作为唯一的一个 KV 头直接参与打分，可以直接对 q 和这个 KV 做 RMSNorm，所以论文明确说不用 QK-Clip。

   </details>

## 参考资料

- Xiao 等，[Efficient Streaming Language Models with Attention Sinks](https://arxiv.org/abs/2309.17453)，ICLR 2024（本章按 arXiv v4）。重点：图 2、§3、表 1–3、附录 A、C。
- Gu 等，[When Attention Sink Emerges in Language Models: An Empirical View](https://arxiv.org/abs/2410.10781)，ICLR 2025。重点：§4–§7、表 4、表 6。
- Sun 等，[Massive Activations in Large Language Models](https://arxiv.org/abs/2402.17762)，COLM 2024。重点：§2–§4、表 3。
- Bondarenko 等，[Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing](https://arxiv.org/abs/2306.12929)，NeurIPS 2023。
- Miller，[Attention Is Off By One](https://www.evanmiller.org/attention-is-off-by-one.html)，博客，2023。
- Qiu 等，[Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free](https://arxiv.org/abs/2505.06708)，NeurIPS 2025 最佳论文。重点：§2.2、表 1、表 2、表 4、表 5、§4。
- OpenAI，[gpt-oss-120b & gpt-oss-20b Model Card](https://arxiv.org/abs/2508.10925)，2025——§2.2 注意力的设计。
- Zuhri 等，[Softpick: No Attention Sink, No Massive Activations with Rectified Softmax](https://arxiv.org/abs/2504.20966)，2025——几种做法的汇聚率对照。
- Barbero 等，[Why do LLMs attend to the first token?](https://arxiv.org/abs/2504.02732)，COLM 2025。
- Biderman 等，[Pythia](https://arxiv.org/abs/2304.01373)，ICML 2023——本章实验用的模型。
- Dehghani 等，[Scaling Vision Transformers to 22 Billion Parameters](https://arxiv.org/abs/2302.05442)，2023；Wortsman 等，[Small-scale proxies for large-scale Transformer training instabilities](https://arxiv.org/abs/2309.14322)，2023。
- Gemma Team，[Gemma 2](https://arxiv.org/abs/2408.00118)、[Gemma 3](https://arxiv.org/abs/2503.19786)；OLMo Team，[2 OLMo 2 Furious](https://arxiv.org/abs/2501.00656)；Qwen Team，[Qwen3 Technical Report](https://arxiv.org/abs/2505.09388)。
- Kimi Team，[Kimi K2: Open Agentic Intelligence](https://arxiv.org/abs/2507.20534)，§2.1、附录 D、E——MuonClip 与 QK-Clip；[GLM-5](https://arxiv.org/abs/2602.15763) §2.1；[DeepSeek-V4](https://arxiv.org/abs/2606.19348) §2.3.3、§2.4。
- 本章代码：<a href="/thinking-and-acting/code/attention-sink.py" download>attention-sink.py</a>、<a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（`--part sink`、`--part numerics`）；数据 `scripts/data/thinking-acting/attention-sink.json`、`attention-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only sink`。

[返回全书总览](./index.md) · 上一章：[1.5 位置编码与长上下文](./rope-yarn.md) · 下一章：[1.7 线性注意力与状态空间](./linear-attention.md)
