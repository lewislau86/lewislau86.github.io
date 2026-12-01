---
title: 全书审查与学习方法
description: Learn Agent by Rust 的逐章教学与证据审查：图文、反例、迁移、技术更新与未验证边界。
prev: false
next: false
pageClass: learn-agent-rust-course
---

# 全书审查与学习方法

[课程总览](./index.md) · [技术跟踪](./technology-radar.md) · [Agent RSI](./agent-rsi.md)

**审查日期：2026-11-10；2026-12-01 随 ADK-Rust 3.0 迁移完成更新。范围：Learn Agent by Rust 的 46 个已成文节点（第 0–39 章和专题 1–6；实验标识 R00–R20、G01–G03、K01–K02、D01–D08、P01–P06、X01–X06），以及总览、环境、架构、学习路径、配图与片段引用。** 全书实验都基于 ADK-Rust 3.0 发布候选版的同一个固定提交；迁移期间每章都经过一轮独立审查并按源码修正，第十一部分（第 34–39 章）是新写的章节。模型与审批仍为固定输入，真实服务质量另验。本页聚焦教学叙事、证据口径、版本一致性和学习迁移。它不是逐行安全审计，也不把其他课程纳入“全书”。

这本书最有价值的主线，是把模型提出的动作放到可检查的运行边界中：消息是否配对、批准是否对应原动作、取消后执行者是否退出、恢复时效果是否重复。图和代码应帮助读者解释这些问题，最后能在新场景中作判断。

本次审查逐章检查了导入、目标、章节位置、图文入口、常见误区、结论、折叠答案与参考资料，阅读各章的问题、机制、实验边界和结论，并针对容易被误读的接缝补充迁移题。资源存在性由站点检查和构建验证。2026-11-10 的那一轮没有重跑历史实验；**2026-12-01 迁移完成时，全书 46 章的实验都在固定提交上重跑并留下了审计记录**（`scripts/data/learn-agent-rust/course-audit.json`），统一下载包也经过检查。这证明的是各章宣称的运行合同在本书环境里成立，不等于真实模型、真实服务或其他平台上的行为。

## 1. 审查发现与本次修订

| 优先级 | 找到的问题与位置 | 对读者的影响 | 本次处理 |
| --- | --- | --- | --- |
| 高 | 架构页仍写“课程学习包待实现”；R15/R14 把 R12 称为提纲；R00、R09、R19 链接仍写“下一章提纲” | 读者无法判断实际可运行的前置课程。 | 修正成文状态、过期导航与架构说明，目录继续由同一清单生成。 |
| 高 | R19 的 2025-11-25 协议基线与当前 MCP 规范存在重大差异 | 把固定示例当成当前协议，会误解初始化、能力与恢复。 | 保留旧实验，R19/R20 就地标明版本，新增[迁移矩阵](./technology-radar.md#mcp-migration)。2026-12-01：R19/R20 已迁移到 ADK-Rust 3.0 的 `McpToolset`，R19 验证了旧 `initialize` 与新 `server/discover` 两种握手；新规范的其余部分仍待验收（见第 5 节）。 |
| 高 | 总览中的能力状态不断追加，仍保留“恢复待验证”等早期结论 | 混淆模块恢复、最小集成、真实模型与生产准入。 | 总览改为阅读与证据入口，更新恢复状态，明确各项结论的适用层。 |
| 中 | 各章机制与检查题已有覆盖，但较少要求读者把机制带到新业务中 | 容易停留在复述 API，难以判断何时该用或不该用。 | 主线与专题均提供“迁移思考”，新增 K01 继续沿用相同结构；推演明确标为练习，不冒充新实验。 |
| 中 | 缺少集中记录一手来源、查阅日期和迁移要求的位置 | 新论文或新协议容易变成无日期的“最新技术”。 | 新增[技术跟踪](./technology-radar.md)，区分规范、工程经验、论文报告与本地实验。 |
| 中 | 自我改进容易与反思、记忆或多轮修复混用 | 小实验会被误解成通用 RSI 或能力持续增长。 | 新增 P06：概念分层、开发集过拟合、固定门控、预算、版本谱系与回滚，并提供真实输出。 |
| 高（2026-12-01） | 全书基于两个小型库手写机制，很多机制（受控工具路径、持久运行、动作账本、急停、审批跨重启）只是示意，和成熟框架的真实行为有出入 | 读者学到的“框架会怎样”可能和实际用到的框架不符。 | 全书迁移到 ADK-Rust 3.0：每章写明“框架替你做了什么、没做什么”和“在 ADK-Rust 源码里”，并新增第十一部分；迁移中发现的框架问题记在迁移计划里，正文按实际行为写。 |
| 中（2026-12-01） | 第十一部分的能力（沙盒、浏览器、桌面、Agent 间协议、常驻、Harness）依赖平台和外部服务，Beta 的 crate 较多 | 容易把替身上的结果当成真实环境的结论。 | 每章都有“本章验证了什么、没验证什么”，Beta 层级写在章首；[技术跟踪第 5 节](./technology-radar.md#frontier)汇总各章证据停在哪一层。 |

“高”表示容易造成能力或协议判断错误，不是已确认的安全漏洞等级。修订完成也不意味着右侧列出的待验收事项已完成。

## 2. 读者应当能沿图回答什么？

![先预测，再运行与构造反例，最后界定边界并把判断迁移到新问题。](/learn-agent-rust/figures/review-learning-chain.svg)

顺着图完成一章：先写出预期行为；运行后找能支持预期的轨迹与产物；再只破坏一个条件，解释结果为什么变化。最后才问换到另一个业务场景时还需要什么。

例如 R16 不能只记住 approve 消息类型。把它放到退款流程：批准是否绑定订单、金额、版本和审批者？旧批准被延迟投递，会不会批准新的退款？只有能解释这种反例，关联身份才成为可迁移的知识。

全书配图分三种阅读方式：架构图找调用与状态归属，时间线找动作顺序与故障窗口，结果图找数据来源、分母和实验条件。图下阅读提示与代码、输出互相对应。保留的参考站图继续原样使用，Python/Claude 语境、原编号和来源不改写成 Rust 实验结果。

**有图不等于讲清楚。** 下表统计资源覆盖，不能自动评判图意是否准确、文字是否有启发。新增七张图已纳入脚本生成；P06 结果图从实际输出证据读取，概念图明确为示意。

## 3. 成功要对应哪一层证据？ {#evidence-layers}

![受控输入、真实边界、恢复、跨机制集成与真实模型生产各需要独立证据。](/learn-agent-rust/figures/review-evidence-layers.svg)

图中向下意味着新增验证责任，不是成熟度打分。脚本模型可以连接真实文件、线程、MCP 子进程或数据库；它能验证运行合同，却无法给真实模型质量作保证。

| 看到的证据 | 可以据此判断 | 继续追问 |
| --- | --- | --- |
| 确定性消息与故障夹具 | 该输入下的状态机、权限和预算行为。 | 实际边界是否被跨越，效果是什么？ |
| 真实文件、线程、进程、数据库 | 本次环境下确实执行了对应 I/O。 | 超时或重启发生在哪一步？ |
| 退出点与恢复重放 | 指定窗口下的恢复、去重与拒写行为。 | 有没有未测的崩溃或外部副作用？ |
| R20 最小集成 | 选定合同在同一任务链中正确衔接。 | 哪些章节能力还没有接入这条链？ |
| P03 本地 HTTP | 客户端和宿主对受控返回的处理、独立产物验收。 | 真实 provider 的决策、时延和费用表现如何？ |
| 真实服务与准入演练 | 指定模型、任务、额度与故障条件下的观察。 | 是否覆盖目标业务、长期流量和事故恢复终点？ |

因此“模块都通过”不能直接加总为“生产系统通过”；重复运行确定性夹具不能当作多个独立模型样本。P06 的小题集与两个候选顺序同样遵守这个口径。

### 四条可以带出本书的判断原则

| 原则 | 贯穿章节 | 换个场景怎样问 |
| --- | --- | --- |
| 知识、建议与执行权分别管理 | R03、R07、R10 | 客服知识库说“可以退款”，它是否有权批准这一订单的退款？ |
| 声明、运行状态与实际效果分别记录 | R05、R16、P05 | 队友回复完成时，产物是否存在；取消返回时，写入者是否已退出？ |
| 身份按所证明的关系设计 | R01、R16、P02、P06 | 一次 RPC 的 call_id 能否代表跨重试的业务意图；候选是否基于当前父修订？ |
| 时间、额度与提交共同决定能否继续 | R11、R17、P01 | worker 重启后额度是否仍累计，租约过期后资源端是否仍拒绝旧代次？ |

这些原则的教育意义在于训练判断责任的能力。读者不必把某个框架当作答案，而应能说明：哪条信息支持哪个决定，谁对这个决定负责，哪个反例会推翻当前结论。把它们带到运维、客服或财务自动化中，仍然可以设计可检查的合同。

## 4. 逐章覆盖与审查重点

以下表格由 `scripts/review-learn-agent-rust.py` 读取课程清单和正文生成。图片是正文 Markdown 图片引用次数（含保留原图），片段是 VitePress 导入次数（含输出），折叠是 details 数量。它们只衡量入口覆盖，不代表独立图片数量、测试数量或教学评分。

<!-- review-coverage:start -->

| 章节 | 图片 / 片段 / 折叠 | 迁移思考焦点 | 证据边界 |
| --- | --- | --- | --- |
| [第 0 章 · 整体架构与环境](./architecture-and-setup.md) | 6 / 5 / 7 | 接线正确与推理有效 | ADK-Rust 3.0 RC 接线；模型采用固定脚本。 |
| [第 1 章 · 最小 Agent 循环](./agent-loop.md) | 3 / 14 / 6 | 终止性是一种业务约束 | 框架内的有界循环与规则模型；真实 provider 另验。 |
| [第 2 章 · 工具注册与图调度](./tools-and-graph.md) | 5 / 7 / 6 | 比较语义而非画法 | ADK-Rust 3.0 RC 与脚本模型；同答案不等于状态等价。 |
| [第 3 章 · 工具权限与审批](./permissions.md) | 5 / 8 / 7 | 授权绑定的是动作 | ADK-Rust 3.0 RC 策略与审批记录；固定请求与决定，审批人身份另验。 |
| [第 4 章 · 生命周期与 Hooks](./hooks.md) | 4 / 8 / 7 | 观察者也会成为故障源 | ADK-Rust 3.0 RC 回调与策略；进程内回调，进程级隔离另验。 |
| [第 5 章 · 图状态、条件路由与有界循环](./graph-state-routing.md) | 1 / 9 / 6 | 路由正确与业务完成分别检查 | ADK-Rust 3.0 RC adk-graph 路由、归并规则与超步上限；固定等级规则，无模型质量结论。 |
| [第 6 章 · 图暂停、检查点与恢复](./graph-pause-resume.md) | 1 / 9 / 6 | 保存冲突与效果重放分别处理 | ADK-Rust 3.0 RC adk-graph 的 SQLite 检查点与跨进程严格恢复；单业务执行者，无外部发布。 |
| [第 7 章 · 图并行、归并与子图](./graph-parallel-subgraphs.md) | 1 / 12 / 6 | 并发安全与业务归并分别验证 | ADK-Rust 3.0 RC adk-graph 超步并行、自动汇合、超时与隔离子图；无外部服务。 |
| [第 8 章 · 可见的任务清单](./todo-planning.md) | 4 / 10 / 6 | 计划不是完成证据 | ADK-Rust 3.0 RC 会话状态与 before_model 回调；规则模型，内存会话；任务持久化见 R12。 |
| [第 9 章 · 子 Agent 与上下文隔离](./subagents.md) | 3 / 8 / 7 | 隔离信息与回收执行者 | ADK-Rust 3.0 RC 的 AgentTool 与 transfer_to_agent；同一进程，规则模型；进程沙箱另验。 |
| [第 10 章 · 按需加载技能](./skill-loading.md) | 4 / 12 / 6 | 知识不携带执行权 | ADK-Rust 3.0 RC adk-skill 的索引、三层加载与 allowed-tools；规则模型；任意第三方技能另验。 |
| [第 11 章 · RAG：检索、证据与回答](./retrieval-augmented-generation.md) | 2 / 9 / 6 | 检索命中与回答有据分开验收 | ADK-Rust 3.0 RC adk-rag 管线与 RagTool；词袋 embedding 与固定摘录生成器，无真实模型质量结论。 |
| [第 12 章 · 联网搜索](./web-search.md) | 1 / 9 / 6 | 搜到的网页只是证据候选 | ADK-Rust 3.0 RC adk-harness（Beta）受管 web_search；离线假后端、规则模型与规则审批人，无真实搜索与模型结论。 |
| [第 13 章 · 上下文压缩](./context-compaction.md) | 8 / 9 / 6 | 压缩优化的是充分信息 | ADK-Rust 3.0 RC 的运行间/运行内压缩；规则模型与估算 token；语义泛化另验。 |
| [第 14 章 · 跨会话记忆](./memory.md) | 5 / 15 / 6 | 记住的事实有时间和来源 | ADK-Rust 3.0 RC adk-memory 的 SQLite 后端、真实文件与独立进程；规则模型；并发写入与语义检索另验。 |
| [第 15 章 · 系统提示词组装](./system-prompts.md) | 4 / 7 / 6 | 来源决定解释方式 | ADK-Rust 3.0 RC LlmAgent 的请求组装；规则模型记录完整请求；真实服务的缓存与攻击覆盖另验。 |
| [第 16 章 · 模式选择：单次调用、工作流与自主循环](./pattern-selection.md) | 1 / 13 / 6 | 输入合同决定最小结构 | ADK-Rust 3.0 RC 的 LlmAgent、SequentialAgent 与 CustomAgent；规则模型、真实临时文件；模型质量另验。 |
| [第 17 章 · 提示链与条件路由](./prompt-chaining-routing.md) | 1 / 7 / 6 | 中间成功也需要版本 | ADK-Rust 3.0 RC 的三种路由 Agent、SequentialAgent 与 output_schema；规则模型，模型分类准确率另验。 |
| [第 18 章 · 并行分解与结果归并](./parallel-decomposition.md) | 1 / 7 / 6 | 归并要验证成员身份 | ADK-Rust 3.0 RC 的 ParallelAgent 与归并；规则模型与固定停顿，无生产加速结论。 |
| [第 19 章 · 规划、执行与动态重规划](./plan-execute-replan.md) | 1 / 8 / 6 | 重规划保留结果账本 | ADK-Rust 3.0 RC 的 LoopAgent 与 adk-harness（Beta）计划模式；规划者与审批人为规则替身，计划质量另验。 |
| [第 20 章 · 协调者、工作者与任务交接](./orchestrator-workers-handoffs.md) | 1 / 7 / 7 | 返回结果与移交控制分开 | ADK-Rust 3.0 RC 的 TeamSpec / CompiledTeam；协调者、工作者与专员都是规则替身，真实团队协作质量另验。 |
| [第 21 章 · 评估、反思与有界修复](./evaluator-reflection.md) | 1 / 8 / 6 | 修复后重验完整合同 | ADK-Rust 3.0 RC 的 LoopAgent 与 adk-retry-reflect；写作者与读文件的模型都是规则替身，评估规则固定，没有模型质量结论。 |
| [第 22 章 · 人工介入与审批恢复](./human-in-the-loop.md) | 1 / 8 / 6 | 需求变了，先撤回旧批准 | ADK-Rust 3.0 RC 的 SqliteSessionService 与 SqliteApprovalStore；模型是规则替身，单写者本地文件，没有用户认证与外部发布服务。 |
| [第 23 章 · 模式组合与选型实战](./pattern-composition.md) | 1 / 11 / 6 | 组合验证接缝 | ADK-Rust 3.0 RC 的 workflow agents、审批记录与 OpenAI 兼容客户端；模型是规则替身或本地 fixture，真实服务未运行，没有模型质量结论。 |
| [第 24 章 · 错误分类与恢复](./error-recovery.md) | 1 / 8 / 6 | 未知结果需要对账 | ADK-Rust 3.0 RC 的 LlmAgent 重试、超时、熔断与 FallbackLlm；故障由工具注入，暂停的 Tokio 时钟，模型是规则替身。 |
| [第 25 章 · 持久化任务系统](./task-system.md) | 1 / 7 / 6 | 恢复数据与恢复执行权 | ADK-Rust 3.0 RC 的 SqliteRunStore，任务板是应用的 JSON 文件；时间注入，每条 disk 命令一个进程；多个工作者见第 30 章。 |
| [第 26 章 · 后台任务](./background-tasks.md) | 1 / 6 / 6 | 取消是一段生命周期 | ADK-Rust 3.0 RC 的 DurableWorker 与内存运行队列；暂停的 Tokio 时钟与注入的时钟，模型是规则替身；多个进程的工作者见第 30 章。 |
| [第 27 章 · 定时调度](./scheduling.md) | 1 / 10 / 6 | 时间事件需要稳定身份 | ADK-Rust 3.0 RC 的 DurableScheduler、SQLite 调度与运行队列；时间由命令行注入，每条命令一个进程；只入队，不执行（执行见第 26 章）。 |
| [第 28 章 · Agent 团队](./agent-teams.md) | 1 / 12 / 6 | 队友的边界要在数据流过的每条路上都成立 | ADK-Rust 3.0 RC 的 TeamSpec 与 BlackboardSpec；一个进程，模型是规则替身；转发事件写状态的问题已记为上游问题，绕法是应用自己的插件。 |
| [第 29 章 · 团队协作协议](./team-protocols.md) | 1 / 10 / 6 | 消息的含义来自状态 | ADK-Rust 3.0 RC 的 TeamSpec 关系策略加本章自己写的应用协议；一个进程，模型是规则替身，协议时间由程序注入；身份取自框架给工具的调用者名字，没有外部认证。 |
| [第 30 章 · 自主任务领取](./autonomous-workers.md) | 1 / 11 / 6 | 所有权必须在写入处生效 | ADK-Rust 3.0 RC 的 DurableWorker、SQLite 运行队列与会话、LeaseStore；同一台机器上的几个进程，真实时钟与 2 秒租约；多机与网络分区没有演示。 |
| [第 31 章 · 工作区隔离](./worktree-isolation.md) | 1 / 14 / 6 | 文件隔离没有隔离全部世界 | ADK-Rust 3.0 RC 的 adk-devtools（Beta）与 LeaseStore，真实 git；一个进程，模型是规则替身，bash 关闭；容器与外部资源隔离没有演示。 |
| [第 32 章 · MCP 外部工具](./mcp-tools.md) | 1 / 11 / 6 | 服务器说的话是数据，不是授权 | ADK-Rust 3.0 RC 的 McpToolset 与 rmcp 3.10；本机 stdio 子进程，模型是规则替身；HTTP 传输、OAuth、elicitation 没有演示。 |
| [第 33 章 · 完整 Agent 集成](./integrated-agent.md) | 2 / 8 / 6 | 接缝是新的故障位置 | ADK-Rust 3.0 RC 的 Runner 组装、stdio MCP 子进程、SQLite 与 git worktree；规则模型；完整生产系统另验。 |
| [专题 1 · PostgreSQL 检查点](./postgres-checkpoints.md) | 1 / 12 / 6 | 检查点是可重建的承诺 | 真实 PostgreSQL（临时集群）与独立进程的退出、immediate stop；物理断电、主从切换另验。 |
| [专题 2 · 外部操作的可靠性](./side-effect-reliability.md) | 1 / 9 / 6 | 业务身份比重试次数稳定 | 两个 SQLite 文件与独立进程，ADK-Rust 3.0 RC 的动作账本与恢复；网络分区、跨主机投递与第三方服务合同另验。 |
| [专题 3 · 模型协议与质量评估](./model-evaluation.md) | 1 / 12 / 6 | 指标衡量的是哪个对象 | 本机 HTTP 夹具与四项公开合成任务；真实服务、费用与泛化另验。 |
| [专题 4 · 生产准入与演练](./production-readiness.md) | 1 / 10 / 6 | 恢复演练要闭合业务链 | 两个临时 PostgreSQL 集群与独立进程；ADK-Rust 3.0 RC 的急停与签名审计；生产 RTO/RPO、真实认证与流量切换另验。 |
| [专题 5 · 固定工作流与目标控制](./workflow-and-goal-control.md) | 1 / 8 / 6 | 继续必须消耗有限资源 | ADK-Rust 3.0 RC 的 LoopAgent、RunBudget 与 adk-harness（Beta）目标引擎；一个进程，模型是规则替身；跨进程续跑没有演示。 |
| [专题 6 · Agent RSI 与受控自我改进](./agent-rsi.md) | 2 / 11 / 7 | 把分数变成目标，会失去什么？ | 有限策略门控（ADK-Rust 3.0 RC 的 Evaluator 与 BaselineStore）与本地发布；递归元改进另验。 |
| [第 34 章 · 沙盒与代码执行](./sandboxed-execution.md) | 1 / 16 / 6 | 隔离要放在执行的那一层 | ADK-Rust 3.0 RC 的 adk-sandbox：Linux 上的 bubblewrap 与进程内 wasmtime；macOS Seatbelt 只读源码；规则模型；真实模型写的代码与沙盒逃逸另验。 |
| [第 35 章 · 浏览器操作](./browser-automation.md) | 1 / 21 / 6 | 能读到的内容不能决定能去的地方 | ADK-Rust 3.0 RC 的 adk-browser 工具层与网址策略；浏览器是讲 WebDriver 协议的替身，真实浏览器的渲染、脚本、点击与网络另验；规则模型。 |
| [第 36 章 · Computer Use：受控桌面操作](./computer-use.md) | 1 / 8 / 6 | 批准的是一个动作，不是一类动作 | ADK-Rust 3.0 RC 的 adk-computer-use 参考图；桌面是自写的 ComputerUseRuntime，真实桌面、computer-use-mcp 与 ComputerUseToolset 另验；没有模型。 |
| [第 37 章 · Agent 间协议：A2A 与 ACP](./agent-protocols.md) | 1 / 18 / 6 | 跨进程以后，边界上只剩消息 | ADK-Rust 3.0 RC 的 adk-server（A2A 0.3）与 adk-acp；回环地址上的真实进程与 stdio 子进程，规则模型；A2A v1、认证与真实编辑器另验。 |
| [第 38 章 · 常驻 Agent：Kernel、唤醒与引导](./resident-agents.md) | 1 / 11 / 6 | 唤醒的理由也是输入 | ADK-Rust 3.0 RC 的 adk-kernel，内存里的运行队列与进程表、手动时钟、直接投递的事件；规则模型；adk-rust up、停机补发、真实事件来源与多副本另验。 |
| [第 39 章 · 编码 Agent Harness](./coding-harness.md) | 1 / 13 / 6 | 一个检查点，一份规则 | ADK-Rust 3.0 RC 的 adk-harness 与 adk-devtools，临时工作区、宿主 bash；规则模型与规则批准者；沙盒、审计、计划图、目标、快照与团队另验。 |

<!-- review-coverage:end -->

每章新增的迁移题都有不同的反例与业务含义，作者数据保存在 `scripts/data/learn-agent-rust/review-prompts.json`。更改章节后运行覆盖检查，避免目录成文状态与正文结构脱节。

## 5. 下一轮最值得补的证据

| 尚未解决的事项 | 应怎样验证 | 对应章节 |
| --- | --- | --- |
| 真实模型的决策与任务质量 | 固定任务、真实 provider、独立判分，保存实际模型标识、轨迹、用量与不确定性。 | P03；本次没有调用付费模型。 |
| MCP 新规范的其余部分 | 握手已验证；HTTP 传输、`input_required`、订阅与 tasks 扩展要新旧对照，再运行集成链。 | R19、R20、技术跟踪页。 |
| 第十一部分的真实环境 | macOS 上的 Seatbelt、真实浏览器、真实桌面（`computer-use-mcp`）、A2A v1 与认证、`adk-rust up` 长驻、真实模型完成编码任务，分别在目标平台上复验。 | 第 34–39 章。 |
| 3.0.0 正式版 | 正式版发布后改用 crates.io 版本，全书重跑；逐项复查迁移中记录的上游问题是否修复，并改写受影响的结论。 | 全书；迁移计划阶段 8。 |
| 各可靠性模块共同上线 | 把检查点、业务幂等、租约、目标验收串成同一链，沿接缝注入故障。 | R20、P01、P02、P04、P05。 |
| 元改进真实收益 | 冻结独立评估、等预算、留出新任务，比较改进器的有效候选产出与总成本。 | P06；当前有限候选搜索未实现此项。 |
| 教学效果 | 请读者先预测、运行、解释新反例，收集误判与卡点，按证据改写文字和图。 | 全书；资源覆盖不能代替实际学习反馈。 |

技术维护按[技术跟踪页](./technology-radar.md#maintenance)的迁移流程进行。任何“已完成”应能回到一份具体结果与清楚的环境；任何“有效”应能指出相对于哪种基线、在哪种任务上有效。

## 6. 如何复查本次修订

在网站仓库根目录执行：

```sh
python3 scripts/review-learn-agent-rust.py --check
python3 scripts/sync-learn-agent-rust-course.py --check
python3 scripts/verify-agent-capstone-adk.py --lesson P06 --check
python3 scripts/generate-learn-agent-rust-figures.py --lesson review
npm run docs:build
```

覆盖脚本检查章结构、迁移题与当前生成表；站点构建检查引用、资源跟踪和死链。P06 验证器实际执行 Rust 测试、Clippy、10 个场景各两次，以及下载包在临时目录的独立解压复验。构建或结构检查通过，不等于重新运行了历史章节的全部运行时测试。

## 参考资料

- [课程写作规范](../guide/course-conventions.md)：正文、独立代码、配图与实验口径。
- [技术跟踪与一手来源](./technology-radar.md)：MCP、Agent Skills、Harness、评估与 RSI。
- [参考原图来源与许可](./architecture.md#reference-assets)：原图快照、适用语境与版权。

从[第 0 章](./architecture-and-setup.md)带着预测开始，或直接阅读[专题 6：Agent RSI](./agent-rsi.md)，练习判断一次“改进”究竟证明了什么。
