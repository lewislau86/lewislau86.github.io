---
title: "第 6.1 章：ReAct——推理、行动与环境反馈"
description: "ReAct（2022）让模型交替写“想法、行动、观察”：想法只改上下文，行动去查维基百科、在虚拟家里走动、在网店里点按钮，观察把结果写回来。它把思维链的幻觉从失败原因的 56% 降到 0%，换来了新的失败：打转和被差的搜索结果带偏。四年后，这个循环成了模型的内置能力（在工具调用之间思考），格式从提示词里的文本变成了函数调用和 MCP 协议，训练从几条示例变成了上千个合成环境里的强化学习。"
pageClass: tinyllm-course
---

# 第 6.1 章：ReAct——推理、行动与环境反馈

[全书总览](./index.md) · 上一章：[5.11 PD 分离之后](./disaggregation-parallelism.md) · 下一章：[6.2 Reflexion](./reflexion.md)

::: tip 本章学习目标
读完后，你能写出 ReAct 的“想法 → 行动 → 观察”循环，说清想法和行动的区别；能读懂论文表 1、表 2 的结论：它主要解决了什么（幻觉）、带来了什么（打转、被搜索结果带偏）；并能说出这个循环在 2023–2026 年怎样变成函数调用、MCP、“在工具调用之间思考”和环境里的强化学习。

**前置：** [第 5.1 章](./test-time-compute.md)（思维链）、[第 5.5 章](./thinking-budget.md) §2（历史思考在工具调用里留不留）。Agent 的工程实现见 [Learn Agent by Rust](/learn-agent-rust/)，TinyLLM 的 [第 44 章](/tinyllm/llm-agent-interaction) 讲了模型和 Agent 的交互。

**实践方式：** 对照 [Yao 等 2022](https://arxiv.org/abs/2210.03629) 的表 1–4 阅读。本章没有实验。
:::

<ThinkingActingMap :active="5" label="本章：6.1 ReAct" />

专题五的推理模型只在自己的脑子里想：思考写在上下文里，想完给出答案。它查不到不知道的事实，也验证不了自己的结论。**Agent** 多了一步：想完可以去做一件事（搜索、运行代码、点一个按钮），再把结果读回来接着想。本专题读这条线的三篇代表作：ReAct 怎样把推理和行动交替起来（6.1），Reflexion 怎样从失败的反馈里学（6.2），以及工具越来越多、任务越来越长之后，怎样管理工具、计划和上下文（6.3）。

## 1. 想法、行动、观察

普林斯顿和 Google 的 Yao 等（arXiv 2210.03629，ICLR 2023）的做法很简单：在提示词里给几条人写的示例轨迹，每一步是三行之一：

- **想法**（Thought）：一段自然语言，比如“我需要先查一下这部电影的导演是谁”。它不改变外部环境，只改变上下文。
- **行动**（Action）：调用一个外部接口，比如 `search[Apple Remote]`。
- **观察**（Observation）：环境返回的结果，由程序填进上下文。

模型读着越来越长的上下文，决定下一步写想法还是写行动。知识类任务里想法很密，几乎每次行动前都想一下；决策类任务里想法稀疏，由模型自己决定什么时候想。论文用的是冻结的 PaLM-540B，只靠 1 到 6 条示例，没有训练。

问答任务用的工具故意很弱：一个维基百科接口，只有三个动作：`search[实体]` 返回页面的前 5 句，`lookup[字符串]` 返回下一句包含它的话（像 Ctrl+F），`finish[答案]` 结束。作者说这比当时最好的检索器弱得多，目的是逼模型通过推理去找信息。

## 2. 证据

**知识类任务**（HotpotQA 多跳问答、FEVER 事实核查，表 1）：

| 方法 | HotpotQA | FEVER |
| --- | --- | --- |
| 直接回答 | 28.7 | 57.1 |
| 思维链（CoT） | 29.4 | 56.3 |
| 思维链 + 21 次投票 | 33.4 | 60.4 |
| 只行动、不写想法（Act） | 25.7 | 58.9 |
| ReAct | 27.4 | 60.9 |
| ReAct 失败时退回投票 | **35.1** | 62.0 |

ReAct 单独用并不总是最好：HotpotQA 上比思维链还低一点。最好的是两者组合。真正有说服力的是表 2 的失败分析（各取 50 条成功和失败的轨迹人工标注）：

| | ReAct | 思维链 |
| --- | --- | --- |
| 成功里，答案对但推理是编的 | 6% | 14% |
| 失败里，幻觉 | **0%** | **56%** |
| 失败里，推理错误 | 47% | 16% |
| 失败里，搜索结果没用 | 23% | — |

思维链失败的主要原因是编事实；ReAct 把这一项降到了 0，因为事实是查来的。代价是两种新的失败：**打转**（重复之前的想法和行动，作者怀疑和贪心解码有关）和**被没用的搜索结果带偏**。

**决策类任务**（表 3、表 4）：ALFWorld 是文字版的虚拟家庭（“把一个干净的杯子放进咖啡机”），ReAct 成功率 71%（6 次里最好的），只行动的版本 45%，此前用模仿学习训练的 BUTLER 37%，这就是“提升 34 个百分点”的来源。WebShop 是模拟网店，按描述买东西，ReAct 成功率 40.0%，只行动 30.1%，人类专家 59.6%。

**微调。** 用 3000 条 ReAct 轨迹微调 PaLM-8B，就胜过了 62B 上所有的提示方法。作者的解释是：微调思维链是在背事实（可能还是编的），微调 ReAct 是在学“怎样去查”，后者更通用。

## 3. 从提示词到协议

ReAct 的“行动”是写在文本里的一行 `search[...]`，靠程序去解析。之后三年，这一层变成了标准接口：

| 时间 | 事件 |
| --- | --- |
| 2023-02 | Meta 的 Toolformer：让模型自己学会何时调用计算器、搜索、翻译等工具（用训练而不是提示） |
| 2023-06 | OpenAI 推出函数调用：模型输出结构化的 JSON 参数，开发者执行后把结果传回 |
| 2023-11 | 一次回复里并行调用多个函数 |
| 2024-10 | Anthropic 的 computer use：模型看屏幕截图、操作鼠标键盘；OSWorld 上 14.9%（人类 72.36%） |
| 2024-11 | Anthropic 发布 MCP（模型上下文协议）：工具和数据源的通用接口 |
| 2025-01 | OpenAI 的 Operator：OSWorld 38.1%，WebArena 58.1% |
| 2025-03 / 04 | OpenAI、Google 宣布支持 MCP |
| 2025-12 | MCP 捐给 Linux 基金会新成立的 Agentic AI Foundation，同时加入的还有 Block 的 goose 和 OpenAI 的 AGENTS.md；当时公开的 MCP 服务器已超过一万个 |
| 2026-07 | MCP 新版规范去掉协议层的会话和初始化握手，变成无状态 |

格式变了，循环没变：模型写一段思考，发出一个调用，读回结果，再思考。

## 4. 从提示到训练：在工具调用之间思考

ReAct 的“想法”在 2025 年变成了推理模型的内置能力。Claude 4（2025-05）开始支持在工具调用之间思考（interleaved thinking）；MiniMax-M2 的博客对比了在历史里保留和删掉这些思考：保留时 τ² 是 87，删掉时 64；BrowseComp 44.0 对 31.4。DeepSeek-V3.2 的报告说，像 R1 那样每轮都删掉思考，模型每次调用工具后都要重新想一遍，“token 效率很差”，于是改成只在新的用户消息到来时才删（[第 5.5 章](./thinking-budget.md)）。

训练方式也变了。ReAct 靠几条示例；2025 年的模型在大量合成环境里用强化学习练“想—做—看”：DeepSeek-V3.2 生成了 1800 多个环境、8.5 万个任务提示，环境设计成“难做但容易验证”；Kimi K2 Thinking 宣称能连续调用工具两三百次而不需要人干预。ReAct 留下的两个问题（打转、被差的结果带偏），正是这类训练要解决的。

## 5. 怎样衡量

Agent 的评测比问答难得多，而且换得很快：

- **SWE-bench Verified**（2024-08，500 个真实 GitHub 问题）曾是代码 Agent 的主要基准。2026 年 2 月 OpenAI 宣布不再用它，理由是“越来越被污染”、测试本身有缺陷，建议改用 SWE-bench Pro。
- **OSWorld**（操作真实桌面）的人类基线是 72.36%，据报道到 2026 年排行榜上已有不少系统超过它，接近饱和。
- **τ²-bench**（2025-06）让用户也能操作工具，模拟客服场景；**BrowseComp**（2025-04）是需要在网上深挖的难题，发布时 GPT-4o 带浏览只有 1.9%。
- **METR 的任务时长**：模型有一半把握完成的任务，人类专家需要多久。2025 年 3 月约每 7 个月翻一倍；2026 年 11 月的更新估计约 3.6 个月翻一倍，原来的任务集已经被做满，只好换了更难的一套（[第 4.5 章](./emergence.md)）。

基准饱和得越来越快，说明能力确实在涨，也说明单个分数越来越不可靠，这是专题九要讨论的问题。

## 6. 2026 年回看

| ReAct 的设计 | 现在 |
| --- | --- |
| 想法和行动写在同一段文本里交替 | 成为内置能力：推理模型在工具调用之间思考，思考在工具循环里保留 |
| 行动是提示词里约定的文本格式 | 变成结构化的函数调用和 MCP 标准协议 |
| 靠几条示例提示，不训练 | 在上千个合成环境里用强化学习训练 |
| 工具是一个很弱的维基百科接口 | 搜索、代码执行、浏览器、整台电脑 |
| 主要风险是打转和被搜索结果带偏 | 仍然存在，再加上长任务里的上下文膨胀（6.3）和多步出错的累积 |

## 7. 和这本书的关系

书名“思考与行动之间”说的就是 ReAct 的这个循环。专题五读的是“思考”这一半：怎样训练、该想多长、能不能信。从这一章起是“行动”这一半：思考之后去做，做了再看结果。每一次行动都会把一段新的观察加进上下文，每一段思考都要决定是否留给下一步，这两件事把专题一的 KV 缓存、专题五的思考预算和专题七的记忆连到了一起。

::: warning 常见误区
- **“ReAct 在所有任务上都比思维链强。”** 在 HotpotQA 上单独的 ReAct 比思维链略低；它的优势是不编事实，最好的结果来自两者组合。
- **“想法会改变环境。”** 想法只改变上下文，改变环境的是行动。
- **“有了函数调用就不需要 ReAct 了。”** 函数调用只是把“行动”的格式标准化了，“想一想再调用、读结果再想”的循环仍然是 ReAct。
:::

## 本章结论

ReAct 让模型交替写想法、行动和观察：想法只改上下文，行动调用外部接口，观察把结果写回来。只用几条示例，它就把思维链失败中的幻觉从 56% 降到 0%，在 ALFWorld 上比之前的方法高 34 个百分点，用 3000 条轨迹微调的 8B 模型胜过 62B 的所有提示方法；代价是打转和被差的检索结果带偏。四年后，“行动”的格式变成了函数调用和 MCP 协议，“想法”变成了推理模型在工具调用之间的内置思考，训练从几条示例变成了上千个合成环境里的强化学习；但想—做—看这个循环本身没有变。

## 检查理解

1. ReAct 的“想法”和“行动”有什么区别？为什么去掉想法（Act）在 ALFWorld 上会差很多？

   <details><summary>参考答案</summary>

   想法只写进上下文，不改变环境；行动调用外部接口，改变环境或取回信息。ALFWorld 的任务要先分解目标、记住做到哪一步、推断东西可能在哪里，这些都要靠想法；只行动的版本没有地方做这些，容易忘记进度或在错误的地方找，所以成功率从 71% 降到 45%。

   </details>

2. 表 2 里 ReAct 的“推理错误”占失败的 47%，比思维链的 16% 高得多。这是不是说明 ReAct 推理更差？

   <details><summary>参考答案</summary>

   不完全是。ReAct 的失败里没有了幻觉（0%），失败就集中到了别的类别上；而且它的推理错误包括一种特有的问题：打转，重复之前的想法和行动。交替的结构让推理更“有根据”，但也降低了推理的灵活性。比较的是失败的构成，不是推理能力的绝对高低。

   </details>

## 参考资料

- Yao 等，[ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)，ICLR 2023。
- Schick 等，[Toolformer](https://arxiv.org/abs/2302.04761)，2023；Nakano 等，[WebGPT](https://arxiv.org/abs/2112.09332)，2021；Huang 等，[Inner Monologue](https://arxiv.org/abs/2207.05608)，2022。
- OpenAI，[Function calling and other API updates](https://openai.com/index/function-calling-and-other-api-updates/)，2023；[Computer-Using Agent](https://openai.com/index/computer-using-agent/)，2025；[Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)，2026。
- Anthropic，[Introducing the Model Context Protocol](https://www.anthropic.com/news/model-context-protocol)，2024；Linux 基金会，[Agentic AI Foundation 成立公告](https://www.prnewswire.com/news-releases/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation-aaif-anchored-by-new-project-contributions-including-model-context-protocol-mcp-goose-and-agentsmd-302636897.html)，2025；[MCP 2026-07-28 规范变更](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx)。
- MiniMax，[Why is interleaved thinking important for M2](https://www.minimax.io/news/why-is-interleaved-thinking-important-for-m2)，2025；DeepSeek-AI，[DeepSeek-V3.2](https://arxiv.org/abs/2512.02556)，2025，§3.2。
- METR，[Q4 2026 capability update](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)，2026。

[返回全书总览](./index.md) · 上一章：[5.11 PD 分离之后](./disaggregation-parallelism.md) · 下一章：[6.2 Reflexion](./reflexion.md)
