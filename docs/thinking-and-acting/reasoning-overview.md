---
title: "第 5.0 章：推理模型导读——多想一会儿，花的是什么"
description: "从 2024 年 9 月的 o1 到 2026 年底，推理模型从“始终思考”的单独产品，变成了几乎所有旗舰模型的默认模式；控制接口从开关、token 预算走向推理强度和自适应；历史思考从“每轮都删”走向“跨轮保留”。一个思考 token 的代价落在延迟、KV 缓存、显存带宽、账单和上下文五处。在 Qwen3-0.6B 上：思考模式 73.3%、平均 1830 个 token，非思考模式 60.8%、274 个 token。本专题七章的阅读路线。"
pageClass: tinyllm-course
---

# 第 5.0 章：推理模型导读——多想一会儿，花的是什么

[全书总览](./index.md) · 上一章：[4.6 推理时与 RL 的规模定律](./test-time-rl-scaling.md) · 下一章：[5.1 从思维链到测试时计算](./test-time-compute.md)

::: tip 本章学习目标
读完后，你能说出 2024–2026 年推理模型的主要节点，以及控制“想多久”的接口怎样从开关、token 预算演变到推理强度和自适应；能说清多轮对话里历史思考“删”还是“留”的三种策略，它们为什么会影响 KV 缓存；能列出一个思考 token 的五种代价；并知道本专题后面六章分别读哪些论文、做哪些实验。

**前置：** 无，建议先读[第 1.0 章](./attention-math.md) §8（KV 缓存从何而来）。规模定律见[专题四](./scaling-law-overview.md)。

**实践方式：** 本章是导读，时间线和接口来自各家的模型卡、对话模板和 API 文档。实验在 <a href="/thinking-and-acting/code/reasoning-lab.py" download>reasoning-lab.py</a> 里，本章引用 `--part think` 和 `--part sc` 的结果。
:::

<ThinkingActingMap :active="4" label="本章：5.0 推理模型导读" />

前四个专题讲的都是“一次前向能做什么”：注意力怎样更快、架构怎样更省、规模怎样换来能力。推理模型换了一个方向：同一个模型，在回答之前先写一段很长的思考，用更多的生成换更高的准确率。2024 年 9 月 OpenAI 发布 o1 时，这还是一个单独的、始终思考的产品；到 2026 年底，几乎所有旗舰模型都默认会思考，问题变成了想多久、想的东西留不留、每多想一个 token 要付多少钱。这一章先把这两年的变化理清，再列出思考的代价，最后给出本专题的阅读路线。

## 1. 两年的时间线

下表按发布时间列出推理模型的关键节点。日期以官方快照名、更新日志为准，2026 年的部分日期来自第三方汇总。

| 时间 | 模型 | 开源 | 新东西 |
| --- | --- | --- | --- |
| 2024-09 | OpenAI o1-preview | 否 | 始终思考，原始思考不给用户看，只给摘要；同时公布的 o1 在 AIME 2024 上单次 74%（o1-preview 44.6%） |
| 2025-01 | DeepSeek-R1 / R1-Zero | 是 | 公开了训练方法：规则奖励加 GRPO，蒸馏进小模型（[第 5.2 章](./deepseek-r1.md)） |
| 2025-02 | Claude 3.7 Sonnet | 否 | 第一个“混合推理”模型：同一个模型可开可关，开启时用 `budget_tokens` 指定思考预算（最少 1024） |
| 2025-03 / 04 | Gemini 2.5 Pro / Flash | 否 | `thinkingBudget`（token 数），−1 表示让模型自己决定，Flash 可设 0 关闭 |
| 2025-04 | Qwen3 | 是 | 开源的混合推理：`enable_thinking` 硬开关，`/think`、`/no_think` 软开关，思考预算到了插入结束指令 |
| 2025-05 | Claude 4、DeepSeek-R1-0528 | 否 / 是 | Claude 4 支持在工具调用之间思考（interleaved thinking）；R1-0528 平均思考从 1.2 万涨到 2.3 万个 token，AIME 2025 从 70% 到 87.5% |
| 2025-07 | Qwen3-2507 | 是 | 混合模式拆回两个模型：Instruct 只答、Thinking 只想 |
| 2025-08 | gpt-oss、GPT-5、DeepSeek-V3.1 | 是 / 否 / 是 | gpt-oss 在系统提示里写 `Reasoning: low/medium/high`；GPT-5 的 `reasoning_effort` 新增 minimal；V3.1 回到混合模式 |
| 2025-11 | Kimi K2 Thinking、Gemini 3、Claude Opus 4.5 | 是 / 否 / 否 | K2 Thinking 可连续数百次工具调用并在其间思考；Gemini 3 改用 `thinking_level`；Opus 4.5 默认保留历史思考，并加入 effort 参数 |
| 2025-12 | DeepSeek-V3.2 | 是 | “工具调用中的思考”：只在新的用户消息到来时才丢弃历史思考 |
| 2026-02 | Claude Opus 4.6、Qwen3.5 | 否 / 是 | Claude 的自适应思考（模型自己决定想不想、想多少），`budget_tokens` 被弃用；Qwen3.5 默认思考 |
| 2026-04 | DeepSeek-V4、Qwen3.6 | 是 | V4 有不思考、High、Max 三档，带工具时跨轮保留全部思考；Qwen3.6 新增 `preserve_thinking` |
| 2026-07 | GPT-5.6、Kimi K3、Claude 5 | 否 / 是 / 否 | GPT-5.6 默认把历史 reasoning 带进后续轮次（`all_turns`）；K3 始终思考并始终保留；Claude 5 起默认自适应思考 |
| 2026-11 / 12 | Qwen4 | 部分开源 | 思考模式的最大输出长度到 26 万 token 量级（第三方报道，未核实官方参数表） |

从这张表里能读出三个方向。第一，**从单独的产品到默认模式**：o1、R1 是专门的推理模型，Claude 3.7 和 Qwen3 把思考做成了同一个模型里的开关，2026 年的旗舰大多默认思考，不思考反而要显式关掉。Qwen3-2507 曾经把两种模式拆开，理由是分开训练能拿到更好的质量，Qwen3 的技术报告也承认融合之后思考模式在 AIME 和 LiveCodeBench 上略有下降；但到 Qwen3.5 又回到了一个模型。第二，**控制粒度从 token 走向档位和自适应**，见下一节。第三，**历史思考从删到留**，见第 3 节。

## 2. 怎样控制“想多久”

| 方式 | 例子 | 特点 |
| --- | --- | --- |
| 开关 | Qwen3 的 `enable_thinking`；DeepSeek 的 `thinking.type`；关闭时 Qwen3 给一段空的 `<think></think>` | 最粗；同一个模型两种用法 |
| token 预算 | Claude 的 `budget_tokens`（最少 1024，“是目标不是硬上限”）；Gemini 2.5 的 `thinkingBudget`（Pro 128–32,768）；Qwen3 的思考预算 | 精确但难用：多少才够因题而异，s1 发现模型自己数不准 token |
| 推理强度档位 | OpenAI 的 `reasoning_effort`（none 到 max 七档）；gpt-oss 的 low/medium/high；DeepSeek-V4 的 low/high/max；Kimi K3 的 low/high/max（默认 max）；Gemini 3 的 `thinking_level` | 训练时就按档位设不同的长度惩罚和上下文（DeepSeek-V4：三档评测时分别用 8K、128K、384K 上下文） |
| 自适应 | Claude Opus 4.6 起的 adaptive thinking，Claude 5 起默认；Gemini 2.5 的 −1 | 模型按题目难度自己决定；工具循环里只处理工具结果的请求可以不思考 |

演变的方向很一致：把“想多久”交还给模型，用户只给一个粗略的意愿。这背后有两个原因。一是 token 预算很难设对：[第 5.5 章](./thinking-budget.md)的实验里，同一个模型、同一批题，预算从 128 到 1024，准确率从 56.7% 到 76.7%，而合适的值换一类题就不一样。二是推理强度可以在训练里学：DeepSeek-V4 报告说三档模式在 RL 时用了不同的长度惩罚和上下文窗口，Kimi K2 的 RL 也按任务类型设了每个样本的最大 token 预算。

## 3. 历史思考：删还是留

多轮对话和工具调用里，上一轮的思考要不要放进下一轮的上下文，是推理模型特有的问题。它同时影响三件事：模型能不能接着之前的思路，上下文涨得多快，以及 KV 缓存能不能直接复用。2025 年初的默认做法是每轮都删（R1 的 API、Qwen3 的模板），到 2026 年，Claude、GLM、Kimi、MiniMax、DeepSeek-V4（带工具时）和 GPT-5.6 都改成了保留。删掉的代价是：下一轮的提示词在上一轮回答的位置就和缓存对不上，之后的全部要重新预填充。[第 5.5 章](./thinking-budget.md)用 Qwen3 的模板实测了这件事，并整理了各家的策略。

## 4. 一个思考 token 的代价

思考的每个 token 都是生成出来的，而生成是串行的（[第 1.1 章](./transformer.md)）。它的代价落在五个地方。

**延迟。** 一个 token 一次前向，思考 2 万个 token 就是 2 万次。R1-0528 在 AIME 2025 上平均每题 2.3 万个 token，按每秒 50 个 token 算要将近 8 分钟。

**KV 缓存。** 每个 token 要存 2 × 层数 × KV 头数 × 每头维度 × 字节数的 K、V：Qwen3-8B 每个 token 144 KiB，一段 32K 的思考 4.5 GiB；DeepSeek-R1 用 MLA，68.6 KiB；DeepSeek-V4-Pro 在部署格式下约 5 KB（[第 5.5 章](./thinking-budget.md) §3）。缓存决定了一张卡能同时服务几个请求。

**显存带宽。** 解码时每生成一个 token，都要把缓存里所有 token 的 K、V 读一遍（[第 1.0 章](./attention-math.md) §8）。本专题的实验在 4 核 CPU 上跑 Qwen3-0.6B，8 条序列一起解码，上下文越长，每一步花在读 KV 做注意力上的时间占比越高，生成越慢。思考越长，后半段越慢。

**账单。** 思考 token 按输出计费，这是各家 API 的通行做法（Azure 的文档写明“推理 token 按输出 token 计费”）。保留的历史思考在下一轮按输入计费；命中缓存的输入便宜得多，DeepSeek 2026 年的价目里大约是未命中的五十分之一。

**上下文。** 保留历史思考时，它一直占着上下文窗口。Kimi 的文档提醒，历史思考“继续占用上下文空间并计费，要控制上下文大小”。

换来的是什么？在本专题实验用的 Qwen3-0.6B 上，GSM8K 前 60 题，思考模式准确率 73.3%，平均每题生成 1830 个 token；非思考模式单次 60.8%，274 个 token。多 12.5 个百分点，用了 6.7 倍的 token。这笔账在不同的题上差别很大：小学数学题上，思考到 1024 个 token 就截断也有 76.7%（[第 5.5 章](./thinking-budget.md)）；在 AIME 这类难题上，大模型的准确率会随思考预算一直涨到几万个 token。

## 5. 本专题读什么

| 章 | 问题 | 主要论文 | 实验 |
| --- | --- | --- | --- |
| [5.1 从思维链到测试时计算](./test-time-compute.md) | o1 之前推理时怎样多花算力；生成与验证哪个是瓶颈；怎样按难度分配 | CoT、Zero-shot CoT、自洽、STaR、Let's Verify Step by Step、Large Language Monkeys、Snell 等 | Qwen3-0.6B：同样的 token，想得更久还是多答几次 |
| [5.2 DeepSeek-R1](./deepseek-r1.md) | 只用规则奖励能不能训出长思考；可读性和通用能力怎么补；蒸馏和 RL 哪个划算 | DeepSeek-R1（v1 与 Nature 版）、s1、Kimi k1.5、o1 博客 | 60 条思考轨迹：长度、反思词、停不下来 |
| [5.3 GRPO 之后](./rlvr-algorithms.md) | GRPO 的副作用和各种修正；推理引擎和训练框架的概率为什么不同 | DeepSeekMath、DAPO、Dr. GRPO、GSPO、CISPO、TIS、批不变性、DeepSeek-V3.2 | 玩具 RL 的熵塌缩；Qwen3 上解码与预填充的 logprob 差 |
| [5.4 RL 教会了什么](./what-rl-teaches.md) | RL 是教会新能力还是挑出已有能力 | Yue 等、ProRL、CoT-Pass@K、Spurious Rewards、1-shot RLVR | “三个数凑目标”：GRPO、蒸馏、随机奖励与乱猜者的 pass@k |
| [5.5 思考多长合适](./thinking-budget.md) | KV 缓存为什么能追加、何时作废；显存与并发怎么算；思考该给多长 | Qwen3 思考预算、s1、L1、ThinkPrune、过度思考与反向缩放，各家的历史思考策略 | 从缓存前缀分叉截断思考；多轮对话的缓存复用 |
| [5.6 思维链能信吗](./cot-faithfulness.md) | 写出来的思考是不是模型真正的理由；能不能用它来监控 | Turpin 等、Lanham 等、Chen 等、Baker 等、Korbak 等、Emmons 等 | Qwen3-0.6B 上加一条错误的权威提示 |
| [5.7 幻觉与校准](./hallucination-calibration.md) | 模型为什么宁可编也不说“不知道”；推理和强化学习让它更好还是更坏 | Kalai 等（OpenAI 与 Nature 版）、SimpleQA、o3 系统卡、The Reasoning Trap、RLCR、拒答电路 | 无 |

建议按顺序读：5.1 把“推理时计算”的背景铺好，5.2 是整个专题的主论文，5.3 和 5.4 分别从算法和效果两面审视它，5.5 回到工程，5.6 看思考作为“可读文本”的价值和局限，5.7 看模型什么时候该说“不知道”。只关心部署的读者，可以读完本章直接跳到 5.5。

本专题的后半部分（5.8–5.12）换一个意思的“推理”：inference，也就是怎样把生成做得又快又便宜。从[第 5.8 章 推理系统 101](./inference-101.md)开始，读量化、投机解码、调度和 PD 分离之后的进展。

::: warning 常见误区
- **“推理模型是另一种架构。”** 不是。推理模型和普通模型的架构相同，区别在训练（用强化学习或蒸馏学会写长思考）和用法（先写思考再回答）；Qwen3 这样的混合模型，同一组权重两种用法都支持。
- **“思考越长越好。”** 准确率随思考长度先升后饱和，过了拐点有时还会下降；各家都在训练里加长度惩罚，并把控制接口从 token 预算改成了档位和自适应。
- **“思考 token 不算钱。”** 思考 token 按输出计费；保留的历史思考在后续轮次按输入计费。
- **“看得到的思考就是模型完整的推理过程。”** OpenAI 和 Claude 4 以后的模型返回的是摘要或加密的思考；即便是原文，它也不一定忠实反映模型的真实理由（[第 5.6 章](./cot-faithfulness.md)）。
:::

## 本章结论

两年里，推理模型从 o1、R1 这样的单独产品，变成了几乎所有旗舰模型的默认模式。控制“想多久”的接口从开关和 token 预算，走向推理强度档位和由模型自己决定的自适应思考；多轮对话里的历史思考，从“每轮都删”走向“工具循环内保留”乃至“跨轮全部保留”，这直接决定了 KV 缓存能不能复用。一个思考 token 的代价落在延迟、KV 缓存、显存带宽、账单和上下文五处；在 Qwen3-0.6B 上，思考模式比非思考模式多 12.5 个百分点，用了 6.7 倍的 token。本专题接下来从测试时计算的源头（5.1）读到 R1（5.2），再从算法（5.3）、效果（5.4）、工程（5.5）和可信度（5.6）四个方向审视它。

## 检查理解

1. 为什么各家的控制接口从“token 预算”走向了“推理强度档位”和“自适应”？

   <details><summary>参考答案</summary>

   token 预算很难设对：合适的长度因题而异，设小了会截断有用的思考，设大了浪费；模型自己也数不准 token（s1 发现即使专门训练，按 token 数控制也不可靠）。档位只表达一个粗略的意愿，具体长度由模型在训练里学会，DeepSeek-V4 就按档位设了不同的长度惩罚和上下文。自适应更进一步，让模型按题目难度决定想不想、想多少。

   </details>

2. 列出一个思考 token 的五种代价。哪一种会随思考变长而“越来越贵”？

   <details><summary>参考答案</summary>

   延迟（多一次前向）、KV 缓存（多存一份 K、V）、显存带宽（后面每一步都要把它读一遍）、账单（按输出计费，保留时后续按输入计费）、上下文（保留时一直占着窗口）。显存带宽这一项会越来越贵：第 $t$ 个 token 要读前面 $t-1$ 个 token 的 KV，思考越长，后面每一步越慢，总的读取量随长度按平方增长。

   </details>

3. 混合推理模型（同一个模型可开可关思考）有什么好处和代价？

   <details><summary>参考答案</summary>

   好处是一份权重两种用法，部署简单，用户可以按任务选择；代价是两种模式会互相牵制，Qwen3 的技术报告承认融合之后思考模式在 AIME 和 LiveCodeBench 上略有下降，Qwen3-2507 一度把两种模式拆成两个模型。到 Qwen3.5、Claude 的自适应思考，主流又回到了一个模型，并把“想不想”交给模型自己判断。

   </details>

## 参考资料

- OpenAI，[Learning to reason with LLMs](https://openai.com/index/learning-to-reason-with-llms/)，2024-09-12。
- DeepSeek-AI，[DeepSeek-R1](https://arxiv.org/abs/2501.12948)，2025（Nature 645，2025）；[DeepSeek-V3.2](https://arxiv.org/abs/2512.02556)，2025；[DeepSeek-V4](https://arxiv.org/abs/2606.19348)，2026；API 文档 [Thinking Mode](https://api-docs.deepseek.com/guides/thinking_mode)。
- Qwen Team，[Qwen3 Technical Report](https://arxiv.org/abs/2505.09388)，2025；Qwen3、Qwen3.5、Qwen3.6 的模型卡与对话模板。
- Anthropic，Extended thinking 与 Adaptive thinking 文档（经 [AWS Bedrock 的 Claude 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/claude-messages-extended-thinking.html)核对）。
- OpenAI，[harmony 格式](https://github.com/openai/harmony/blob/main/docs/format.md)；Microsoft Learn，[Azure OpenAI reasoning models](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning)。
- Google，[Gemini thinking](https://github.com/google-gemini/cookbook)（cookbook 中的 Get_started_thinking 笔记本）。
- Moonshot AI，[Kimi K2 Thinking 模型卡](https://huggingface.co/moonshotai/Kimi-K2-Thinking)与 Kimi 平台文档。

[返回全书总览](./index.md) · 上一章：[4.6 推理时与 RL 的规模定律](./test-time-rl-scaling.md) · 下一章：[5.1 从思维链到测试时计算](./test-time-compute.md)
