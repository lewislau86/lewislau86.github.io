---
title: "第 1.2 章：FlashAttention——精确注意力与显存读写"
description: "把 FlashAttention 论文当成一篇论证来读：它为什么说注意力慢在搬运而不在计算，定理 2 的 Θ(N²d²/M) 在什么前提下成立；用可运行的逐块记账检验定理、重算的代价和图 2 的 9 倍，再看四年后它的判断哪些应验了。"
pageClass: tinyllm-course
---

# 第 1.2 章：FlashAttention——精确注意力与显存读写

[全书总览](./index.md) · 上一章：[1.1 Transformer](./transformer.md) · 下一章：[1.3 FlashAttention 2–4](./flashattention-2-4.md)

::: tip 本章学习目标
读完后，你能说出论文的核心论证：注意力慢在 HBM 读写而不在 FLOPs，以及它依赖的两个前提（计算比显存快得多、SRAM 容量 $M$ 远大于 $d^2$）；能用定理 2 估算一次注意力要搬多少数据，并说明它的常数和适用范围；能读懂图 2 和表 1–6 各自证明了什么，哪些对比的基线偏弱；还能说出作者在 2022 年列出的几条局限（难写、单卡、注意力以外的 IO 感知），后来分别被谁接住了。

**前置：** 读过[第 1.1 章 §3](./transformer.md)（$n<d$ 的前提怎样翻转）。online softmax、分块注意力和反向只存每行一个数，[TinyLLM 第 29 章](/tinyllm/attention-kernels)已经逐行实现并和 PyTorch 对齐过，本章不再从头推导。

**实践方式：** 对照[原论文](https://arxiv.org/abs/2205.14135)（本章按 arXiv v2）的 §3、图 2、表 1–6 和附录 B、E 阅读。配套代码 <a href="/thinking-and-acting/code/flashattention.py" download>flashattention.py</a> 需要 `torch`，4 核 CPU 约 10 秒跑完；它把论文的算法 0、1、3、4 逐块写出来并记账，不测 GPU 速度。
:::

<ThinkingActingMap :active="0" label="本章：1.2 FlashAttention" />

第 1.1 章结尾留下一个问题：$n<d$ 这个前提翻转以后，注意力的 $n^2$ 项成了长上下文的主要开销。2022 年以前，研究者对这个问题的标准回答是**少算一点**：稀疏注意力、低秩近似、核方法，各种“近似注意力”把 $O(n^2)$ 的计算量降到 $O(n\log n)$ 甚至 $O(n)$。论文数得出来的就有十几种。

可它们几乎都没有进入主流模型。Tri Dao 等人在这篇论文里给出的解释是：诊断错了。注意力在 GPU 上慢，主要不是因为算得多，而是因为**搬得多**。FLOPs 降下来了，搬运没降，墙钟时间就不会快。

这一章先读这个论证，再把论文的定理 2 写成能运行的记账程序，看看“搬得多”到底是多少、在什么前提下成立。

## 0. 三分钟补齐零件

![GPU 的存储层级：寄存器和 SRAM 小而快，HBM 大而慢，CPU 内存更慢](/tinyllm/figures/gpu-memory-hierarchy.svg)

*图：GPU 的存储层级，由 TinyLLM 配图脚本生成。论文只区分两级：HBM（片外显存）和 SRAM（每个 SM 的片上存储）。*

| 零件 | 论文位置 | 一句话 | 在哪里动手 |
| --- | --- | --- | --- |
| 两级存储 | §2.1 | A100：HBM 40–80GB、1.5–2.0TB/s；SRAM 每个 SM 192KB、共 108 个 SM，带宽约 19TB/s | [TinyLLM 第 29 章 §1](/tinyllm/attention-kernels) |
| 分块 + 带缩放的 softmax | §3.1 | 每行维护“目前最大值 $m$、指数和 $\ell$”，新块来了先把旧结果按 $e^{m_{\text{旧}}-m_{\text{新}}}$ 缩放 | [TinyLLM 第 29 章 §3–4](/tinyllm/attention-kernels) |
| 重算 | §3.1、附录 B.2 | 反向不读 $N\times N$ 的 $P$，用存下的 $\ell$、$m$ 在片上把 $S$、$P$ 重算一遍 | [TinyLLM 第 29 章 §6](/tinyllm/attention-kernels) |
| 融合成一个内核 | §3.1 | 读 Q、K、V，算 S、softmax、乘 V，写 O，全在一个 CUDA 内核里完成 | [TinyLLM 第 29 章 §7](/tinyllm/attention-kernels) |

记号沿用论文：$N$ 是序列长度，$d$ 是每个头的维度，$M$ 是 SRAM 能放多少个元素。

## 1. 2022 年的局面：省下的 FLOPs 没有变成时间

论文引言对此前工作的诊断只有一句：近似注意力方法“关注减少 FLOPs（而 FLOPs 未必和墙钟时间相关），往往忽视了访存（IO）的开销”（§1，笔者译）。

表 3 的 Long-Range Arena 结果可以佐证这一点。在 1K–4K 的序列上，近似方法相对标准 Transformer 的加速只有 1.3 到 2.5 倍（Reformer 1.3 倍，Performer 1.8 倍，Linformer 2.5 倍），其中多数的平均准确率还掉了 0.4 到 4.4 个点（Linear Attention 是例外，高 0.3）；精确计算的 FlashAttention 有 2.4 倍加速，准确率不降。

online softmax 本身也不是这篇论文发明的。它的来历值得理清，因为这能看出 FlashAttention 真正新在哪里：

| 工作 | 做了什么 | 目的 |
| --- | --- | --- |
| Milakov 与 Gimelshein，2018 | 单遍扫描同时维护最大值和归一化因子，把 softmax 的访存从每元素 4 次降到 3 次 | **省访存**，但全文没有提到注意力 |
| Rabe 与 Staats，2021 | 把同一招用在注意力上，配合梯度检查点，16K 序列的显存占用降到 1/59（推理）、1/32（训练） | **省显存**；速度反而慢了 8%～35%（TPU） |
| FlashAttention，2022 | 分块 + 重算 + 融合成一个 CUDA 内核，并给出 IO 复杂度的上下界 | **省时间**：搬运少了，墙钟时间就少了 |

论文附录 B.5 专门和 Rabe 与 Staats 比较，说得很直接：对方关注的是“总的显存占用”，自己关注的是“减少访存次数”，所以对方“速度相当或略慢”，自己快 2–4 倍。**同一个算法技巧，换一个成本模型来衡量，结论就完全不同。** 这才是这篇论文的贡献。

## 2. 核心论证：搬运决定时间

论证分三步：

1. **前提：** 在现代 GPU 上，计算速度已经远超显存速度，Transformer 里大多数操作受访存限制（§1）。softmax 这类归约、掩码和 dropout 这类逐元素操作，都是算得很少、读写很多（§2.1）。
2. **目标：** “避免把注意力矩阵读出、写回 HBM”（§1）。为此要做到两件事：不看完整一行也能算 softmax（分块），反向不存那张大表（重算）。
3. **结论：** 定理 2 给出搬运量，命题 3 证明它在一定意义上不能更好。

![左：标准实现把 N×N 的 S 和 P 都写回 HBM 再读出，三次往返；右：FlashAttention 把 Q、K、V 分块送进 SRAM，S、P 只在片上出现，代价是反向要重算](/thinking-and-acting/figures/flashattention-io-ledger.svg)

**怎么读这张图：** 左边的 HBM 里多了两张 $N\times N$ 的表，这就是 $\Theta(N^2)$ 的来源，和 SRAM 有多大无关。右边 HBM 里只剩输入、输出和每行两个数，SRAM 越大，分块越大，K、V 之外的东西被反复读写的次数越少。

**定理 2**（§3.2）：设 $d \le M \le Nd$。标准注意力需要 $\Theta(Nd + N^2)$ 次 HBM 访问，FlashAttention 需要 $\Theta(N^2d^2M^{-1})$ 次。

论文的解释是：$d$ 通常取 64–128，$M$ 约 100KB，$d^2$ 比 $M$ 小很多倍，所以 FlashAttention 的访问次数少得多。**命题 3** 补了一个下界：对 $[d, Nd]$ 范围内的所有 $M$，不存在用 $o(N^2d^2M^{-1})$ 次 HBM 访问计算精确注意力的算法。

决定性的证据是图 2 左，GPT-2 medium（序列长 1024，头维度 64，16 个头，batch 64），A100 上一次前向加反向：

| | 标准注意力 | FlashAttention |
| --- | --- | --- |
| GFLOPs | 66.6 | **75.2** |
| HBM 读写（GB） | 40.3 | **4.4** |
| 运行时间（ms） | 41.7 | **7.3** |

*表：摘自论文图 2 左。*

FLOPs 多了 13%，读写少了 9 倍，时间少了 5.7 倍。论文的结论是：“HBM 访问是影响运行时间的首要因素。”

这里要记住论证依赖的两个前提，后面会分别检验：

- **R1 访存是瓶颈。** 证据是这一组 A100、$d=64$、$N=1024$ 的测量。
- **R2 $d^2 \ll M$。** 定理 2 的优势全部来自这个比值。

## 3. 把定理 2 算成数字

定理 2 是一个渐近结论，$\Theta$ 里藏着常数。要知道它在具体尺寸上意味着什么，最直接的办法是把算法照抄下来，每搬一次数据记一笔账。

::: info 本章代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/flashattention.py" download>flashattention.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/flashattention.py)），单独复制一段可能缺少 `import` 或前面定义的变量。输出来自 torch 2.14.1+cpu。
:::

记账本只记 HBM 和 SRAM 之间搬了多少个元素，片上算多少次不管：

<<< @/public/thinking-and-acting/code/flashattention.py#ledger

算法 1 照论文逐行写，行号注在旁边。外层按 K、V 的块走，内层按 Q 的块走，$O$、$\ell$、$m$ 每走一步都从 HBM 读进来、更新、再写回去：

<<< @/public/thinking-and-acting/code/flashattention.py#algorithm1

先确认它是精确的。用 float64 和 PyTorch 自动求导的结果比，换三种 SRAM 大小（块的形状随之变化），连反向一起：

<<< @/public/thinking-and-acting/code/flashattention.py#exact

```text
SRAM 放   512 个元素（块 (4, 4)）：输出最大误差 7.2e-16，梯度最大误差 1.2e-15
SRAM 放  2048 个元素（块 (16, 16)）：输出最大误差 6.7e-16，梯度最大误差 8.9e-16
SRAM 放  8192 个元素（块 (32, 64)）：输出最大误差 6.7e-16，梯度最大误差 8.9e-16
```

误差都在 float64 的舍入量级。这是 FlashAttention 和此前近似方法最根本的区别：**它不改变结果，只改变搬运顺序。**

现在固定 $N=1024$、$d=64$，只改 SRAM 能放的元素数 $M$，数前向的 HBM 读写：

<<< @/public/thinking-and-acting/code/flashattention.py#theorem2

```text
M =   1024（块    (4, 4)）  标准  4.46M  Flash 51.58M  Flash ÷ (N²d²/M) = 12.30
M =   2048（块    (8, 8)）  标准  4.46M  Flash 25.89M  Flash ÷ (N²d²/M) = 12.34
M =   4096（块  (16, 16)）  标准  4.46M  Flash 13.04M  Flash ÷ (N²d²/M) = 12.44
M =   8192（块  (32, 32)）  标准  4.46M  Flash  6.62M  Flash ÷ (N²d²/M) = 12.63
M =  16384（块  (64, 64)）  标准  4.46M  Flash  3.41M  Flash ÷ (N²d²/M) = 13.01
M =  32768（块 (64, 128)）  标准  4.46M  Flash  1.80M  Flash ÷ (N²d²/M) = 13.77
M =  65536（块 (64, 256)）  标准  4.46M  Flash  1.00M  Flash ÷ (N²d²/M) = 15.28
```

![左：N=1024、d=64 时，FlashAttention 的前向读写随 SRAM 容量成反比下降，约等于 12·N²d²/M，与标准实现在 M≈3d² 处持平；右：M 固定时，d=32、64、128、256 的读写分别是标准实现的 7%、26%、96%、368%](/thinking-and-acting/figures/flashattention-io-sweep.svg)

**怎么读这张图：** 左图两条线都是记账的结果，横轴每格翻一倍。蓝线斜率是 −1：SRAM 翻倍，搬运减半，这就是定理 2 里的 $M^{-1}$。橙线是标准实现，不随 $M$ 变化。右图下一节再看。

三件事可以从这里读出来。

**常数大约是 12。** 来源很具体：$B_c = M/4d$，外层要走 $N/B_c = 4dN/M$ 圈；每一圈，内层把 $Q$、$O$ 各读一遍、$O$ 写一遍，共 $3Nd$ 个元素。乘起来正是 $12N^2d^2/M$。$M$ 大了以后比值升到 15，是 $\Theta$ 里被忽略的 $Nd$ 项开始显形。第 1.3 章会看到，FlashAttention-2 换了循环顺序，把 $O$ 留在片上，这个常数随之变小。

**有一个持平点。** 标准实现最省也要 $4N^2$ 量级（写 $S$、读 $S$、写 $P$、读 $P$）。令 $12N^2d^2/M = 4N^2$，得到 $M = 3d^2$。$d=64$ 时是 12288 个元素：SRAM 比这小，分块反而搬得更多。论文的定理没有错，它说的是阶；但在具体硬件上划不划算，取决于这个常数。

**阶没有变。** FlashAttention 仍然是平方级的：

<<< @/public/thinking-and-acting/code/flashattention.py#n-sweep

```text
N =  512：标准 4.50 个 N²，Flash 1.53 个 N²，标准 ÷ Flash = 2.9
N = 1024：标准 4.25 个 N²，Flash 1.34 个 N²，标准 ÷ Flash = 3.2
N = 2048：标准 4.12 个 N²，Flash 1.15 个 N²，标准 ÷ Flash = 3.6
N = 4096：标准 4.06 个 N²，Flash 1.05 个 N²，标准 ÷ Flash = 3.9
```

两种做法的读写都约等于“若干个 $N^2$”，序列长 4 倍，搬运多 16 倍。FlashAttention 把 $N^2$ 前面的系数从约 4 降到约 1（这里 $M$ 取 51200，相当于 100KB 的 16 位数据），没有把平方变成线性。论文标题里的 “Memory-Efficient” 指的是**额外显存**从 $O(N^2)$ 降到 $O(N)$（定理 1），不是计算量或搬运量变成线性。

## 4. 第二个前提：$d^2 \ll M$

图右边那一栏把头维度从 32 加到 256，SRAM 大小不变：

<<< @/public/thinking-and-acting/code/flashattention.py#head-dim

```text
N=4096，d= 32：d²/M =  0.02  块  (32, 400)  Flash 读写是标准做法的  7.3%
N=4096，d= 64：d²/M =  0.08  块  (64, 200)  Flash 读写是标准做法的 25.9%
N=4096，d=128：d²/M =  0.32  块 (100, 100)  Flash 读写是标准做法的 96.4%
N=4096，d=256：d²/M =  1.28  块   (50, 50)  Flash 读写是标准做法的 368.1%
```

$d$ 翻倍，块的边长减半，外层的圈数翻倍，每圈搬的 $Nd$ 也翻倍，读写涨 4 倍。到 $d=128$，按论文算法 1 的块大小公式，在 100KB 的 SRAM 里已经几乎省不下前向的读写；$d=256$ 时反而多搬 2.7 倍。

论文自己的测量和这个推算方向一致。附录 E.5 写道：A100 上 $d=128$ 时加速比 $d=64$ 小，原因是“块更小”；SRAM 更小的 T4 加速也更小，“与 IO 复杂度分析相符”。实际的 GPU 内核不会照搬算法 1 的块公式，会针对每个 $d$ 手工选块（FlashAttention-2 §3.3 写明块大小在 $\{64,128\}\times\{64,128\}$ 里按 $d$ 和共享内存手调），但 $d^2/M$ 这个比值的约束一直在。

这个前提在后来的模型里越来越紧。H100 每个 SM 的共享内存是 228KB，比 A100 大，但 DeepSeek-V3 的 MLA 在训练和预填充时，Q、K 的头维度是 192（128 + 64 的位置部分），推理时把矩阵吸收进去以后更是 576（第 1.4 章）；FlashAttention-4 的论文专门为 $(192, 128)$ 这种不对称的头维度做了测试。**一个算法的优势写在定理的哪个比值里，硬件和模型就会在哪个比值上给它出题。**

## 5. 重算：多算 FLOPs，换少搬数据

前向只存了 $O$ 和每行的 $\ell$、$m$，反向要用 $P$ 时就在片上重算。算法 4 的关键一步来自附录 B.2：$\mathrm{d}S$ 的每一行需要 $D_i = \sum_j P_{ij}\,\mathrm{d}P_{ij}$，看起来要读整行 $P$；但它等于 $\mathrm{d}O_i \cdot O_i$，两个长度为 $d$ 的向量的点积。

<<< @/public/thinking-and-acting/code/flashattention.py#algorithm4

第 3 节的梯度误差 $10^{-15}$ 已经确认它是精确的。现在按图 2 的设置记一次完整的前向加反向账（$M$ 取 51200，即“约 100KB、16 位”）：

<<< @/public/thinking-and-acting/code/flashattention.py#fig2

```text
HBM 读写：标准 12.45M 个元素，Flash 3.84M，少 3.2 倍（论文实测 40.3/4.4 = 9.2 倍）
矩阵乘 FLOPs：标准 0.805G，Flash 0.940G，多 16.7%（论文 75.2/66.6 多 12.9%）
论文的 40.3 GB 摊到每个头约 19.7M 个元素 = 18.8 个 N²；我们的标准做法只数到 11.9 个 N²
```

FLOPs 这一行和论文对得上：重算让反向多做一次 $QK^\top$，矩阵乘从 $12N^2d$ 变成 $14N^2d$，多 $1/6$；论文的 GFLOPs 还包含 softmax 等逐元素运算，所以比例略小。

读写这一行只对上了方向：我们数出 3.2 倍，论文测出 9.2 倍。差距在两头：

- **标准实现那一侧，真实代码搬得更多。** 我们的算法 0 假设 softmax 一步完成；论文的 GPT-2 带着因果掩码和 dropout，PyTorch 的标准写法每做一步逐元素操作就要把 $N\times N$ 的表完整读写一遍。论文实测摊到每个头是 18.8 个 $N^2$，比我们数的最省版本多出约 60%。
- **FlashAttention 那一侧，实测比纸面还省。** 论文的 4.4GB 摊到每个头约 2.15M 个元素，比我们按算法 1 数出的 3.84M 还少。两级模型把每次读块都算作访问 HBM，真实 GPU 在 SRAM 和 HBM 之间还有一层 40MB 的 L2 缓存，内层循环反复读的 $Q$、$O$ 块很可能有一部分落在 L2 里。这是我们的推测，论文没有拆分这一项。

所以，**定理 2 给的是量级，不是读数。** 它能告诉你“搬运降一个数量级，且随 $M$ 成反比”，具体几倍要看标准实现有多浪费、硬件有几层缓存。这也是为什么后来每一代 FlashAttention 都要回到具体硬件上重新算账（第 1.3 章）。

## 6. 证据：各张表实际证明了什么

| 证据 | 结果 | 能说明什么 | 要注意什么 |
| --- | --- | --- | --- |
| 表 1：BERT-large 训练到 MLM 准确率 72.0% | 17.4 分钟，对比 NVIDIA MLPerf 1.1 的 20.0 分钟，快 15% | 对手是 MLPerf 里高度优化的实现，这个 15% 很硬 | 序列只有 512，$N^2$ 项本来就不大 |
| 表 2：GPT-2 训练到相同困惑度 | small 比 HuggingFace 快 3.5 倍（摘要写“3 倍”），比 Megatron-LM 快 1.7 倍 | 端到端训练确实变快 | HuggingFace 当时的注意力是未融合的 PyTorch 写法，基线偏弱；对 Megatron 的倍数，正文 §4 写 1.8 倍，§4.1 与表注写 1.7 倍 |
| 表 4：GPT-2 small 用更长的上下文 | 4K 上下文困惑度 17.5（1K 时 18.2），训练时间仍比 Megatron 的 1K 快 1.3 倍 | **省下的时间可以换成更长的上下文** | 只有这一个模型规模 |
| 表 5：长文档分类 | MIMIC-III 从 512 到 16K 提高 4.3 点，ECtHR 从 512 到 8K 提高 8.5 点 | 更长的上下文在这类任务上有用 | ECtHR 在 16K 时反而降到 79.2 |
| 表 6：Path-X（16K）、Path-256（64K） | 此前所有 Transformer 都在随机水平；FlashAttention 在 Path-X 上 61.4，块稀疏版在 Path-256 上 63.1 | 第一次有 Transformer 在这两个任务上超过随机水平 | 训练方式是先在 Path-64 上预训练、再插值位置嵌入迁移过去 |
| §4.3 基准测试 | 比 PyTorch 精确实现快最多 3 倍，显存省最多 20 倍；序列在 512 到 1024 之间时，近似方法开始反超 | 在常见长度上，精确计算不比近似慢 | 全部在 A100 上测；1K 以上部分近似方法更快 |

最值得记住的是表 4 和表 6。表 2 的 3.5 倍只说明“同样的事做得更快”；表 4 和表 6 说明“快了以后能做以前做不了的事”：在同样的预算下训练更长的上下文，并且长上下文真的带来了更好的模型。这正是第 1.1 章那条 $n<d$ 前提翻转之后，行业最需要的东西。

表 3 下面有一个脚注值得注意：LRA 的准确率高度依赖调参。所以表 3 里各方法之间零点几的准确率差别不能排序，能读出的只有速度这一列。

## 7. 用 2026 年的眼光核对：作者的判断

| 判断 | 出处 | 后来 | 结果 |
| --- | --- | --- | --- |
| 注意力算法应当“IO 感知”，以访存而不是 FLOPs 为成本 | 摘要、§1 | PyTorch 2.0（2023）把 FlashAttention 内置进 `scaled_dot_product_attention`，2.2 升级到 FlashAttention-2；cuDNN、vLLM、FlashInfer 的注意力内核都沿用分块 + online softmax 的结构 | 应验 |
| HBM 访问是运行时间的首要因素 | §3.2、图 2 | 在 A100 上成立；HBM 读写被消掉以后，瓶颈依次换成片上任务划分、exp 单元、共享内存带宽（第 1.3 章） | 当时对，后来瓶颈搬家 |
| 精确注意力可以比近似注意力更快，近似方法的价值被高估 | §1、§4.3 | 2022 年那一批近似注意力基本退出主流；可训练的稀疏注意力在 2025 年回归（NSA 按块、DSA 按 token 选择），内核都建立在 FlashAttention 式的分块计算之上（第 1.8 章） | 应验，稀疏以新形式回归 |
| 局限一：每种注意力变体都要手写 CUDA，难以跨架构移植 | §5 | Triton 版的融合注意力、PyTorch FlexAttention（2024，前向达到 FlashAttention-2 的 90%）、ThunderKittens，以及完全用 Python CuTe-DSL 写成的 FlashAttention-4（2026） | 逐步解决 |
| 局限二：网络里的每一层都要读写 HBM，IO 感知应推广到注意力以外 | §5、附录 D.2 | 算子融合成为编译器的标准功能（`torch.compile` 把一层里的小算子融合成几个内核，见 [TinyLLM 第 29 章 §7](/tinyllm/attention-kernels)）；稀疏 MLP 等方向仍在探索 | 部分应验 |
| 局限三：多 GPU 的 IO 感知方法 | §5、附录 D.2 | Ring Attention、DeepSpeed-Ulysses（均为 2023）、Megatron 的上下文并行，把 K、V 块在 GPU 之间传递 | 已解决 |
| 块稀疏 FlashAttention 是近似注意力的正确基础操作 | §3.3、命题 4 | MoBA、NSA 都在块粒度上选择要算的 K、V | 应验 |
| （没有讨论）推理时逐 token 解码 | — | 解码时查询只有 1 个，batch 较小时按批和头并行会让 GPU 利用率低于 1%；Flash-Decoding（2023）沿 K、V 的长度切分再归约，长序列生成最多快 8 倍 | 后人补上 |

**“IO 感知”这个原则活了下来，“HBM 是瓶颈”这个具体判断没有。** 这两者经常被混为一谈。FlashAttention 之后，HBM 读写已经不再是训练时注意力的主要成本；但每一代硬件都有新的“慢的那一层”，IO 感知的分析方法换一层存储继续适用。第 1.3 章就沿着这条线读后面三代。

推理时的解码是一个反例：查询只有 1 个时，注意力的算术强度很低，重新变成纯粹受显存带宽限制的问题，FlashAttention 最初的框架在那里原样成立。这也是第 1.4 章 KV 缓存瘦身的出发点。

## 8. 和这本书的关系

第 1.1 章说，训练是并行的、生成是串行的。FlashAttention 解决的主要是训练那一半：它让长上下文的训练变得负担得起，表 4 的“同样的时间训练 4 倍长的上下文”就是例子。今天的推理模型能写几万 token 的思考，Agent 能在一个上下文里装下几十轮工具调用的记录，前提都是模型在训练时见过这么长的序列。

生成那一半，FlashAttention 当时没有回答。逐 token 解码时，每生成一个 token 都要把整个 KV 缓存从 HBM 读一遍，这正是它最初诊断的那种“搬运受限”的问题，只是换了一个位置出现。本专题后面几章，从 KV 缓存瘦身（1.4）到线性注意力（1.7）和稀疏注意力（1.8），都在回答“生成时少搬一点”这个问题。

::: warning 常见误区
- **“FlashAttention 把注意力变成了线性复杂度。”** 计算量仍是 $O(N^2d)$，HBM 读写仍是 $\Theta(N^2d^2/M)$，都随 $N$ 平方增长；变成线性的只是额外显存。
- **“FlashAttention 是一种近似注意力。”** 它是精确的，结果和标准实现只差浮点舍入；它改变的是计算顺序和数据搬运。
- **“FlashAttention 减少了 FLOPs。”** 恰恰相反，反向的重算让 FLOPs 多了 13%（论文图 2）；省下的是读写。
- **“online softmax 是 FlashAttention 发明的。”** 单遍 softmax 来自 Milakov 与 Gimelshein（2018），用在注意力上省显存来自 Rabe 与 Staats（2021）。FlashAttention 的贡献是 IO 成本模型、融合内核和复杂度上下界。
- **“定理 2 说明分块总是更省。”** $\Theta$ 里有常数；按算法 1 的块公式，SRAM 小于约 $3d^2$ 个元素时，分块反而搬得更多。头维度变大时，这个前提会越来越紧。
:::

## 本章结论

FlashAttention 的论证建立在一个成本模型上：在 GPU 上，注意力慢在 HBM 读写，而不在 FLOPs。按这个模型，标准实现把 $N\times N$ 的 $S$、$P$ 写回 HBM，读写 $\Theta(Nd+N^2)$；分块、重算、融合以后，读写降到 $\Theta(N^2d^2/M)$，并且这个量级在一定意义上不能再低。图 2 的 GPT-2 medium 上，FLOPs 多 13%，读写少 9 倍，时间少 5.7 倍。

把算法逐块记账可以看到这个定理的具体样子：结果精确到 $10^{-15}$；常数约为 12，SRAM 小于约 $3d^2$ 时分块不划算；读写仍随 $N$ 平方增长；$d$ 翻倍，读写涨 4 倍。论文实测的 9.2 倍里，一部分来自标准实现本身的浪费，一部分来自真实硬件的缓存层级，纸面模型只能给出量级。

四年后，“IO 感知”成了所有注意力内核的设计原则，作者列出的局限（难写、单卡）都有了后继者；“HBM 是瓶颈”这一具体判断则随着硬件演进被一次次改写，这是下一章的内容。

## 检查理解

1. Rabe 与 Staats（2021）和 FlashAttention 用的是同一类分块技巧，为什么一个变慢了，一个变快了？

   <details><summary>参考答案</summary>

   两者优化的目标不同。Rabe 与 Staats 关注总显存占用，配合通用的梯度检查点，在 TPU 上反而慢了 8%～35%；FlashAttention 以 HBM 访问次数为成本，把整个计算融合进一个内核，并解析地推导反向，只重算注意力矩阵（附录 B.5）。同一个算法技巧，在不同的成本模型下得出相反的速度结论。

   </details>

2. 按本章的记账，$N=1024$、$d=64$ 时，FlashAttention 的前向读写约为 $12N^2d^2/M$。这个 12 是怎么来的？SRAM 多大时分块才划算？

   <details><summary>参考答案</summary>

   算法 1 的块宽 $B_c = M/4d$，外层要走 $N/B_c = 4dN/M$ 圈；每圈内层把 $Q$、$O$ 各读一遍、$O$ 写一遍，共 $3Nd$ 个元素，乘起来是 $12N^2d^2/M$。标准实现至少要搬约 $4N^2$ 个元素，两者相等时 $M = 3d^2$；$d=64$ 时约 12288 个元素，SRAM 比这小，分块反而更费。

   </details>

3. 图 2 里 FlashAttention 的 FLOPs 比标准实现多 13%，为什么还快了 5.7 倍？这个结论依赖什么前提？

   <details><summary>参考答案</summary>

   多出的 FLOPs 来自反向重算 $QK^\top$，但它省掉了 $N\times N$ 的 $S$、$P$ 在 HBM 的反复读写，读写少了约 9 倍。在 A100 上，注意力受访存限制，时间主要由读写决定。前提是计算远比访存快（R1），以及 $d^2$ 远小于 SRAM 容量（R2）；在 $d=64$、$N=1024$ 的设置下两者都成立。

   </details>

4. 头维度从 64 增加到 128，为什么 FlashAttention 的优势会明显缩小？论文自己的哪项测量支持这一点？

   <details><summary>参考答案</summary>

   定理 2 的读写量正比于 $d^2/M$：$d$ 翻倍，块的边长减半、外层圈数翻倍，每圈搬的数据也翻倍，读写涨 4 倍。按本章记账，$M$ 固定为 51200 时，$d=128$ 的前向读写已经接近标准实现。论文附录 E.5 报告 A100 上 $d=128$ 时加速比 $d=64$ 小，原因是块更小；SRAM 更小的 T4 加速也更小。

   </details>

5. 表 2 的“比 HuggingFace 快 3.5 倍”和表 4 的“4K 上下文困惑度 17.5”，哪一个对后来的影响更大？为什么？

   <details><summary>参考答案</summary>

   表 4。表 2 的基线是未融合的 PyTorch 注意力，偏弱，而且只说明同样的事做得更快；表 4 说明省下的时间可以换成 4 倍长的上下文，并且更长的上下文确实让模型更好，训练时间仍比 Megatron 的 1K 上下文短。后来长上下文成为模型的标配，正是沿着这个方向走的。

   </details>

## 参考资料

- Dao 等，[FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness](https://arxiv.org/abs/2205.14135)，NeurIPS 2022（本章按 arXiv v2）。重点：§2.1、§3、图 2、表 1–6、附录 B.2、B.5、E.5。
- Milakov 与 Gimelshein，[Online normalizer calculation for softmax](https://arxiv.org/abs/1805.02867)，2018。
- Rabe 与 Staats，[Self-attention Does Not Need O(n²) Memory](https://arxiv.org/abs/2112.05682)，2021。
- Dao，[FlashAttention-2](https://arxiv.org/abs/2307.08691)，2023——§3.3 的块大小；见[第 1.3 章](./flashattention-2-4.md)。
- Dao 等，[Flash-Decoding for long-context inference](https://crfm.stanford.edu/2023/10/12/flashdecoding.html)，Stanford CRFM 博客，2023。
- Liu 等，[Ring Attention with Blockwise Transformers for Near-Infinite Context](https://arxiv.org/abs/2310.01889)，2023；Jacobs 等，[DeepSpeed Ulysses](https://arxiv.org/abs/2309.14509)，2023。
- PyTorch 团队，[FlexAttention](https://pytorch.org/blog/flexattention/)，2024。
- TinyLLM [第 29 章：注意力内核与算子融合](/tinyllm/attention-kernels)——online softmax、分块与反向的逐行实现。
- 本章代码：<a href="/thinking-and-acting/code/flashattention.py" download>flashattention.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/flashattention.py)）；配图数据 `scripts/data/thinking-acting/flashattention.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only flash`。

[返回全书总览](./index.md) · 上一章：[1.1 Transformer](./transformer.md) · 下一章：[1.3 FlashAttention 2–4](./flashattention-2-4.md)
