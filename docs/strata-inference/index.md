---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: 从 Strata 学推理系统
description: 以开源推理引擎 Strata 为案例的推理系统教材：一个 token 怎样在显卡、内存和硬盘之间被算出来，顺带串起计算机组成、操作系统、并行计算等基础课。28 章、两个专栏、14 个交互实验。
pageClass: strata-book
prev: false
outline: [2, 2]
readerTools: false
---

# 从 Strata 学推理系统

一颗 token 的计算机科学之旅。

::: warning 初版 · AI 辅助编写 · 未经同行审阅
这是 [Jackwwg83](https://github.com/Jackwwg83) 用 AI 辅助编写的教材初版（v0.2.28，2026-12-07），没有经过正式的同行外审。发现错误请到[上游仓库提交勘误](https://github.com/Jackwwg83/strata-inference-textbook/issues)。它也不是 Strata 官方作品，不代表上游作者背书。
:::

你用过 ChatGPT，也许还在自己电脑上跑过本地模型。这本书拆开一个真实的开源推理引擎 [Strata](https://github.com/Niko1221/Strata)，带你看清一个 token 是怎样在显卡、内存和硬盘之间被算出来的，顺便把计算机组成、操作系统、算法这些基础知识串起来。每章都有能上手玩的交互图。

本站转载时换成了本站的排版，并接入站内搜索和[阅读工具](/notes)（书签、划词高亮、每章笔记）；交互图沿用原书的教学代码，自测题写成“题目 + 折叠答案”。无需显卡即可学习与实验。

<a class="reading-link" href="/strata-inference/chapters/01-token-journey">从第 1 章开始阅读 <span aria-hidden="true">→</span></a>

## 学习路线 {#tracks}

同一本教材，三种深度；路线只决定先读哪些章，不删除内容。

**通识路线**（面向所有专业 · 先理解再计算）：不要求先学深度学习。完成手算、浏览器实验与解释题；较复杂的代码追踪可作为选读。

章节：[1](/strata-inference/chapters/01-token-journey) · [2](/strata-inference/chapters/02-tokens-and-sampling) · [3](/strata-inference/chapters/03-tensors-and-memory) · [4](/strata-inference/chapters/04-quantization) · [5](/strata-inference/chapters/05-performance-first-principles) · [8](/strata-inference/chapters/08-attention-gqa-sparse) · [10](/strata-inference/chapters/10-moe) · [17](/strata-inference/chapters/17-kv-capacity) · [23](/strata-inference/chapters/23-token-to-api) · [27](/strata-inference/chapters/27-performance-experiments)

**系统工程路线**（28 章全课程 · 从原理走到代码）：适合计算机、电子信息及跨专业工程学习者。按先修关系完成微型引擎、源码契约与验证项目。

章节：[1](/strata-inference/chapters/01-token-journey) · [2](/strata-inference/chapters/02-tokens-and-sampling) · [3](/strata-inference/chapters/03-tensors-and-memory) · [4](/strata-inference/chapters/04-quantization) · [5](/strata-inference/chapters/05-performance-first-principles) · [6](/strata-inference/chapters/06-model-loading) · [7](/strata-inference/chapters/07-model-layer) · [8](/strata-inference/chapters/08-attention-gqa-sparse) · [9](/strata-inference/chapters/09-gated-deltanet) · [10](/strata-inference/chapters/10-moe) · [11](/strata-inference/chapters/11-ple-and-ngram) · [12](/strata-inference/chapters/12-expert-cache) · [13](/strata-inference/chapters/13-cpu-gpu) · [14](/strata-inference/chapters/14-pinned-memory-dma) · [15](/strata-inference/chapters/15-gpu-kernels) · [16](/strata-inference/chapters/16-prefill) · [17](/strata-inference/chapters/17-kv-capacity) · [18](/strata-inference/chapters/18-speculative-decoding) · [19](/strata-inference/chapters/19-draft-length) · [20](/strata-inference/chapters/20-prefix-reuse) · [21](/strata-inference/chapters/21-two-gpus) · [22](/strata-inference/chapters/22-portability) · [23](/strata-inference/chapters/23-token-to-api) · [24](/strata-inference/chapters/24-lifecycle) · [25](/strata-inference/chapters/25-scheduler) · [26](/strata-inference/chapters/26-correctness-testing) · [27](/strata-inference/chapters/27-performance-experiments) · [28](/strata-inference/chapters/28-course-project)

**研究专题路线**（已有基础 · 聚焦异构与正确性）：把已有数学与系统基础带进源码。重点完成反例、真实硬件复现设计及多序列扩展；不能跳过质量门。

章节：[5](/strata-inference/chapters/05-performance-first-principles) · [9](/strata-inference/chapters/09-gated-deltanet) · [12](/strata-inference/chapters/12-expert-cache) · [13](/strata-inference/chapters/13-cpu-gpu) · [14](/strata-inference/chapters/14-pinned-memory-dma) · [15](/strata-inference/chapters/15-gpu-kernels) · [16](/strata-inference/chapters/16-prefill) · [17](/strata-inference/chapters/17-kv-capacity) · [18](/strata-inference/chapters/18-speculative-decoding) · [19](/strata-inference/chapters/19-draft-length) · [20](/strata-inference/chapters/20-prefix-reuse) · [21](/strata-inference/chapters/21-two-gpus) · [25](/strata-inference/chapters/25-scheduler) · [26](/strata-inference/chapters/26-correctness-testing) · [27](/strata-inference/chapters/27-performance-experiments) · [28](/strata-inference/chapters/28-course-project)

## 目录 {#toc}

### I · 计算基础

- [第 1 章 · 从一个 token，看见整台计算机](/strata-inference/chapters/01-token-journey)：你在聊天框里打出一句话，电脑里发生了什么？先把整张地图画出来。
- [第 2 章 · 词元、条件概率与采样](/strata-inference/chapters/02-tokens-and-sampling)：模型不会直接说出下一个词：它先给出一张概率表，再掷一次骰子。
- [第 3 章 · 张量就是带坐标的内存](/strata-inference/chapters/03-tensors-and-memory)：线性代数回答“算什么”，内存布局回答“去哪个格子取数”。
- [第 4 章 · 量化：减少比特，不删除误差](/strata-inference/chapters/04-quantization)：少存几个比特，换来更小的模型；代价是误差，而误差必须算出来。
- [第 5 章 · 性能的第一性原理：带宽、算力与关键路径](/strata-inference/chapters/05-performance-first-principles)：显卡算力那么高，token 为什么还是来得慢？用三把尺子找出时间花在哪。

### II · 模型与状态

- [第 6 章 · 模型加载：从文件到可信的张量](/strata-inference/chapters/06-model-loading)：打开文件、读进内存、证明字节没错，是三件不同的事。
- [第 7 章 · 一个模型层：归一化、残差与模块契约](/strata-inference/chapters/07-model-layer)：48 位编辑轮流在页边写修改意见：一层怎样读、算、写回。
- [第 8 章 · 注意力、GQA 与稀疏选择](/strata-inference/chapters/08-attention-gqa-sparse)：带着问题回头翻书：注意力怎么算，为什么越长越贵，Strata 的模型怎样少看一点。
- [第 9 章 · GDN：用固定大小的状态记住历史](/strata-inference/chapters/09-gated-deltanet)：不翻笔记，擦写白板：外积、Delta 规则和门控衰减怎样把历史压进 128 × 128 的矩阵。
- [第 10 章 · MoE：为什么大模型能在小显卡上跑](/strata-inference/chapters/10-moe)：参数多，不等于每一步都用很多参数。
- [第 11 章 · PLE 与 n-gram：模型也会查一张大表](/strata-inference/chapters/11-ple-and-ngram)：哈希算行号、按页读硬盘、8 路组相联的行缓存：一张 28.8 GB 的表怎样每个 token 只取 16 行。

### III · 异构执行

- [第 12 章 · 专家缓存：放谁、怎么分、何时换](/strata-inference/chapters/12-expert-cache)：命中率的分母、按频率的开局名单、每层一段槽位、衰减计数的替换，以及“先拷贝、后登记”的交换顺序。
- [第 13 章 · CPU + GPU：同一层并行，层与层排队](/strata-inference/chapters/13-cpu-gpu)：算专家的大头是读字节；命中归 GPU、未命中归 CPU，两边同时算；数据依赖决定了关键路径。
- [第 14 章 · 锁页内存、DMA 与异步：一边搬一边算](/strata-inference/chapters/14-pinned-memory-dma)：虚拟地址会被挪，DMA 只认物理地址；“已提交”不等于“已完成”；双缓冲靠两个信号才正确。
- [第 15 章 · GPU 内核、融合与 CUDA Graph](/strata-inference/chapters/15-gpu-kernels)：每启动一次 kernel 都要付挂号费：怎样少挂号，又不把位置录死？
- [第 16 章 · Prefill：把许多 token 变成批量问题](/strata-inference/chapters/16-prefill)：同一台电脑，读题比写答案快二十多倍：秘密是批量和流水线。

### IV · 复用与投机

- [第 17 章 · KV 容量、工作集与分层存储](/strata-inference/chapters/17-kv-capacity)：记住一段对话要多少字节、写成 GB 还是 GiB、又放在显存还是内存？
- [第 18 章 · 投机解码：猜测可以大胆，提交必须严格](/strata-inference/chapters/18-speculative-decoding)：先猜几个 token 再一次验证：猜错了怎样撤回，答案为什么不变？
- [第 19 章 · 草稿该猜几个：期望值、成本与边跑边学](/strata-inference/chapters/19-draft-length)：猜对的 token 是白赚的，可验证要花时间。猜几个最划算，接受率变了又怎么办？
- [第 20 章 · 前缀复用、快照与写时复制](/strata-inference/chapters/20-prefix-reuse)：追问为什么几乎秒回？引擎存下了读过的前缀。可“相同问题”不等于“相同状态”，存下 KV 也不等于存下整段对话。

### V · 服务与扩展

- [第 21 章 · 两张显卡：分层、流水线与交接](/strata-inference/chapters/21-two-gpus)：两张显卡先解决“装不下”，不是“算不快”：一个 token 照样一层层排队，读提示词时流水线才转起来。
- [第 22 章 · 可移植性：同一份源码，不同的机器](/strata-inference/chapters/22-portability)：芯片只懂自己的指令。一份源码要为每种机器各编一次，“能编译”离“支持”还隔着好几级证据。
- [第 23 章 · 从 token 到 API：模板、SSE 与工具调用](/strata-inference/chapters/23-token-to-api)：回答一个字一个字冒出来，靠的是三道“先攒齐再处理”的门。
- [第 24 章 · 生命周期、取消与安全边界](/strata-inference/chapters/24-lifecycle)：“停止回答”是一个要穿过网络、进程和显卡的信号；“谁能提问”由认证把关。

### VI · 验证与实践

- [第 25 章 · 从单序列到多用户：调度器设计课](/strata-inference/chapters/25-scheduler)：上游 Strata 默认一次只服务一条序列，v0.1.39 起可以选择打开批槽位。这一章是设计课：用调度算法和排队论算清“等多久”，再看多序列要隔离什么。
- [第 26 章 · 正确性测试：从一行算式到整段会话](/strata-inference/chapters/26-correctness-testing)：流畅的文字最会骗人。测试要有独立的参照答案，还要先说清楚什么叫“相等”。
- [第 27 章 · 性能实验：不把一个数字搬离它的条件](/strata-inference/chapters/27-performance-experiments)：同一台机器连跑三次，速度能差将近一倍。一个性能数字要带着条件、样本数和统计方法，才经得起追问。
- [第 28 章 · 综合课程项目：做一台可解释的推理机器](/strata-inference/chapters/28-course-project)：先打通一条最细的纵切，再一层层加功能。交付的不只是能跑的代码，还有每个取舍的理由和每个组件的证据。

## 专栏 {#columns}

### DeepInfer 专栏：推理的另一端

Strata 让一台机器跑起大模型；DeepSeek 的 DeepInfer 让上百张卡一起服务海量用户。同一套概念，换到集群上怎么做。

- [另一端：DeepSeek 怎么在集群上跑推理](/strata-inference/deepinfer/overview)
- [宽专家并行：把专家铺满 64 张卡](/strata-inference/deepinfer/wide-ep)
- [三段分离与 72 小时 KV 缓存](/strata-inference/deepinfer/pd-kv)
- [DSpark 投机解码与零开销调度](/strata-inference/deepinfer/spec-sched)
- [批次不变、确定性采样与结构化输出](/strata-inference/deepinfer/determinism)

### DeepSeek 专栏：同一个模型，一台电脑

Strata v0.2.4–v0.2.13 用另一个引擎 strata-dsv41 在一台电脑上跑 DeepSeek-V4.1-Flash（v0.2.14 起移除，本专栏讲 v0.2.9 的实现）：专家分三层放，查找表放在 SSD 上，草稿模型和会话停车一起提速。

- [同一个模型，换成一台电脑](/strata-inference/deepseek/overview)
- [288 GB 的专家放在哪](/strata-inference/deepseek/experts)
- [128 行窗口、压缩行与索引器](/strata-inference/deepseek/attention)
- [Engram：放在 SSD 上的一张大表](/strata-inference/deepseek/engram)
- [DSpark 草稿、验证窗口与会话停车](/strata-inference/deepseek/draft)

## 实验与资料 {#resources}

- [交互实验室](/strata-inference/labs/)：14 个“先猜、再调参数、再解释”的实验，外加一条 Python 标准库写的微型推理链。
- [源码地图](/strata-inference/sources)：书中每个 S/R 编号对应的 Strata 源码窗口、原始资料和逻辑导读。
- [术语表](/strata-inference/glossary)：正文里带下划线的术语，鼠标停留（手机上点一下）也会浮出解释。
- [课程关联图](/strata-inference/course-map)：各章对应的大学课程。
- [授课材料](/strata-inference/teacher)：16 周、64 学时的课程安排和教师手册。

## 版本与范围 {#scope}

- 本书版本：v0.2.28（2026-12-07），对照 Strata 提交 [`e654c31512de`](https://github.com/Niko1221/Strata/tree/e654c31512de7dce66cd767c210ffb28d8e26fb9)。
- 审阅范围：审阅列出的关键代码窗口与上游文档；未逐行审计全仓库；未编译运行上游 GPU 引擎；未审阅用户多并发 fork。
- 关于数字：所有浏览器数字来自显式教学模型。上游性能仅作为阅读案例，无独立复测。
- 读者：大学通识 / 系统工程 / 研究专题

## 来源与许可 {#license}

- 原书：[从 Strata 学推理系统](https://github.com/Jackwwg83/strata-inference-textbook)，作者 [Jackwwg83](https://github.com/Jackwwg83)（AI 辅助编写），在线版 <https://strata-inference-textbook.vercel.app>
- 许可：正文与课程内容 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans)；交互图与实验的教学代码 MIT；摘编的 Strata 源码保留上游 MIT。本站的转载页同样按 CC BY-SA 4.0 共享。
- 本站的改动：换成本站排版并按页拆分；站内链接改成本站地址；自测题改为折叠答案；章节笔记、书签改用本站阅读工具；未改动正文文字。
- <a href="/strata-inference/LICENSE-CONTENT.txt" target="_blank">内容许可</a> · <a href="/strata-inference/LICENSE.txt" target="_blank">教学代码许可</a> · <a href="/strata-inference/Strata-MIT.txt" target="_blank">Strata 源码许可</a> · <a href="/strata-inference/NOTICE.txt" target="_blank">本站的转载方式</a>
