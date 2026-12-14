---
title: "第 5.5 章：思考多长合适——长度、预算与 KV 缓存的账"
description: "推理时 KV 缓存为什么能一直往后追加，什么时候不能；每个思考 token 要多少显存，并发数怎么估；思考该给多长。实验：自写引擎里逐个解码和整段预填充逐位相同；在 Qwen3-0.6B 的 60 条思考轨迹上直接引用缓存前缀分叉，从 8 个位置截断：硬截断在预算 1024 时只剩 38.3%，插入“结束思考”的预算强制是 76.7%、只用不限长度时 59% 的 token；多轮对话里按 Qwen3 模板删掉历史思考，每轮要重算 263～533 个 token，保留则只要 35～66 个。"
pageClass: tinyllm-course
---

# 第 5.5 章：思考多长合适——长度、预算与 KV 缓存的账

[全书总览](./index.md) · 上一章：[5.4 RL 教会了什么](./what-rl-teaches.md) · 下一章：[5.6 思维链能信吗](./cot-faithfulness.md)

::: tip 本章学习目标
读完后，你能说清推理时 KV 缓存为什么能一直往后追加、从中间分叉也不用重算，以及哪几种情况会让缓存作废（模板删掉历史思考、滑动窗口、压缩、改了思考参数）；能用“2 × 层数 × KV 头数 × 每头维度 × 字节数”算出任意模型每个思考 token 的 KV 大小，再按长度分布的尾部估出一张卡能同时服务几个请求；能解释为什么不该用 max_tokens 硬截断思考，预算强制、思考预算参数和推理强度分别怎样控制长度；并能在自己的任务上，用一次生成、多次分叉的办法量出“预算–准确率”曲线。

**前置：** [第 1.0 章](./attention-math.md) §8（KV 缓存从何而来）、[第 1.11 章](./kv-serving.md)（分页与前缀缓存）、[第 5.2 章](./deepseek-r1.md)的思考轨迹实验。KV 缓存的实现见 TinyLLM [第 28 章](/tinyllm/inference-efficiency)和[第 33 章](/tinyllm/kv-memory)。

**实践方式：** 实验在 <a href="/thinking-and-acting/code/reasoning-lab.py" download>reasoning-lab.py</a> 里：`--part budget`（在 `--part think` 的轨迹上分叉，约 40 分钟）、`--part cache`（只用分词器和 Qwen3 的对话模板，几秒钟）、`--part kv`（只用标准库）。
:::

<ThinkingActingMap :active="4" label="本章：5.5 思考预算与 KV" />

推理模型把能力换成了长度：Qwen3-0.6B 解一道小学应用题，思考的中位数是 1334 个 token（[第 5.2 章](./deepseek-r1.md)）；R1 论文附录里，它在一组竞赛题上平均想 8,793 个 token，最难的题超过 1.8 万；AIME 2025 上 R1-0528 平均每题 2.3 万。每一个思考 token 都要算出自己的 K、V 存进缓存，后面每生成一个 token 都要把它们读一遍。于是有三个很实际的问题：缓存凭什么能一直往后追加；它要占多少显存、一张卡能同时跑几个这样的请求；思考到底该给多长，有没有规则。本章依次回答。

## 1. 为什么能追加：因果掩码与“只依赖前缀”

[第 1.0 章](./attention-math.md)已经证明过：在因果掩码下，位置 $i$ 在每一层的隐藏状态只由第 0 到第 $i$ 个 token 决定，后来的 token 不会回头改它，所以它的 K、V 一旦算出就永远有效。生成下一个 token 时，只要算出新 token 的 $q,k,v$，把 $k,v$ 接到缓存末尾，再让 $q$ 读一遍全部 K、V，结果和把整段重算一遍完全相同。RoPE 不破坏这一点：旋转角只取决于这个 key 自己的位置，写入时转一次就够了，点积里自然只剩相对位置。

这个性质还有一个推论，平时用得不多，对推理模型却很有用：**缓存可以从任意位置分叉**。同一条思考的前 $b$ 个 token 的 KV，不管后面写了什么，都是“只想了 $b$ 个 token”这个状态的精确缓存。所以要比较“思考到第 128、256、512……个 token 就停下来”会怎样，不必生成 8 次，生成一次、再从缓存的 8 个位置分叉就行；分叉出去的序列直接引用原序列缓存的前缀，不复制、不重算：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#branch

本章的引擎里，几条分叉共享同一段前缀时，前缀的 K、V 每层只读一遍，所有分叉的 query 一起和它算分数，再和各自追加的部分合并 softmax（推理系统里叫 cascade attention 或共享前缀注意力）。这一步和[第 1.11 章](./kv-serving.md)的前缀缓存是同一个原理，只是共享的不是系统提示词，而是半截思考。

**数学上相同，数值上呢？** 在这个引擎里，逐个解码（8 条序列一批、KV 一个个追加）和整段预填充（512 个 token 一块）算出的 logits **逐位相同**，`--part mismatch` 开头的检查在批大小 1、8、24 下的最大差都是 0.0；60 条轨迹共 109,543 个 token，两种算法的 logprob 之差最大也不到 0.0005（打印精度）。原因是这台 CPU 上的矩阵乘法每一行独立计算、累加顺序和批大小无关，注意力的分数也一律用 fp32。换一种同样精确、只是分块方式不同的注意力，情况就变了，这是[第 5.3 章](./rlvr-algorithms.md) §5 的实验：按 256 个 token 分块合并 softmax，84% 的 token 的 logprob 发生变化，单个 token 最多差 0.347。对推理来说这点差别无关紧要；对强化学习，它就是“训推不一致”。

## 2. 什么时候不能追加

追加成立的前提是：**上一次请求结束时缓存里的完整序列，正好是这一次请求的提示词的前缀**。有四种常见的情况会打破它。

**模板删掉了历史思考。** 这是推理模型特有、也最常见的一种。Qwen3 的对话模板会从后往前找到最后一个真正的用户提问，只给它之后的助手消息保留 `<think>` 块，之前的轮次只留答案；DeepSeek-R1 的 API 要求多轮对话时不要回传思考内容。于是第二轮的提示词在上一轮回答的位置就和缓存对不上了：

![删掉与保留历史思考时前缀缓存的复用范围：删掉时第 2 轮提示词在“回答 1”处就和缓存分叉，只能复用“问题 1”；保留时上一轮的完整序列是这一轮的前缀，只有“问题 2”要预填充](/thinking-and-acting/figures/reason-cache-diagram.svg)

用 Qwen3-0.6B 自带的 Jinja 模板，拿 `--part think` 里 4 道题的真实思考和回答拼成一段 4 轮对话，量每一轮的提示词里有多少 token 能复用上一轮留在引擎里的缓存：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#cache-reuse

```text
删掉历史思考（Qwen3 模板默认）
  第 1 轮：提示词    73 个 token，可复用     0，要重新预填充    73
  第 2 轮：提示词   606 个 token，可复用    73，要重新预填充   533
  第 3 轮：提示词   869 个 token，可复用   606，要重新预填充   263
  第 4 轮：提示词  1179 个 token，可复用   869，要重新预填充   310
保留历史思考
  第 1 轮：提示词    73 个 token，可复用     0，要重新预填充    73
  第 2 轮：提示词  1939 个 token，可复用  1904，要重新预填充    35
  第 3 轮：提示词  2807 个 token，可复用  2741，要重新预填充    66
  第 4 轮：提示词  4802 个 token，可复用  4758，要重新预填充    44
```

![多轮对话中删掉或保留历史思考时，每轮提示词的可复用部分与要重新预填充的部分：删掉时每轮要重算 263 到 533 个 token，保留时只要 35 到 66 个，但第 4 轮提示词从 1179 长到 4802](/thinking-and-acting/figures/reason-cache.svg)

**怎么读这张图：** 删掉历史思考时，每一轮都要把上一轮的回答重新预填充一遍（Qwen3 在思考之后还会写一段两三百 token 的正式解答），思考那部分的缓存则整段作废；保留时每轮只需预填充新问题。但保留的代价同样清楚：第 4 轮的提示词从 1179 个 token 涨到 4802 个，这些思考一直占着上下文和显存，按 API 计费时也算输入。哪个更划算取决于两件事：上一轮的思考对这一轮有没有用，以及缓存命中比重算便宜多少。按 DeepSeek 2026 年的价目，deepseek-flash 命中缓存的输入价格是未命中的五十分之一，deepseek-v4-pro 约三十分之一。

到 2026 年，各家的做法分成三种，演变方向很一致：

| 策略 | 例子 |
| --- | --- |
| 每轮都删 | DeepSeek-R1 API；QwQ、Qwen3、Qwen3.5 模板（最后一次提问之前）；Claude 3.7 到 Sonnet 4.5、Haiku 4.5（API 自动忽略）；OpenAI GPT-5.4/5.5 默认（`reasoning.context = current_turn`）；gpt-oss 的 harmony 格式（给出最终答案之后丢弃）；DeepSeek-V4 不带工具时 |
| 工具循环内保留，新的用户消息到来时删 | DeepSeek-V3.2 明确写成规则；几乎所有模板对“最后一次提问之后”的助手消息都保留；Claude 要求工具调用时原样回传 thinking 块，OpenAI 要求回传 reasoning items，Gemini 要求回传 thought signature |
| 跨轮全部保留 | MiniMax-M2（README 要求不要删 `<think>`）；Claude Opus 4.5 起默认保留；GLM-4.7 的 Preserved Thinking（GLM-5.4 起全端点默认）；DeepSeek-V4 带工具时；Qwen3.6 的 `preserve_thinking` 选项；GPT-5.6、GPT-6 默认 `all_turns`；Kimi K3 始终保留 |

好几家在文档里直接写了缓存上的后果。OpenAI 的 cookbook 说，丢掉上一轮的 reasoning items，第四次调用就“无法完全命中缓存”，他们的测试里从 Completions API 换到 Responses API 后缓存利用率从 40% 升到 80%；Anthropic 的文档说，在会剥离历史 thinking 的模型上，工具调用之后来一条普通的用户消息，第一个被剥离的块之后的缓存全部失效；Qwen3.6 的模型卡说保留思考“能提高 KV 缓存的利用率”；智谱说 Preserved Thinking “提高缓存命中率”，还提醒回传的思考必须和原始输出逐字一致，否则命中率下降。DeepSeek-V3.2 的技术报告给了另一个理由：照 R1 那样每轮都删，模型在每次工具调用后都要把整个问题重新想一遍，“token 效率很差”。

**滑动窗口与淘汰。** gpt-oss 一半的层是 128 个 token 的滑动窗口，窗口外的 KV 不再保留；[第 1.10 章](./kv-compression.md)的淘汰类方法会按注意力分数丢掉一部分 token。这些都不再是单纯的追加，前缀缓存在这些层上也要特殊处理（vLLM 对 DeepSeek-V4.1 的滑动窗口层，命中前缀后要重算最后一个窗口）。

**改了思考的配置。** Anthropic 的文档写明：开关思考、改变思考预算或推理强度，会让消息部分的缓存失效；在把思考配置渲染在工具定义和系统提示前面的模型上，这两部分的缓存也一起失效。同一个对话里应当固定一种思考模式。

**换了模型或采样设置。** 这一条显而易见，但在 Agent 里常被忽略：同一个任务中途切换到另一个模型（比如把简单的步骤交给小模型），缓存就要从头建。

## 3. 每个思考 token 要多少显存

KV 缓存的大小只由架构决定：

$$
\text{每个 token 的 KV 字节数}=2\times\text{层数}\times\text{KV 头数}\times\text{每头维度}\times\text{每个数的字节数}.
$$

“2”是 K 和 V 各一份。MLA 每层只存一个压缩向量加一份 RoPE 键，按 $(\text{kv\_lora\_rank}+\text{qk\_rope\_head\_dim})\times$ 字节数算；混合架构只算全注意力层，线性注意力层的状态大小固定、不随长度增长。按各模型的 `config.json`：

<<< @/public/thinking-and-acting/code/reasoning-lab.py#kv-bytes

```text
Qwen3-0.6B                         112.0 KiB/token   32K token： 3.50 GiB   
Qwen3-8B                           144.0 KiB/token   32K token： 4.50 GiB   
Qwen3-32B / QwQ-32B                256.0 KiB/token   32K token： 8.00 GiB   
Qwen3-235B-A22B                    188.0 KiB/token   32K token： 5.88 GiB   
DeepSeek-R1 / Kimi K2 Thinking      68.6 KiB/token   32K token： 2.14 GiB   MLA
gpt-oss-120b                        36.0 KiB/token   32K token： 1.12 GiB   另 18 层滑动窗口 128，固定 4.5 MiB
Qwen3-Next-80B-A3B                  24.0 KiB/token   32K token： 0.75 GiB   另 36 层线性注意力，固定状态
```

一段 32K token 的思考，在 Qwen3-32B 上占 8 GiB，在 DeepSeek-R1 上占 2.1 GiB，在 Qwen3-Next 上只有 0.75 GiB。2026 年的旗舰把这个数压得更低：按配置推算，Qwen3.5-397B 每个 token 30 KiB，Kimi K3 约 27 KiB（另有每条序列固定几百 MiB 的线性注意力状态），DeepSeek-V4-Pro 在部署格式下约 5～6 KB（索引器的存储格式没有公开，只能估），官方称 1M 上下文下只有 V3.2 的 10%，V4.1-Flash 进一步降到 890 字节。专题一里 GQA、MLA、混合线性注意力和稀疏注意力的演进（1.4、1.7–1.9 章），很大程度上就是被长思考推着走的：思考要多长，取决于每个思考 token 有多便宜。

## 4. 显存怎样分给并发

推理引擎并不给每个请求预留 max_model_len 那么多缓存，而是先算出一个 KV 池，再按块按需发放（[第 1.11 章](./kv-serving.md)）。vLLM 启动时测出权重和激活的峰值，剩下的显存划成 KV 池，并在日志里打出类似“KV cache size: N tokens, Maximum concurrency for X tokens per request: Y x”的一行：池里一共能放 N 个 token，每个请求按 max_model_len 算的话能同时跑 Y 个。2026 年 12 月的 v0.35 默认按 64 个 token 一块分配（2025 年是 16），CUDA 上默认按实测的剩余显存划池（`gpu_memory_utilization` 默认 1.0，不再是 0.9）；池子不够时把后加入的请求“抢占”掉、以后重新预填充（V1 默认是重算，不是换出到内存）。

于是“加多大合适”的第一部分是一道算术题。设 KV 池能放 $N$ 个 token，每个请求的总长度（提示词 + 思考 + 回答）是随机变量 $\ell$，那么并发数大约是 $N/\ell$。关键在于用 $\ell$ 的哪个值。推理模型的长度分布尾巴很重：Qwen3-0.6B 的 60 个请求，总长度的中位数 1715 个 token，均值 1913，p90 约 3500，最长 3733，差了一倍。按均值估并发，长请求一扎堆就会触发抢占，被抢占的请求要整段重算，长请求恰恰重算最贵。

本章的引擎就是这样跑的：KV 池设为 14,000 个 token（约 1.5 GiB），8 条序列同时解码，平均每条约 1900 个 token，大部分时候放得下，生成 60 条轨迹的过程中抢占了 1 次、重算了 6,084 个 token。一个经验的做法是：**max_model_len 设为提示词加官方推荐的最大输出长度，并发按总长度的 p95～p99 估，估不准就留出余量，或者打开 FP8 KV 缓存把池子翻倍**（要在自己的任务上核对精度，见[第 1.10 章](./kv-compression.md)）。

一个具体的例子。假设一张卡上留给 KV 池的显存是 40 GiB，跑 Qwen3-8B（144 KiB/token），池里能放约 29 万个 token；如果请求的 p99 长度是 32K，同时只能跑约 9 个；换成 DeepSeek-R1 那样 68.6 KiB/token 的 MLA，是约 19 个；换成 Qwen3-Next 的 24 KiB，是约 53 个。同样的显存，架构决定了并发差六倍。

## 5. 思考该给多长：一次生成，八次截断

第二部分没有公式，只能量。最常见的错误做法是用 max_tokens 一刀切：生成到上限就停，思考没写完，答案自然也没有。Qwen3 的技术报告给了另一种做法：思考长度到达预算时，插入一句 `Considering the limited time by the user, I have to give the solution based on the thinking directly now.\n</think>.\n\n`，让模型根据已经想到的内容直接作答；报告说这个能力不是专门训练的，而是“思考模式融合”带来的副产品。s1（arXiv 2501.19393）把这类做法叫**预算强制**（budget forcing）。

用第 1 节的分叉法，在 `--part think` 的 60 条轨迹上，对每条在 0、128、256、512、1024、2048 个思考 token 处截断（只截比自然长度短的位置），插入上面那句话，让模型作答（最多 384 个 token）。和它对比的是**硬截断**：max_tokens 设为“预算 + 409”（和预算强制允许的最大总长度相同），超出就没有答案。两种做法用的是同一批轨迹，差别只在截断以后怎么处理：

```text
    预算      硬截断     预算强制    平均用掉的 token
     0     1.7%    63.3%            236
   128     1.7%    56.7%            369
   256     8.3%    63.3%            460
   512    25.0%    70.0%            709
  1024    38.3%    76.7%           1088
  2048    60.0%    73.3%           1568
  3072    73.3%    73.3%           1830
```

![思考预算与准确率：预算强制（青色）在预算 1024 时达到 76.7%，高于不限长度的 73.3%；硬截断（红色）在 1024 时只有 38.3%；右图把横轴换成平均每题生成的 token 数，并和非思考模式多次投票对比](/thinking-and-acting/figures/reason-budget.svg)

**怎么读这张图：** 先看红线。硬截断在预算 1024 时只剩 38.3%，到 2048 也只有 60.0%：一半以上的“错”不是想错了，而是没写完。再看青线。预算强制在预算为 0（刚写完 `<think>` 就要求作答）时还有 63.3%，因为模型会在答案部分写一段简短的推导；预算 128 反而降到 56.7%，半截的思考比没有思考更容易把它带偏；到 1024 时达到 76.7%，平均只用 1088 个 token，是不限长度（1830 个）的 59%。

有两点要说清楚。第一，60 道题里 1 道题就是 1.7 个百分点，76.7% 和 73.3% 只差 2 道题，不能说“截在 1024 比不截更好”，能说的是**到 1024 已经不比不限长度差**。第二，这是一个很小的模型在很简单的题上的结果；R1、Qwen3 在 AIME 这类难题上，准确率会随预算一直上升到几万个 token（Qwen3 技术报告图 2 说性能随思考预算“平滑地”提升，并预计超过 32K 还会继续涨）。曲线的形状在不同任务上差别很大，所以要在自己的任务上量。

反方向也试了一下：在思考自然结束、正要写 `</think>` 的地方不让它停，接上 “Wait” 再想最多 256 个 token（s1 的做法）。前 20 题里思考自然结束的 15 题，准确率从 73.3% 到 80.0%，只有 1 道题的答案变了（由错变对），平均多想了 242 个 token，15 题里有 10 题一直想到 256 的上限。s1 报告这样做能把 AIME 从 50% 提到 56.7%，但压制停止到 6 次时曲线就平了，模型会陷入重复。

**文献里的证据。** 文献里的结果大体是同一个形状：准确率随思考长度先上升后饱和，过了某个点甚至下降，拐点因任务和模型而异。

- **越长越好的部分。** o1 的博客说准确率随推理时计算的对数平滑上升；Qwen3、DeepSeek-V4 都按难度给出不同的推理强度：V4 的三档在评测时分别用 8K、128K、384K 的上下文。
- **越长越差的部分。** Anthropic Fellows 的 Gema 等（arXiv 2507.14417）专门构造了长思考有害的任务：在带干扰项的计数题上，R1 的准确率随自然思考长度从 70% 降到 30%。Hassid 等（arXiv 2505.17813）发现同一道题采 20 次，最短的那条比最长的准确率高至多 34.5%。Su 等（arXiv 2505.00127）在 R1 蒸馏模型上量到，MATH 上答错的回答平均 6000 多个 token，答对的不到 3000。
- **怎样控制。** 训练时可以加长度惩罚：Kimi k1.5 按组内长短给奖励，long2short 后 AIME 60.8% 只用 3,272 个 token；L1 把目标长度写进提示词、用 RL 学会遵守，在 512、1024 的预算下比 s1 的预算强制高 20～25 个点；ThinkPrune 把 R1-Distill-Qwen-1.5B 的平均长度从 10,355 压到 3,574，准确率不降反升。推理时可以早停：DeepConf 按局部置信度提前终止低质量的并行轨迹，token 少用至多 84.7%。

## 6. 有没有规则

把前面几节合起来，可以给“推理时 KV 缓存加多大、思考给多长”整理出几条可操作的规则：

1. **上限先用官方推荐值。** DeepSeek-R1 评测时最大生成长度 32,768；Qwen3 建议一般任务 32,768、数学和编程竞赛 38,912（Qwen3.5、3.6 的竞赛设置是 81,920）；DeepSeek-V4 的 Think Max 模式建议上下文至少 384K；Claude 的思考预算最少 1024，建议从最小值往上加，超过 32K 用批处理接口。max_model_len 至少是提示词加这个上限。
2. **显存按长度分布的尾部算。** 每个 token 的 KV 用第 3 节的公式算，并发按总长度的 p95～p99 估；长度分布要在自己的流量上量，推理模型的尾部通常是中位数的两倍以上。
3. **不要用 max_tokens 截断思考。** 用模型自带的思考预算参数、推理强度（low/medium/high）或预算强制；硬截断在本章的实验里，同样的预算下准确率低了一半。
4. **在自己的任务上量“预算–准确率”曲线，取拐点。** 一次生成、从缓存的多个位置分叉，代价只比生成一次多一点。拐点之后的 token 只增加延迟和显存，有时还会降低准确率。
5. **多轮和 Agent 场景，先决定历史思考留不留。** 保留能命中缓存、能接着之前的思路想，但上下文涨得快；删掉省上下文，代价是每轮重算上一轮的回答、模型要重新想。不管选哪种，同一个会话里都不要改思考配置。

## 7. 用 2026 年的眼光核对

| 2025 年初的做法 | 2026 年的情况 |
| --- | --- |
| 历史思考每轮都删（R1） | 方向反转：工具循环内保留成为标配，Claude、GLM、Kimi、MiniMax、DeepSeek-V4（带工具时）、GPT-5.6 默认跨轮保留，理由之一就是缓存命中 |
| 用 token 数控制思考（Claude 的 budget_tokens、Gemini 2.5 的 thinkingBudget、Qwen3 的思考预算） | 转向档位和自适应：Claude Opus 4.6 起弃用 `budget_tokens`、改用自适应思考加 effort，Claude 5 起不传参数就默认自适应思考；Gemini 3 改用 thinking_level；DeepSeek-V4 有 low/high/max 三档，训练时就按档位设不同的长度惩罚和上下文 |
| 越长越好 | 过度思考成为公认问题，长度惩罚、早停、自适应思考成为常规手段 |
| 每个 token 的 KV 是 GQA 的几十到几百 KiB | 旗舰模型普遍用 MLA、混合线性注意力或压缩稀疏注意力，DeepSeek-V4-Pro 约 5～6 KB、V4.1-Flash 890 字节 |
| vLLM 默认 16 个 token 一块、显存用 90% | v0.35 默认 64 个一块，CUDA 上按实测剩余显存划 KV 池 |

## 8. 和这本书的关系

这一章是专题一（注意力与 KV 缓存）和后面 Agent 专题的交汇点。推理模型让每个请求变长，Agent 让一个任务变成几十个请求，两者叠加，KV 缓存的命中率就成了 Agent 系统最重要的成本指标之一（[第 1.11 章](./kv-serving.md)）。而“历史思考留不留”这个看似模板层面的细节，同时决定了三件事：模型能不能接着之前的思路行动（专题六），上下文会以多快的速度被占满、要不要压缩（专题七的记忆），以及缓存能不能命中。思考写进上下文以后，它也成了可以被读、被监控的东西，这是下一章的问题。

::: warning 常见误区
- **“KV 缓存是一种近似，长了会累积误差。”** 它在数学上是精确的；本章的引擎里逐个解码和整段预填充逐位相同。数值差异来自换了 kernel 或分块方式，不来自缓存本身。
- **“思考预算就是 max_tokens。”** max_tokens 一到就停，思考没写完就没有答案；思考预算到了会插入结束思考的指令，让模型基于已有的思考作答。同样的预算下，本章实验里两者差一倍。
- **“保留历史思考一定更省。”** 它让缓存命中、省掉重算，但提示词更长，占更多显存，按输入计费；删掉则每轮重算上一轮的回答。要看思考对后续有没有用、命中比重算便宜多少。
- **“并发数 = KV 池 ÷ 平均长度。”** 推理模型的长度尾部很重，按平均估会频繁抢占；要按 p95～p99 估。
- **“想得越长，答得越好。”** 只在一定范围内成立；过了拐点，多出的 token 只增加成本，有的任务上还会降低准确率。
:::

## 本章结论

KV 缓存能追加，是因为因果掩码下每个位置的 K、V 只依赖它之前的 token，写下就永远有效；这也意味着缓存可以从任意位置分叉，同一条思考的不同截断点直接引用同一段前缀，不复制、不重算。追加的前提是上一次的完整序列是这一次提示词的前缀，模板删掉历史思考、滑动窗口与淘汰、改动思考配置都会打破它：按 Qwen3 模板删掉历史思考，4 轮对话里每轮要重算 263～533 个 token，保留则只要 35～66 个，代价是提示词从 1179 涨到 4802 个 token；2025 到 2026 年，各家从“每轮都删”转向“工具循环内保留”乃至“跨轮全保留”。每个 token 的 KV 大小等于 2 × 层数 × KV 头数 × 每头维度 × 字节数，从 Qwen3-32B 的 256 KiB 到 DeepSeek-V4-Pro 的约 5～6 KB；并发要按长度分布的 p95～p99 估。思考该给多长没有通用公式：在 Qwen3-0.6B 的实验里，硬截断在预算 1024 时只剩 38.3%，预算强制达到 76.7%、只用不限长度时 59% 的 token。可操作的规则是：上限用官方推荐值，显存按长度尾部算，不用 max_tokens 截断思考，在自己的任务上量预算–准确率曲线取拐点，多轮场景先决定历史思考留不留。

## 检查理解

1. 为什么“从同一条思考的第 512 个 token 处分叉”可以直接引用原缓存的前 512 个位置，而不用重算？如果把注意力换成双向的，还行吗？

   <details><summary>参考答案</summary>

   因果掩码下，前 512 个位置在每一层的 K、V 只由它们自己和它们之前的 token 决定，原轨迹在第 512 个 token 之后写了什么，不影响这些值。所以“只想到第 512 个 token”这个状态的缓存，就是原缓存的前 512 个位置。双向注意力下每个位置都能看到后面的 token，后面的内容一变，前面所有位置的值都会变，缓存就失效了（第 1.0 章的实验里最多变了 0.71）。

   </details>

2. Qwen3 的模板默认删掉历史思考。在一个 Agent 里，模型先思考、调用工具、读回结果、再思考、再调用工具，最后回答，然后用户追问。哪几次请求能完整命中缓存？

   <details><summary>参考答案</summary>

   模板只删“最后一次真正的用户提问之前”的思考。工具调用循环里，工具结果是以 `<tool_response>` 包着的用户消息出现的，不算新的提问，所以这一轮里的每次请求都保留着之前的思考，上一次的完整序列是下一次提示词的前缀，可以完整命中（除了模板补的少量格式 token）。用户追问时，最后一次提问变成了新问题，上一轮所有助手消息的思考都被删掉，提示词在上一轮第一条助手消息处就和缓存分叉，此后的部分都要重新预填充。

   </details>

3. 一张卡留给 KV 池 40 GiB，跑 Qwen3-32B（每个 token 256 KiB），请求长度的中位数 4K、p99 是 32K。按中位数和按 p99 估，并发数各是多少？应该按哪个设置？

   <details><summary>参考答案</summary>

   池里能放 40 GiB ÷ 256 KiB ≈ 16.4 万个 token。按中位数 4K 估约 40 个并发，按 p99 的 32K 估约 5 个。按中位数设置时，只要有几个长请求同时出现就会超出，引擎会抢占后加入的请求、以后整段重算，而长请求重算最贵；所以应按 p95～p99 设置并发上限，或者接受一定的抢占率并监控它。也可以用 FP8 KV 缓存把池子翻倍，再核对精度。

   </details>

4. 在本章的实验里，预算强制在预算为 0 时有 63.3%，预算 128 时反而降到 56.7%。怎样解释？这对“给多少预算”有什么启示？

   <details><summary>参考答案</summary>

   预算为 0 时，模型在答案部分会写一段简短的推导，相当于退回非思考模式；预算 128 时，思考才刚开始，往往只读完题、起了个头，就被要求作答，半截的思路可能把它带向错误的方向。启示是预算–准确率曲线不一定单调，很小的预算可能比不思考还差；要么给到足以完成一轮思路的长度，要么干脆不思考。这也是自适应思考（让模型自己决定想不想、想多少）流行起来的原因之一。

   </details>

## 参考资料

- Qwen Team，[Qwen3 Technical Report](https://arxiv.org/abs/2505.09388)，2025，§4.3（思考预算）与图 2；Qwen3、Qwen3.6 的模型卡与 `chat_template`。
- Muennighoff 等，[s1: Simple test-time scaling](https://arxiv.org/abs/2501.19393)，2025。
- Kimi Team，[Kimi k1.5](https://arxiv.org/abs/2501.12599)，2025，§2.3.3、§2.4。
- Aggarwal、Welleck，[L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning](https://arxiv.org/abs/2503.04697)，2025；Hou 等，[ThinkPrune](https://arxiv.org/abs/2504.01296)，2025。
- Gema 等，[Inverse Scaling in Test-Time Compute](https://arxiv.org/abs/2507.14417)，2025；Hassid 等，[Don't Overthink it](https://arxiv.org/abs/2505.17813)，2025；Su 等，[Between Underthinking and Overthinking](https://arxiv.org/abs/2505.00127)，2025；Fu 等，[Deep Think with Confidence](https://arxiv.org/abs/2508.15260)，2025。
- DeepSeek-AI，[DeepSeek-V3.2](https://arxiv.org/abs/2512.02556)，2025，§3.2.1（思考上下文管理）；[DeepSeek-V4](https://arxiv.org/abs/2606.19348)，2026；DeepSeek API 文档 [Thinking Mode](https://api-docs.deepseek.com/guides/thinking_mode) 与[价格](https://api-docs.deepseek.com/quick_start/pricing)。
- OpenAI，[Better performance from reasoning models using the Responses API](https://cookbook.openai.com/examples/responses_api/reasoning_items)（cookbook）；[harmony 格式](https://github.com/openai/harmony/blob/main/docs/format.md)。
- Anthropic，Extended thinking 与 prompt caching 文档（经 [AWS Bedrock 的 Claude 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/claude-messages-extended-thinking.html)核对）。
- MiniMax，[MiniMax-M2 README](https://github.com/MiniMax-AI/MiniMax-M2)；智谱，[Thinking Mode 文档](https://docs.z.ai/guides/capabilities/thinking-mode)。
- vLLM，[Optimization and Tuning](https://docs.vllm.ai/en/latest/configuration/optimization/) 与 [Engine Arguments](https://docs.vllm.ai/en/latest/configuration/engine_args/)，v0.35。

[返回全书总览](./index.md) · 上一章：[5.4 RL 教会了什么](./what-rl-teaches.md) · 下一章：[5.6 思维链能信吗](./cot-faithfulness.md)
