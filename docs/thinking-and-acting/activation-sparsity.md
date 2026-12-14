---
title: "第 3.2 章：激活稀疏——真正的零、按幅值置零与 batch 的墙"
description: "前馈层的中间激活里如果有很多 0，推理时就可以跳过 down 矩阵的对应行。SwiGLU 几乎没有真正的 0，于是有两条路：换回 ReLU 系（ReLU Strikes Back、ReLU² Wins、ProSparse、Turbo Sparse 的 dReLU），或者不改模型、按幅值置零（TEAL、CATS、Prox）。读清每篇的加速是怎么量的，并在唐诗小模型和 Qwen2.5-0.5B 上实测：哪些激活经得起置零，以及为什么同时处理几个 token 收益就消失。"
pageClass: tinyllm-course
---

# 第 3.2 章：激活稀疏——真正的零、按幅值置零与 batch 的墙

[全书总览](./index.md) · 上一章：[3.1 正尾与离群值](./activation-stability.md) · 下一章：[3.3 新形态与门控的去处](./activation-new-forms.md)

::: tip 本章学习目标
读完后，你能解释为什么 ReLU 系的激活天然有大量的 0、而 SwiGLU 几乎没有；能分清“换激活再继续训练”和“不训练、按幅值置零”两条路线各自的代价，读懂这些论文里“快 3 倍”“快 1.8 倍”分别是在什么口径、什么硬件、多大 batch 下量出来的；并能用一个简单的计数说明，为什么激活稀疏只在一次处理很少 token 时才有加速。

**前置：** 读过[第 3.0 章](./activation-overview.md)。解码为什么受显存带宽限制，见[第 1.4 章](./mqa-gqa-mla.md)；服务端怎样把很多请求拼成一批，见[第 1.11 章](./kv-serving.md)。

**实践方式：** 对照 [TEAL](https://arxiv.org/abs/2408.14690) 的表 1、表 3 和 [Turbo Sparse](https://arxiv.org/abs/2406.05955) 的表 2–3、§7 阅读。配套代码是 <a href="/thinking-and-acting/code/activation-lab.py" download>activation-lab.py</a> 的 `--part compare` 与 `--part qwen`。
:::

<ThinkingActingMap :active="2" label="本章：3.2 激活稀疏" />

一次只生成一个 token 时，前馈层的 down 矩阵（宽 $d_\text{ff}$ 行）要从显存里整个读一遍，计算量却很小。如果中间激活 $h$ 的第 $i$ 个值是 0，down 的第 $i$ 行乘出来也是 0，这一行就**不用读**。解码受带宽限制，少读多少行，就大致快多少。这一章看两条利用它的路线，以及它们共同的那堵墙。

## 1. 为什么 SwiGLU 几乎没有零

| 激活 | $h_i$ 什么时候恰好是 0 |
| --- | --- |
| ReLU、ReLU²（不带门控） | 输入 ≤ 0 时 |
| ReGLU：$\text{ReLU}(g)\cdot u$ | 门 $g \le 0$ 时，不管 $u$ |
| dReLU：$\text{ReLU}(g)\cdot\text{ReLU}(u)$ | $g \le 0$ **或** $u \le 0$ 时 |
| SwiGLU：$\text{SiLU}(g)\cdot u$ | 只在 $g = 0$ 或 $u = 0$ 这一点 |

SiLU 在负半轴不是 0，而是一个很小的负数（最低约 −0.28，在 $g\approx-1.28$ 处）。所以 SwiGLU 模型上说的“稀疏度”，都是人为把幅值小的值**置零**得到的近似，会引入误差；ReLU 系的 0 则是真的 0，跳过它们不改变任何结果。ReGLU 的 0 由门决定，于是可以先算门 $g$，再只算 $u$ 和 down 里需要的那部分（ProSparse 的“输出侧稀疏”算子就是这样做的）。

## 2. 路线一：换回 ReLU 系，再继续训练

**ReLU Strikes Back**（Mirzadeh 等，Apple，ICLR 2024）先在 OPT 1.3B、1000 亿 token 上从头比较，说激活函数换成 ReLU 对精度影响很小（只有图，没有表）；然后把已有模型“ReLU 化”：Falcon 7B 的 GELU 换成 ReLU、Llama 7B 的 SwiGLU 换成 ReGLU，再微调 300 亿 token。表 1 里 Falcon 7B 的 down 输入稀疏度从 1% 升到 94%，每个 token 的计算量从 6.6 降到 4.1 GFLOPs；第二阶段在归一化之后再插 ReLU，降到 2.2。摘要说的“最多减少三倍计算”就是 6.6 对 2.2，**比的是 FLOPs，不是实测延迟**；Llama 7B 只到 2.3 倍，down 输入稀疏度 65%。

**ReLU² Wins**（Zhang 等，2024）不再看“是不是 0”，而看每个神经元对输出的贡献：把贡献小的神经元当作没激活，只要被丢掉部分占输出的比例（CETT）不超过 0.2。1.3B、1000 亿 token 上，ReLU²、ReGLU、SwiGLU 的最终性能“非常接近”，而在同样的稀疏度 0.95 下，ReLU² 的 CETT 只有 0.2，约为 ReLU、ReGLU 的一半。论文据此估算 1B 的 ReLU² 模型能省 56% 的 FLOPs、92% 的前馈层读写，**这两个数都是估算**。

**ProSparse**（Song 等，COLING 2025）把 SwiGLU 换成 ReGLU，再加一个逐渐增大的 L1 正则把中间激活往 0 推，最后把 ReLU 的阈值从 0 挪到 0.01。7B 上平均稀疏度 89.32%，平均分 38.46（原版 37.96）。两点值得记住：作者**复现不出** ReLU Strikes Back 里平移 ReLU 的“近 95% 稀疏”；表 2 里 13B 的 4.52 倍（7B 为 4.44 倍）是 PowerInfer（带预测器、近似计算）对比 llama.cpp 稠密基线，论文没写硬件，自写的精确 GPU 算子只给了单步加速（13B 为 2.44 倍和 1.70 倍）。

**Turbo Sparse**（Song 等，2024，PowerInfer 团队）指出 ReGLU 只管住了门，值 $u$ 仍有一半是负的，于是让两个分支都过 ReLU（dReLU）。300M、50 亿 token 的小模型上，dReLU 和 SwiGLU 的困惑度几乎一样（28.45 对 28.48），按幅值置零 90% 后却差得很远：

| 按幅值置零 | 0% | 50% | 80% | 90% |
| --- | --- | --- | --- | --- |
| dReLU | 28.45 | 28.45 | 28.45 | 29.19 |
| SwiGLU | 28.48 | 28.62 | 36.28 | 112.36 |

把 Mistral-7B 和 Mixtral-47B 换成 dReLU 再训 1500 亿 token 后，Mistral 每层约 90% 的神经元为 0，Mixtral 每个专家约 85% 为 0；叠上 8 选 2 的路由，每个 MoE 层只激活约 3% 的参数。实测加速 2 到 4.6 倍，手机上 22 倍，但**全部是单 batch、消费级显卡或内存卸载的场景**；论文里激活参数量也前后不一（表里 2.5B 和 4.3B，正文写 3B 和 4.5B）。

## 3. 路线二：不改模型，按幅值置零

**TEAL**（Liu 等，ICLR 2025 Spotlight）不训练、不换激活：在注意力和前馈层全部 7 个矩阵的**输入**上，把幅值小于阈值的值置零，阈值离线标定，使平均置零比例达到目标 $p$。作者观察到这些输入近似零均值的高斯或拉普拉斯分布，大部分值挤在 0 附近。表 1 的 WikiText 困惑度：

| 置零比例 | Llama-3-8B | Llama-3-70B | Llama-2-7B | Mistral-7B |
| --- | --- | --- | --- | --- |
| 0 | 5.87 | 2.93 | 5.07 | 4.92 |
| 25% | 5.94 | 3.02 | 5.09 | 5.01 |
| 40% | 6.21 | 3.52 | 5.22 | 5.13 |
| 50% | 6.67 | 4.30 | 5.43 | 5.31 |

25% 几乎无损，40% 损失较小；训练 token 更多的 Llama-3 比 Llama-2 掉得多。摘要里的“40% 时快 1.53 倍、50% 时快 1.8 倍”是 A6000 上的数字；A100 上 50% 只快 1.33 到 1.45 倍，0% 时 TEAL 的内核还比基线慢 7% 到 9%。全部在 batch = 1 下测得。

**CATS**（Lee 等，2024）只看门：$|\text{SiLU}(g)|$ 小的位置整个置零。它把 SiLU 门当作一个“软路由器”，但这样会把 $u$ 很大的位置一起丢掉；TEAL 复核时，CATS 在 40% 时 Llama-3-8B 的困惑度直接到 7.6 万；不过 CATS 的 40% 是整个模型的口径，落到前馈层中间态上约是 90%（Llama-2-7B）。**Prox**（Liu 等，2026）用 INT4 的代理权重先粗算一遍 $u\odot\text{SiLU}(g)$ 来挑通道，再只对挑中的通道做精确计算；在 Qwen3-8B 上置零 70% 时 6 项平均 68.6，TEAL 63.3，稠密 76.1；A6000 上单 batch 快 1.51 到 1.99 倍。作者明说不支持大 batch。

## 4. 在唐诗小模型上

[第 3.3 章](./activation-new-forms.md)的 12 种激活训完以后（4 层、宽 128、参数量对齐、每种 3 个种子），先数 down 输入里恰好是 0 的比例，再把每个 token 的 $h$ 只留幅值最大的一部分、其余置零，看验证损失：

<<< @/public/thinking-and-acting/code/activation-lab.py#sparsify

```text
按幅值把 down 的输入置零（每个 token 只留最大的一部分），验证损失（前 64 段，3 个种子平均）：
激活                         不置零   置零 50%   置零 70%   置零 90%
SwiGLU                    4.446    4.447    4.456    4.540
GeGLU                     4.433    4.434    4.441    4.491
ReGLU                     4.446    4.446    4.447    4.480
dReLU                     4.487    4.487    4.487    4.524
ReLU²                     4.381    4.381    4.382    4.434
GELU                      4.492    4.529    4.604    4.695
xIELU                     4.448    4.469    4.520    4.607
```

三个 ReLU 系的激活天然就有 77%（ReGLU）、85%（dReLU）、77%（ReLU²）的值恰好为 0（[第 3.3 章](./activation-new-forms.md)的表），所以置零 50%、70% 时它们的损失几乎不动：要丢的大多本来就是 0。置零到 90% 时，dReLU 和 ReGLU 只升 0.03 到 0.04，和 Turbo Sparse 表 3 的方向一致。

更值得说的是平滑激活之间的差别：**门控激活远比不带门控的平滑激活经得起置零**。同样置零 70%，SwiGLU 只升 0.010、GeGLU 0.008，GELU 却升 0.112、xIELU 升 0.072。原因不是“尾巴重”：xIELU 的峰度（182，[第 3.3 章](./activation-new-forms.md)的表）比 SwiGLU（98）还高。更可能的解释是门的乘积：两个分支相乘，只要有一个接近 0，乘积就更接近 0，于是大部分值贴着 0，丢掉影响不大。这也和 TEAL 在 SwiGLU 模型上 25% 几乎无损、40% 损失较小的结果一致。

## 5. 在 Qwen2.5-0.5B 上

照 TEAL 的做法，只在每层 down 的输入上按幅值置零（每个 token 精确取分位数，而不是离线标定一个阈值）；再试 CATS 的做法，只按 $|\text{SiLU}(g)|$ 置零。评测文本是 8 段验证集唐诗，每段 256 个 token：

<<< @/public/thinking-and-acting/code/activation-lab.py#qwen-sparsity

```text
按幅值把 down 的输入置零（TEAL 式），以及按门的大小置零（CATS 式）：
    置零比例     按 |h|   按 |SiLU(g)|
     25%    74.108        80.387
     40%    77.350
     50%    80.185       132.906
     60%    86.590
     70%   103.337       917.215
     80%   152.670
     90%   816.827
```

原样的困惑度是 73.519（古诗对 0.5B 的通用模型很难，困惑度本身偏高）。按 $|h|$ 置零 25% 时只升 0.8%，50% 时升 9%，70% 时升 41%，80% 以后迅速崩掉；只看门的 CATS 式在 25% 时就升了 9%，50% 时升 81%。差距的原因正是第 1 节说的：SiLU 门小，不代表 $u$ 也小，乘积 $h$ 才是 down 真正要读的东西。这里只稀疏了 down 的输入，TEAL 是全部 7 个矩阵都稀疏，两者的数字不能直接对比，但趋势一致：SwiGLU 模型上 25% 到 40% 比较安全，再往上代价陡增。

## 6. batch 的墙

上面所有的加速都有一个前提：一次只处理一个 token。服务端会把几十上百个请求拼成一批（[第 1.11 章](./kv-serving.md)），down 矩阵的第 $i$ 行只要**批里有任何一个** token 需要，就得读。下面数一数：同时处理 $B$ 个相邻 token 时，要读的行占多少。

```text
同时处理 B 个相邻 token 时，down 矩阵要读的行的比例（3 个种子平均）：
激活 / 口径                            B=1     B=4    B=16    B=64
ReLU²：自然的 0                      23.3%   55.8%   80.0%   85.7%
dReLU：自然的 0                      14.7%   40.1%   64.4%   72.1%
ReGLU：自然的 0                      23.0%   51.1%   69.1%   76.2%
SwiGLU：按幅值留 30%                  29.9%   70.9%   96.6%   99.7%
ReLU²：按幅值留 30%                   19.5%   51.6%   79.6%   85.7%
```

```text
每个 token 置零 50% 时，B 个相邻 token 一起算，down 要读的行：B=1 50.0%，B=2 72.0%，B=4 89.9%，B=8 98.0%，B=16 99.8%，B=32 100.0%，B=64 100.0%
```

![左：唐诗小模型上按幅值置零 down 的输入，置零 70% 时 SwiGLU 的验证损失升 0.010、GELU 升 0.112，ReLU² 与 dReLU 几乎不变；中：Qwen2.5-0.5B 上按 |h| 置零与按门置零的困惑度；右：同时处理的 token 越多，down 矩阵要读的行越接近 100%](/thinking-and-acting/figures/act-sparsity.svg)

第二段是 Qwen2.5-0.5B。单个 token 只需读一半的行，4 个 token 一起就要读九成，16 个就几乎全读：每个 token 需要的那一半各不相同，并起来很快就是全部。小模型上 ReLU 系的情况好一些（64 个 token 时 dReLU 仍只需读 72%），因为有一部分神经元几乎从不激活；但离单个 token 时的 15% 已经很远。这里的 $B$ 个 token 来自同一段文本的相邻位置，彼此相关；服务端一批里的 token 来自不同请求，并起来只会更快接近 100%。

这就是 TEAL、Prox 和 Turbo Sparse 都把测速限定在 batch = 1 的原因。TEAL 自己的数字也说明了这一点：在 Llama-2-7B 的第 16 层，要保持同样的误差，down 的稀疏度在 batch = 1 时约 60%，batch = 4 时只剩约 38%。唯一绕开这堵墙的是结构化的做法：Meta 的 2:4 激活稀疏（Haziza 等，2025）利用 ReLU² 训练后 84% 到 98% 的稀疏度，每 4 个值只留最大的 2 个，交给张量核心的稀疏单元；在 H100 上前馈层最多快 1.3 倍，前向反向都适用，但目前只有内核级的测速。

## 7. MoE 与生产模型

MoE 的专家已经只激活一部分，专家**内部**还有稀疏吗？三篇独立的工作都说有：Turbo Sparse 在 DeepSeek-MoE、Qwen1.5-MoE、Mixtral 上置零一半只掉 1% 到 2%；Szatkowski 等（ICLR 2026）发现 Qwen3-30B-A3B 的专家和稠密模型一样可稀疏；Park 等（2026）在 vLLM 的融合 MoE 内核里跳过专家内部不活跃的神经元，端到端最多快 1.37 倍，但 batch 一大就要切回稠密路径，作者称这是“基于 gather 的稀疏执行的根本局限”。

生产模型的选择则很保守。2025–2026 年没有一个开源的旗舰 MoE 声明“为了激活稀疏”选 ReLU 系；NVIDIA 的 Nemotron 一直用 ReLU²，但所有报告都没给理由，NVIDIA 自己的 nGPT 论文讨论的是损失（SwiGLU 低约 1%）和速度（SwiGLU 慢最多 5%）。唯一把激活稀疏写进架构的公开模型是端侧的 Gemma 3n：前 10 层的 GeGLU 门先减去“均值 + 1.645 倍标准差”的统计阈值再过 ReLU，约 95% 的位置恰好为 0（从公开镜像的配置和 transformers 代码读出；它和 Google 的 Spark Transformer 论文同一思路，但 Google 没有公开说明两者的关系）。

## 8. 和这本书的关系

激活稀疏把推理分成了两个世界。数据中心的服务按大 batch 运行，激活里的零几乎帮不上忙，省带宽要靠 KV 缓存的管理（第 1.10、1.11 章）和 MoE 的路由；手机、笔记本和单张消费级显卡上，一次往往只服务一个用户、一个 token 一个 token 地写，跳过 down 的行就是实打实的提速，Gemma 3n、PowerInfer、Turbo Sparse 都瞄准这里。本地运行的 Agent 正属于后一类；把大模型塞进一台电脑的完整账目，可以对照本站转载的[《从 Strata 学推理系统》](/strata-inference/)。

::: warning 常见误区
- **“ReLU Strikes Back 证明 ReLU 化以后推理快 3 倍。”** 3 倍是 Falcon 7B 的 FLOPs（6.6 对 2.2 GFLOPs），Llama 7B 只有 2.3 倍，论文没有自己的内核实测。
- **“TEAL 在 50% 稀疏下几乎无损、快 1.8 倍。”** 1.8 倍只出现在 A6000 和 Llama-2-13B 上；A100 上 50% 只快 1.33 到 1.45 倍，Llama-3-8B 的 6 项平均从 68.07 掉到 63.42，而且全部是 batch = 1。
- **“按门的大小置零就够了。”** SiLU 门小不代表乘积小；本章在 Qwen 上置零 50% 时，按门置零的困惑度是按 $|h|$ 置零的 1.7 倍。
- **“MoE 已经稀疏，激活稀疏对它没用。”** 专家内部同样可以稀疏，三篇独立工作都观察到了；但收益同样只在小 batch 时存在。
- **“NVIDIA 用 ReLU² 是为了激活稀疏。”** 一手材料里找不到这个理由。
:::

## 本章结论

ReLU 系的激活天然有大量真正的 0，SwiGLU 几乎没有，所以利用激活稀疏有两条路：换成 ReLU、ReGLU、dReLU 再继续训练几百亿到上千亿 token（ReLU Strikes Back、ProSparse、Turbo Sparse），或者不改模型、推理时按幅值置零（TEAL、Prox）。前者能做到 85% 到 90% 的真零，后者在 SwiGLU 模型上 25% 到 40% 比较安全。这些论文的“快 3 倍”多是 FLOPs 或估算，实测加速集中在 1.3 到 2 倍（A100、A6000）和 2 到 5 倍（消费级显卡、内存卸载），而且几乎都在 batch = 1 下测得（例外是 Park 等的小 batch MoE 内核和 2:4 结构化稀疏）。

在唐诗小模型上，ReGLU、dReLU、ReLU² 的中间激活分别有 77%、85%、77% 恰好为 0，置零到 70% 损失几乎不变；门控的 SwiGLU 置零 70% 只升 0.010，远好于不带门控的 GELU（0.112）和 xIELU（0.072），而 xIELU 的峰度比 SwiGLU 还高，起作用的更可能是门的乘积。在 Qwen2.5-0.5B 上，按 $|h|$ 置零 25% 困惑度只升 0.8%，50% 升 9%；只看门的置零在 50% 时升 81%。而同时处理的 token 一多，要读的行迅速回到全部：Qwen 上每个 token 只需一半，4 个 token 就要九成，16 个几乎全读。

## 检查理解

1. 为什么 ReGLU 可以“先算门、再只算需要的部分”，SwiGLU 不行？

   <details><summary>参考答案</summary>

   ReGLU 的输出是 $\text{ReLU}(g)\cdot u$，只要门 $g\le 0$，结果就恰好是 0，与 $u$ 无关。所以可以先算出 $g$，找出 $g>0$ 的位置，只算这些位置的 $u$、只读 down 的这些行，结果和完整计算完全相同。SwiGLU 的 SiLU 在负半轴不为 0，任何位置的结果都取决于 $u$；想跳过，只能按幅值近似置零，并且要先算出 $u$ 和 $g$ 才知道乘积大不大（或者像 Prox 那样用低精度的代理先粗算）。

   </details>

2. 本章的小模型上，同样置零 70%，SwiGLU 的损失只升 0.010，GELU 却升 0.112。为什么？

   <details><summary>参考答案</summary>

   SwiGLU 的中间激活是两个分支的乘积，只要其中一个接近 0，乘积就更接近 0，所以绝大多数值挤在 0 附近，按幅值丢掉小的那 70%，丢掉的信号很少。GELU 是单个分支过平滑激活，值的大小分布得更均匀，丢掉 70% 就会丢掉不少有用的信号。注意这不是“峰度高”就能解释的：本章里同样不带门控、峰度比 SwiGLU 还高的 xIELU 也怕置零。这也是 TEAL 能在 SwiGLU 模型上不训练就做到 25% 到 40% 稀疏的原因。

   </details>

3. 一个推理服务每次把 64 个请求拼成一批解码。把模型换成 dReLU、做到每个 token 90% 的真零，down 矩阵的读取量能省多少？

   <details><summary>参考答案</summary>

   省不了多少。down 的一行只要批里任何一个 token 需要就得读。本章的小模型上，dReLU 单个 token 只需读约 15% 的行，64 个相邻 token 一起时就要读 72%；Qwen 上每个 token 置零一半，16 个 token 一起时已经要读 99.8%。不同请求的 token 彼此无关，并起来只会更接近全部。激活稀疏的加速只在 batch 很小（端侧、单用户）时成立，大 batch 服务要靠结构化稀疏（例如 2:4）或别的办法。

   </details>

## 参考资料

- Mirzadeh 等，[ReLU Strikes Back: Exploiting Activation Sparsity in Large Language Models](https://arxiv.org/abs/2310.04564)，ICLR 2024。重点：表 1、§5.3。
- Zhang 等，[ReLU² Wins: Discovering Efficient Activation Functions for Sparse LLMs](https://arxiv.org/abs/2402.03804)，2024。重点：§3 的 CETT、§5.4。
- Song 等，[ProSparse](https://arxiv.org/abs/2402.13516)，COLING 2025。重点：表 1、表 2、§4.4。
- Song 等，[Turbo Sparse: Achieving LLM SOTA Performance with Minimal Activated Parameters](https://arxiv.org/abs/2406.05955)，2024。重点：表 2–3、§6.2、§7。
- Liu 等，[Training-Free Activation Sparsity in Large Language Models](https://arxiv.org/abs/2408.14690)（TEAL），ICLR 2025。重点：表 1–3、§5.4、§6。
- Lee 等，[CATS](https://arxiv.org/abs/2404.08763)，2024；Liu 等，[Prox](https://arxiv.org/abs/2607.27591)，2026。
- Haziza 等，[Accelerating Transformer Inference and Training with 2:4 Activation Sparsity](https://arxiv.org/abs/2503.16672)，2025。
- Szatkowski 等，[Universal Properties of Activation Sparsity in Modern LLMs](https://arxiv.org/abs/2509.00454)，ICLR 2026；Park 等，[Uncovering Intra-expert Activation Sparsity for Efficient Mixture-of-Expert Model Execution](https://arxiv.org/abs/2605.08575)，2026。
- You 等，[Spark Transformer](https://arxiv.org/abs/2506.06644)，NeurIPS 2025；Loshchilov 与 Ginsburg，[Training nGPT](https://arxiv.org/abs/2608.01284)，2026。
- 本章代码：<a href="/thinking-and-acting/code/activation-lab.py" download>activation-lab.py</a>（`--part compare`、`--part qwen`）；数据 `scripts/data/thinking-acting/activation-lab.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only act`。

[返回全书总览](./index.md) · 上一章：[3.1 正尾与离群值](./activation-stability.md) · 下一章：[3.3 新形态与门控的去处](./activation-new-forms.md)
