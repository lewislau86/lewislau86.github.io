---
title: "第 5.3 章：GRPO 之后——长度偏置、熵塌缩、序列级比值与训推不一致"
description: "GRPO 成为推理模型 RL 的默认算法后，2025 年的改进几乎都在修它的某个副作用：Dr. GRPO 和 DAPO 修按长度归一化带来的偏置，DAPO 的 Clip-Higher、CISPO 和熵的研究对付熵塌缩，GSPO 把重要性比值改到序列级以稳住 MoE，而 2025 下半年最大的问题变成了推理引擎和训练框架算出的概率对不上。在玩具任务上对比 GRPO、Dr. GRPO、Clip-Higher：三者 pass@1 几乎相同，熵都从 0.60 塌到 0.12–0.13；在 Qwen3-0.6B 上量同一条思考轨迹在解码时和整段预填充时的 logprob 差多少。"
pageClass: tinyllm-course
---

# 第 5.3 章：GRPO 之后——长度偏置、熵塌缩、序列级比值与训推不一致

[全书总览](./index.md) · 上一章：[5.2 DeepSeek-R1](./deepseek-r1.md) · 下一章：[5.4 RL 教会了什么](./what-rl-teaches.md)

::: tip 本章学习目标
读完后，你能写出 GRPO 的目标函数，并指出其中三个“看上去无害”的设计（按回答长度平均、除以组内标准差、逐 token 的重要性比值）各自带来什么副作用；能说清 Dr. GRPO、DAPO、GSPO、CISPO 分别修的是哪一个，证据有多强；能解释“熵塌缩”是怎么发生的、为什么 Clip-Higher 能缓解；还能说明为什么同一组权重，推理引擎和训练框架算出的概率会不同，它怎样让 RL 变成“悄悄的离策略”，以及业界在 2025–2026 年用了哪些办法。

**前置：** [第 5.2 章](./deepseek-r1.md)的 GRPO。PPO 与重要性采样见 TinyLLM [第 41 章](/tinyllm/rlhf)，GRPO 的实现见 TinyLLM [第 43 章](/tinyllm/grpo)；“数学上等价、数值上不等”的 KV 缓存见[第 1.0 章](./attention-math.md) §8。

**实践方式：** 对照 [DAPO](https://arxiv.org/abs/2503.14476)、[Dr. GRPO](https://arxiv.org/abs/2503.20783)、[GSPO](https://arxiv.org/abs/2507.18071)、[MiniMax-M1](https://arxiv.org/abs/2506.13585) §3 阅读。实验在 <a href="/thinking-and-acting/code/reasoning-lab.py" download>reasoning-lab.py</a> 里：`--part toy`（玩具 RL，只需 `torch`）、`--part budget`（Qwen3-0.6B，复算 logprob）和 `--part mismatch`（换注意力写法再比）。
:::

<ThinkingActingMap :active="4" label="本章：5.3 GRPO 之后" />

R1 之后，GRPO 几乎成了推理模型强化学习的代名词：不需要和策略一样大的价值模型，一道题采一组回答、用组内平均当基线就行。它简单到可以写在一页纸上，于是 2025 年出现了一个奇特的现象：几乎每篇 RLVR 算法论文都以“我们发现 GRPO 的某一项有问题”开头。本章把这些论文按它们修的问题归类，最后落到 2025 年下半年最受关注、也和本书的 KV 缓存主线直接相关的那个问题：同一组权重，生成用的推理引擎和算梯度用的训练框架，算出来的概率并不一样。

## 1. GRPO 的目标函数，以及三个“看上去无害”的设计

DeepSeekMath（arXiv 2402.03300）给出的 GRPO 是

$$
\mathcal{J}(\theta)=\mathbb{E}\Bigg[\frac{1}{G}\sum_{i=1}^{G}\frac{1}{|o_i|}\sum_{t=1}^{|o_i|}\Big(\min\big(r_{i,t}\hat A_i,\ \text{clip}(r_{i,t},1-\varepsilon,1+\varepsilon)\hat A_i\big)-\beta\,\mathbb{D}_{\text{KL}}\Big)\Bigg],\quad
r_{i,t}=\frac{\pi_\theta(o_{i,t}\mid q,o_{i,<t})}{\pi_{\theta_\text{old}}(o_{i,t}\mid q,o_{i,<t})},\quad
\hat A_i=\frac{R_i-\text{mean}(R)}{\text{std}(R)}.
$$

对一道题 $q$ 采 $G$ 个回答 $o_1,\dots,o_G$，每个回答的奖励 $R_i$ 减去组内平均、再除以组内标准差，就是这个回答里每个 token 的优势 $\hat A_i$。其余部分来自 PPO：重要性比值 $r_{i,t}$ 加裁剪，防止一次更新走太远；KL 项把策略拴在参考模型附近。值得记住几个历史细节：DeepSeekMath 用的是**训练出来的奖励模型**，不是规则判分；每题 64 个样本、$\beta=0.04$，每批采样只更新一次，所以比值恒为 1，裁剪实际上不起作用。R1 把奖励换成规则、把 $\beta$ 降到 0.001（[第 5.2 章](./deepseek-r1.md)）。

本章的玩具 RL（[第 5.4 章](./what-rl-teaches.md)用的同一个任务）就是这个公式，只是去掉了 KL，并把每批采样分成 4 个 minibatch 依次更新，这样后几个 minibatch 的比值不再是 1，裁剪才会起作用：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#toy-grpo

公式里有三处设计，单看都很自然：**按回答长度平均**（$1/|o_i|$）、**除以组内标准差**、**逐 token 的重要性比值**。2025 年的改进几乎都对着这三处。

## 2. 长度偏置：Dr. GRPO 与 DAPO 的 token 级损失

$1/|o_i|$ 让每个回答的总权重相同，于是长回答里的每个 token 分到的权重更小。Sea AI Lab 的 Dr. GRPO（arXiv 2503.20783）指出这会造成**长度偏置**：优势为正时，短的正确回答每个 token 被推得更多；优势为负时，长的错误回答每个 token 被罚得更少。举个数：同一组里两个错误回答，优势都是 −1，一个 100 个 token，一个 1000 个 token。前者每个 token 的梯度系数是 −1/100，后者是 −1/1000，差 10 倍。模型很快学到：要错，就错得长一点。论文的实验（Qwen2.5-1.5B）显示，GRPO 训练中回答长度在奖励增长放缓后仍持续上升，去掉 $1/|o_i|$ 之后，**错误回答的长度明显下降**。作者还发现，开源 PPO 实现普遍按回答长度归一化损失，同样带着这个偏置。

第二处是除以标准差。组内全对或全错时标准差很小，除以它会把这些“太容易或太难”的题放大，Dr. GRPO 称为**难度偏置**。它的修法是两项都去掉：优势只减平均，损失除以一个常数（比如生成长度上限）。附录 A 证明，这时的优势乘以 $G/(G-1)$ 正好是 RLOO 的留一基线。

字节跳动 Seed 的 DAPO（arXiv 2503.14476）从另一个角度到了同一处：把损失改成对一批里所有 token 平均（除以 $\sum_i|o_i|$），让长回答里的每个 token 和短回答里的一样重要。它的消融表里这一项只把 AIME24 从 41 提到 42，作者的评价是“提升不大，但训练更稳，长度增长更健康”。DeepSeek-V3.2 和 Olmo 3 的 RL 也都去掉了标准差。

**在玩具上。** 玩具任务的回答固定 6 个 token，长度偏置无从体现，只能看标准差那一项：

```text
测试集 pass@k                k=1      k=4     k=16     k=64    k=256
grpo（3 个种子）               0.283    0.404    0.508    0.606    0.712
drgrpo（3 个种子）             0.281    0.390    0.480    0.568    0.668
cliphigher（3 个种子）         0.279    0.394    0.497    0.600    0.707
```

pass@1 在三个种子的范围内分不出来（GRPO 0.283，Dr. GRPO 0.281），大 $k$ 处 Dr. GRPO 略低。这和 Dr. GRPO 论文的主张并不矛盾：它的主要收益在长度上，玩具测不到。

## 3. 熵塌缩：Clip-Higher、CISPO 与“分叉 token”

RL 训练里最常见的现象之一是策略的熵迅速下降。Cui 等（arXiv 2505.22617）在 11 个基座模型上量到，2400 步的训练里，**73% 的熵下降和 76% 的性能提升发生在前 200 步**，并拟合出一条经验关系 $R=-a\,e^{H}+b$：熵 $H$ 耗尽时，奖励就到顶了。他们推导出熵的变化近似正比于“一个 token 的 log 概率”和“它的优势”的协方差的负数：高概率又有正优势的 token 被继续推高，熵就下降；只有低概率、正优势的 token 被推高时熵才上升。而后者恰恰最容易被 PPO 的裁剪挡住。

DAPO 把这个机制说得很直白。对称裁剪 $\varepsilon=0.2$ 时，一个旧概率 0.01 的 token 一次最多被推到 0.012，而 0.9 的 token 可以被推到 1.08（实际被概率上限 1 截住）：**裁剪上界对低概率 token 是一道窄门**。DAPO 的 Clip-Higher 把上界放宽到 $1+0.28$，下界保持 $1-0.2$。DAPO 的另外三项改进：**动态采样**，把组内全对或全错（优势全为 0、不产生梯度）的题过滤掉，重采到批次填满；**超长惩罚**，生成上限 20,480，最后 4,096 个 token 里线性扣分；以及上一节的 token 级损失。四项叠加，Qwen2.5-32B 基座上 AIME24 从朴素 GRPO 的 30 一路到 50，用的步数是 R1 论文里同一基座 RL 结果（47）的一半。

MiniMax-M1（arXiv 2506.13585）发现，在他们每批采样要做 16 次离策略更新的设置下，Clip-Higher 不够用：那些对长思考至关重要的“分叉”token，比如 However、Recheck、Wait、Aha，往往概率很低，第一次更新后比值就超出上界、被裁掉，以后再也贡献不了梯度。他们的 CISPO 不裁 token，改为裁剪重要性**权重**并截断梯度：

$$
\mathcal{J}_\text{CISPO}=\mathbb{E}\Bigg[\frac{1}{\sum_i|o_i|}\sum_{i,t}\text{sg}\big(\hat r_{i,t}\big)\,\hat A_{i,t}\,\log\pi_\theta(o_{i,t}\mid q,o_{i,<t})\Bigg],\quad \hat r_{i,t}=\text{clip}\big(r_{i,t},1-\varepsilon^{IS}_\text{low},1+\varepsilon^{IS}_\text{high}\big),
$$

于是每个 token 都留在梯度里，只是权重有上限。论文称在 Qwen2.5-32B 的对照实验里，CISPO 用 DAPO 一半的步数达到相同的 AIME24。Qwen 团队和清华的 80/20 论文（arXiv 2506.01939）从另一面印证了“分叉 token”的重要性：只用熵最高的 20% token 的梯度训练，Qwen3-32B 的 AIME'25 反而提高 11.04 分；只用熵最低的 80%，性能明显下降。

**在玩具上，熵塌缩非常清楚，Clip-Higher 没有缓解它：**

```text
基座贪心解码（每步取最大概率）的准确率 0.223；平均每个位置的熵：基座 0.599，grpo 0.132，drgrpo 0.121，cliphigher 0.131，random 0.501，random-noclip 0.525，distill 0.281
```

![玩具任务上三种 GRPO 变体的训练曲线：训练批次的奖励从 0.18 升到约 0.6，平均每个位置的熵从 0.59 降到 0.12–0.13，三条曲线几乎重合；前 40 步熵已经掉了一半](/thinking-and-acting/figures/reason-toy-train.svg)

**怎么读这张图：** 左边是训练批次的平均奖励，右边是测试题上的平均熵。三种变体的曲线重合，熵在前 40 步就从 0.59 掉到约 0.28，和 Cui 等“大部分熵在最初一小段训练里耗掉”的描述一致。Clip-Higher 没有显出作用，原因可能有两个：我们每批只做 4 次 minibatch 更新，被上界挡住的 token 不多；回答只有 6 个 token，没有“分叉”的空间。这是实验边界，不能当作 Clip-Higher 无效的证据。

## 4. 序列级比值：GSPO

Qwen 团队的 GSPO（arXiv 2507.18071）认为 GRPO 的问题更根本：重要性采样要在很多样本上平均才能纠正分布差异，而 GRPO 给每个 token 的比值只来自**一次**采样，起不到纠正作用，只引入噪声；噪声沿长序列累积，再被裁剪放大，最终导致“往往不可逆”的崩溃。它的原则是“**优化目标的单位要和奖励的单位一致**”：奖励是给整条回答的，比值也应该按整条回答算，

$$
s_i(\theta)=\Big(\frac{\pi_\theta(o_i\mid q)}{\pi_{\theta_\text{old}}(o_i\mid q)}\Big)^{1/|o_i|}=\exp\Big(\frac{1}{|o_i|}\sum_t\log\frac{\pi_\theta(o_{i,t}\mid\cdot)}{\pi_{\theta_\text{old}}(o_{i,t}\mid\cdot)}\Big),
$$

再对 $s_i$ 做裁剪。开 $1/|o_i|$ 次方是为了让不同长度的回答落在同一个数值范围，因此 GSPO 的裁剪宽度左边只有 $3\times10^{-4}$、右边 $4\times10^{-4}$（GRPO 对照组是 0.2 和 0.27），小了约三个数量级；被裁掉的 token 比 GRPO 多两个数量级，训练效率反而更高。

GSPO 最实际的好处在 MoE 上。Qwen3-30B-A3B 每做一次梯度更新，新策略下大约 10% 的专家选择会变，逐 token 的比值随之剧烈抖动，GRPO 要靠“路由回放”（把旧策略选的专家记下来，算新策略概率时照用）才能收敛；序列级的似然对这种抖动不敏感，GSPO 不需要回放。论文说 GSPO 用于 Qwen3 的 RL 训练。它的局限也很明显：论文只有曲线，没有给出可以和其他方法逐项对照的基准表。

## 5. 训推不一致：同一组权重，两个概率

前面几节都假设一件事：采样时的策略 $\pi_{\theta_\text{old}}$ 和算梯度时的 $\pi_\theta$，在参数相同的那一刻是同一个分布。实际系统里不是。采样用 vLLM、SGLang 这类推理引擎，为了吞吐用不同的 kernel、批大小随请求变化、KV 缓存一个个追加；算梯度用 FSDP、Megatron 这类训练框架，整段一次前向。[第 1.0 章](./attention-math.md)证明过，逐个追加 KV 和整段计算在**数学上**完全相同，但浮点数的累加顺序不同，bf16 下每一步的舍入误差都不一样，逐层累积到最后的概率上。

这件事 2025 年接连被几家撞上。MiniMax-M1 发现训练模式和推理模式下同一个 token 的概率差得很远，奖励涨不上去；逐层排查后发现问题在 LM head 的高幅值激活，把输出层改成 FP32，两边概率的相关系数从“约 0.9x”提到“0.99x”（论文原文没有给具体数字）。Yao 等在博客里把它称为“你的高效 RL 框架悄悄把训练变成了离策略”，提出截断重要性采样（TIS）：用 $\min(\pi_\text{train}/\pi_\text{infer}, C)$ 给每个 token 加权，纠正采样分布和训练分布的差。Thinking Machines 的 He 等（2025 年 9 月）把根源追到**批不变性**：kernel 的归约策略随批大小、分块方式变化，于是同一个请求和不同的请求凑成一批，结果就不同。他们让 Qwen3-235B 在温度 0 下对同一个提示生成 1000 次，得到 80 种不同的结果，前 102 个 token 全部相同，第 103 个 token 开始分叉；换成批不变的 kernel，1000 次完全一样，RL 训练里采样器和训练器的 KL 恒为 0。Sea AI Lab 的 FP16 论文（arXiv 2510.26788）则认为根源是 bf16 的精度：尾数只有 7 位，换成 10 位尾数的 FP16，序列级的不一致缩小约 24 倍，各种纠正算法之间的差别也随之消失。

**在 Qwen3-0.6B 上量一量。** `--part think` 生成思考轨迹时，记下了每个 token 在**解码时**的 logprob（连续批处理，8 条序列一批，KV 缓存逐个追加，也就是推理引擎的算法）。`--part budget` 再把每条轨迹**整段预填充**一次（训练框架算 logprob 的方式），复算同一批 token 的 logprob，词表投影分别用 bf16 和 fp32：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#qwen3-mismatch

先猜一下：同一组权重、同一串 token，两种算法算出的 logprob 会差多少？

```text
训推不一致（109543 个 token）：|Δlogp| 中位数 0.0000，p99 0.000，最大 0.000
  预填充的词表投影换成 fp32：|Δlogp| 中位数 0.0008，p99 0.054，最大 0.154
  概率的相关系数：解码 vs 预填充(bf16) 1.00000，解码 vs 预填充(fp32 词表投影) 0.99972
```

一点都不差。60 条轨迹、109,543 个 token，逐个解码和整段预填充算出的 logprob 在打印精度内完全相同。`--part mismatch` 开头直接比较了 logits：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#batch-invariance

```text
批大小  1：逐个解码与整段预填充的 logits 最大差 0.0
批大小  8：逐个解码与整段预填充的 logits 最大差 0.0
批大小 24：逐个解码与整段预填充的 logits 最大差 0.0
```

逐位相同，和批大小、同批里别的序列有多长都无关。原因是这台 CPU 上的 bf16 矩阵乘法每一行独立累加、顺序固定，注意力的分数一律转成 fp32 算，softmax 里多出来的被掩掉的位置贡献的是精确的 0。换句话说，我们的引擎碰巧满足了 Thinking Machines 说的“批不变性”。这本身就是一个有用的结论：**KV 缓存逐个追加，不仅数学上、在批不变的 kernel 下连数值上都和整段计算相同；不一致不来自缓存，来自 kernel。**

上面第二行已经显出了一个来源：把预填充的词表投影从 bf16 换成 fp32，99% 的 token 的 logprob 差在 0.054 以内，最大差 0.154，概率的相关系数 0.99972。这正是 MiniMax 改 LM head 精度的那个位置。再换掉注意力：一种是 FlashDecoding 的思路，把 K、V 按 256 个 token 分块，每块单独算 softmax 的最大值和分母再合并，数学上和整块算完全等价；另一种直接用 bf16 矩阵乘算分数和加权和，不先转 fp32。各在前 8 条轨迹上预填充一次，和默认写法比：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#attn-variants

```text
注意力按 256 个 token 分块合并（14994 个 token）：logprob 有变化的 token 83.7%，|Δlogp| 中位数 0.0004，p99 0.102，最大 0.347；整条序列的 log 比值最大 2.18
注意力分数用 bf16（14994 个 token）：logprob 有变化的 token 84.5%，|Δlogp| 中位数 0.0005，p99 0.112，最大 0.397；整条序列的 log 比值最大 4.33
```

![几种数学上等价的算法算出的 logprob 之差：默认写法下逐个解码和整段预填充全部为 0；只换词表投影精度、注意力分块合并、注意力分数用 bf16 时，差异分布在 ±0.1 左右；右图是前 8 条轨迹整条序列的 log 比值，分块合并最大 2.18，bf16 分数最大 4.33](/thinking-and-acting/figures/reason-mismatch.svg)

**怎么读这张图和这组数：** 只改分块方式，八成以上 token 的 logprob 就变了；单个 token 的差很小（中位数 0.0004），但 RL 用的是整条序列的比值：GSPO 这类序列级目标、MIS 这类序列级掩码，看的都是 $\sum_t(\log\pi_\text{train}-\log\pi_\text{infer})$。在平均约 1900 个 token 的思考上，这个和的绝对值最大到 2.18，也就是比值偏到 $e^{-2.18}\approx 1/9$；用 bf16 算分数时最大到 4.33（约 1/76）。右图里的点大多在 0 以下：这些 token 是按默认算法的概率采出来的，换一种算法去看，它们的概率平均略低，这是一个系统性的偏差，不是随机噪声。一个本该接近 1 的重要性比值偏到这个程度，序列级的裁剪或掩码就会把整条样本丢掉。这就是为什么长思考让训推不一致从“可以忽略”变成了“必须处理”：单步的误差没变大，累加的长度变长了。

**实验边界。** 0.6B 的模型、CPU 上的 bf16；真实系统里不一致的来源更多（GPU 上随批大小切换的 GEMM 算法、张量并行的归约顺序、MoE 的路由、FP8 或 FP4 量化的采样），量级通常更大。这里的“推理引擎”和“训练框架”是同一份代码的两种算法，只说明了“数学等价不保证数值相同”，不代表任何具体框架的数字。

## 6. 业界怎样处理不一致

到 2026 年，处理办法分成三类。

**在算法上纠正。** TIS 和它的序列级版本 MIS（按整条序列的比值掩掉偏差过大的样本），以及 DeepSeek-V3.2（arXiv 2512.02556）的一组做法：优势不除以标准差；KL 估计乘上 $\pi_\theta/\pi_\text{old}$ 变成无偏的；**离策略序列掩码**，只把优势为负、而且采样概率和当前策略偏差超过阈值的序列从损失里去掉（“模型从自己的错误里学得最多，但偏离太远的负样本有害”）；**保持路由**，训练时沿用推理引擎选的专家；**保持采样掩码**，top-p、top-k 截掉的 token 在训练时也截掉，否则两边的动作空间不同。这里的 $\pi_\text{old}$ 直接取推理引擎返回的采样概率，所以同时覆盖了 minibatch 的陈旧和引擎的数值差异。2026 年又有一批论文把不一致拆成“恒定的数值偏差”和“策略滞后”两部分分别处理（score centering、CIS、DLC、GRACE 等）。

**在数值上消除。** 把 LM head 或 logits 改成 FP32（MiniMax-M1；Meta 等的 ScaleRL 在 40 万 GPU 小时的研究里发现这一项把渐近性能从 0.52 提到 0.61）；改用 FP16；或者像 DeepSeek-V4 那样，从预训练、后训练到推理全部用“端到端、逐位批不变、确定性”的 kernel，专家权重做 FP4 量化感知训练、采样时直接用 FP4 权重，让采样行为和线上部署完全一致（§3.3、§5.2.1）。

**在目标上容忍。** GSPO 的序列级似然“对精度差异宽容得多”，论文甚至建议直接用推理引擎返回的似然，省掉训练框架的复算。ScaleRL 的大规模对照也发现 CISPO 和 GSPO 的渐近性能明显高于 DAPO，而损失怎么聚合、优势怎么归一化这类选择，主要影响的是效率而不是上限。

## 7. 用 2026 年的眼光核对

| 改进 | 修的问题 | 证据强度 | 后来 |
| --- | --- | --- | --- |
| Dr. GRPO（去掉 $1/\lvert o\rvert$ 和标准差） | 错误回答越来越长；偏向太易/太难的题 | 1.5B–7B，Oat 框架 | 去掉标准差被 DeepSeek-V3.2、Olmo 3 采用 |
| DAPO 四件套 | 熵塌缩、零梯度的组、超长、长回答 token 权重小 | Qwen2.5-32B，逐项消融 30→50 | 动态采样、Clip-Higher 成为常规配置；ProRL 等沿用 |
| CISPO | 低概率的分叉 token 被裁掉 | MiniMax-M1 与 32B 对照 | ScaleRL 选它作为最终配方 |
| GSPO | 逐 token 比值噪声大；MoE 路由抖动 | Qwen3-30B-A3B，只有曲线 | 用于 Qwen3；ScaleRL 中与 CISPO 并列 |
| TIS / MIS / 掩码 / FP32 head / 批不变 kernel | 推理引擎和训练框架的概率不一致 | 多家独立复现 | 2026 年成为默认关注项；DeepSeek-V4 做到逐位一致 |

这一轮改进有一个共同点：它们修的都是**训练是否稳、效率高不高**，而不是“RL 能把模型推到哪里”。ScaleRL 的结论最能说明这一点：大多数设计选择只改变曲线爬升的快慢，不改变渐近值。至于渐近值本身由什么决定，是[第 5.4 章](./what-rl-teaches.md)的问题。

## 8. 和这本书的关系

训推不一致把本书两条看似无关的线接到了一起。一条是推理系统：KV 缓存按块追加、连续批处理、预填充和解码分开跑（专题一的 1.0、1.10、1.11 章），每一项都是为了吞吐；另一条是训练：RL 需要采样分布和训练分布一致。前者的每一项优化都在悄悄改变数值，于是推理系统的工程选择第一次直接影响了训练的正确性。这也是为什么 DeepSeek-V4 宁可多花工程量，也要让推理和训练逐位一致。到了 Agent 场景（专题六），多轮对话、工具调用让轨迹更长、批组成更乱，这个问题只会更突出。

::: warning 常见误区
- **“GRPO 不需要价值模型，所以没有偏差。”** 组内基线本身无偏，但 $1/|o_i|$ 和除以标准差都会引入偏差：前者偏向更长的错误回答，后者偏向太容易或太难的题。
- **“Clip-Higher 一定能防止熵塌缩。”** 它放宽的是低概率 token 被推高的上限；在更新次数少、回答很短的设置里（如本章的玩具）几乎没有作用；MiniMax 也报告在 16 次离策略更新的设置下它不够用。
- **“同一组权重，推理引擎和训练框架算出的概率应该一样。”** 数学上一样，数值上不一样：kernel、批大小、预填充还是逐个解码，都会改变 bf16 的舍入。要么纠正（TIS、掩码），要么消除（FP32 head、FP16、批不变 kernel），要么容忍（序列级比值）。
- **“温度 0 就是确定性的。”** Thinking Machines 的实验里，同一个提示在温度 0 下生成 1000 次得到 80 种结果，原因是批组成不同带来的数值差异，不是采样随机性。
:::

## 本章结论

GRPO 的目标函数里有三处看似无害的设计：按回答长度平均、除以组内标准差、逐 token 的重要性比值。Dr. GRPO 和 DAPO 的 token 级损失修第一处（否则错误回答会越来越长），Dr. GRPO 去掉第二处，GSPO 把第三处改成序列级以稳住 MoE；DAPO 的 Clip-Higher、CISPO 和关于熵的研究则对付 RL 最常见的副作用：熵在训练初期迅速耗尽，能力随之封顶。玩具实验里三种变体的 pass@1 分不出差别，熵都从 0.60 塌到约 0.13。2025 年下半年最受关注的问题是训推不一致：推理引擎逐个追加 KV、按变化的批组成计算，训练框架整段预填充，同一组权重给出不同的概率，RL 悄悄变成离策略。业界的应对分三类：用重要性权重或掩码纠正，用 FP32 输出层、FP16、批不变 kernel 消除，或者用序列级比值容忍。这些改进提高的是训练的稳定和效率，而不是 RL 能达到的上限。

## 检查理解

1. 同一组里有两个错误回答，优势都是 −1，长度分别是 100 和 1000 个 token。在 GRPO 的目标下，它们每个 token 受到的惩罚差多少？长期会让模型怎样变化？Dr. GRPO 怎样修？

   <details><summary>参考答案</summary>

   GRPO 先对每个回答按长度平均，所以每个 token 的系数是 $\hat A_i/|o_i|$：短的是 −1/100，长的是 −1/1000，差 10 倍。错误回答越长，每个 token 被罚得越轻，模型会倾向于在答错时写得更长。Dr. GRPO 把 $1/|o_i|$ 换成一个与回答无关的常数（例如生成长度上限），每个 token 的权重就只由优势决定；DAPO 的做法是对一批里所有 token 平均，效果类似。

   </details>

2. 为什么说对称裁剪对低概率 token 是一道“窄门”？这和熵塌缩有什么关系？

   <details><summary>参考答案</summary>

   裁剪限制的是比值 $\pi_\theta/\pi_\text{old}$，不是概率的绝对变化。$\varepsilon=0.2$ 时，旧概率 0.01 的 token 一次最多到 0.012，旧概率 0.9 的 token 可以到 1.08（实际被 1 截住）。熵的下降主要来自“高概率、正优势”的 token 被继续推高，上升则依赖“低概率、正优势”的 token 被推高；后者被裁剪挡住，熵就只降不升。Clip-Higher 放宽上界，CISPO 改成裁权重、保留梯度，都是为了让这些 token 继续起作用。

   </details>

3. GSPO 为什么要对序列概率比开 $1/|o_i|$ 次方？它为什么能让 MoE 不再需要路由回放？

   <details><summary>参考答案</summary>

   整条序列的概率比是各 token 比值的乘积，长度越长越容易变得极大或极小；开 $1/|o_i|$ 次方相当于取 log 比值的平均，让不同长度的回答落在同一个数值范围，裁剪才有统一的意义。MoE 每次更新后约 10% 的专家选择会变，个别 token 的比值随之剧烈抖动；序列级的平均把这种局部抖动平滑掉了，所以不必把旧策略的路由记下来回放。

   </details>

4. 第 1.0 章说逐个追加 KV 和整段计算“只差浮点舍入”，为什么到了 RL 里这点舍入就成了问题？

   <details><summary>参考答案</summary>

   推理时，舍入误差只让输出略有不同，用户察觉不到。RL 的梯度要用 $\pi_\text{train}/\pi_\text{infer}$ 这样的比值，或者默认两者相等：采样分布来自推理引擎，梯度按训练框架的概率算。两者的差异让训练变成离策略的，而且差异不是随机的，会随训练、随序列长度累积；个别 token 的概率差到一定程度，比值会极大或极小，再经过裁剪，就会让训练不稳甚至崩溃。长思考的序列动辄上万个 token，误差的累积更明显，所以这个问题在推理模型的 RL 里才变得突出。

   </details>

## 参考资料

- Shao 等，[DeepSeekMath](https://arxiv.org/abs/2402.03300)，2024，§4（GRPO）。
- Yu 等，[DAPO: An Open-Source LLM Reinforcement Learning System at Scale](https://arxiv.org/abs/2503.14476)，2025。
- Liu 等，[Understanding R1-Zero-Like Training: A Critical Perspective](https://arxiv.org/abs/2503.20783)，2025（Dr. GRPO）。
- Zheng 等，[Group Sequence Policy Optimization](https://arxiv.org/abs/2507.18071)，2025。
- MiniMax，[MiniMax-M1](https://arxiv.org/abs/2506.13585)，2025，§3（CISPO、FP32 输出层）。
- Cui 等，[The Entropy Mechanism of Reinforcement Learning for Reasoning Language Models](https://arxiv.org/abs/2505.22617)，2025；Wang 等，[Beyond the 80/20 Rule](https://arxiv.org/abs/2506.01939)，NeurIPS 2025。
- Yao 等，[Your Efficient RL Framework Secretly Brings You Off-Policy RL Training](https://fengyao.notion.site/off-policy-rl)，2025（博客）。
- He 等，[Defeating Nondeterminism in LLM Inference](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)，Thinking Machines，2025。
- [Defeating the Training-Inference Mismatch via FP16](https://arxiv.org/abs/2510.26788)，2025。
- DeepSeek-AI，[DeepSeek-V3.2](https://arxiv.org/abs/2512.02556)，2025，§3.1；[DeepSeek-V4](https://arxiv.org/abs/2606.19348)，2026，§3.3、§5.2.1。
- Khatri 等，[The Art of Scaling Reinforcement Learning Compute for LLMs](https://arxiv.org/abs/2510.13786)，2025（ScaleRL）。

[返回全书总览](./index.md) · 上一章：[5.2 DeepSeek-R1](./deepseek-r1.md) · 下一章：[5.4 RL 教会了什么](./what-rl-teaches.md)
