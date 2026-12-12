---
title: "第 1.7 章：线性注意力与状态空间——Mamba-2 与 Gated DeltaNet"
description: "把 Mamba、Mamba-2、DeltaNet 和 Gated DeltaNet 当成一条论证链来读：用固定大小的状态代替 KV 缓存，换来了什么、丢掉了什么；用可运行的代码核对“状态空间模型就是带掩码的线性注意力”这一对偶，直接考一个 32×32 的状态能记住多少对键值、能不能改写，再在唐诗语言模型上比较四种更新规则。"
pageClass: tinyllm-course
---

# 第 1.7 章：线性注意力与状态空间——Mamba-2 与 Gated DeltaNet

[全书总览](./index.md) · 上一章：[1.6 注意力汇聚与门控](./attention-sink-gating.md) · 下一章：[1.8 可训练稀疏注意力](./sparse-attention.md)

::: tip 本章学习目标
读完后，你能写出线性注意力、Mamba-2、DeltaNet、Gated DeltaNet 四种状态更新规则，并说清它们各自管“写入”“遗忘”“改写”中的哪一件；能解释 Mamba-2 的“状态空间对偶”说的是什么，为什么同一个层既能像 RNN 一样逐步算、又能像注意力一样整块算；能用“d_k 维的键最多只有 d_k 个互相正交”这个论证说明固定状态的记忆上限，以及 delta 规则真正改进的是什么；还能说出这条路线在 2025–2026 年的生产模型里落到了哪里。

**前置：** 读过[第 1.4 章](./mqa-gqa-mla.md)（KV 缓存随上下文线性增长）。线性注意力在今天模型里的位置，[TinyLLM 第 3 章](/tinyllm/architecture-evolution)用 Kimi K3 的 KDA 层介绍过。

**实践方式：** 对照 [Mamba](https://arxiv.org/abs/2312.00752)（arXiv v2）、[Mamba-2](https://arxiv.org/abs/2405.21060)（arXiv v1）、[DeltaNet 的并行化](https://arxiv.org/abs/2406.06484)（arXiv v6）、[Gated DeltaNet](https://arxiv.org/abs/2412.06464)（arXiv v3）阅读。实验在 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a> 里，`python attention-lab.py --part linear` 在 4 核 CPU 上约 30 分钟（核对与容量实验几秒钟，其余是 5 种层 × 3 个种子的语言模型）。
:::

<ThinkingActingMap :active="0" label="本章：1.7 Mamba-2 与 Gated DeltaNet" />

前几章都在给 KV 缓存“减肥”：少存几组 K、V（1.4），扔掉窗口外的 token 但留住汇聚（1.6）。这一章换一个更彻底的思路：**不存 token，只存一个固定大小的状态。** 每读一个 token，就把它的信息写进这个状态；生成时只读状态。缓存不再随上下文变长，每一步的计算也是常数。

这就是循环网络的思路，第 1.1 章说 Transformer 当年正是为了摆脱它才诞生的。它在 2023 年以 Mamba 的形式回来，在 2024–2025 年又和注意力找到了一种严格的对应关系。这一章读这条线上的四篇论文，追问一个问题：**固定大小的状态，到底能记住多少？**

## 0. 三分钟补齐：去掉 softmax 会发生什么

因果注意力的输出是 $o_t = \sum_{i\le t} \mathrm{softmax}(q_t^\top k_i)\, v_i$。如果去掉 softmax（或者换成一个可以拆开的核函数），就得到

$$
o_t = \sum_{i\le t} (q_t^\top k_i)\, v_i = \Big(\sum_{i\le t} v_i k_i^\top\Big) q_t = S_t\, q_t,\qquad S_t = S_{t-1} + v_t k_t^\top .
$$

括号里的部分 $S_t$ 是一个 $d_v\times d_k$ 的矩阵，可以随着 token 一个个累加。这就是线性注意力：训练时可以整块并行算 $(QK^\top \odot M)V$，推理时可以像 RNN 一样只维护 $S_t$。Schlag 等（2021）指出，这等价于 1990 年代的“快权重”：$S$ 是一个被输入不断改写的权重矩阵。

![四种线性层的状态更新：线性注意力只累加；Mamba-2 每步先按输入决定的比例整体遗忘；DeltaNet 先擦掉 k 方向上的旧值再写；Gated DeltaNet 两者兼有](/thinking-and-acting/figures/linear-recurrences.svg)

**怎么读这张图：** 四行只差“旧状态怎样处理”。线性注意力从不处理，只往上加；Mamba-2 乘一个标量 $\alpha_t$，所有记忆一起变淡；DeltaNet 乘 $(I-\beta_t k_tk_t^\top)$，只擦掉当前键方向上的那一份；Gated DeltaNet 两样都做。本章的实验就是比较这四行。

## 1. Mamba：选择性的压缩

### 论证

Mamba（Gu 与 Dao，2023）的出发点写在 §3.1：“序列建模的一个根本问题，是把上下文压缩进一个更小的状态。”注意力“有效但低效，因为它根本不压缩上下文”；此前的状态空间模型（S4 等）是线性时不变的，参数不随输入变，所以“无法从上下文里选择正确的信息”。

Mamba 让状态更新的参数（步长 $\Delta$、写入向量 $B$、读出向量 $C$）都由当前输入决定，这就是“选择性”。代价是不能再写成卷积，作者为此写了一个硬件感知的并行扫描内核，借鉴的正是 FlashAttention 的思路（第 1.2 章）。

### 证据

| 证据 | 结果 |
| --- | --- |
| 选择性复制（§4.1.1） | Mamba 99.8%；不带选择的 S4 只有 18.3% |
| 归纳头（§4.1.2） | 在长度 256 上训练，一直外推到 100 万长度仍然正确，“比训练时长 4000 倍”；注意力因显存只测到 $2^{14}$ |
| 零样本（表 1，Pile 3000 亿 token） | Mamba-2.8B 平均 63.3；Pythia-2.8B 59.1，Pythia-6.9B 61.7 |
| 速度（§4.5） | 推理吞吐是同规模 Transformer 的 4–5 倍 |

摘要的说法是 Mamba-3B “超过同规模的 Transformer，并与两倍规模的 Transformer 相当”。§5 的局限写得很坦白：评测“限于小模型”，更大规模上是否仍然占优“有待检验”；微调、上下文学习等“下游能力”是否同样可用，也还不知道。

## 2. Mamba-2：状态空间模型就是带掩码的注意力

### 论证

Mamba-2（Dao 与 Gu，ICML 2024）的标题是“Transformers are SSMs”。它做了一个简化：状态转移矩阵 $A$ 从对角阵退化成“标量乘单位阵”，即每个头只有一个遗忘系数 $\alpha_t$。表达能力略降，换来一个漂亮的结论（§5.3）：这种状态空间模型和一种带 1-半可分掩码的注意力**互为对偶，线性形式和二次形式完全相同**。

把上面的递推展开：

$$
o_t = \sum_{i\le t} \Big(\prod_{j=i+1}^{t}\alpha_j\Big)\, (q_t^\top k_i)\, v_i ,
$$

这正是一个“带衰减掩码”的线性注意力：$O = (QK^\top \odot L)V$，$L_{ti} = \alpha_{i+1}\cdots\alpha_t$。同一个计算有三种算法：逐步递推（$O(T)$，适合生成）、整块的二次形式（适合短序列，全是矩阵乘），以及 §6 的分块算法：块内用二次形式，块与块之间只传一个状态，大部分运算是矩阵乘，在 GPU 上快。

### 核对

本站的实验文件把四种线性层写在同一个外壳里（短卷积 → q、k、v → 状态更新 → 每头归一化 → 输出门），训练用整块的并行写法，另写一个逐步递推作为参照。DeltaNet 一类的并行写法要解一个下三角方程组，这是 DeltaNet 论文 §3.2 的 UT 变换做的事：

::: info 本章代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/attention-lab.py)），模型的其余部分见[第 1.4 章 §2](./mqa-gqa-mla.md)。输出来自 torch 2.14.1+cpu。
:::

<<< @/public/thinking-and-acting/code/attention-lab.py#linear-mixer

<<< @/public/thinking-and-acting/code/attention-lab.py#linear-duality

```text
N：并行 vs 递推 最大差 2.0e-15；分块 vs 递推 1.8e-15
M：并行 vs 递推 最大差 9.4e-16；分块 vs 递推 2.5e-16
D：并行 vs 递推 最大差 5.6e-16
G：并行 vs 递推 最大差 3.7e-16
```

三种算法在 float64 下差在 $10^{-15}$ 量级：对偶不是近似，是同一个函数的三种算法。这也说明了 Mamba-2 引言里那句话的含义：“计算状态空间模型的不同方法，可以看成结构化矩阵上的不同矩阵乘法算法。”

### 证据

| 证据 | 结果 |
| --- | --- |
| 速度（§9.3） | 比 Mamba 的扫描内核快 2–8 倍；序列 2K 起比 FlashAttention-2 快，16K 时快 6 倍；状态维度从 16 加到 64、256 几乎不变慢 |
| 联想回忆 MQAR（§9.1） | Mamba-1 很吃力，Mamba-2 在所有设置下都表现良好；状态维度越大越好 |
| 零样本（表 1） | Mamba-2-2.7B 平均 60.2，Mamba-2.8B 59.9，Pythia-2.8B 55.7（这张表多了一项评测，平均分不能和 Mamba 论文的表直接比） |
| 混合（表 2，3.5 亿参数、48 层） | 0 层注意力 8.60；6 层注意力 **8.26**（最好）；24 层 8.50；纯 Transformer 8.68 |

最后一行是这篇论文对后来影响最大的发现：“大约 10% 的层用注意力最好”。作者的假设是，注意力层充当了检索机制，模型不必把所有上下文都压进状态里。§10.3 也承认，SSD “不能推广标准的 softmax 注意力”，复制和上下文学习仍是开放问题。

## 3. 一个固定的状态能记住多少

### 论证

这个问题有一个干净的答案。Schlag 等（2021）§4.1：$d_k$ 维空间里最多只有 $d_k$ 个互相正交的向量，“存储超过 $d_k$ 个关联就会产生检索错误”。Zoology（Arora 等，2023）把它变成了测量：门控卷积类模型（Hyena、H3、RWKV 等）和注意力的困惑度差距，82% 来自“联想回忆”的那些 token（前文出现过的二元组再次出现），而它们只占 6.4%。Based（Arora 等，2024）给出下界：任何因果的循环模型，要解多查询联想回忆，状态至少需要 $\Omega(N)$ 比特。

### 直接考状态

不训练任何模型，直接往一个 $32\times32$ 的状态里依次写入 $n$ 对随机的（键，值），都是 32 维单位向量，写完逐个用键去查，看取回的向量离哪个值最近：

<<< @/public/thinking-and-acting/code/attention-lab.py#linear-capacity

```text
取回正确的比例          8    16    24    32    48    64    96   ← 写入的对数
softmax（KV 缓存）  100%  100%  100%  100%  100%  100%  100%
线性（求和）          100%  100%  100%   99%   92%   83%   62%
衰减              100%   99%   91%   77%   53%   39%   26%
delta           100%   98%   92%   82%   60%   46%   30%
门控 delta        100%   90%   72%   55%   38%   28%   18%
```

![左：往 32×32 的状态里依次写入随机键值对再查询，KV 缓存始终 100%，求和规则在 32 对以内几乎全对、96 对时 62%，衰减与 delta 更早下降，门控 delta 最低；右：4 层唐诗语言模型的验证损失，完整注意力最低，线性注意力最高，其余三种接近](/thinking-and-acting/figures/linear-lab-results.svg)

**怎么读这张图：** 左图横轴是写进去的对数，红色虚线是键的维度 32。黑线是注意力的做法：所有键值都原样留在缓存里，查询时用 softmax 挑出最匹配的那个，写多少都能取回。另外四条都是同一个 $32\times32$ 的矩阵。

结果有一处和直觉相反：**只论“一次写入、事后查询”，最简单的求和规则反而最好。** 32 对以内它几乎全对，过了 32 对才开始掉，正是 Schlag 的容量论证。衰减（$\alpha=0.95$）让早写的记忆变淡，越早写的越难取回，这就是 Gated DeltaNet 论文 §3.2 的小标题“衰减损害记忆保持”。delta 规则（$\beta=1$）每写一次都把当前键方向上的旧内容擦掉；键不正交时，这一擦会顺带擦掉前面写进来的一部分，所以它也不如求和。

那 delta 规则好在哪里？换一个任务：同一个键先后写两个不同的值，查询时应当得到新值。

<<< @/public/thinking-and-acting/code/attention-lab.py#linear-overwrite

```text
线性（求和）：改写后查询，取回的主要是新值的比例 1%
delta：改写后查询，取回的主要是新值的比例 93%
```

求和规则把新旧两个值叠在一起，几乎从来取不回干净的新值；delta 规则先擦后写，93% 的时候取回的主要是新值。这正是 DeltaNet 论文的说法：$\beta=1$ 时 $I - kk^\top$ 是一个投影，“擦掉一个子空间的信息，保留其余 $d-1$ 个子空间”，是“更有针对性的遗忘”。

所以四种规则分工各不相同：求和擅长“只写不改”；衰减擅长丢掉过时的东西，代价是记不久；delta 擅长定点改写；门控 delta 两者兼有，代价是在“一次写入大量信息”这种测试里最吃亏。哪一个更好，要看数据里“改写”和“长期保存”哪个更重要。语言建模更像前者还是后者？下一节用训练来回答。

这个实验的边界：键是随机向量，$\alpha$、$\beta$ 是固定的；训练好的模型可以学会让键更接近正交、按需调节 $\alpha$ 和 $\beta$，所以真实模型的容量会比这里好，但上限仍在 $d_k$ 附近。

## 4. DeltaNet 与 Gated DeltaNet

### 论证

DeltaNet 的更新规则来自 Schlag 等（2021），可以读成对 $\tfrac12\|S k_t - v_t\|^2$ 做一步梯度下降：先用旧状态预测 $k_t$ 对应的值，再按误差修正。它当年只能逐步训练。Yang 等（2024）用 WY 表示和 UT 变换把它改写成分块并行的形式，第一次在 13 亿参数上训练。他们的局限一节写道：DeltaNet 的长度泛化有限，“我们猜测是因为它缺少显式的衰减”。

Gated DeltaNet（Yang、Kautz、Hatamizadeh，ICLR 2025）补上了这一点。论文的论证很对称：Mamba-2 的门让“所有键值关联被同等地遗忘”，DeltaNet “缺少快速清除过时信息的能力”；两者“互补，门负责快速擦除，delta 规则负责定点更新”。

$$
S_t = S_{t-1}\big(\alpha_t (I - \beta_t k_tk_t^\top)\big) + \beta_t v_tk_t^\top .
$$

### 证据

| 证据（13 亿参数，FineWeb-Edu 1000 亿 token） | Mamba2 | DeltaNet | Gated DeltaNet |
| --- | --- | --- | --- |
| 大海捞针 S-NIAH-1（8K，表 2） | 30.4 | **98.8** | 91.8 |
| S-NIAH-2（4K，表 2） | 56.2 | 18.6 | **92.2** |
| 常识推理平均（表 3） | 54.89 | 52.14 | **55.32** |
| WikiText 困惑度（表 3） | 16.56 | 17.71 | **16.42** |

*表：摘自 Gated DeltaNet 表 2、表 3。同表的 Transformer++ 平均 52.25；加上滑动窗口注意力的混合版本 H1 平均 56.40。*

S-NIAH 的两行很能说明上一节的分工：S-NIAH-1 只要找一个密钥，DeltaNet 不遗忘，8K 时仍有 98.8；Mamba2 的衰减让它掉到 30.4。S-NIAH-2 的干扰更多，DeltaNet 在 4K 时只剩 18.6，需要遗忘来清理，门控版本保住了 92.2。但门控版本在更难的 S-NIAH-3 上 4K 时也只有 27.6：固定状态的上限还在。

## 5. 在唐诗语言模型上

把四种线性层和完整注意力分别搭成 4 层的语言模型（所有层都带同样的短卷积，其余与第 1.4 章相同，3 个种子）：

<<< @/public/thinking-and-acting/code/attention-lab.py#linear-lm

```text
完整注意力          参数 1,050,496  验证损失 4.488（4.484～4.494）
线性注意力          参数 1,120,304  验证损失 4.651（4.640～4.658）
Mamba-2 式衰减    参数 1,120,304  验证损失 4.519（4.473～4.584）
DeltaNet       参数 1,120,304  验证损失 4.513（4.504～4.528）
Gated DeltaNet 参数 1,120,304  验证损失 4.509（4.500～4.524）
```

三点：

- **纯线性注意力差得最多**（+0.16），尽管参数还多了约 7%（线性层多了门和 $\alpha$、$\beta$ 的投影）。只加不减的状态里，每首诗的内容都和前面几首叠在一起。
- **衰减或 delta 都能把差距缩到 0.02–0.03**，三者之间分不开；Mamba-2 式衰减的种子波动最大。在语言建模里，“丢掉旧东西”和“定点改写”都比“一直累加”重要，这和上一节“一次写入”测试的排序正好相反。
- **完整注意力仍然最好。** 上下文只有 128 个字，KV 缓存本来就不大，固定状态在这里没有效率优势，只剩记忆上的劣势。线性层的优势要在长上下文、逐 token 生成时才体现，CPU 上的这个实验看不到。

实验的边界：4 层、宽 128，600 步，上下文 128；没有测长上下文。检索类任务放到第 1.9 章，在混合架构里一起比较。

## 6. 用 2026 年的眼光核对

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| Mamba-3B 与两倍规模的 Transformer 相当 | Mamba 摘要 | NVIDIA 与原作者合作的 8B、3.5 万亿 token 对照中，纯 SSM 在需要复制和上下文学习的任务（5-shot MMLU、电话簿）上落后 | 在小规模、语言建模上成立 |
| SSM 与带掩码的注意力对偶 | Mamba-2 §5 | 给了线性注意力一族一个统一的视角；DeltaNet、GDN、KDA 也都用分块算法训练（分块训练本身早于 Mamba-2，如 GLA） | 应验 |
| 约 10% 的注意力层最好 | Mamba-2 §9.2.3 | 8B 的 Mamba-2-Hybrid（7% 注意力）在 12 项标准任务上全部超过同规模 Transformer；生产模型多取 3:1 到 9:1 | 应验，比例因模型而异 |
| 固定状态有容量上限 | Schlag §4.1、Based 定理 3.1 | 至今没有被绕开；Kimi Linear 写道“长上下文检索仍是纯线性注意力的主要瓶颈” | 应验 |
| 门和 delta 互补 | Gated DeltaNet | Qwen3-Next、Qwen3.5 用 Gated DeltaNet 与注意力 3:1 混合；Kimi Linear 把门改成逐通道（KDA），Kimi K3 用 69 层 KDA 加 24 层 MLA | 被生产采用 |
| 线性注意力可以取代全注意力 | 这一路线的远期目标 | MiniMax 在 M2 上放弃混合、回到全注意力，理由之一是更大规模下多跳推理明显变差；2026 年 Qwen 把那 25% 的全局层换成了稀疏注意力，而不是去掉 | 没有发生 |

Mamba-3（ICLR 2026）把状态改成复数、加入多输入多输出，在 15 亿参数上比 Gated DeltaNet 高约 0.6 分，等于承认了 Mamba-2 的标量 $A$ 牺牲了表达能力。这条路线仍在改进“同样大小的状态记得更好”，没有改变“状态大小固定”这个前提。

## 7. 和这本书的关系

Agent 需要的记忆有两种。一种是“大意”：这个任务在做什么，刚才的计划是什么；另一种是“原样”：上一次工具调用返回的订单号、文件路径、报错的第 37 行。固定大小的状态擅长前一种，第 3 节的实验说明它在后一种上有硬上限，写入的东西一多，就取不回原样。

这就是为什么没有一个生产模型完全去掉注意力。第 1.9 章会看到，几乎所有混合架构都是“大部分层用线性注意力记大意，少数几层用完整或稀疏的注意力查原样”。这和专题五 Agent 记忆的层级结构惊人地相似：工作记忆是压缩的，外部记忆是原样可查的。

::: warning 常见误区
- **“线性注意力是注意力的近似。”** 它是一种不同的模型，训练时就按这个结构学；对偶说明它和带衰减掩码的线性注意力是同一个函数，不是 softmax 注意力的近似。
- **“状态空间模型能记住任意长的上下文。”** 状态大小固定，$d_k$ 维的键最多 $d_k$ 个互相正交；本章实验里求和规则过了 32 对才开始丢，衰减、delta 和门控 delta 在 16–24 对就已经开始丢。
- **“delta 规则让状态容量更大。”** 一次写入大量随机键值时，它不如简单求和；它的优势是改写同一个键时能取回新值（93% 对 1%）。
- **“Mamba 已经证明可以不要注意力。”** 8B 规模的对照里纯 SSM 在复制和上下文学习任务上落后；生产模型都保留了一部分注意力层。
- **“线性层在任何长度上都更快。”** 短序列上注意力更快（Mamba-2 §9.3 承认 2K 左右训练可能不如 Transformer 高效）；优势在长上下文和逐 token 生成。
:::

## 本章结论

线性注意力一族用一个固定大小的状态代替 KV 缓存。Mamba 让状态更新依赖输入，获得了“选择”的能力；Mamba-2 把转移矩阵简化为标量，证明这类模型与带衰减掩码的注意力互为对偶，同一个计算可以逐步递推、整块计算或分块计算，三者在本站的代码里差 $10^{-15}$。DeltaNet 把写入改成“先擦后写”，Gated DeltaNet 再加上门控遗忘。

固定状态的上限可以直接量出来：往 $32\times32$ 的状态里写随机键值，求和规则过了 32 对开始丢，衰减和两种 delta 规则更早，KV 缓存则始终全对。四种规则分工不同：求和最适合“只写不改”，衰减会忘掉早期内容，delta 规则在改写同一个键时 93% 能取回新值（求和只有 1%）。在唐诗语言模型上，纯线性注意力比完整注意力差 0.16，加上衰减或 delta 后差距缩到 0.02–0.03，但仍未追平。

到 2026 年，这条路线进入了生产，但都是以混合的形式：Gated DeltaNet 或 KDA 占大多数层，少数层保留完整或稀疏的注意力来检索原样信息。

## 检查理解

1. 去掉 softmax 以后，注意力为什么可以写成一个固定大小的状态？这个状态的大小由什么决定？

   <details><summary>参考答案</summary>

   没有 softmax 时，$o_t = \sum_{i\le t}(q_t^\top k_i)v_i = (\sum_{i\le t} v_ik_i^\top)q_t$，括号里的和可以随 token 逐个累加，得到 $S_t = S_{t-1} + v_tk_t^\top$。状态是 $d_v\times d_k$ 的矩阵，大小只由键和值的维度（以及头数）决定，与读过多少 token 无关。

   </details>

2. Mamba-2 说状态空间模型和注意力“对偶”。在本章的代码里，这个对偶体现为什么？为什么它在工程上重要？

   <details><summary>参考答案</summary>

   同一个层有三种算法：逐步递推、整块的带掩码矩阵（$O = (QK^\top\odot L)V$）、分块（块内二次形式、块间传状态），在 float64 下结果相差 $10^{-15}$ 量级。工程上的意义是：训练时可以用分块算法，让大部分运算变成 GPU 擅长的矩阵乘；生成时用递推，每步常数时间、常数显存。

   </details>

3. 在“一次写入、事后查询”的实验里，求和规则比 delta 规则好；在语言模型上，delta 规则比求和规则好得多。怎样解释这两个结果？

   <details><summary>参考答案</summary>

   一次写入随机键值时，键不正交，delta 规则每写一次都擦掉当前键方向上的旧内容，顺带损坏前面写入的关联；求和规则只是叠加，32 对以内串扰不大。语言建模则不断有新信息覆盖旧信息（新的一首诗、新的一句），需要遗忘或改写；只加不减的状态会把前面几首诗的内容都叠在一起。delta 规则在改写同一个键时 93% 能取回新值，求和只有 1%，这种能力在语言建模里更重要。

   </details>

4. Gated DeltaNet 论文表 2 里，DeltaNet 在 S-NIAH-1（8K）上 98.8、在 S-NIAH-2（4K）上只有 18.6，Mamba2 则正好相反。这对应本章说的哪种分工？

   <details><summary>参考答案</summary>

   S-NIAH-1 只要找一个密钥，干扰少，需要的是“长期保存”：DeltaNet 不遗忘，所以好；Mamba2 的衰减让早期信息变淡，所以 8K 时掉到 30.4。S-NIAH-2 干扰多，需要清理过时信息：DeltaNet 没有遗忘机制，状态被塞满；Mamba2 的衰减反而有帮助。Gated DeltaNet 同时有两种机制，在两项上都保持在 90 以上。

   </details>

5. 为什么 2025–2026 年的生产模型都没有完全去掉注意力？

   <details><summary>参考答案</summary>

   固定状态有容量上限（$d_k$ 维最多 $d_k$ 个正交键，Based 证明解联想回忆需要 $\Omega(N)$ 比特的状态），精确检索原样信息的任务总会超出它。大规模对照里纯 SSM 在复制和上下文学习上落后，MiniMax 发现混合模型在多跳推理上变差。所以生产模型用线性层承担大多数层，保留约四分之一到十分之一的完整或稀疏注意力层来做检索。

   </details>

## 参考资料

- Gu 与 Dao，[Mamba: Linear-Time Sequence Modeling with Selective State Spaces](https://arxiv.org/abs/2312.00752)，COLM 2024。重点：§3.1、§4、§5。
- Dao 与 Gu，[Transformers are SSMs: Generalized Models and Efficient Algorithms Through Structured State Space Duality](https://arxiv.org/abs/2405.21060)，ICML 2024。重点：§5.3、§6、§9、§10。
- Schlag、Irie 与 Schmidhuber，[Linear Transformers Are Secretly Fast Weight Programmers](https://arxiv.org/abs/2102.11174)，ICML 2021。重点：§3.1、§4.1、§4.2。
- Yang 等，[Parallelizing Linear Transformers with the Delta Rule over Sequence Length](https://arxiv.org/abs/2406.06484)，NeurIPS 2024。重点：§3、表 1、§5.3。
- Yang、Kautz 与 Hatamizadeh，[Gated Delta Networks: Improving Mamba2 with Delta Rule](https://arxiv.org/abs/2412.06464)，ICLR 2025。重点：§3、表 2、表 3。
- Arora 等，[Zoology: Measuring and Improving Recall in Efficient Language Models](https://arxiv.org/abs/2312.04927)，ICLR 2024；Arora 等，[Simple linear attention language models balance the recall-throughput tradeoff](https://arxiv.org/abs/2402.18668)，ICML 2024。
- Waleffe 等，[An Empirical Study of Mamba-based Language Models](https://arxiv.org/abs/2406.07887)，2024。
- Kimi Team，[Kimi Linear: An Expressive, Efficient Attention Architecture](https://arxiv.org/abs/2510.26692)，2025。
- Lahoti 等，[Mamba-3](https://arxiv.org/abs/2603.15569)，ICLR 2026。
- TinyLLM [第 3 章：架构演进](/tinyllm/architecture-evolution)——Kimi K3 的 KDA 与 MLA 混合。
- 本章代码：<a href="/thinking-and-acting/code/attention-lab.py" download>attention-lab.py</a>（`--part linear`）；实验汇总 `scripts/data/thinking-acting/attention-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only linear`。

[返回全书总览](./index.md) · 上一章：[1.6 注意力汇聚与门控](./attention-sink-gating.md) · 下一章：[1.8 可训练稀疏注意力](./sparse-attention.md)
