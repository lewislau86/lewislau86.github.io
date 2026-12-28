---
title: 文档首页
---

# Lewis 的知识库

记录技术研究，整理项目文档，沉淀学习笔记。

这里按知识类别组织内容，同一类别按从基础到进阶的建议顺序排列。每篇文档都可以持续补充，让零散的记录逐渐成为可以查阅、复用的知识。

## 数学基础

### [大模型的数学底座 · 中文译编](./math-for-llms/index.md)

从二进制小数算到注意力矩阵。沿着 RiazML《Math for LLMs》的 25 个专题，学习大模型训练和推理背后的数学。可以从头读，也可以带着 TinyLLM 里的问题回来查公式、做实验。

[查看全书目录 →](./math-for-llms/index.md) · [数系与数值表示](./math-for-llms/number-systems.md) · [注意力机制的数学原理](./math-for-llms/attention.md)

## 深度学习 · 从基础到进阶

建议顺序：理解深度学习的基本概念 → 动手搭建语言模型 → 学习表征与评估 → 深入 MoE 训练专题 → 理解 GGUF 量化 → 看推理引擎怎样把模型跑起来。

### [理解深度学习 · 中文译本](./understanding-deep-learning/index.md)

Simon J. D. Prince 的深度学习教材，涵盖神经网络基础、模型训练、Transformer、生成模型与强化学习。本站收录 happydog-intj 项目的完整中文译本，可逐章阅读、搜索全书，也可查阅原书的配套练习。

[查看全书目录 →](./understanding-deep-learning/index.md)

### [TinyLLM · 从零学习语言模型](./tinyllm/index.md)

先用不到 100 行代码跑通一个会写唐诗的小模型，再顺着数据流从分词、词嵌入、注意力一路搭出模型，接着用残差、初始化和归一化让深层网络训得动，最后是预训练、推理、中训练、后训练与应用，外加一章推理专题。课程分十部分 45 章，都已有完整教案、配图和配套 notebook，另有四篇附录讲真实大模型会踩、TinyLLM 踩不到的坑；每章开头的架构总图会标出本章负责的零件。只有半小时的话，从[30 分钟快速体验](./tinyllm/quickstart.md)开始。

[进入 TinyLLM 教程 →](./tinyllm/index.md)

### [深度表征学习工程实践 · 从原理到 PyTorch 系统](./representation-learning/index.md)

围绕表征的学习、理解与验证，连接基本原理、大模型语义、L1／L2 时间序列与 PyTorch 实践。全书分七个部分、31 章，正文与配套实践均已完成，逐章提供独立脚本、已执行 notebook、真实输出与图表。工程部分覆盖复现、性能及向量系统更新；[第 31 章：前沿研究](./representation-learning/frontier-research.md)结合六组论文导读与三个机制诊断，不声称完整复现论文模型。视觉、表格、图、音频、多模态与动态状态各用一章概览。

[进入课程 →](./representation-learning/index.md) · [阅读前沿研究 →](./representation-learning/frontier-research.md)

### [终极 MoE 训练手册（中文译本）](./moe-handbook-zh/index.md)

Hugging Face《The Ultimate MoE Training Handbook》的中文社区译本，按路由器、负载均衡、专家配置、训练稳定性和系统性能逐项讲解，并保留原有的交互图表。原作者为 Nouamane Tazi、Leandro von Werra、Thomas Wolf；中文译者为 [leonyuhe](https://github.com/leonyuhe/moe-handbook-zh)。译本按 CC BY 4.0 许可转载，详见[原文](https://huggingface.co/spaces/huggingface/moe-blogpost)与[译文仓库](https://github.com/leonyuhe/moe-handbook-zh)。

[阅读终极 MoE 训练手册 →](./moe-handbook-zh/index.md)

### [GGUF 量化内幕](./gguf-quant-internals/index.md)

为什么同样标着 4 位的模型，大小和速度却不一样？从 Q4_0 的一个字节读起，逐步拆解 K 系列、IQ 码本和三值格式，再用工具链检查模型质量与推理性能。本站收录 Datawhale 的 20 章正文和 8 篇附录，附字节布局图与可下载的 Python 参考实现。

[查看全书目录 →](./gguf-quant-internals/index.md) · [开始第 1 章 →](./gguf-quant-internals/why-quantize.md)

### [从 Strata 学推理系统](./strata-inference/index.md)

以开源推理引擎 [Strata](https://github.com/Niko1221/Strata) 为案例的推理系统教材：一个 token 怎样在显卡、内存和硬盘之间被算出来，量化、注意力与 GDN、MoE 专家缓存、CPU 与 GPU 分工、KV 缓存、投机解码、服务与调度逐章展开，并顺带串起计算机组成、操作系统、并行计算等基础课。全书 28 章，另有 DeepInfer 与 DeepSeek 两个专栏共 10 篇、14 个交互实验、术语表和 16 周授课材料，每章都有可以上手调参数的交互图。原书由 [Jackwwg83](https://github.com/Jackwwg83/strata-inference-textbook) 用 AI 辅助编写，尚未经过同行审阅，按 CC BY-SA 4.0 转载。

[阅读从 Strata 学推理系统 →](./strata-inference/index.md)

### [深度强化学习 · Hugging Face 中文社区版](./deep-rl/index.md)

小老鼠走到迷宫尽头才吃到奶酪，下次出发时，它怎么知道第一步该往哪走？先手算一次 Q 表更新，再训练月球着陆器、控制机械臂、让智能体自我对弈。全书从奖励与策略讲到深度 Q 网络、策略梯度、Actor-Critic 和 PPO，配有 9 份实验 Notebook。

[查看全书目录 →](./deep-rl/index.md) · [什么是强化学习](./deep-rl/basics-what-is-rl.md) · [迷宫里的 Q 表](./deep-rl/tabular-q-learning-example.md)

### [TinyZero · 从零训练一个会下五子棋的 AI](./tinyzero/index.md)

白棋已经连成四子。你能看出该堵在哪里，怎么让程序也看出来？围绕同一盘五子棋，从写规则、搜索落点到训练神经网络，动手做一个能和自己对弈的棋手。全书 35 章，每章配有 Notebook 和独立脚本。进阶篇教你用真人棋谱训练模型，让两个 AI 互相练习，再用换色比赛检验棋力。网页训练场能保存和恢复本机训练进度。

[查看全书目录 →](./tinyzero/index.md) · [第 0 章 · 环境准备](./tinyzero/setup.md) · [先下一手](./tinyzero/play.md) · [第 27 章 · 先向人类棋手学习](./tinyzero/human-games.md) · [进阶篇目录](./tinyzero/index.md#roadmap) · [个人训练场](./tinyzero/play.md#studio)

## Agent 工程实践

从 Agent 的运行机制、工具和编排，读到编码助手的源码实现，再看经过网关的模型调用与内容审核。

### [Learn Agent by Rust · 构建可理解、可恢复的 Agent](./learn-agent-rust/index.md)

围绕一个工作区助手，基于 [ADK-Rust](https://github.com/zavora-ai/adk-rust) 3.0 学习模型工具循环、图编排、权限、Skills、RAG、联网搜索、上下文、任务、团队和 MCP，再用恢复、幂等与目标验收实验检查运行边界，最后讨论沙盒、浏览器、桌面、Agent 间协议、常驻运行与编码 Agent Harness。课程分十一部分，46 个节点都已成文并有独立 Rust 实验；[常见 Agent 设计模式](./learn-agent-rust/agent-design-patterns.md)独立成部分（第 16–23 章）。各章明确区分固定夹具、真实效果与待验证范围。

[进入课程 →](./learn-agent-rust/index.md) · [开始第 0 章 →](./learn-agent-rust/architecture-and-setup.md) · [查看学习路径 →](./learn-agent-rust/learning-path.md) · [环境准备 →](./learn-agent-rust/setup.md)

### [OpenCode 源码中文详解](./opencode-source/index.md)

一句“帮我改代码”，怎样经过会话、模型、权限与工具变成一次真实操作？以 Ubik42 原书为基础，结合官方 2026 年 12 月 28 日源码 `657986a` 校订全部 39 个主题，补充 Effect 生命周期、AI 协议运行时与 Code Mode。沿架构和流程图阅读 Inbox、Runner、SQLite 事件投影与权限策略，逐章链接固定源码；原书另存下载归档，静态研读与真实运行的验证范围分别标明。

[查看全书目录 →](./opencode-source/index.md) · [先看架构总览 →](./opencode-source/architecture.md) · [从会话开始 →](./opencode-source/session.md) · [追踪提示词组装 →](./opencode-source/prompt-assembly.md)

### [智能体内容安全审核技术研究](./qwen3guard/index.md)

用户只要一份工单草稿，智能体却打算把它发出去。沿着模型请求和工具调用两条路，了解 Qwen3Guard 能审核什么、Agentgateway 能在哪一步叫停。

[查看全书目录 →](./qwen3guard/index.md) · [从第 1 章开始 →](./qwen3guard/agent-traces.md) · [先看网关架构 →](./qwen3guard/gateway-architecture.md) · [查看实验记录 →](./qwen3guard/notebooks/runtime-lab.md)

## 本体工程

### [从业务语义到可信智能系统](./ontology/index.md)

同一份数据，两个部门为什么会数出不同的客户数？从业务口径出发，学习用 RDF 和 OWL 表达知识，用 SPARQL 核对结果，再看 RAG 如何引用证据、Agent 如何确认授权与执行结果。全书六篇 30 章，附练习答案和实验资料。

[查看全书目录 →](./ontology/index.md) · [开始第 1 章 →](./ontology/semantics.md) · [下载实验资料 →](./ontology/experiments.md)

## 论文研读 · 从经典到前沿

以《思考与行动之间》为论文研读主线，从 Transformer、GPT 等经典工作，逐步进入大模型推理、Agent 记忆与自我改进研究。

### [思考与行动之间 · Agent 与大模型论文研读](./thinking-and-acting/index.md)

按专题研读大模型和 Agent 的经典论文与近期研究：注意力机制、模型架构、激活函数、Scaling Law 与规模化、推理模型与推理系统，以及 Agent 的行动、记忆、自我改进与评测。已成文的有：专题一注意力机制的全部十四章（从先导数学、重读 Transformer 到 FlashAttention、KV 缓存、线性与稀疏注意力）；专题二模型架构的六章；专题三激活函数的四章，只看 SwiGLU 之后的问题：正尾与离群值、激活稀疏、新形态与门控的去处，在 Qwen2.5-0.5B 上量激活尖峰、试截断与 FP8，并在唐诗小模型上对照 12 种激活；专题四的规模定律导读、GPT-2、Kaplan 与 Chinchilla；专题五推理模型与推理系统的十三章（含幻觉与校准），后半部分从“推理系统 101”出发，补量化、投机解码、调度与 PD 分离之后的论文和 2026 年进展；专题七 Agent 记忆的四章；专题八自我改进的十一章，覆盖模型一侧（自生成数据、自博弈、天花板、改进训练）和 Agent 一侧（改程序、进化搜索、上下文进化、harness），以及 AI 做研究与起飞测量。其余章节正在规划。

[进入论文研读 →](./thinking-and-acting/index.md) · [阅读 1.1：重读 Transformer →](./thinking-and-acting/transformer.md) · [阅读 3.0：激活函数导读 →](./thinking-and-acting/activation-overview.md) · [阅读 4.0：Scaling Law 导读 →](./thinking-and-acting/scaling-law-overview.md) · [阅读 Agent 记忆专题 →](./thinking-and-acting/agent-memory.md)

## Rust 与系统工程

先沿一条 Redis 请求学习异步服务与共享状态，再进入深度学习框架、GPU 与训练系统。

### [mini-redis · 从源码学习 Rust 与 Redis 架构](./mini-redis/index.md)

沿着一条 SET/GET 请求，学习 Rust 所有权、Tokio 异步任务、共享存储、过期清理、发布订阅与优雅停机。包含整体架构导读、13 章教程、28 篇逐文件源码分析、Rust 源码阅读说明、6 个可运行实验、源码学习包及原始验证记录。第 13 章记录 TTL 测试挂起的定位与修复过程。

[进入 mini-redis 教程 →](./mini-redis/index.md)

### [深入理解 Burn 深度学习框架](./burn/index.md)

从环境、模型数学、张量与 Rust 出发，通过 learn-cuda 学习 GPU 的线程、内存与分块，再认识 Rust CUDA 和 CubeCL，随后进入 Burn 的模型、后端、自动微分、训练、执行性能、部署与扩展。全书分七部分、18 章，统一学习目标、实践方式与章间导航；最后用 PyTorch 对照、源码追踪和实验索引检查理解。CPU 学习包以 Burn 0.22.1 为基线，实际验证范围在实验章逐项说明。

另有配备公式、图解、手算和自测的[数学预备篇](./burn/math-foundations.md)，可按需与正文对照阅读。

[进入 Burn 教程 →](./burn/index.md)

## 量化交易

在具备 Rust、Python 和事件驱动系统基础后，从源码理解交易平台的领域模型、回测与实盘运行。

### [深入理解 NautilusTrader](./nautilus-trader/index.md)

从源码读开源量化交易平台 NautilusTrader，结构和官方文档的概念划分对齐。开篇带你从零编译 Rust 和 Python 两部分（附一次完整编译的实测记录），第 0 章给出静态地图（节点分层、源码目录、核心数据结构、PyO3 绑定），第 1 章给出运行全景（内核、消息总线、一条报价和一笔订单的完整路径、回测/沙盒/实盘三种模式）。第一部分交易领域模型七章：数值类型与标识符、品种、行情数据与订单簿、订单状态机与条件单、成交仓位与盈亏、账户与保证金、事件与事件溯源，每章都有一条贯穿的手算例子。“写策略”一部分四章：Rust 策略的框架与运行机制、回调的完整流程、K 线聚合器（附真实成交数据的实验）、指标（注册表、Python 边界的开销、预热，以及一个从零实现、写单元测试、在回测里验证数值的动手教程），以及 Actor、执行算法与配置。第三部分内核组件十章：NautilusKernel 的组装与启动关闭、MessageBus 的路由与可重入派发、Cache 的索引与持久化、Clock 与回测时间线，DataEngine 的订阅计数与历史请求、RiskEngine 的检查与限流、ExecutionEngine 的路由与成交处理、订单仿真与联动、Portfolio 的盈亏与账户重算、Trader 的组件生命周期。第四部分回测五章：回测引擎的主循环与命令结清、Parquet 数据目录、模拟交易所的撮合与成交价规则、成交手续费延迟保证金四类行为模型、回测统计与报告。第五部分实盘与 Tokio 运行时九章：全局运行时与线程分布、节点的事件循环与启动关闭顺序、任务组的有界关闭、实时计时器、网络层的限流与重连、执行对账、订单簿断档恢复、Redis 与 PostgreSQL 外部后端、确定性仿真测试，每章都附一组在本机实际运行过的实验（对账用一个脚本化的假交易所，外部后端用本机的 Redis，确定性仿真对照真 Tokio 和 madsim 两种构建）。第 38 章以富途为例接入一个券商，正文是官方适配器开发指南的中文全译，逐节附富途的做法。第七部分讲 Python 层：第 39 章说明 Python 的 `Strategy` 是 Rust 策略框架的一个绑定，回调怎样穿过 PyO3 边界、代价多大；第 40 章讲 Python 的 DataActor、执行算法和 Controller，以及信号、自定义数据穿过边界时的不同待遇，都附实验。第 41 章在 Python 里跑回测（引擎与数据目录两条路、报表与业绩报告），第 42 章在 Python 里跑实盘（`run()` 与托管在 asyncio 上的 `run_async()`），第 43 章用 Python 写一个对接假 OpenD 的完整适配器，第 44 章总结 Python 与 Rust 的边界和从 v1 迁移时的陷阱，都附实验。

[进入全书 →](./nautilus-trader/index.md) · [从零编译 →](./nautilus-trader/build-from-source.md) · [第 0 章：NautilusTrader 架构 →](./nautilus-trader/nautilus-architecture.md)

## 阅读与查找

点击左侧目录切换文档；阅读长文时，使用右侧的「本页目录」跳转到具体章节。在手机上，点击「文档目录」展开导航。

点击顶部「搜索文档」，或按下 `⌘ K`（Windows / Linux 为 `Ctrl K`），输入关键词即可查找已收录的内容。

## 开始整理文档

准备写第一篇文档时，可以从 [新增与发布文档](./guide/writing.md) 开始。需要标题、代码块、表格等写作格式时，参考 [Markdown 写作示例](./guide/markdown.md)。

## [后训练](./post-training/index.md)

从示范、偏好对和可验证的答案出发，看同一个模型怎样学会遵循指令、比较回答和使用工具。先跟 Datawhale 做 SFT、DPO 与在线强化学习，再读《RLHF 中文手册》的推导，最后对照《大模型后训练》研究推理和智能体训练。

[进入后训练专栏 →](./post-training/index.md) · [Datawhale 教程](./post-training/datawhale/index.md) · [RLHF 中文手册](./post-training/rlhf/index.md) · [对齐、推理与智能体](./post-training/alignment/index.md)
