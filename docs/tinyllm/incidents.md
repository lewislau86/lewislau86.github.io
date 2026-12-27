---
title: "附录 A：真实大模型事故簿"
description: "TinyLLM 只有一百多万参数、在一台 CPU 上用 FP32 训几百步，真实大模型踩过的坑它大多踩不到。这一篇按事故讲：PaLM 的损失尖峰、OPT 的训练日志、Llama 3 的 419 次中断、Kimi K2 的 QK-Clip、DeepSeek-V3 的 FP8 累加、梯度累积的分母、BF16 下的 RoPE、温度为 0 也不可复现、MiniMax-M1 的训推不一致、MoE 的路由和强化学习的熵坍缩；每件事说清经过、原因、修法，再链接回本课讲原理的那一章，以及附录 B～D 里能在小模型上复现的部分。"
pageClass: tinyllm-course
---

# 附录 A：真实大模型事故簿

[课程总览](./index.md) · [上一章](./llm-agent-interaction.md) · [下一篇：附录 B](./incidents-numerics.md)

::: tip 本篇学习目标
能说清 TinyLLM 和真实大模型之间差在哪几个“放大器”上（参数量、训练时长、卡数、单次训练的代价、数值精度、训练与推理是不是同一套系统），并把每件事故归到其中一个；能讲出十几件公开报告过的事故各自的现象、原因和修法；知道哪些可以在小模型上提前看到苗头（附录 B～D 做了实验），哪些只能靠读案例。

**前置：** 读完第 12 章就能读懂大部分；每件事故末尾都链接了讲原理的章节，遇到没读过的可以先跳过。

**实践方式：** 本篇只讲案例，没有代码。能复现的部分在[附录 B](./incidents-numerics.md)（数值与表示）、[附录 C](./incidents-training.md)（训练过程）、[附录 D](./incidents-rl.md)（强化学习），各配一个脚本，CPU 上半分钟到两分钟。
:::

读到这里，你可能会有一个疑问：TinyLLM 只有 131 万参数（第 12 章），后面大部分实验用的代理模型更小，只有 16 万；它在一台 CPU 上用 FP32 训几百步，几乎没遇到过“数值不稳定”。那真正训练一个几百亿、上万亿参数的模型时，坑都在哪里？

这一篇换一个角度回答：不从原理出发，而是从公开报告过的**事故**出发。每一件都来自技术报告、论文或工程博客，写清楚当时看到了什么、后来查出的原因、怎么修的，再链接回本课讲原理的那一章。

## 为什么 TinyLLM 踩不到这些坑

真实模型的坑，大多是被下面几个“放大器”放大出来的。TinyLLM 在每一个上都差了好几个数量级：

| 放大器 | TinyLLM | 真实模型 | 它会引出什么 |
| --- | --- | --- | --- |
| 宽度与参数量 | 16 万～131 万 | 数十亿到上万亿 | 离群特征、超大激活 |
| 训练时长 | 几百步、几十万 token | 数十万步、数万亿 token | 只在长训练里慢慢累积的问题，比如 FP8 下 SwiGLU 的离群值被一步步放大 |
| 卡数 | 1 台 CPU | 数千到数万张卡 | 硬件故障、静默数据损坏、慢节点；频率和卡数成正比 |
| 单次训练的代价 | 秒到分钟 | 数月、上千万美元 | 不能出了问题就从头再来，只能回滚、跳数据、在线修补 |
| 数值精度 | FP32 | BF16、FP8 | 舍入、位置精度、累加误差 |
| 系统数量 | 一份 PyTorch 代码 | 训练框架、推理引擎、强化学习框架各一套 | 同一组参数在不同系统里算出不同的数 |

不过，说“小模型完全看不到”也不对。[Wortsman 等（2023）](https://arxiv.org/abs/2309.14322)发现，好几种大模型上的不稳定，在小模型上把学习率调大就能诱发出来，对策也同样有效；[第 25 章](./large-model-stability.md)就是这样复现了注意力分数失控。附录 B～D 沿用这个思路，把下面能复现的几件在小模型上量了一遍。

[![真实大模型事故簿总览：四列分别是预训练数值、基础设施、推理、后训练，每列三件事故，例如 PaLM 的损失尖峰、Llama 3 的 419 次中断、BF16 下的 RoPE、MiniMax-M1 的训推不一致](/tinyllm/figures/incidents-overview.svg)](/tinyllm/figures/incidents-overview.svg)

怎么读这张图：四列对应模型生命周期的四段，每张卡片是一件事故和一句话的经过。下面按同样的顺序逐件展开。

## 1. 预训练：数值与稳定

### PaLM 的损失尖峰（2022）

[PaLM](https://arxiv.org/abs/2204.02311) 540B 训练时，损失曲线大约出现了 20 次尖峰：损失突然跳高，而且出现的时间很不规律，有时已经训到很后面。他们的处理办法很朴素：从尖峰开始前大约 100 步的检查点重新开始，跳过尖峰附近大约 200～500 个 batch 的数据。

更有意思的是他们的排查结论：尖峰**不是坏数据单独造成的**。把尖峰附近的那些 batch 拿出来，从另一个更早的检查点开始训，并不会再出现尖峰。所以它是“这批数据 × 模型当时的参数状态”共同造成的，换掉其中一样就过去了。这也说明了为什么尖峰很难提前防住：同一批数据，换个时间喂就没事。

**在本课里：**[第 20 章](./gradient-stability.md)人为注入了一次梯度尖峰，看裁剪怎样挡住它；[第 21 章](./training-loop.md)讲了怎样存检查点、怎样从检查点逐位恢复，这正是“回滚”的前提。

### Kimi K2：注意力分数破千（2025）

[Kimi K2](https://arxiv.org/abs/2507.20534) 用 Muon 优化器代替 AdamW。他们在一个激活 90 亿、总共 530 亿参数的中等规模实验里发现，注意力分数（softmax 之前的 $q\cdot k$）很快涨到 1000 以上，随之出现损失尖峰，有时直接发散。这正是第 25 章在小模型上用大学习率复现的那种失控，只是换了优化器以后来得更快。

常规的解法是 QK Norm，可 K2 用的 MLA 注意力在推理时不显式存每个头的 K，加不了。他们换了一个位置下手，叫 QK-Clip：每一步更新之后，量每个头的最大注意力分数，超过 100 的头，把它的 $W_q$、$W_k$ 按比例缩小。前 7 万步里有 12.7% 的头至少被裁过一次，之后分数自己回落、不再触发；15.5 万亿 token 的预训练全程没有出现损失尖峰。

**在本课里：**[第 25 章](./large-model-stability.md)复现了注意力分数失控和 QK Norm 的效果，也介绍了 QK-Clip 和 Gemma 2 的软截断。

### DeepSeek-V3：FP8 矩阵乘只累加约 14 位（2024）

[DeepSeek-V3](https://arxiv.org/abs/2412.19437) 的大部分矩阵乘用 FP8 算。他们发现，H800 的张量核在做 FP8 矩阵乘时，部分和只保留大约 14 位精度，远低于 FP32；矩阵的内维一大（比如 4096），累加误差就不能忽略。修法是每累加 128 个数，就把部分和挪到 CUDA core 上用 FP32 继续加。缩放因子也做得很细：激活每 1×128 个数一个，权重每 128×128 个数一个，这样一个离群值只影响它所在的小块。报告说整个训练没有出现过不可恢复的损失尖峰，也没有回滚过。

另一项研究说明了 FP8 的坑为什么难发现：[Fishman 等（2024）](https://arxiv.org/abs/2409.12517)把 FP8 训练拉长到 2 万亿 token，才遇到此前短训练里看不到的发散。原因是 SwiGLU 的两个权重向量在训练中慢慢对齐，把个别通道的激活放大成离群值，FP8 装不下。这是“训练时长”这个放大器的典型例子：前一千亿 token 一切正常。

**在本课里：**[第 19 章](./precision.md)讲了浮点格式、舍入和累加精度；[第 30 章](./quantization.md)量到 TinyLLM 最大的离群值也出现在 SwiGLU 相乘之后（`down` 的输入），只有中位数的 14.8 倍。

### OLMo 2：一整套稳定性配方（2024）

[OLMo 2](https://arxiv.org/abs/2501.00656) 的上一版模型训练时，梯度范数频繁出现尖峰，而且模型越大越频繁。他们逐项排查，最后改了一整套：

- **数据。** 尖峰附近的数据里，常见很长的重复片段（同一个 1～13 个 token 的片段连续重复几十次）；过滤掉连续重复 32 次以上的文档。
- **嵌入不做 weight decay。** 对嵌入做 weight decay，会让嵌入的范数慢慢变小、梯度范数相应变大。
- **其他。** 加 QK Norm、z-loss，换初始化，把 Adam 的 $\varepsilon$ 从 1e-5 调到 1e-8。

**在本课里：**[第 14 章](./data-pipeline.md)讲去重；[第 16 章](./optimizers.md)讲 Adam 和分组 weight decay。值得注意：TinyLLM 的写法是“二维的参数都衰减”，嵌入表也在其中，正是 OLMo 2 改掉的那种做法。[附录 C](./incidents-training.md) 在小模型上做了“嵌入衰减与否”和“$\varepsilon$ 多大才不能忽略”两组对照。

### 超大激活与注意力汇（2023～2024）

[Sun 等（2024）](https://arxiv.org/abs/2402.17762)在 LLaMA2-7B 的残差流里发现，极少数激活比中位数大约 10 万倍，固定出现在两个维度上，而且只出现在第一个 token 和第一个句号或换行上。它们的值几乎不随输入变化，作用相当于一个偏置，并让大量注意力落到这几个 token 上。这和 [StreamingLLM](https://arxiv.org/abs/2309.17453) 发现的“注意力汇”是同一件事：滑动窗口推理时如果丢掉开头几个 token 的 KV，困惑度会急剧上升，保留 4 个就能稳住。

这类大数对量化（[第 30 章](./quantization.md)）、FP8 训练和 KV cache 淘汰都有影响。[LLM.int8()](https://arxiv.org/abs/2208.07339) 观察到，离群特征大约在 6.7B 参数附近突然成片出现，朴素的 INT8 推理随之失效。

**在本课里：**[附录 B](./incidents-numerics.md#massive) 在代理模型上量了：TinyLLM 也有一个固定维度在逗号、句号和 `<eos>` 上特别大，但只是中位数的 17～28 倍；第 0 个位置上没有注意力汇。

## 2. 基础设施与工程 {#infrastructure}

### OPT-175B 的训练日志（2022）

Meta 训练 [OPT-175B](https://arxiv.org/abs/2205.01068) 时公开了整本训练日志。992 张 A100 训了大约两个月，至少手动重启了 35 次，自动重启估计在 70 次以上，原因包括显存 ECC 错误、网络故障、GPU 掉线；前后换下了 100 多台机器。损失发散时的处理是回滚到更早的检查点、降低学习率再继续。日志里还记了他们中途试过把优化器换成 SGD，很快停滞，又换了回来。

这份日志的价值在于它展示了大模型训练的日常：不是一条平滑的曲线，而是一连串“发现问题、回滚、改一个设置、继续”。

### Llama 3：54 天里 419 次意外中断（2024）

[Llama 3](https://arxiv.org/abs/2407.21783) 405B 用了 16,384 张 H100。在一段 54 天的预训练里，作业一共中断了 466 次，其中 47 次是计划内的维护，419 次是意外。意外中断里，大约 78% 是确认或疑似的硬件问题：GPU 故障 148 次、显存（HBM3）72 次、网络交换机和线缆 35 次；软件 bug 54 次。平均大约每 3 小时一次。靠自动检测、驱逐坏节点、从检查点自动恢复，他们仍然保持了 90% 以上的有效训练时间。

同一份报告里还有两件小模型想象不到的事：白天气温高，训练吞吐有 1～2% 的昼夜波动；上万张卡同时开始或停止计算，整个数据中心的功耗会在瞬间波动几十兆瓦，供电系统要能扛住。

“疑似硬件问题”里有一类特别麻烦：**静默数据损坏**（silent data corruption）。芯片算错了，但不报错，结果是一个看起来正常的错数。Meta 在[整个机群上系统地观察过这类问题](https://arxiv.org/abs/2102.11245)。

**在本课里：**[第 21 章](./training-loop.md)讲了检查点、恢复，以及“多久存一次”的估算 $\sqrt{2CM}$。[附录 C](./incidents-training.md#sdc) 在训练中人为翻转一位，看一个错数会留下什么痕迹、哪种保护有用。

### transformers：梯度累积的分母（2024）

2024 年 10 月，有人发现用梯度累积训练和直接用大 batch 训练，损失曲线对不上。原因是 transformers 的 Trainer 对每个 micro-batch 先按 token 求平均、再对各 micro-batch 求平均；序列长短不一时，这不等于按全部 token 求平均。4.46.0 版修复之前，几乎所有基于它做微调的库都带着这个偏差，损失照样下降，没有任何报错。

**在本课里：**[第 15 章](./language-model-loss.md)第 5 节量过这个偏差（按长度分组时梯度方向的余弦只有 0.939），并讲了这次事故和正确的写法。

## 3. 推理与部署

### BF16 下的 RoPE（2024）

RoPE 的旋转角是“位置 × 频率”。如果这一步在 BF16 里算，问题从位置本身就开始了：BF16 只有 8 位有效数字，256 以上的整数就存不全，4096 以上每 16 个整数才有一个能表示。2024 年初，Unsloth 的作者发现 transformers 里的 RoPE 在 `autocast` 下会被自动降到 BF16 算，上下文 8192 时，最后几个位置全被当成了 8192；[修复](https://github.com/huggingface/transformers/pull/29285)是在 RoPE 这一步关掉 autocast，强制 FP32。此后 transformers 各个模型的 RoPE 代码里都带着一句注释：“Force float32 since bfloat16 loses precision on long contexts”。

即使角度用 FP32 算对了，后面的旋转和点积在 BF16 里做，相对位置也会有误差。[Wang 等（2024）](https://arxiv.org/abs/2411.13476)发现这种误差在长上下文里会破坏 RoPE“只依赖相对位置”的性质；MegaBeam 模型的大海捞针测试失败，最后的修法也是把 RoPE 的计算单独放回 FP32。

**在本课里：**[第 19 章](./precision.md)开头的“1001 去哪儿了”就是同一个原因；[附录 B](./incidents-numerics.md#rope) 量了三种精度下注意力分数随绝对位置的误差。

### 温度为 0 也不可复现（2025） {#nondeterminism}

Thinking Machines 做了一个实验：用 Qwen3-235B，温度设为 0，同一个提示（“讲讲 Richard Feynman”）请求 1000 次，每次生成 1000 个 token。结果得到 80 种不同的回答。前 102 个 token 完全一样，第 103 个 token 开始分叉：992 次说他生在 “Queens, New York”，8 次说 “New York City”。

[他们的分析](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)指出，主要原因不是常说的“GPU 并发、原子加法顺序随机”，而是**批不变性**：矩阵乘、归一化、注意力的内核会根据批的大小换一种切分和归约顺序，而一个请求被拼进多大的批，取决于同一时刻服务器上有多少别人的请求。浮点加法不满足结合律，顺序一变，结果就差最后几位；某一步第一名和第二名的分数又恰好很近，就换了一个 token，后面全不一样了。换成批不变的内核以后，1000 次结果逐位相同，代价是变慢。

**在本课里：**[第 34 章](./inference-optimization.md)观察到 INT8 量化让 16 个请求的贪心输出改变，机理相同；[附录 B](./incidents-numerics.md#batch-invariance) 在 CPU 上量了“单独算”和“一起算”的差别有多大，以及多近的平局会被它翻过来。

## 4. 后训练：强化学习

### MiniMax-M1：训练端和推理端的概率对不上（2025）

强化学习的一步分两半：用推理引擎（vLLM、SGLang 之类）大批量采样回答，再用训练框架算这些回答的对数概率、求梯度。两边用的是同一组参数，理论上给同一个 token 的概率应该相同。[MiniMax-M1](https://arxiv.org/abs/2506.13585) 训练时发现，两边的概率相关系数只有大约 0.9，奖励涨不上去。逐层排查以后，误差主要来自输出层（LM head）：那里的激活数值很大，低精度下误差最明显。把输出层提到 FP32 以后，相关系数升到 0.99 左右，奖励恢复增长。

同一份报告还记了一个优化器的坑：他们训练时的梯度大小从 1e-18 到 1e-5 不等，大部分小于 1e-14，比 Adam 默认的 $\varepsilon=10^{-8}$ 小得多，于是把 $\varepsilon$ 调到了 1e-15（$\beta_2$ 也调到 0.95）。

[Yao 等（2025）](https://fengyao.notion.site/Your-Efficient-RL-Framework-Secretly-Brings-You-Off-Policy-RL-Training-237721e3f6c48094ad67dad3ac091c56)系统地分析了这个问题：训推不一致让名义上的 on-policy 算法实际变成了 off-policy。他们给出的修法是**截断重要性采样**（TIS）：每个 token 的梯度乘上“训练端概率 ÷ 推理端概率”，并把这个比值截断在一个上限（常用 2）以内。

**在本课里：**[第 41](./rlhf.md)、[43 章](./grpo.md)的采样和训练用的是同一份 FP32 代码，这个问题天然不存在。[附录 D](./incidents-rl.md#mismatch) 故意让采样端用 BF16 输出层、INT8、INT4，量两边差多少，并在 GRPO 里试了加不加 TIS。

### MoE：更新一步，路由就变了（2025）

MoE 模型（[第 26 章](./mixture-of-experts.md)）做强化学习更麻烦：同一个回答，参数更新一次以后，路由器选中的专家可能就变了，新旧策略的概率之比剧烈波动。Qwen 团队在 [GSPO](https://arxiv.org/abs/2507.18071) 里报告，用 GRPO 训练 MoE 模型时，要靠“路由重放”（把采样时的路由记下来，算概率时照样用）才能收敛；他们把重要性比率从逐 token 改成按整条序列算，才去掉了这个补丁。路由不一致也是训推不一致的一种：推理引擎和训练框架的路由器数值上差一点，选中的专家就可能不同。

### 熵坍缩（2025）

[Cui 等（2025）](https://arxiv.org/abs/2505.22617)在多个模型和算法上观察到同一个现象：强化学习一开始，策略的熵就迅速掉到接近 0，模型只会写一种答案，不再探索，性能随之见顶。他们证明熵的变化由“动作的概率和它的优势之间的协方差”驱动：高概率又高优势的 token 被加强，熵就下降，而这个协方差在实践中一直是正的。DAPO 的 clip-higher、他们提出的 Clip-Cov 和 KL-Cov，都是想办法让熵降得慢一点。

**在本课里：**[第 43 章](./grpo.md)看到 3 个种子都收敛到同一个韵组；[附录 D](./incidents-rl.md#entropy) 记下了每一步的熵：100 步里从 5 降到 0.03～1.4，模型学会了用“年年年年”凑韵脚。

## 这些事故的共同点

把十几件事放在一起看，有三点反复出现：

- **问题出现在“放大”之后。** 参数量放大引出离群值，时长放大引出慢慢累积的漂移，卡数放大让小概率的硬件故障变成每天都有，系统一多就有不一致。小模型上看不到，不是因为小模型做对了，而是放大器没开。
- **很多问题不报错。** 梯度累积的分母、BF16 的位置、静默数据损坏、训推不一致，损失照样下降，程序照样运行。发现它们靠的是对照（换一种算法再算一遍，看结果对不对得上）和监测（梯度范数、注意力分数、两边概率的差）。
- **修法往往很朴素。** 回滚、跳数据、把某一步提到 FP32、截断一个比值、把一个参数排除在 weight decay 之外。难的是定位，不是修。

这也是本课一直坚持“同一组 batch、多个种子、写明口径”的原因：对照做得干净，才看得出一个本不该有的差别。

::: warning 常见误区
- **小模型稳定，说明这套配方在大模型上也稳定。** 本篇大部分事故的触发条件（规模、时长、卡数、精度、系统不一致）在小模型上都不存在。小模型能做的是在调大学习率、降低精度、人为注入错误之后，提前看到某些现象的苗头。
- **损失在降，训练就没问题。** 梯度累积的分母、训推不一致都不影响损失下降。要和一个“应该相同”的参照比。
- **温度为 0 就一定可复现。** 推理服务里，同一个请求的结果还取决于它和谁拼在一个批里。
:::

## 检查理解

1. PaLM 发现把尖峰附近的数据换一个检查点重新训，尖峰不再出现。这对“提前过滤掉会引起尖峰的数据”这个想法意味着什么？

   <details><summary>参考答案</summary>

   意味着不能指望单靠数据过滤防住所有尖峰：同一批数据在某个参数状态下引起尖峰，在另一个状态下没事，所以没法只看数据就判断它“危险”。过滤仍然有用（OLMo 2 去掉长串重复片段后尖峰少了很多），但还需要监测加回滚这条兜底的路。

   </details>

2. Llama 3 的 419 次意外中断里，GPU 和显存的问题占了一半以上。如果卡数翻倍、其他不变，平均多久中断一次？“多久存一次检查点”应该怎么跟着变？

   <details><summary>参考答案</summary>

   故障率大致和卡数成正比，卡数翻倍，平均间隔从约 3 小时缩短到约 1.5 小时。按第 21 章的估算，最佳保存间隔约为 $\sqrt{2CM}$，$M$ 减半，间隔缩小到原来的 $1/\sqrt{2}$，约 0.7 倍；如果保存本身的耗时 $C$ 不变，花在保存上的时间比例会上升，所以大规模训练要把保存做成异步、做得更快。

   </details>

3. 为什么“温度为 0 也不可复现”在大模型上明显，在 TinyLLM 上几乎看不到？

   <details><summary>参考答案</summary>

   内核换顺序带来的只是最后几位的差别。要翻转一个 token，这一步第一名和第二名的分数必须近到和这个差别同一量级。TinyLLM 用 FP32，差别在 1e-6 左右，验证集上几乎没有位置的分数差这么小（附录 B）；大模型用 BF16，差别大几个数量级，回答又长达上千 token，总有某一步碰上。

   </details>

4. MiniMax-M1 把输出层提到 FP32，为什么偏偏是输出层？

   <details><summary>参考答案</summary>

   他们逐层比较以后发现输出层的误差最大：那里的激活数值很大，又要和整个词表做矩阵乘、再过 softmax，低精度下的相对误差直接变成概率上的误差。而强化学习的梯度里正好要用到“训练端概率 ÷ 推理端概率”，这一层的误差影响最直接。

   </details>

## 参考资料

- [PaLM: Scaling Language Modeling with Pathways，Chowdhery 等，2022](https://arxiv.org/abs/2204.02311)（第 5.1 节，损失尖峰与回滚）
- [OPT: Open Pre-trained Transformer Language Models，Zhang 等，2022](https://arxiv.org/abs/2205.01068)（第 2.5 节与公开的训练日志）
- [The Llama 3 Herd of Models，Llama 团队，2024](https://arxiv.org/abs/2407.21783)（第 3.3.4 节与表 5，训练中断统计）
- [Silent Data Corruptions at Scale，Dixit 等，2021](https://arxiv.org/abs/2102.11245)
- [Kimi K2: Open Agentic Intelligence，Kimi 团队，2025](https://arxiv.org/abs/2507.20534)（MuonClip 与 QK-Clip）
- [DeepSeek-V3 Technical Report，DeepSeek-AI，2024](https://arxiv.org/abs/2412.19437)（FP8 训练的细粒度量化与累加精度）
- [Scaling FP8 training to trillion-token LLMs，Fishman 等，2024](https://arxiv.org/abs/2409.12517)
- [2 OLMo 2 Furious，OLMo 团队，2024](https://arxiv.org/abs/2501.00656)（第 3 节，稳定性）
- [Massive Activations in Large Language Models，Sun 等，2024](https://arxiv.org/abs/2402.17762) · [Efficient Streaming Language Models with Attention Sinks，Xiao 等，2023](https://arxiv.org/abs/2309.17453) · [LLM.int8()，Dettmers 等，2022](https://arxiv.org/abs/2208.07339)
- [Fixing Gradient Accumulation，Hugging Face，2024](https://huggingface.co/blog/gradient_accumulation)
- [transformers PR #29285：RoPE loses precision for Llama / Gemma](https://github.com/huggingface/transformers/pull/29285) · [When Precision Meets Position: BFloat16 Breaks Down RoPE in Long-Context Training，Wang 等，2024](https://arxiv.org/abs/2411.13476)
- [Defeating Nondeterminism in LLM Inference，He 等，Thinking Machines，2025](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)
- [MiniMax-M1，MiniMax，2025](https://arxiv.org/abs/2506.13585)（第 3 节，训推精度不一致与优化器设置）
- [Your Efficient RL Framework Secretly Brings You Off-Policy RL Training，Yao 等，2025](https://fengyao.notion.site/Your-Efficient-RL-Framework-Secretly-Brings-You-Off-Policy-RL-Training-237721e3f6c48094ad67dad3ac091c56)
- [Group Sequence Policy Optimization，Zheng 等，2025](https://arxiv.org/abs/2507.18071)
- [The Entropy Mechanism of Reinforcement Learning for Reasoning Language Models，Cui 等，2025](https://arxiv.org/abs/2505.22617)
- [Small-scale proxies for large-scale Transformer training instabilities，Wortsman 等，2023](https://arxiv.org/abs/2309.14322)

下一篇先看不需要大规模训练就能量出来的四件：[附录 B：小模型复现（一）：数值与表示](./incidents-numerics.md)。
