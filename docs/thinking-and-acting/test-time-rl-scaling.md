---
title: "第 4.6 章：推理时计算与强化学习的规模定律"
description: "2024 年起，规模定律长出了两条新的坐标轴：推理时花多少算力（多采样、想得更久），以及强化学习花多少算力。推理一侧，覆盖率随采样按指数化幂律增长、投票会收敛到上限、长思考的准确率随 token 数对数增长后饱和；强化学习一侧，ScaleRL 用 40 万 GPU 小时拟合出 S 形曲线，发现大多数设计只改变爬升的快慢、不改变上限。把推理成本算进去，最优的预训练会走向更小的模型、更多的数据。"
pageClass: tinyllm-course
---

# 第 4.6 章：推理时计算与强化学习的规模定律

[全书总览](./index.md) · 上一章：[4.5 涌现能力](./emergence.md) · 下一章：[5.0 推理模型导读](./reasoning-overview.md)

::: tip 本章学习目标
读完后，你能说出规模定律在 2024–2026 年多出来的两条坐标轴：推理时计算和强化学习计算；能说清两边各有哪些可以拟合的规律（覆盖率、投票的上限、长思考的对数增长；RL 的 S 形曲线）以及它们的边界；能解释为什么“把推理成本算进总账”会让最优的预训练走向更小的模型、更多的数据；并知道关于 RL 算力效率的主要争议。

**前置：** [第 4.0 章](./scaling-law-overview.md)、[第 4.4 章](./chinchilla.md)。推理时计算的具体方法见[第 5.1 章](./test-time-compute.md)，RL 算法见[第 5.3 章](./rlvr-algorithms.md)。

**实践方式：** 对照 [o1 博客](https://openai.com/index/learning-to-reason-with-llms/)、[Brown 等](https://arxiv.org/abs/2407.21787)、[Snell 等](https://arxiv.org/abs/2408.03314)、[ScaleRL](https://arxiv.org/abs/2510.13786) 阅读。本章没有实验。
:::

<ThinkingActingMap :active="3" label="本章：4.6 推理时与 RL 的规模定律" />

Kaplan 和 Chinchilla 回答的是：训练时花多少算力、分给模型和数据各多少，损失能降到多少（[第 4.2](./kaplan-scaling-laws.md)、[4.4 章](./chinchilla.md)）。2024 年 9 月，o1 的博客画了两张图：AIME 准确率随**强化学习的训练算力**和**推理时的思考算力**（都取对数）稳定上升。规模定律从此多了两条坐标轴。这一章把两边已经知道的规律和还在争论的问题理一遍。

## 1. 推理一侧：三条规律

**采样的覆盖率。** Brown 等（Large Language Monkeys）发现，对同一道题采 $k$ 次，“至少一次对”的比例在四个数量级上平滑增长，可以拟合为 $c\approx\exp(a\,k^{b})$（§3.1）。SWE-bench Lite 上从采 1 次的 15.9% 到采 250 次的 56%。但这是“答案在不在里面”，不是“挑不挑得出来”：没有自动判分时，多数投票和奖励模型在约 100 个样本处就不涨了。

**投票的上限。** Wu 等（arXiv 2408.00724）从理论上证明，多数投票的准确率随样本数**指数地收敛**到一个只由模型分布决定的上限：只靠采样和投票，不可能无限提高。所以小模型多采样在小预算时最划算，饱和以后大模型胜出。

**思考长度的对数增长。** 长思考的准确率随思考 token 数大致按对数增长，然后变平。s1 的预算强制在 AIME 上从 50% 提到 57%，之后“变平”（§6.2）；2026 年用 RL 训练竞赛编程的一项工作（arXiv 2604.01302）也看到验证准确率与平均思考 token 数“近似对数线性”；同年另一项工作（arXiv 2604.10739）发现预算越高边际收益越小，模型还会推翻原本正确的答案。还有一项工作（arXiv 2609.27166）在 R1 蒸馏模型上发现：题目越大，正确率按指数下降，输出长度按幂律增长，而且大模型并没有变得更省 token。

Snell 等把这些放在一起，给出了“计算最优”的分配：简单题多做顺序修订，难题顺序与并行搭配，比 best-of-N 省约 4 倍；小模型加推理算力在简单、中等题上能胜过大 14 倍的模型，但推理负载很大或题目最难时不成立（[第 5.1 章](./test-time-compute.md)）。

## 2. 把推理成本算进预训练

Chinchilla 只优化训练成本。一旦模型要被大量使用，推理成本就会超过训练成本，这时更小的模型更划算（[第 4.4 章](./chinchilla.md)已经讨论过 LLaMA 这样的“过度训练”）。推理时计算让这笔账更明显：如果每个问题都要采多次或想很久，模型越小，每次越便宜。

Roberts 等（arXiv 2604.01411，2026）把这件事写成了一个联合的规模定律：在固定的总预算下，同时决定模型大小 $N$、训练 token 数 $D$ 和推理时的采样次数 $k$。8 个下游任务上的结论一致：算上推理成本以后，最优的预训练“彻底转向过度训练”，远超 Chinchilla 的每个参数约 20 个 token。论文的边界也很明显：所有模型都小于 10 亿参数。

## 3. 强化学习一侧：S 形曲线

RL 的规模定律比预训练晚得多，原因之一是 RL 不稳定、贵，很难做系统的扫描。2025 年 10 月，Meta 等的 ScaleRL（arXiv 2510.13786）用超过 40 万 GB200 GPU 小时做了这件事。

他们发现，RL 的验证集通过率随算力 $C$ 的变化用 S 形曲线拟合比幂律稳得多：

$$
R_C-R_0=(A-R_0)\cdot\frac{1}{1+(C_\text{mid}/C)^{B}},
$$

$A$ 是渐近的上限，$B$ 决定爬升有多快，$C_\text{mid}$ 是爬到一半的位置。用训练早期的点拟合，可以较准地预测到 10 万 GPU 小时的那次大规模运行（图 1）。

更有用的是三条原则（§1）：

- **上限不是固定的。** 损失函数的类型（CISPO、GSPO 比 DAPO 高）、批大小、logits 用 FP32、模型规模都会改变 $A$。17B×16 的 MoE 模型（Llama 4 Scout）上限明显高于 8B 稠密模型，并且只用 1/6 的 RL 算力就超过了它。
- **小算力上好的方法，外推后可能更差**（“苦涩的教训”）。
- **很多设计只改变效率，不改变上限。** 损失怎么聚合、数据课程、长度惩罚、优势怎样归一化，主要影响 $B$，对 $A$ 影响不大。

这和[第 5.3 章](./rlvr-algorithms.md)读的那一串 GRPO 改进对得上：大部分改进让训练更稳、更快，而不是让 RL 能走得更远；[第 5.4 章](./what-rl-teaches.md)则讨论了上限本身由什么决定。2026 年 3 月的 IsoCompute（arXiv 2603.12151）进一步研究了在固定算力下怎样分配每题的采样数、每批的题数和更新步数：每题最优的采样数随预算增长后饱和，简单题上是靠“锐化”，难题上是靠扩大覆盖。

## 4. RL 用了多少算力

各家公开的数字口径不一，只能列出原话：

| 来源 | 说法 |
| --- | --- |
| OpenAI o3（2025-04） | “沿着规模化的路径再走一遍，这次在 RL 上”，训练算力和推理时的思考都“再加一个数量级”，仍有明显提升 |
| xAI Grok 4（2025-07） | 用 20 万卡的集群“以预训练的规模”做 RL（官方页面未能直接打开，来自转引） |
| DeepSeek-R1 | R1-Zero 的 RL 用了约 10 万 H800 GPU 小时；ScaleRL 据此算出约为预训练的 3.75%，Epoch AI 按 FLOP 估算约为 20%，两者口径不同 |
| MiniMax-M1（2025-06） | 512 张 H800 训练三周，租金 53.47 万美元 |
| DeepSeek-V3.2（2025-12） | 后训练的算力预算超过预训练的 10% |

趋势是清楚的：RL 从“预训练之后的一小步”变成了和预训练同一量级的投入。Epoch AI 在 2025 年 5 月指出，前沿训练算力每年增长约 4 倍，而 RL 算力几个月就增长约 10 倍，这种速度很快会追上总量、不得不放慢。

## 5. 争议：RL 的效率

牛津的 Toby Ord 在 2025 年的两篇文章里提出了一个悲观的估算：RL 每小时训练学到的信息量，比预训练少 1000 到 100 万倍（奖励只有一个数，预训练每个 token 都有监督）；从 OpenAI 公布的 o1、o3 曲线读出，RL 算力增加 4 个数量级，AIME 从约 26% 到约 88%，同样的提升需要的数量级是推理时计算的两倍。他的结论是，RL 算力已经扩大了约百万倍，再来一次百万倍不可行。这些是分析和观点，没有经过同行评审，数据也主要来自 o1、o3 两个点。

另一个事实是：推理时计算的成本正在变成主要成本。Epoch AI 统计，推理模型的回答长度每年增长约 5 倍（非推理模型约 2.2 倍），平均比非推理模型多约 8 倍的 token；2026 年一个竞赛编程系统为了把 pass@16 的水平变成 pass@1，每道题用了约 760 万个 token。

## 6. 2026 年回看

| 问题 | 现在知道的 |
| --- | --- |
| 推理时多采样有没有规律 | 覆盖率按 $\exp(ak^b)$ 增长；投票收敛到上限；瓶颈在验证 |
| 想得更久有没有规律 | 准确率随思考 token 近似对数增长后饱和，过了某点会下降；拐点随难度变化 |
| RL 有没有规模定律 | 有可拟合的 S 形曲线，能从早期外推；上限由损失类型、模型规模等少数选择决定 |
| 预训练还该按 Chinchilla 吗 | 算上推理成本后，最优解是小模型、多数据（目前证据在 10 亿参数以下） |
| RL 能一直扩大吗 | 有争议：投入已到预训练的同一量级，效率可能远低于预训练 |

## 7. 和这本书的关系

本书第 1.1 章说：训练是并行的，生成是串行的。规模定律前半段只管训练那一半；推理时计算和 RL 都是在生成那一半上花钱：推理时计算直接多生成，RL 则要先生成大量的轨迹（rollout）才能训练。Agent（专题六到九）让一个任务包含几十次模型调用，生成那一半的比重只会更大。接下来的专题五讲推理模型怎样把这些算力花出去。

::: warning 常见误区
- **“推理时多算就能无限提高准确率。”** 只靠采样和投票会收敛到模型决定的上限；想得更久会饱和，过了某点还会下降。
- **“RL 的改进都是在提高上限。”** ScaleRL 发现多数设计只改变效率；上限主要由损失类型、批大小、FP32 logits、模型规模这几项决定。
- **“RL 只占预训练的一点零头。”** 2025 年以后，头部模型的 RL 或后训练投入已到预训练的一成甚至同一量级。
:::

## 本章结论

规模定律在 2024 年以后多了两条坐标轴。推理一侧：采样覆盖率随次数按指数化幂律增长，多数投票收敛到上限，长思考的准确率随 token 数近似对数增长后饱和；按难度分配推理算力比 best-of-N 省约 4 倍。把推理成本算进总账，最优的预训练会走向更小的模型、更多的数据。强化学习一侧：ScaleRL 用 40 万 GPU 小时拟合出 S 形曲线，可以从训练早期外推；大多数设计只改变爬升速度，上限由少数选择决定。RL 的投入已到预训练的同一量级，它的效率是否值得继续扩大，还有争议。

## 检查理解

1. 为什么“多采样、多数投票”的准确率会收敛到一个上限，而“至少一次对”的覆盖率可以一直涨？

   <details><summary>参考答案</summary>

   多数投票的结果取决于答案分布的众数。采样越多，众数越稳定地等于模型最常给出的那个答案，准确率就收敛到“众数正确的题的比例”，这由模型决定。覆盖率只要求正确答案出现一次，哪怕它的概率很低，采样足够多次总会出现，所以会持续上升，前提是有办法把它挑出来。

   </details>

2. ScaleRL 说“很多设计只改变效率 $B$，不改变上限 $A$”。这对评价一个新的 RL 算法有什么影响？

   <details><summary>参考答案</summary>

   在小算力上看到的提升，可能只是爬得更快，到大算力时会被追平，甚至因为上限更低而落后（苦涩的教训）。评价新算法要拟合整条曲线，看它改变的是 $B$ 还是 $A$，最好能在足够大的算力上验证外推。

   </details>

## 参考资料

- OpenAI，[Learning to reason with LLMs](https://openai.com/index/learning-to-reason-with-llms/)，2024；[Introducing o3 and o4-mini](https://openai.com/index/introducing-o3-and-o4-mini/)，2025。
- Brown 等，[Large Language Monkeys](https://arxiv.org/abs/2407.21787)，2024；Snell 等，[Scaling LLM Test-Time Compute Optimally](https://arxiv.org/abs/2408.03314)，2024；Wu 等，[Inference Scaling Laws](https://arxiv.org/abs/2408.00724)，2024；Muennighoff 等，[s1](https://arxiv.org/abs/2501.19393)，2025。
- Roberts 等，[Test-Time Scaling Makes Overtraining Compute-Optimal](https://arxiv.org/abs/2604.01411)，2026。
- Zhang 等，[Scaling Reasoning Tokens via RL and Parallel Thinking](https://arxiv.org/abs/2604.01302)，2026；Zhou 等，[When More Thinking Hurts](https://arxiv.org/abs/2604.10739)，2026；Laber 等，[Scaling of Capability and Efficiency at Inference Time in Large Reasoning Models](https://arxiv.org/abs/2609.27166)，2026。
- Khatri 等，[The Art of Scaling Reinforcement Learning Compute for LLMs](https://arxiv.org/abs/2510.13786)，2025（ScaleRL）；Cheng 等，[IsoCompute Playbook](https://arxiv.org/abs/2603.12151)，2026。
- Epoch AI，[How far can reasoning models scale?](https://epoch.ai/gradient-updates/how-far-can-reasoning-models-scale)，2025；[LLM responses are getting longer](https://epoch.ai/data-insights/output-length)，2025。
- Toby Ord，[The Extreme Inefficiency of RL for Frontier Models](https://www.tobyord.com/writing/inefficiency-of-reinforcement-learning)、[How Well Does RL Scale?](https://www.tobyord.com/writing/how-well-does-rl-scale)，2025。

[返回全书总览](./index.md) · 上一章：[4.5 涌现能力](./emergence.md) · 下一章：[5.0 推理模型导读](./reasoning-overview.md)
