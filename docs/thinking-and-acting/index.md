---
title: 思考与行动之间
description: 从 Transformer 到自我进化 Agent 的论文研读。
---

# 思考与行动之间

**从 Transformer 到自我进化 Agent 的论文研读**

本书沿两条相互交织的主线阅读论文：大语言模型的结构、效率与推理，以及 Agent 的行动、反馈与自我改进。每个专题关注论文要解决的问题、方法、实验和结论边界。

::: tip 当前进度
本书正在编写：已成文 Transformer 与 GPT-2 两篇论文解读（第 1、2 章）与 Agent 记忆精读（第 11 章，以及 Claude Code、Codex、ChatGPT 的案例对照、MindMem 角色记忆和 Hy-Memory 双系统与写入学习），其余章节仍在规划中，顺序与范围可能调整。
:::

## 阅读路线

先从 Transformer 和 GPT 建立模型基础，再学习注意力优化与推理；Agent 主线从 ReAct 和反馈机制出发，延伸到 Dream-RSI，并以评测与可靠性贯穿。已有基础的读者也可以直接从感兴趣的专题入手。

## 第一部分 · Transformer 与 GPT

- [第 1 章 · Transformer：重读 Attention Is All You Need](./transformer.md)（已成文）：表 1 的核心论证与 $n<d$ 前提、表 2/表 3 的证据边界、作者的判断九年后的结果
- [第 2 章 · GPT-2：从语言建模到零样本任务](./gpt2.md)（已成文）：“监督目标是语言建模的一部分”的论证与两个前提、LAMBADA 一格数字的三次换口径、用 GPT-2 124M/355M 真跑零样本问答与翻译
- GPT-3：上下文学习与少样本任务（规划中）

## 第二部分 · 模型效率与推理

- FlashAttention：精确注意力与显存读写（规划中）
- FlashAttention 2–4：并行与硬件协同（规划中）
- DeepSeek-R1：强化学习与推理能力（规划中）
- 推理过程的收益与局限（规划中）

## 第三部分 · Agent 基础

- ReAct：推理、行动与环境反馈（规划中）
- Reflexion：语言反馈与反思记忆（规划中）
- 工具使用、规划与上下文管理（规划中）
- [第 11 章 · Agent 记忆：笔记、做梦与记忆层级](./agent-memory.md)。精读 Anthropic 的四层记忆、记忆写入、做梦纠错和 wiki 实验
- [第 11 章案例 · Claude Code 为什么用 Markdown 做记忆](./claude-code-memory.md)。从人工笔记和外部检索讲到模型主动读写，并对照本地 Codex 与 ChatGPT 的记忆演进
- [第 11 章案例 · MindMem：角色从记得到用上](./mindmem.md)。精读 Livo 团队的陪伴角色记忆论文：40 维心理状态与来源链接、“知道”与“用上”两种分数，以及“超过标准答案注入”实际比较了什么
- [第 11 章案例 · Hy-Memory：记忆演化与写入学习](./hy-memory.md)。研读腾讯混元两代工作：双向修订链与后台归纳，工作和代码记忆，以及专用写入模型的归因奖励、跨框架评估与尚缺的消融；附 Agent 接入脚本、可下载 notebook、小型评估和 CMB 基准解读

## 第四部分 · Agent 自我改进

- RISE：通过训练学习迭代改进（规划中）
- Dream-RSI：历史回放与探索策略（规划中）
- Agent Harness 的递归改进（规划中）

## 第五部分 · 评测与开放问题

- Agent 评测：任务、环境与指标（规划中）
- 可靠性、成本与复现（规划中）
- 近期论文与研究方向（规划中）

## 研读方式

每篇论文当作一篇论证来读：作者要解决什么问题、已有方法卡在哪里、核心论证依赖什么前提、实验实际证明了什么（哪些差距不能当真）、作者下了哪些判断，以及用今天的眼光看这些判断是否应验。模型机制本身不在这里重复，统一链接到 TinyLLM 中的对应章节。

模型基础可以配合 [TinyLLM 教程](/tinyllm/) 阅读；Agent 的工程实现可参考 [Learn Agent by Rust](/learn-agent-rust/)。
