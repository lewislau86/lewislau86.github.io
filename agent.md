# Learn Agent by Rust · ADK-Rust 3.0 全书迁移计划

> 本文件是 `docs/learn-agent-rust/` 与 `docs/public/learn-agent-rust/code/` 迁移到 ADK-Rust 3.0 的工作计划和进度记录。
> 它不是网站页面（VitePress `srcDir` 是 `docs/`，根目录文件不会发布）。仓库通用约束仍以 [AGENTS.md](./AGENTS.md) 与 `docs/guide/course-conventions.md` 为准；两者冲突时，以它们为准并回来修改本计划。
>
> **怎样维护本文件：** 每完成一项工作，更新第 9 节状态表；每做出一个取舍，追加到第 10 节决策记录；每次查阅上游，更新第 2 节基线并在第 11 节记一笔。不要删除旧决策，改判时写新条目并注明替代了哪一条。

- 创建日期：2026-11-27
- 当前阶段：阶段 9 完成（9.1 记录）。阶段 0–7、9 完成：全书 46 章（第 0–39 章与专题 1–6）都基于 ADK-Rust 3.0 RC，导读、总览、学习路径、审查与技术跟踪页的课程描述已统一，旧字样只留在历史对照段落；全书 46 章打包 `--check` 通过（1021 个文件）。剩下阶段 8：等 3.0.0 正式版发布到 crates.io 后切换并全书重跑。
- 上游基线：adk-rust `main` @ `98515241133d24f7e41f8fd272649035416a142f`（2026-11-26，workspace 版本 3.0.0，未发布）；唯一登记处是 `scripts/learn-agent-rust-adk.json`

---

## 1. 目标与原则

**目标：** 全书 39 个学习节点的实验全部改用 ADK-Rust 3.0，移除 `graph-flow` 与 `langchain-rust`；同时借助 3.0 新增能力补写沙盒、浏览器、Computer Use、Agent 间协议、常驻运行与编码 Harness 等章节。理念是“为未来而写”：读者学到的 API 和机制，应当是未来一两年里生产 Rust Agent 真会用到的。

迁移时必须守住的原则：

1. **机制优先，框架其次。** 每章仍围绕“一个具体问题 → 预测 → 观察轨迹 → 破坏条件 → 迁移思考”。框架替我们做的事，要用事件流、`ScriptedLlm::requests()`、存储内容或源码引用让读者看见，不能只写成配置说明。每章新增“框架替你做了什么、没做什么”一节。
2. **证据制度不变。** 每章仍有独立 Cargo 工程、锁文件、验证器、`outputs/`、`evidence.json`、章节 zip、解压复验。evidence 额外记录 adk-rust 版本 / 提交、启用的 feature 与工具链。
3. **旧实验的场景清单就是新实验的需求清单。** 每个旧场景在新版里必须标注：保留（用 adk 实现）、由框架提供（写明对应 API 与验证方式）、或删除（写明理由）。不允许静默丢掉故障场景。
4. **默认离线、确定性。** 所有默认实验用 `adk_model::ScriptedLlm`（不需要 feature、不读凭据）、内存或 SQLite 存储、`ManualClock` 等注入时间。真实 provider、WebDriver、真实桌面等只放在单独标注的 live 小节，默认验证不运行。
5. **按稳定度写作。** Stable crate 先写；Beta crate（harness、kernel、computer-use、devtools、acp、surface）的章节最后写，并在章内标明层级；Experimental crate 不进正文。
6. **网站仍是唯一来源。** 不从 adk-rust 仓库复制文档进来；源码引用指向固定提交的行号。

## 2. 上游基线与版本策略

### 2.1 已核实事实（2026-11-27）

| 项目 | 事实 | 来源 |
| --- | --- | --- |
| 发布状态 | crates.io 最新 `adk-rust 2.3.0`（2026-10-09）；`main` 是 3.0.0 RC，README 标明 “unpublished”；CHANGELOG 的 `[3.0.0] - 2026-10-10` 小节为空，条目在 `changelog.d/` | crates.io API；`README.md`；`CHANGELOG.md` |
| 版本历史 | 0.1.0 2025-11-30 → 1.0.0 2026-06-07 → 2.0.0 2026-08-09 → 2.3.0 2026-10-09 | crates.io API |
| 工具链 | workspace `rust-version = "1.95"`，仓库 `rust-toolchain.toml` 为 `1.95.0`；edition 2024；SQLx 0.9 | `Cargo.toml` |
| 许可 | Apache-2.0（`adk-vision-sam-codec` 例外，为 SAM License，不使用） | `README.md`、`STABILITY.md` |
| 3.0 发布条件 | `STABILITY.md` 中 semver 清单、迁移指南、供应链、发布记账四项仍为 Open | `STABILITY.md` |
| 依赖 3.0 的方式 | 官方文档写法：克隆仓库，在项目里用 `[patch.crates-io] adk-rust = { path = ".../adk-rust" }`，每个直接依赖的 `adk-*` crate 各写一行。git + rev 依赖未写进文档，需阶段 0 实测 | `docs/official_docs/quickstart.md` |
| Linux 链接器 | 仓库 `.cargo/config.toml` 在 Linux 上使用 clang + wild，只影响在克隆目录内构建；下游工程按 Cargo 规则不读依赖的配置（推断，阶段 0 实测） | `quickstart.md` |

### 2.2 稳定度分层（摘自 `STABILITY.md`）

| 层级 | 本书会用到的 crate |
| --- | --- |
| Stable | core、agent、model、tool、runner、session、graph、memory、skill、rag、eval、guardrail、plugin、retry-reflect、telemetry、auth、server（含 A2A）、browser、code、sandbox、rust-macros、cli、anthropic、rust（伞 crate） |
| Beta | harness、kernel、computer-use、devtools、acp、surface（3.x 小版本可能有破坏性变化，附迁移指南；harness 计划在 3.2.0 评审转 Stable） |
| Experimental（不用） | managed、enterprise、codeact-monty、site、drivers、vision、vision-sam-codec、website |

### 2.3 版本策略

1. **RC 期间：** 全书锁定同一个 `main` 提交（当前 `98515241…`，登记在 `scripts/learn-agent-rust-adk.json`）。各章 `Cargo.toml` 写正式版本号 `3.0.0`、不带 `[patch]`；章节目录里的 `.cargo/config.toml` 用 path patch 指向 `../adk-rust/<crate>`，即源码放在章节目录旁边（D-3）。更换基线提交时全书一起换，不允许各章各锁一个提交。
2. **3.0.0 发布后：** 删除各章 `.cargo/config.toml`，依赖改成 crates.io `=3.0.0` 并重新生成锁文件（这时锁文件才会带上 crates.io 来源与校验和），全书重跑验证器，技术跟踪页记录 RC → 正式版的差异。
3. **3.x 小版本：** Stable 章节按需升级；Beta 章节每次升级都要读该 crate 的迁移说明，并重跑对应章。
4. **课程工具链：** 暂定继续用 Rust 1.99.1（≥ MSRV 1.95）。阶段 0 确认 adk 在 1.99.1 下 `clippy -D warnings` 不出问题（见决策 D-7）。

## 3. 3.0 对教学最重要的变化（写作时必须处理）

以下来自 `docs/official_docs/migration/2.x-to-3.0.md` 等文档，每条都会影响某几章的讲法或确定性：

| 变化 | 影响章节 | 处理方式 |
| --- | --- | --- |
| 所有工具调用经过 `adk_core::authorize_tool_call` 一条受控路径；顺序为 budget → plugins → callbacks → circuit breaker →（kill switch → consent → resume binding → egress → `ToolPolicy` → guardrails → confirmation）→ action ledger → execute → after-hooks | R03、R04、R11、P02 | 第 4 章画出这条顺序并用实验逐段验证；第 3 章只讲 policy 与 confirmation 两段 |
| `ToolEffect` 决定重试：只有 `ReadOnly` / `Idempotent` 会重试；未声明的工具视为 `NonIdempotent`，只执行一次 | R02、R11、P02 | 第 2 章引入 `#[tool(read_only)]` / `#[tool(idempotent)]`；第 23 章与 P02 用它讲重试边界 |
| 非幂等调用超时、panic、取消后返回 `outcome_unknown`；`ActionLedger` 保证同一幂等键最多执行一次 | R11、P02 | P02 核心；已知限制“模型在 `outcome_unknown` 后重发会得到新键、不去重”正好做成故障场景 |
| 审批指纹包含执行 Agent 与工具来源；`tool_call_fingerprint(name,args)` 不再匹配；无处理器时调用被挂起为 `confirmation_pending`，同轮其他调用照常执行；`tool_confirmation_timeout` 默认 5 分钟 | R03、G02、D07 | 实验必须显式设置超时或 `ManualClock`，避免墙钟依赖 |
| 自动上下文压缩默认开启（`without_intra_compaction()` 关闭） | 全书 | **除 R08 外，所有章节显式关闭**，否则长场景输出不确定；R08 专门讲开启后的行为 |
| 工具错误信息默认不交给模型（`expose_tool_error_messages(true)` 打开） | R02、R11 | 第 2 章作为“模型看到什么”的观察点 |
| `#[tool]`、`FunctionTool` 按 schema 校验参数（`tool.invalid_arguments`）；重名工具构建失败；无 ID 的调用生成 `adk-call-…` | R01、R02 | 第 1–2 章的故障场景 |
| 指令以 `system` 角色发送；`LlmRequest::tools` 改为保留声明顺序的 `ToolDeclarations` | R10 | 用 `ScriptedLlm::requests()` 断言完整请求 |
| 模型拒答使运行失败（`model.refusal`），空回复失败（`model.empty_response`） | R01、R11 | 故障场景 |
| `skills` 不再是 adk-agent / adk-runner 的默认 feature | R07 | Cargo.toml 显式启用 |
| `adk_runner::Callbacks` 已删除；Runner 插件的 before 钩子先于 Agent 自己的钩子运行 | R04 | 以 3.0 顺序为准，旧资料不要照搬 |
| `RunConfig` 新增约 25 个字段；`RunnerConfig` 只能由 `Runner::builder()`（typestate）构建 | 全书 | 片段统一使用 builder 与 `..Default::default()` |
| `RunBudget`（模型调用、工具调用、费用、墙钟、单位）超限以 `budget.*` 结束 | R06、R11、R15、P05 | 替代各章自建的预算账本，但保留“共享累计预算”的教学问题 |

`ScriptedLlm`（`adk-model/src/scripted.rs`，始终编译）是离线实验的基石：每次 `generate_content` 消费一条脚本回复，可脚本化单个或多个工具调用、流式分片、流中断与调用失败；没有 ID 的调用分配 `scripted_tc_{call}_{index}`；脚本用尽以 `model.scripted.exhausted` 失败；`requests()` / `last_request()` 返回模型实际收到的全部请求。`MockLlm` 每次重放同一列表，不适合多轮，本书不用。

## 4. 新的全书结构

保留现有十个部分、章号与主题网址（`docs/learn-agent-rust/<slug>`），实验标识（R/G/K/D/P）不变；新增第十一部分，暂用 X 标识（见决策 D-5）。

### 4.1 现有 39 章的迁移映射

“层级”指主要依赖的最低稳定度。“阶段”对应第 6 节。

| ID | 章 | 主题（slug） | 现在的依赖 | ADK-Rust 3.0 落点 | 教学重点与注意事项 | 层级 | 阶段 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R00 | 0 | architecture-and-setup | 标准库 | 伞 crate feature 分层、`Agent` / `Tool` / `Llm` / `Runner` / `Session` / `Event` 全景；环境改为固定 adk 提交 | 重画架构图：应用策略 / Runner / 受控工具路径 / 存储；说明 Stable 与 Beta | Stable | 2 |
| R01 | 1 | agent-loop | 标准库 | `LlmAgentBuilder` + `Runner` + `ScriptedLlm`；从事件流 `tool_calls()` / `tool_results()` 和 `requests()` 还原每次往返；`max_iterations` | Runner 拥有循环、没有单步 API，所以必须靠事件与请求记录“看见循环”；按 D-2 不保留手写循环，源码引用要指到 Runner / LlmAgent 执行这几步的位置 | Stable | 2 |
| R02 | 2 | tools-and-graph | graph-flow + langchain-rust | `#[tool]` / `FunctionTool`、`ToolEffect`、schema 校验、`tool_execution_strategy`；图部分用 `adk-graph` 的 `AgentNode` | **试点章，已完成**；对照改为 `Runner(LlmAgent)` 与 `Runner(GraphAgent 包同一个 Agent)`，图节点 `assistant` + `check_answer` | Stable | 1 |
| R03 | 3 | permissions | 标准库 | `DeclarativePolicy`（先匹配、默认拒绝）、`PolicyRule` + `ArgPredicate`、`require_approval`、`ApprovalStore`（取用即消费：一次批准一次执行）、`ToolResultStatus` | 指纹绑定执行 Agent 与来源；宿主仍是最终决策者 | Stable | 2 |
| R04 | 4 | hooks | 标准库 | 8 种回调（before/after agent、model、tool，after_tool_full，on_tool_error）+ Runner 插件（`EnhancedPlugin`）+ guardrail | 用实验验证 `authorize_tool_call` 的完整顺序 | Stable | 2 |
| G01 | 5 | graph-state-routing | graph-flow | `StateGraph` / `StateSchema` reducer（覆盖、追加、Sum、Custom）、`add_conditional_edges`、`Router::by_field`、`with_goto`、`with_recursion_limit` | 导读改为 LangGraph ↔ adk-graph 对照，比 graph-flow 更直接 | Stable | 2 |
| G02 | 6 | graph-pause-resume | graph-flow + rusqlite | `with_interrupt_before/after`、`interrupt_with_data`、`SqliteCheckpointer`、新进程只共享数据库即可恢复、`Checkpoint::with_version` 必须递增、`session_thread_id` | 保留“修订绑定、版本冲突、终态保护”三类故障；**试点候选** | Stable | 2 |
| G03 | 7 | graph-parallel-subgraphs | graph-flow | 多入边自动延迟汇合、`DeferredNodeConfig{min_predecessors}`、`run_node_with`（类似 `Send`）、`with_max_concurrency`、`SubgraphNode`（编译期通道检查）、节点重试与超时 | 旧版“父子持久恢复未实现”的边界需重新验证 | Stable | 2 |
| R05 | 8 | todo-planning | serde + tempfile | 主线：会话 state（`EventActions.state_delta`）+ 自定义清单工具；对照：harness todos | 清单写入 state 的可见性与恢复 | Stable（对照 Beta） | 3 |
| R06 | 9 | subagents | 标准库 | `sub_agent` + `transfer_to_agent`、`AgentTool`（独立上下文）、`allows_transfer_to_parent/peers`、共享 `RunBudget` | 区分“交接控制权”与“当工具调用” | Stable | 3 |
| R07 | 10 | skill-loading | 两库 + serde_yaml | `adk-skill`：`load_skill_index`、`select_skills`、`SkillInjector`、`SkillToolset`（list / load / load_resource 渐进披露） | 显式启用 `skills` feature；宿主执行权仍单独授权 | Stable | 3 |
| K01 | 11 | retrieval-augmented-generation | 标准库 | `adk-rag`（切块、embedding、向量检索、rerank） | 离线需要确定性 embedder：阶段 3 先验证能否注入自定义 embedder 与内存后端（D-8）；BM25 基线可作为对照保留 | Stable | 3 |
| K02 | 12 | web-search | （新章） | adk-harness 的 `web_search` + 应用实现的 `SearchProvider`；对照 adk-tool 的 `WebSearchTool`（Anthropic）、`GoogleSearchTool`（Gemini）与原生搜索 | 按 D-11 新增：离线假后端进验证器；`live` 子命令换成 SearXNG / DeepSeek 后端走同一条受管路径，不进验证 | Beta（adk-harness） | 3+ |
| R08 | 13 | context-compaction | 两库 | `EventsCompactionConfig`（调用间）、`IntraCompactionConfig`（调用内，3.0 默认开）、`RunConfig::history_max_events`；摘要器改为应用自写的 `FactSummarizer`（实现 `BaseEventsSummarizer`，核对事实清单），不用 `LlmEventSummarizer` | 实际做法见 6.3 节；规则模型代替 `ScriptedLlm` | Stable | 3 |
| R09 | 14 | memory | serde | `SqliteMemoryService`（FTS5）、app / user / project 隔离；应用工具 `remember` / `recall_memory` / `forget` 核对来源、按时间取最新；对照 `LoadMemoryTool` / `PreloadMemoryTool`；`delete_user` 与 FTS `optimize` + `VACUUM` | 每一步是独立子进程；双时态知识图谱只在源码表里提及 | Stable | 3 |
| R10 | 15 | system-prompts | 两库 | `static_instruction`（策略 + AGENTS.md）、`instruction` 模板（每次运行渲染一次）、`with_skills` 注入用户这一轮 vs `global_instruction_provider`、`ToolDeclarations` 顺序、技能 ID pin、`before_model_callback` 字节预算、策略拒绝写入 | 规则模型自己记录每次请求（代替 `requests()`），比较“系统消息 + 工具声明”的前缀指纹 | Stable | 3 |
| D01 | 16 | pattern-selection | graph-flow | 单次调用 vs `SequentialAgent`（CustomAgent 读步骤 + 写作者）vs 带工具的 `LlmAgent`（`max_iterations`） | 9 场景；已完成（6.4 节） | Stable | 4 |
| D02 | 17 | prompt-chaining-routing | graph-flow | `SequentialAgent` 链 + 产物门、`LlmConditionalAgent`、`ConditionalAgent`、`DecisionAgent`、`output_schema` | 10 场景；workflow agents 与 graph 的选择写进第五部分导读 | Stable | 4 |
| D03 | 18 | parallel-decomposition | graph-flow | `ParallelAgent` + 归并 `CustomAgent`，暂停的 Tokio 时钟 | 7 场景（失败、上报、过期、缺项、状态键冲突） | Stable | 4 |
| D04 | 19 | plan-execute-replan | graph-flow | `LoopAgent`（规划者 `write_plan` / `exit_loop` + 执行者 `CustomAgent`）；adk-harness 计划模式（`exit_plan_mode` 审批） | 7 场景；补了“计划怎样产生、怎样被批准”（用户 2026-11-28 问到） | Stable（对照 Beta） | 4 |
| D05 | 20 | orchestrator-workers-handoffs | graph-flow | `TeamSpec`（JSON）→ `CompiledTeam`：Delegate 降为 `AgentTool`、Handoff 走 `transfer_to_agent`；执行回执、覆盖分析、恢复计划 | 10 场景；交接不带载荷，要靠交接说明 | Stable | 4 |
| D06 | 21 | evaluator-reflection | graph-flow | `LoopAgent`（写作者 + 规则评估者）、adk-retry-reflect（`max_retries`、`global_limit`） | 8 场景；反思提示会盖掉失败状态 | Stable | 4 |
| D07 | 22 | human-in-the-loop | graph-flow | 工具策略挂起、`SqliteSessionService` + `SqliteApprovalStore`、改参数批准、工作流从挂起处恢复、撤回 | 8 场景 + 独立进程记录；批准绑定调用不绑定意图 | Stable | 4 |
| D08 | 23 | pattern-composition | graph-flow | workflow agents 组合 + 接缝适配器、`RunBudget`、`OpenAIClient::compatible`（`live` + 本地 fixture）；`model_compare.py` 保留 | 7 场景；默认只跑替身与 fixture，live 由读者配置 | Stable | 4 |
| R11 | 24 | error-recovery | 标准库 | `ToolEffect` 与重试、`RetryBudget`、`circuit_breaker_threshold`、`outcome_unknown`、`ErrorCategory`（含 `Conflict`、`ResourceExhausted`）、`model.refusal` / `model.empty_response` | 保留“什么错误值得重试”的分类表 | Stable | 5 |
| R12 | 25 | task-system | serde | 业务任务仍由应用建模；运行由 `DurableRunStore`（`NewRun` 幂等键、并发键、`OnConflict`）承载 | 讲清业务任务、durable run、图节点三者区别 | Stable | 5 |
| R13 | 26 | background-tasks | 标准库 | `adk_server::background::DurableWorker`（feature `background`）、后台运行、持久取消、`Runner::close` | 可查询、可取消 | Stable | 5 |
| R14 | 27 | scheduling | chrono + rusqlite | `ScheduleStore`、`ScheduleSpec::{Cron, At, Every}`、`MissedFirePolicy::{Skip, FireOnce, CatchUp(n)}`、`ManualClock`、`DurableScheduler` | adk-core 需启用 `cron` feature；kernel 留到 X05 | Stable | 5 |
| R15 | 28 | agent-teams | 两库 | `TeamSpec` / `CompiledTeam`、`ParallelAgent`、共享 `RunBudget` | 私有历史与共享预算 | Stable | 5 |
| R16 | 29 | team-protocols | tokio | `TeamSpec` 的策略与回执；批准 / 拒绝 / 关闭握手中框架未覆盖的部分在 adk 之上自建 | 写清哪些协议由框架提供、哪些仍是应用契约 | Stable | 5 |
| R17 | 30 | autonomous-workers | rusqlite | `LeaseStore`（按 epoch 设栅栏，旧写入 `run_store.stale_epoch`）、过期接管 | 旧代次拒写场景直接对应 | Stable | 5 |
| R18 | 31 | worktree-isolation | 标准库 | `adk-devtools` 的 `Workspace` / `DevToolset` + git worktree；harness 团队成员作对照 | Beta，最后写本部分时再定深度 | Beta | 5 |
| R19 | 32 | mcp-tools | rmcp 3.9.0 | `McpToolset` over `rmcp` 3.9（与现有基线同一 SDK）、stdio `TokioChildProcess`、HTTP；`ClientLifecycleMode::Discover` 支持 2026-07-28 | 顺带完成技术跟踪页里“MCP 2026-07-28 迁移尚未实现”的那一项 | Stable | 6 |
| R20 | 33 | integrated-agent | 两库 + rmcp + rusqlite | 主线：用 `Runner::builder()` 组装前面验证过的部件；HarnessAgent 留到 X06 | 验收范围按旧版口径逐项对照；K01 这次接入 | Stable | 6 |
| P01 | 专题 1 | postgres-checkpoints | postgres | `PostgresCheckpointer::from_pool`、Postgres 会话 / run / ledger store、`migrate()`、`adk-core` 的 `conformance` 测试套件 | 仍需 PostgreSQL 18 临时集群 | Stable | 6 |
| P02 | 专题 2 | side-effect-reliability | rusqlite | `SqliteActionLedger`、`Runner::recover_unanswered_calls`（`already_succeeded` / `already_failed` / `outcome_unknown`）、`InMemoryActionLedger` 重启后不保留 | **试点章**；Outbox 与对账仍是应用职责，继续自建 | Stable | 1 |
| P03 | 专题 3 | model-evaluation | 两库 + reqwest | `adk-eval`：`Evaluator`、`.test.json`、轨迹匹配、rubric、LLM judge、A/B（Wilcoxon）、`cargo adk eval`；本地 HTTP fixture 走 OpenAI 兼容客户端 | 协议正确与任务完成仍分开报告 | Stable | 6 |
| P04 | 专题 4 | production-readiness | postgres | `adk-telemetry`（OpenTelemetry）、签名审计日志（`AuditFailureMode::Block`）、`GovernanceControl` 冻结、`RunBudget` / `SpendLedger`、server 默认只绑 127.0.0.1 | 迁移、回滚、容量与接管演练保留 | Stable | 6 |
| P05 | 专题 5 | workflow-and-goal-control | serde | 主线：graph + `LoopAgent` 固定流程与独立验收；对照：harness `GoalSpec`（`with_until`、`with_rubric`、`with_max_iterations`）与 `GoalEngine` | 目标完成仍由独立验收判定 | Stable（对照 Beta） | 6 |
| P06 | 专题 6 | agent-rsi | 标准库 | `adk-eval` 的基线与 A/B 作发布门控；策略搜索保持自建 | 结论边界不变 | Stable | 6 |

### 4.2 第十一部分（新增）：受控的外部行动与常驻运行

这些主题在旧技术栈下要么写不了，要么要从零搭一大套；3.0 提供了可学习的实现。每章先回答“风险在哪、框架怎样约束它”，再动手。

| 暂定 ID | 主题 | 依赖 | 离线可验证的部分 | live 部分（单独标注，默认不跑） | 层级 |
| --- | --- | --- | --- | --- | --- |
| X01 | 沙盒与代码执行 | `adk-sandbox`（`ProcessBackend`、`WasmBackend`、`sandbox-native` 的 Seatbelt / bubblewrap）、`adk-code` | 子进程与 WASM 后端全部离线；OS 级限制在 macOS / Linux 实测 | Docker 后端 | Stable |
| X02 | 浏览器操作 | `adk-browser`（WebDriver） | 本地静态测试页；需 `with_private_network_access(true)` 才能访问回环地址 | 需要本机 chromedriver / Selenium | Stable |
| X03 | Computer Use：受控桌面操作 | `adk-computer-use` | `build_reference_graph` + 进程内 `ComputerUseRuntime`（官方 `minimal_graph` 示例无需任何外部依赖）；`ComputerUseToolset` + 自写假桌面 `ComputerActuator` | `McpComputerActuator` over `npx @zavora-ai/computer-use-mcp`，读者本机运行 | Beta |
| X04 | Agent 间协议：A2A 与 ACP | `adk-server`（A2A v1）、`adk-acp` | 回环地址上的两个进程互调 | 接入外部编辑器 | Stable / Beta |
| X05 | 常驻 Agent：Kernel、唤醒与引导 | `adk-kernel`、`Runner::steer`、`GovernanceControl` | `Kernel::builder()` 全内存运行；`InMemoryQueueSource`、`ManualClock`；webhook 用本地 HMAC | `adk-rust up` 长驻 | Beta |
| X06 | 编码 Agent Harness（全书收官） | `adk-harness`、`adk-devtools` | `HarnessAgent` + `ScriptedLlm`：模式（read_only / plan / ask / auto）、常设批准、沙盒 bash、AGENTS.md 信任、plan graph、持久目标、`/rewind` | 真实模型完成编码任务 | Beta |

X03 的教学要点（来自 `docs/official_docs/computer-use/index.md`）：观察 → 预览 → 绑定 `args_digest` 的审批中断 → 只执行一次 → 验证；执行前重新校验信封、租约和预约；`VerificationOutcome` 区分 `Verified`、`CommittedUnverified`、`Failed`（“动作已执行”不等于“效果已达成”，和 P02 一脉相承）；坐标空间与设备像素比；租约预算与边界。**限制：** 目前没有已发布的 `computer-use-mcp` 提供参考图需要的受控工具（`preview_action`、`execute_action` 等），所以参考图只能跑进程内 runtime，真实桌面只能走 `ComputerUseToolset` 路线。

暂不纳入：实时语音视频（Stable，但离线无法验证，只作延伸阅读候选）；支付、AWP、网站、视觉（Experimental 或偏离主题）；Gemini Enterprise / Agent Engine 部署（云厂商绑定）。

## 5. 每章的交付清单（Definition of Done）

一章标为完成，必须全部满足：

- [ ] **场景映射表：** 旧版每个场景标注保留 / 框架提供 / 删除及理由，写进章节 README 与 evidence。
- [ ] **工程：** `docs/public/learn-agent-rust/code/<slug>/` 下有 `Cargo.toml`（adk 依赖与 feature 最小化，`default-features = false` 起步）、`Cargo.lock`、`rust-toolchain.toml`、`README.md`、`src/`；`cargo fmt --check`、`cargo clippy --all-targets -D warnings`、`cargo test --locked` 通过。
- [ ] **确定性：** 默认运行只用 `ScriptedLlm`；除 R08 外关闭自动压缩；时间用注入时钟；不读任何凭据。
- [ ] **验证器：** `scripts/verify-agent-*.py`（或新命名）生成 `outputs/`、`evidence.json`、章节 zip；`--check` 重跑并解压复验。evidence 记录 adk 提交、feature、工具链。
- [ ] **正文：** 符合规范第 4 节章节结构；代码只用片段导入，不手抄；新增“框架替你做了什么、没做什么”一节和“在 ADK-Rust 源码里”一节（由 `scripts/learn-agent-rust-adk-refs.py` 生成，见阶段 0）。
- [ ] **配图：** 由 `scripts/generate-learn-agent-rust-figures.py --lesson <ID>` 重新生成，删除 graph-flow / langchain-rust 字样。
- [ ] **登记：** `scripts/learn-agent-rust-lessons.json`、`scripts/learn-agent-rust-experiments.json`、`scripts/data/learn-agent-rust/review-prompts.json` 同步；`.github/workflows/check-agent-*.yml` 更新。
- [ ] **全书检查：** `python3 scripts/sync-learn-agent-rust-course.py --check`、`python3 scripts/review-learn-agent-rust.py --check`、`python3 scripts/package-agent-experiments.py --check`、`npm run docs:build` 通过。
- [ ] **本文件：** 第 9 节状态表更新。

## 6. 阶段计划

### 阶段 0 · 基建（先于任何章节）

1. lewislau 在仓库打标签 `learn-agent-rust-v1`，冻结旧版全部工程和 zip（D-4）。
2. 在 Mac 上克隆 adk-rust 并检出基线提交；分别实测 `[patch.crates-io]` 的 path 方式与 git + rev 方式，记录哪种能让读者“解压即构建”（D-3）。
3. 用最小 feature 组合（`adk-core`、`adk-agent`、`adk-runner`、`adk-model` 关闭默认 feature、`adk-session`、`adk-tool`）建一个空工程，记录：冷编译耗时、`target/` 大小、依赖数量、Rust 1.99.1 下的 clippy 结果。这些数字写进 `setup.md`。
4. 写共享片段 `scripts/snippets/adk-trace.rs`：把事件流打印成统一的轨迹格式（调用 ID、工具名、参数摘要、结果状态、state_delta）。各章原样复制，检查脚本核对一致（参照 TinyLLM 的 corpus 片段做法）。
5. 写 `scripts/learn-agent-rust-adk-refs.py`：按 SPEC 为每章生成“在 ADK-Rust 源码里”一节，指向固定提交的文件与行号；支持 `--fetch`、`--check`（参照 `scripts/tinyllm-real-model-refs.py`）。
6. `learn-agent-rust-lessons.json` 每章增加 `stack` 字段（`v1` / `adk3`），课程地图与总览显示迁移状态；改 `sync-learn-agent-rust-course.py` 与 `LearnAgentRustMap.vue`。按 D-9 这一步必须在第一章上线前完成。
7. 抽一个验证器模板（参照现有 `verify-agent-*.py`），统一 evidence 里的 adk 版本字段。

**完成标准：** 空工程在 Mac 与 CI（Linux）上都能离线复建；两个新脚本有 `--check`；`npm run docs:build` 通过。

### 6.0 阶段 0 的执行记录（2026-11-27）

**已完成（沙盒，aarch64 Linux，4 核 / 3 GB 内存）：**

| 步骤 | 产物 | 结果 |
| --- | --- | --- |
| 2. 取源码、定依赖方式 | `scripts/learn-agent-rust-adk.json`（基线）、`scripts/fetch-adk-rust.py`（`git` 浅取指定提交；`cdn` 按文件从 jsDelivr 下载，可续传；`--check`） | 沙盒访问不了 GitHub git，用 `--method cdn` 取到全部 2981 个构建所需文件，`--check` 通过。实测 path patch 写在章节 `.cargo/config.toml`、路径 `../adk-rust/<crate>` 可用，锁文件与把 patch 写在 Cargo.toml 时逐字节相同；git 与 path 两种 patch 不能叠加（cargo 报 `specification is ambiguous`），见 D-3 |
| 3. 最小工程测量 | 探针工程（`adk-core`、`adk-agent`、`adk-model`、`adk-runner`、`adk-session`、`adk-tool`，ADK 依赖全部 `default-features = false`；未入库） | 锁定 181 个包，解析后 194 个；冷编译 17 秒、峰值内存约 0.8 GB；`target/` 1.6 GB（debug）；连跑 3 次输出逐字节相同；`cargo clippy --all-targets -- -D warnings` 通过 |
| 4. 共享轨迹片段 | `scripts/snippets/adk-trace.rs`（`event_lines`、`request_lines`） | 在探针中编译、运行通过，样例轨迹见下 |
| 5. 源码引用脚本 | `scripts/learn-agent-rust-adk-refs.py`（`--check`、`--src`；标记 `<!-- adk-refs:start/end -->`） | 已为 R02 写好 6 条 SPEC，全部定位成功；只对 `stack: adk3` 的章节写正文 |
| 6. 迁移状态字段 | `lessons.json` 全部 39 章加 `"stack": "v1"`；`sync-learn-agent-rust-course.py` 校验该字段；`LearnAgentRustMap.vue` 标注 | 只要还没有一章是 `adk3`，站点输出与原来完全相同（`--check` 0 个文件过期）；临时把一章改成 `adk3` 后，总览目录、学习路径、课程地图都出现对应标注，VitePress 构建通过 |
| 7. 验证器公共部分 | `scripts/learn_agent_rust_adk.py`（打包、解压后在旁边放 `adk-rust/`、按实际依赖生成最小 patch 列表、fmt / clippy / test / 离线构建、3 次重复比对、证据头）；`scripts/check-learn-agent-rust-snippets.py`（检查 trace 片段、patch 配置、版本号、工具链；`--sync SLUG` 重写） | 最小 patch 列表在探针上算出 9 个 crate（比直接依赖多出 `adk-rust-macros`、`adk-sandbox`、`adk-telemetry`） |

探针用 `ScriptedLlm` 脚本化“调用 `read_readme` → 回答”两步，得到的轨迹：

<!-- output-check: skip -->
```text
[assistant] call    id=scripted_tc_0_0 read_readme {}
[assistant] result  id=scripted_tc_0_0 read_readme status=ok {"content":"运行：cargo run","path":"README.md"}
[assistant] text    "项目用 cargo run 运行。"
[assistant] final
request 0: roles=system,user tools=[read_readme]
request 1: roles=system,user,model,function tools=[read_readme]
```

两点观察会进入正文：指令以 `system` 角色出现在请求内容里；工具结果以 `function` 角色回传，调用 ID 由 `ScriptedLlm` 按 `scripted_tc_{第几次调用}_{第几个}` 分配。

**注意：** 用 Rust 1.99.1 编译时，adk-core 有 3 条 `fetch_update` 弃用警告（上游固定 1.95.0）。path 依赖属于本地包，警告会显示在 cargo 输出里，但不影响本章代码的 `clippy -D warnings`。验证器只在失败时打印 cargo 输出，读者手动编译时会看到，`setup.md` 要说明。

**lewislau 在本机完成的部分：**

1. 已完成：标签 `learn-agent-rust-v1` 指向 `e8707197ad15…`（迁移前最后一个提交）。
2. 已完成：Mac 上用 git 方式取到 `.cache/adk-rust`，`fetch-adk-rust.py --check` 输出 `ok: git checkout at 98515241133d`。阶段 1 的验证器默认从这里取源码。
3. 待做：记录 Mac 上的冷编译时间和 `target/` 大小，回填本节（阶段 1 第一个工程编译时顺便记录）。

**未完成、移到阶段 1：** CI 工作流（`.github/workflows/check-agent-*.yml`）需要先取 adk 源码再编译，等试点章的验证器定型后一起改；`setup.md` 改写随 R00 进行。

### 阶段 1 · 试点：R02 + P02

R02 检验 Stable 层能否撑起“先看清循环，再映射到图”；P02 检验 3.0 的 action ledger 能否复现书里的故障窗口。

**继续推进的条件（全部满足）：**

1. `ScriptedLlm` 驱动的轨迹逐字节可复现（连跑 3 次一致）。
2. R02 旧版全部场景都能完成映射，且“显式循环 vs 图执行状态一致”的对照仍成立。
3. P02 能在“工具已成功、检查点 / 回答未保存”之间注入进程终止（参照上游 `crash_mid_payment` 的 SIGKILL 门禁），并观察到 `recover_unanswered_calls` 不重复执行。
4. P02 能复现“`outcome_unknown` 后模型重发得到新键、不去重”的已知限制，正文能讲清应用要补什么。
5. 单章冷编译时间与 zip 体积在可接受范围（阈值在阶段 0 测完后定，写进决策记录）。

任一条不满足：回到本文件记录原因，评估是否改为“框架章 + 机制章”混合方案。

### 6.1 阶段 1 的执行记录（2026-11-27）

**结论：5 条全部满足，继续推进（GO）。** 逐条证据：

| 条件 | 结果 | 证据 |
| --- | --- | --- |
| 1. 轨迹可复现 | 满足 | R02 默认演示连跑 3 次逐字节相同；P02 ADK 部分 6 个场景整套连跑 2 次逐字节相同（验证器内强制检查） |
| 2. R02 场景映射与对照 | 满足 | 旧版 9 个场景全部保留或拆细为 14 个；`Runner(LlmAgent)` 与 `Runner(GraphAgent 包同一个 Agent)` 在 14 个场景上事件轨迹、请求、计数、停止原因全部一致；结论变化的只有 `duplicate-id`（旧版应用拒绝，3.0 框架不检查） |
| 3. 崩溃窗口与恢复 | 满足 | 真实进程退出：工具内退出（外部已写、账本无结果）→ `recover_unanswered_calls` 回答 `outcome_unknown`；工具后退出（账本已有结果、会话未保存）→ `already_succeeded`；两者都不重复执行，外部工单数保持 1 |
| 4. 新键不去重的限制 | 满足 | 恢复后新一轮运行里模型重发同一调用：幂等键按“应用/用户/会话/本次运行/调用 ID”组成，换了运行就换了键，外部工单变成 2 张；工具改用业务身份（会话 + 标题的摘要）后，外部服务去重，工单仍是 1 张。这正是专题 2 要讲的“框架账本管同一次调用，业务身份管同一件事” |
| 5. 编译与体积 | 满足 | 沙盒（aarch64，4 核）冷编译 R02 约 16 秒；章节 zip 约 26 KB（不含第三方源码）；关掉调试信息与增量编译后 target 约 0.7 GB。阈值暂定：冷编译 ≤ 2 分钟、zip ≤ 200 KB。Mac 实测待回填 |

**R02 已完成并按 D-9 上线状态：** 工程、验证器、输出、证据、zip、三张配图、正文重写、源码引用一节、`lessons.json` 标为 `adk3`、全书代码库（`run.py` 新增 `fetch-adk`，下载检查脚本会先取或链接 adk 源码）、四个导读页加“正在迁移”说明。独立审查子代理找出 3 个必改、8 个应改问题，已全部修正（最重要的两条：schema 校验是 `FunctionTool` 做的，不是 `LlmAgent`；“JSON 损坏”在 3.0 里是 `not_run`，与类型不对的 `failed` 不同，因此新增 `invalid-json` 场景）。

**P02 已迁移（按 D-10 方案 a）：** 原 29 个场景的业务协议实验只依赖 rusqlite，原样保留为第 1–8 节；新增第 9 节“放进 ADK-Rust：动作账本管同一次调用，业务身份管同一件事”，工程在章节目录的 `adk/` 子目录（`code/side-effect-reliability/adk/`，`.cargo/config.toml` 用 `../../adk-rust`），验证器 `scripts/verify-agent-effects-adk.py`（由 `verify-agent-effects.py` 先调用），输出 `outputs/p02adk-summary.txt`，证据 `scripts/data/learn-agent-rust/p02adk-results.json`。6 个场景（含基线）记录外部服务被调用次数与工单数，证明恢复不再执行工具。章节 zip 与全书代码库都包含 `adk/`，`run.py test P02` 会检查并构建子工程。独立审查子代理找出 2 个必改、5 个应改问题，已全部修正（最重要：“会话 + 标题”的业务身份与第 3 节矛盾，改为明确标注为演示简化并给出可靠做法；`already_succeeded` 只带结果哈希、不带工单号，只补上第 6 节窗口的一半；恢复要由应用在重启后显式调用）。

**迁移中新确认的框架事实（写其他章时用得上）：**

- 参数 schema 校验由 `FunctionTool` 完成（对象 schema 默认封闭），`with_lenient_args(true)` 可关；手写 `Tool` 实现没有这项检查。
- 参数不是合法 JSON：模型适配器用 `adk_core::invalid_tool_arguments` 的标记对象代替参数，`LlmAgent` 回答 `not_run`、不运行工具。
- 工具错误交给模型多少由 `ErrorCategory` 决定：拒绝类（InvalidInput、Forbidden、NotFound、Unsupported、Conflict、ResourceExhausted）带消息，其余默认只给类别和错误码；`expose_tool_error_messages(true)` 打开后文字里不再有错误码，错误码始终在结果注解 `adk.tool_result.error_code`。
- 框架不检查调用 ID 重复；幂等键由调用 ID 组成，重复 ID 会得到相同幂等键。
- `max_iterations` 默认 100 轮，超限错误码是笼统的 `agent.legacy`；`RunBudget::max_model_calls` 在调用模型前检查，错误码 `budget.model_calls`。
- `recover_unanswered_calls` 只补答案、不调用模型、不执行工具；`InMemoryActionLedger` 进程退出即丢，同样的“工具后崩溃”会从 `already_succeeded` 变成 `outcome_unknown`。
- `after_tool_callback` 里退出进程，可以稳定制造“账本已记结果、会话未保存”的窗口。
- `GraphAgent` 的 `output_mapper` 产出的事件由框架补上作者（图名）和 invocation_id；`AgentNode` 出错时图停在该节点，后续节点不运行。
- 用户输入事件的 `is_final_response()` 也为真，轨迹片段只给非 `user` 作者标 `final`。

**沙盒构建要点：** 设 `CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0`，所有工程共用一个 target 目录（`$HOME/.cache/lar/dev`，验证器的 target 名用符号链接指过去），否则 /sessions 的 9.8 GB 很快写满；不要在仓库目录里创建或删除临时文件（`--sync` 已改为在临时副本里运行 cargo）。

### 阶段 2 · 第一、二部分（R00、R01、R03、R04、G01–G03）

同步改写 `index.md`、`architecture.md`、`setup.md`、`graph-orchestration.md`（改为 LangGraph ↔ adk-graph 导读）。

### 6.2 阶段 2 的执行记录（2026-11-27）

R00、R01、R03、R04、G01–G03 全部迁移上线，`graph-orchestration.md` 改写为 LangGraph ↔ adk-graph 导读。每章都经过独立审查子代理复核并修正（G01–G03 一轮：2 处高、6 处中、若干低）。

**adk-graph 实测事实（写阶段 4 设计模式章、阶段 6 P01 时直接用）：**

- 按超步执行：一步运行全部就绪节点，按节点名 + 通道名排序后应用更新。`stream(…, StreamMode::Updates)` 才有 `StepComplete`，`Values` 模式没有；返回的流要 `Box::pin`。
- 归并规则：`channel` 覆盖、`list_channel` 追加（写数组逐项追加）、`counter_channel` 按 **f64** 求和（写 1 读回 1.0）。未声明的通道默认按覆盖收下；`with_strict_channels()` 在应用更新时以 `UndeclaredChannel` 失败。
- 路由：条件边未映射的键、`with_goto` 的未知目标都是运行时 `UnknownRouteTarget`；悬空边、缺 START 在编译时拒绝；`with_goto` 替代节点声明的出边；两条普通出边 = 并行。
- `with_recursion_limit(n)`（默认 100）数的是一次运行从头的步数，暂停 / 失败后恢复接着累计；超出后检查点保留已走到的状态。
- 检查点：`SqliteCheckpointer::new("sqlite:path?mode=rwc")`（特性 `sqlite`，表 `graph_checkpoints`，不建父目录）；默认 `Durability::Sync`；版本只增不减，并发保存后到者 `CheckpointConflict`；已完成线程再调用直接返回最终状态。**框架不核对图版本**：节点改名后恢复会静默完成、什么都不跑，宿主要自己存 `graph_version`。
- 暂停：`NodeOutput::interrupt_with_data(..).with_response_schema(..)`；ID = hash(线程, 步号, 节点, 问题, 数据, 格式)；`strict_resume()` 只认当前挂起的 ID，答案先按 schema 校验，失败为 `ResumeRejected` 且不运行节点；恢复时暂停节点整段重跑，`ctx.resume_value()` 只在恢复那一步有值。
- 失败：同一步已完成的兄弟节点作为 pending writes 存进检查点，恢复只重跑失败节点。超时用 `NodeDefaults::with_timeout(TimeoutPolicy{..})`，`OnTimeout::Skip` 以空输出继续。
- 汇合：多条**无条件**入边的节点编译时自动标为 deferred，到齐后只运行一次（条件边不计）。
- 子图：`SubgraphNode::new(..).isolated().with_input(父, 子).with_output(子, 父)`；映射每端须在其所属一侧声明，否则父图编译时 `SubgraphChannelMismatch`；子图线程为 `父线程/节点@步号`；声明了暂停关口却无检查点的子图在父图编译时被拒。

**CI：** 阶段 0 移来的 CI 待办在本阶段完成：`check-agent-permissions.yml`、`check-agent-hooks.yml`、`check-agent-orchestration.yml` 改用 Rust 1.99.1 + rustfmt/clippy，缓存并 `fetch-adk-rust.py .cache/adk-rust` 后再跑验证器，路径过滤改成迁移后的目录与 zip 名。R00–R02 没有单章工作流，由 `check-agent-experiments.yml` 的下载包检查覆盖。P02 的 `verify-agent-effects-adk.py` 尚未进 CI，阶段 6 重写时一起加。

**给 lewislau 的提示：** 仓库里 8 个旧章节目录下有 11 月 7–8 日留下的 `target/`（git 已忽略，共约 1.5 GB，如 `code/mcp-tools/target`），本机 `npm run docs:build` 会把它们复制进站点产物，建议删除。

### 阶段 3 · 第三、四部分（R05、R06、R07、K01、R08、R09、R10）

先做 K01 的离线 embedder 可行性验证（D-8）。同步改写 `knowledge-and-capabilities.md`。

### 6.3 阶段 3 的执行记录（2026-11-28）

七章全部迁移：R05（会话状态 + `before_model` 回调）、R06（`AgentTool` / `transfer_to_agent`）、R07（adk-skill）、K01（adk-rag，D-8）、R08（运行间 / 运行内压缩 + 应用摘要器）、R09（adk-memory SQLite）、R10（LlmAgent 请求组装）。每章：工程、验证器（结果表写回正文、两次逐字节一致）、正文、配图、源码引用表（`learn-agent-rust-adk-refs.py` 共 16 章 SPEC）、`lessons.json` / `experiments.json` / `review-prompts.json` 登记、单章 CI 工作流、审查子代理一轮并修正。`knowledge-and-capabilities.md` 加 ADK 入口对照表并更新 R07/R09 段落；`index.md`、`setup.md`、`graph-orchestration.md` 的迁移说明改为“第 0–14 章”；`setup.md` 第 8–14 章合成一段。

**实测到的框架事实（写进各章）：**
- `instruction` 的 `{key}` 模板在 `prepare_conversation` 里每次运行渲染一次；运行中途改状态要到下一次运行才进系统消息（R05、R10）。缺键在调用模型前报错；带花括号的原文放 `static_instruction`。
- 同一批工具调用看不到彼此的 `state_delta`；`ToolContext::actions()` 返回副本，改完要 `set_actions`（R05、R10）。
- `with_skills` 把技能拼进用户这一轮、不写进会话；AGENTS.md 等约定文件被索引成带 `convention` 标签的技能，和别的技能一起排名，未必被选中（R07、R10）。
- `AgentTool` 默认隔离快照，返回 `{"response"}`，与父 Agent 共用预算、策略与审批；中途取消得到 `outcome_unknown`；`transfer_to_agent` 的子 Agent 看得到用户原话（R06）。
- 运行内压缩默认开启（窗口 80%，未知时 10 万估算 token）；切口不分开调用与结果；摘要器出错或不更短则保留原历史（R08）。
- adk-memory SQLite：FTS5 把连续汉字当一个词且所有词 AND，自然语言问句检索为空；同一键的新旧版本按相关度（并列时按写入顺序）返回，没有替换语义；`LoadMemoryTool` / `PreloadMemoryTool` 默认最多 5 条；`delete_user` 后文件里仍有原文，FTS `optimize` + `VACUUM` 后才没有；文件损坏或表结构更新时 `migrate` 报错、文件不变；Runner 从不自动写记忆（R09）。

**上游问题（待整理后报给 adk-rust）：**
1. `LlmAgent` 的 `AgentToolContext` 没有实现 `ReadonlyContext::state()`：`SkillToolset` 的 `ActivatedOnly` 资源检查总失败，激活记录互相覆盖。
2. `instruction` 模板每次运行只渲染一次，文档没有说明。
3. 同一批工具调用看不到彼此的 `state_delta`。
4. adk-rag 默认 `similarity_threshold = 0.0`，零分结果也返回。
5. `AgentTool` 的 Parent 快照里，子 Agent 用任务文字替换复制来的最后一条用户消息。
6. `list_skills` / `load_skill` 把绝对路径和修改时间交给模型。
7. 运行内压缩的 `session_cut` 依赖毫秒级时间戳，同一毫秒的事件会让它整段压缩且不记录。

**CI：** 新增或改写 `check-agent-rag.yml`、`check-agent-todos.yml`、`check-agent-subagents.yml`、`check-agent-skills.yml`、`check-agent-compaction.yml`、`check-agent-memory.yml`、`check-agent-prompts.yml`，都用 Rust 1.99.1、缓存并取 adk 源码后跑 `--check` 与配图检查。

**未完成、需要 lewislau 处理：** 另一会话修了 `verify-agent-checkpoints.py`，使 P01 的检查记录过期，`package-agent-experiments.py` 因此拒绝打包。请在 Mac 上运行 `python3 scripts/verify-agent-experiments.py --lesson P01`（需要 PostgreSQL），再运行 `python3 scripts/package-agent-experiments.py` 重新生成全书代码库；在此之前 `experiments/learn-agent-rust/` 与统一下载包里第 8–14 章仍是旧版。R09 的归档改名为 `memory.zip`（旧 `memory-lab.zip` 已删除）。

### 阶段 4 · 第五部分（D01–D08）

八章共用一个验证器 `verify-agent-patterns.py`，可一起迁移。同步改写 `agent-design-patterns.md`，加一节“workflow agents 与 graph 两套 API 怎样选”。

### 6.4 阶段 4 的执行记录（2026-11-28）

D01–D08 全部迁移上线。八章共用新验证器 `scripts/verify-agent-patterns-adk.py`（`LESSONS` 表：场景期望、详细轨迹、结果表列、`checks`；`extra=` 挂额外检查，`files=` 打包额外文件），配图由 `learn-agent-rust-pattern-adk-figures.py` 从结果证据生成。旧的 `verify-agent-patterns.py` 已删除，`learn-agent-rust-pattern-figures.py` 只剩第五部分导读的选型总图；`check-agent-patterns.yml` 只跑新验证器（不再 `cargo fetch` 旧工程）。合计 66 个场景、32 项 Rust 测试；每章一轮审查子代理并修正。`agent-design-patterns.md` 重写相关段落，新增“在 ADK-Rust 里用什么搭”一节（含 workflow agents 与 adk-graph 怎样选）；`index.md`、`setup.md`、`graph-orchestration.md` 的迁移范围改为第 0–23 章；`course-conventions.md` 的 D01–D08 段落更新。全书代码库重新打包（987 个文件），`--check` 通过。

**实测到的框架事实（写进各章）：**
- workflow agents：`SequentialAgent` 就是只跑一轮的 `LoopAgent`；子 Agent 的事件原样交给外层，内层的 escalate 外层同样看见（D08 `naive`：修复循环“通过”让整个发布流程结束）。`LoopAgent` 轮数用完不报错，默认 1000 轮。`ParallelAgent` 无并发上限，出错的分支等兄弟分支做完再报错，上报的分支让其他分支被丢下。
- 指令模板每次运行渲染一次：同一次运行里调用工具改了状态，模型要到下一次运行才在指令里看到（D04 `planner_saw`）。
- 路由：`LlmConditionalAgent` 先完全匹配、再按标签长度子串匹配，无默认分支时只产出说明文字；`DecisionAgent` 低置信度走兜底，无兜底则报错。`output_schema` 不合格时追加纠正提示重试，纠正提示不写进会话。
- adk-harness 计划模式：`exit_plan_mode` 只在计划模式有效，先问人再查步骤（环检查要 `graph` 特性）；批准后的模式从下一轮对话起生效，默认进询问模式。
- 团队（D05）：`TeamSpec` 可从 JSON 反序列化；关系图必须无环、从协调者可达（不能“交回”）；团队策略默认 `context: shared`；委派降为 `AgentTool`，同一成员同时进行的委派受 `maxConcurrentDelegations` 限制，但 `LlmAgent` 默认顺序执行工具调用，要 `ToolExecutionStrategy::Parallel`；交接后接手者只看用户的话和自己的回答，下一轮由它回答；未声明的交接作为 `not_run` 工具结果还给模型；中断后 `resume_plan` 给 `UnsafeDelegate`。
- adk-retry-reflect（D06）：次数按“运行 + 工具 + 参数”计，换参数就重新计，需要 `global_limit`；插件改过的结果交给模型时失败状态和错误码都丢了。
- 审批（D07）：`SqliteSessionService` 与 `SqliteApprovalStore` 可共用一个文件；`decide` 后请求即离开 `pending()`；同一指纹再 `decide` 会覆盖；挂起的调用让工作流停在那一步，只要调用还挂着，下一次运行（不管用户说什么）先回到它——已批准就按原参数执行；改参数批准会再过一遍策略。
- 预算（D08）：`RunBudget` 每次运行新建计数器，恢复运行重新计数；停止说明记在最后一个发出事件的 Agent 名下。`OpenAIClient::compatible` 换掉替身后流程不变，非流式请求走 `/chat/completions`。

**上游问题（续 6.3 节编号）：**
8. adk-harness 的 `web_search` 不调用 `record_grounding_sources`，`CitationRequired` 形同虚设（K02）。
9. 团队运行时 `start_edge` 先把关系记进回执再检查预算：被 `maxDelegations` 拒绝、根本没执行的委派在回执里停在 `running`，`resume_plan` 会把它当成未完成的委派。
10. `LlmAgent` 用增强插件改过的工具结果重建回答时不保留状态与错误码（`answer(modified, None, None)`），adk-retry-reflect 的反思提示让失败显示为 `status=ok`。

**CI：** `check-agent-patterns.yml` 改为取 adk 源码后跑 `verify-agent-patterns-adk.py --check`（D01–D08）与配图检查；删除旧验证器步骤与 `cargo fetch`。

### 阶段 5 · 第六、七部分（R11–R18）

R18 依赖 Beta 的 devtools，放在本阶段最后。

#### 5.1 计划（2026-11-28 制定）

**现状。** 八章里只有 R15 用 graph-flow + langchain-rust；其余七章只用标准库、serde、rusqlite、chrono、Tokio，**都没有接过任何 Agent 框架**。所以本阶段多数章节不是“换框架”，而是第一次把应用自建的机制换成 ADK-Rust 的持久化运行设施，同时保留框架不管的应用契约。旧实验场景很多（R11 21、R12 26、R13 14、R14 27、R15 22、R16 28、R17 25、R18 19），按“框架接管的删、应用契约留下、框架新行为补”重排。

**3.0 里对应的设施（已在固定源码核实）：**

| 设施 | 位置 | 说明 |
| --- | --- | --- |
| `ErrorCategory`、`is_retryable`、`RetryBudget`、`LlmAgentBuilder::default_retry_budget` / `circuit_breaker_threshold`、`outcome_unknown`、`RunBudget` | adk-core、adk-agent | 分类自带“可否重试”；`ResourceExhausted`、`Conflict` 明确不可原样重试；退避带随机抖动 |
| `DurableRunStore`（`NewRun` 幂等键、并发键、`OnConflict::{Reject, Enqueue, Interrupt}`、`max_attempts`、`not_before`、`claim` / `heartbeat` / `wait` / `wake` / `finish` / `request_cancel`） | adk-core `run_store`；`SqliteRunStore`（adk-session `sqlite`） | 每次 claim 纪元加一，旧纪元写入得 `run_store.stale_epoch`；可注入 `Clock` |
| `DurableWorker`、`DurableSubagents`、`WorkerHandle` | adk-server `background` 特性（Stable，但带 axum 等依赖） | 认领、心跳（ttl/3）、取消、超期接管、挂起审批后 `wait`/`wake`、`with_clock` |
| `ScheduleStore`（`ScheduleSpec::{Cron, At, Every}`、`MissedFirePolicy::{Skip, FireOnce, CatchUp(n)}`）、`DurableScheduler`、`ManualClock` | adk-core `schedule`（cron 需 `cron` 特性）、`SqliteScheduleStore`、adk-server | 每个触发时刻一个幂等键 `schedule:{id}:{时刻}`，`advance` 按修订号 CAS；夏令时跳过的时刻不触发、重复的只触发一次 |
| `LeaseStore`（`acquire` / `renew` / `release`，纪元栅栏 `lease.stale_epoch`） | adk-core `lease`、`SqliteLeaseStore` | 过期未被接管的租约原持有者仍可续 |
| `TeamSpec` 的历史 / 上下文 / 状态写键 / 合并冲突、`TeamBudget`、生命周期钩子、终止策略、熔断、`Retry` / `Fallback`、关系审批 | adk-agent `team` | D05 已讲委派 / 交接 / 回执，R15、R16 只讲没讲过的部分 |
| `Workspace` / `DevToolset`（路径约束、只读、bash 开关） | adk-devtools（**Beta**） | 不管 git worktree；worktree 的创建与回收仍是应用的事 |

**逐章方案：**

- **R11 错误分类与恢复（第 24 章）**：模型与工具的失败按 `ErrorCategory` 分类，看 `is_retryable`；`default_retry_budget` 的重试次数与退避、熔断（同一次运行内连续失败后短路）、`ToolEffect::NonIdempotent` 不自动重试、超时后 `outcome_unknown`、`RunBudget` 用完不重试；`Retry-After`、截止时间、恢复后沿用账本等**旧版应用契约保留**（框架没有对应），用暂停的 Tokio 时钟消除抖动带来的不确定。单进程。
- **R12 任务系统（第 25 章）**：业务任务（稳定 ID、依赖图、合法迁移）仍由应用建模；每个可执行的任务以 `NewRun` 进 `SqliteRunStore`：幂等键防重复入队、并发键 + `OnConflict` 处理“同一件事又来一次”、`max_attempts` 与可重试失败、取消。讲清业务任务、durable run、图节点三者的区别。保留多进程与崩溃场景（每条命令一个进程，在写入前后被杀）。
- **R13 后台任务（第 26 章）**：慢工具改为后台运行：入队 → `DurableWorker` 认领执行 → 可查询（`RunRecord` 状态）→ 可取消（`request_cancel` 由下一次心跳看到，取消与完成的竞争）→ 容量（`with_max_concurrent_runs`）→ 关闭（`WorkerHandle`、`Runner::close`）。补“进程重启后旧运行被接管”。
- **R14 定时调度（第 27 章）**：应用自写的调度器换成 `SqliteScheduleStore` + `DurableScheduler` + `ManualClock`：cron 在具名时区（夏令时跳过与重复）、`MissedFirePolicy` 三种、多副本只入队一次（幂等键 + CAS）、崩溃在入队与推进之间、入队不等于完成。旧版的“扫描游标与入队同一事务”改由框架的幂等规则覆盖，写清差别。
- **R17 自主工作者（第 30 章）**：多个 `DurableWorker` 进程认领同一队列：原子认领、纪元栅栏、心跳续约、超期接管、旧纪元写入被拒（`run_store.stale_epoch`）、卡住的工作者被丢弃执行；`LeaseStore` 作对照（调度器领导权一类的资源）。保留“业务幂等与所有权分开”（与 P02 呼应）和四进程竞争。
- **R15 Agent 团队（第 28 章）**：唯一一章从 graph-flow + langchain-rust 换过来。`TeamSpec` 团队：成员私有历史（`TeamHistoryPolicy`）、共享 `TeamBudget`、`state_write_keys` 与 `RejectConflicts`、生命周期钩子拦截、`TeamTerminationPolicy`、并发上限与取消。旧版的有界邮箱、收件回执在 ADK 里没有对应，按 D-13 移到 R16。
- **R16 团队协议（第 29 章）**：框架提供的：关系审批（`approval: required` 走工具确认）、`timeout_ms`、熔断、`Retry` / `Fallback`、取消与 `close`；框架没有的：请求 ID 与收发身份、计划修订绑定的审批、截止时间写入点检查、关闭握手。后者在 ADK 之上用少量应用代码实现，验证二者接缝。
- **R18 工作区隔离（第 31 章）**：git worktree 的创建、绑定、五项清理检查保持为应用代码（真实 git）；每个尝试的 Agent 用 `DevToolset` 限定在自己的 worktree（路径越界、只读、bash 关闭），所有权改用 `LeaseStore` 的纪元代替旧版自造的 owner + epoch。adk-devtools 是 Beta，正文标注。

**共用设施：** 照阶段 4 的做法写一个共用验证器 `scripts/verify-agent-longrun-adk.py`（`LESSONS` 表 + `extra=` 多进程 / 崩溃钩子 + `files=`），一个配图脚本，一个 CI 工作流替换现有 7 个（R18 原来没有工作流）；每章仍走：工程 → 验证器 → 正文 → 配图 → 源码对照 → 登记 → 审查子代理 → 审计。第六、七部分没有独立导读页，只改 `index.md` / `learning-path.md` 的部分简介与迁移范围。

**顺序：** R11 → R12 → R13 → R14 → R17（共用持久化运行设施，逐章加深）→ R15 → R16 → R18（Beta 最后）。

**风险：** adk-server 带 axum 等依赖，R13 / R14 / R17 冷编译更慢，沙盒磁盘要按章清理；多进程与杀进程场景要在 Linux 沙盒和 macOS 上都跑过；`RetryBudget` 的退避带随机抖动，轨迹里不能打印具体等待时长；R12 / R17 都用 `DurableRunStore`，边界要按上面的分工写死，避免两章重复。

### 6.5 阶段 5 的执行记录（2026-11-28 ~ 29）

R11–R18 全部迁移上线（按 5.1 的顺序 R11 → R12 → R13 → R14 → R17 → R15 → R16 → R18），每章一轮审查子代理后修正，`verify-agent-experiments.py --lesson` 逐章 PASS（共用验证器最后一次修改后全部重跑）。八章共用验证器 `scripts/verify-agent-longrun-adk.py`（`LESSONS` 表；`extra=` 生成多进程 `disk` 记录，`files=` 打包集成测试）、配图脚本 `scripts/learn-agent-rust-longrun-adk-figures.py`、CI `check-agent-longrun.yml`；删除 7 个旧验证器、7 个旧配图脚本、6 个旧工作流和旧 `*-lab.zip`。场景数：R11 21→14、R12 26→14、R13 14→10、R14 27→14、R15 22→9、R16 28→14、R17 25→8、R18 19→12，合计 95 个场景、33 项 Rust 测试。

**实测到的框架事实（写进各章）：**
- 重试（R11）：`LlmAgent` 只对只读 / 幂等工具按 `RetryHint` 重试，不看 `Retry-After`；`RunBudget` 数逻辑调用不数重试；熔断按运行计；模型错误不重试，`FallbackLlm` 换模型。
- 运行队列（R12、R13、R17）：恢复计入 `max_attempts`；栅栏写要求纪元与 running 状态同时匹配；`DurableWorker` 每 ttl/3 心跳，Agent 运行另有租约栅栏（模型 / 工具调用前后核对最后一次心跳），过期就丢下这次尝试；接管时按动作账本把没结果的调用答成 `outcome_unknown`。暂停的 Tokio 时钟下 sqlx 连接池会超时，R13 改用内存存储。
- 调度（R14）：存储的 upsert 不解析 cron；相同定义的 upsert 不改修订号；先入队后推进，幂等键是 `schedule:{id}:{UTC 时刻}`；重新注册必须沿用存着的下一次触发时刻。
- 团队（R15、R16）：委派的历史投影复制已完成的对话（含本轮用户的话），`last n` 截取后由委派请求顶替最后一条用户消息；别的成员的话以用户角色加引用标记出现；团队钩子与关系审批都和“这一轮从哪个 Agent 开始”有关。
- 工作区（R18）：`DevToolset` 只读时不提供写工具；`edit_file` 有读写记录检查，`write_file` 默认没有；`LeaseStore::current()` 对过期未被获取的租约返回 `None`。

**上游问题（续 6.4 节编号）：**
11. `SchedulerTick::rejected` 的注释写“`Skip` policy”，实际对应 `OnConflict::Reject`（文档）。
12. 卡住的工作者醒来后，工具返回、过租约栅栏之前先写动作账本 `complete`，账本可能被记成成功，而会话里接管方已答成 `outcome_unknown`；接管时只在会话里答、不写账本，`complete` 不带纪元（R17）。
13. `AgentTool` 转发子事件时保留 `state_delta`，Runner 直接写进调用方会话，绕过 `stateWriteKeys` 与 `RejectConflicts`（R15，应用用 `on_event` 插件绕开）。
14. `RejectConflicts` 只比较已写入调用方会话的值，并行兄弟委派能否被拦取决于时序（R15）。
15. 第二轮起 Runner 把用户输入直接交给上一轮最后发言的成员，团队的根与 `Team` 层生命周期钩子不再执行（R15）。
16. 挂起的委派审批记在那一轮起点的执行身份下，第二轮从成员开始时恢复被拒、决定作废，新调用又要再批（R16，应用用不支持转交的外壳 Agent 绕开）。
17. 关系的 `timeoutMs` 文档写“Per-attempt”，实际经 `timeout_override` 由调用方对整次委派计时，超时答 `outcome_unknown`，`retryThenFallback` 不接手（R16）。
18. adk-tool `mcp/mod.rs` 文档说 `Auto` 只在 `METHOD_NOT_FOUND` 时回退、探测没有超时，与 rmcp 3.10 的实际行为不符（R19）。
19. 要批准的调用先在会话里留一条“等待批准”的占位结果，与调用 ID 配对；批准后恢复执行时进程退出，`recover_unanswered_calls`（`InFlightCalls::observe` 把任何配对的回答都算已回答）看不到它，动作账本里的开始记录也不被查，恢复补 0 个调用（R20，应用靠对账产物绕开）。审查补充：同一模块 `history.rs` 第 386–392 行的 `held_tool_calls` 却把这种占位当成“仍在等待批准”，下一次运行会再次请求批准、批准后再执行一次；两处对同一占位的判断不一致。

**其他：** `index.md`、`setup.md`、`graph-orchestration.md` 的迁移范围改为第 0–31 章，`setup.md` 新增第 24–31 章的准备说明，总览页实践状态表更新 R11–R18；`course-conventions.md` 的 R11–R18 段落改写。沙盒里 VitePress 构建内存不足（Node OOM），站点构建要在 Mac 上跑；`check-doc-snippets.mjs` 只报“未跟踪文件”，需要先 `git add`。

### 阶段 6 · 第八、九、十部分（R19、R20、P01–P06）

P02 按 D-10 整章重写，和 P01 一起设计持久存储布局。

R19 同时完成 MCP 2026-07-28 迁移，更新 `technology-radar.md` 第 2 节。R20 接入 K01。

#### 6.6 计划（2026-11-29 制定）

**环境核实：** 沙盒没有 root，但可以 `apt-get download` + `dpkg -x` 解出 PostgreSQL 14 在用户目录运行（`initdb -A trust`、Unix 套接字 + 端口）；Mac 上是 18，上游 CI 测 17，文档写 13 以上。所以 P01 / P04 的验证器**不锁主版本**，只记录版本，按需要的特性（`gen_random_uuid` 等）检查下限。rmcp 在固定源码里已是 **3.10.0**（安全底线升级），R19 / R20 的旧锁定 `=3.9.0` 要改。

**逐章方案（详细调研见本次会话的两份调研记录，结论如下）：**

- **R19 MCP 外部工具（第 32 章）**：客户端换成 adk-tool `McpToolset`（feature `mcp`，Stable）；生命周期三种模式 `ClientLifecycleMode::{Initialize, Auto, Discover}`（2026-07-28 修订）、发现上限 `McpDiscoveryLimits` / `McpSchemaLimits`、过滤、`PrefixedToolset` 改名、`mcp_tool_effect` 按注解映射副作用、确认走统一受控路径（指纹含 `origin`）、`Runner::close` 回收子进程；服务端用 `adk_tool::mcp::server::McpServer`（feature `mcp-server`）或直接 rmcp `server`，故障夹具（脏 stdout、循环游标、超大 schema）用裸 rmcp。约 14 个场景，全部本机 stdio 子进程。顺带更新 `technology-radar.md` 第 1、2 节。
- **P05 固定工作流与目标控制（专题 5）**：主线 `SequentialAgent` / `LoopAgent`（执行者 + 检查者）+ 独立验收，`RunBudget`；对照 adk-harness（Beta，`default-features=false, features=["runner"]`）的 `GoalSpec` / `UntilCheckAgent`（真的跑一条命令）。应用保留：冻结的契约、进度度量、可修复 / 阻塞的区分、交接记录。约 12 个场景。
- **P03 模型协议与质量评估（专题 3）**：模型客户端换成 `OpenAIClient::compatible`（本机 HTTP 夹具），评分换成 adk-eval `Evaluator`（轨迹、精确匹配、rubric + 脚本评审、多次运行、`AbComparator` 的 Wilcoxon）。要写进正文的坑：默认相似度是 Jaccard、出错的用例会被 A/B 悄悄丢掉、小样本永远不显著、缺失的 usage 记成 0。约 12 个场景。
- **P06 Agent RSI（专题 6）**：候选策略变成规则 Agent，dev / val / test 三个 `.test.json`，`BaselineStore` + `check_regressions` 作发布门，`AbComparator` 作对照；策略搜索、父版本 / 评估器 / 权限检查、版本指针与回滚仍是应用代码；`PromptOptimizer` 只用一个评估集，正好演示过拟合。约 10 个场景。
- **P01 PostgreSQL 检查点（专题 1）**：adk-session `postgres`（会话、运行队列、动作账本、租约）与 adk-graph `PostgresCheckpointer`；多进程、`pg_ctl -m immediate` 重启、并发迁移、检查点冲突、`graph_version` 由应用检查；`cargo test -- --ignored` 跑 adk-core 的 conformance 宏。约 13 个场景，需要临时 PostgreSQL 集群。
- **P02 外部操作的可靠性（专题 2，按 D-10 整章重写）**：全部经 Runner + 规则模型，每个场景独立进程；`ToolEffect`、动作账本与 `recover_unanswered_calls` 交给框架，业务操作 ID、Outbox、对账、过期与回执仍是应用代码。和 P01 共用一份 `stores.rs`（`Backend::{Sqlite, Postgres}`，一个库一个连接池）；P01 在 Postgres 上重跑 P02 的几个崩溃窗口。约 14 个场景，附 29 个旧窗口的对应表。
- **P04 生产准入与演练（专题 4）**：`GovernanceControl`（冻结、跨进程镜像、过期即拒绝）、`AuditTrail` + adk-auth 签名审计（`AuditFailureMode::Block`）、`RunBudget` / `SpendLedger`、adk-telemetry（SQLite 轨迹，离线）、adk-server 的治理端点。更正：只绑 127.0.0.1 是 adk-cli 启动器的默认，不是 adk-server 的。按 D-15 保留 PostgreSQL 演练（迁移回滚、旧读者拒绝、备份恢复）作为第二部分。约 12 个场景。
- **R20 完整 Agent 集成（第 33 章）**：`Runner::builder()` 组装前面验证过的部件（运行队列、租约、DevToolset、技能、记忆、RAG + 引用护栏、清单、审查子 Agent、共享预算、策略与审批、插件、MCP、动作账本）；独立验收、终态提交、worktree 管理仍是应用代码。约 12 个场景，需要 git 与一个本机 MCP 子进程。放在最后，等其他章节的事实都定下来。

**共用设施：** 一个共用验证器 `scripts/verify-agent-capstone-adk.py`（同 6.5 的 `LESSONS` 表，`extra=` 挂多进程 / HTTP 夹具 / PostgreSQL 集群，`files=` 打包夹具脚本），一个配图脚本，一个 CI 工作流 `check-agent-capstone.yml`（P01 / P04 的 PostgreSQL 场景在 CI 里用 `postgres:17` 服务容器，见 D-16）。

**顺序：** R19 → P05 → P03 → P06 → P01 → P02 → P04 → R20。

**风险：** adk-server、mcp-server、signed-audit（aws-lc）、telemetry 会让冷编译变慢；同一进程只能初始化一次 telemetry 订阅者；暂停的 Tokio 时钟下 sqlx 连接池会超时（R13），涉及 SQL 存储的场景用 `ManualClock`；`BaselineStore` 的时间戳、adk-eval 的 HashMap 顺序要在证据里规整；PostgreSQL 的表名固定、不带 schema，每个场景用独立数据库。

#### 6.7 阶段 6 的执行记录（2026-11-29 ~ 30）

R19、P05、P03、P06、P01、P02、P04、R20 全部迁移上线（按 6.6 的顺序），共用验证器 `scripts/verify-agent-capstone-adk.py`（最后一次修改后八章 `verify-agent-experiments.py --lesson` 全部重跑 PASS）、配图脚本 `scripts/learn-agent-rust-capstone-adk-figures.py`（每章一张数据图，P06 另有一张概念图）、CI `check-agent-capstone.yml`。旧验证器 `verify-agent-mcp.py`、`verify-agent-goals.py`、`verify-agent-evaluation.py`、`verify-agent-rsi.py`、`verify-agent-checkpoints.py`、`verify-agent-effects.py`、`verify-agent-effects-adk.py`、`verify-agent-production.py`、`verify-agent-integration.py` 与对应的配图脚本、CI 工作流删除；课程审查的 review 图与覆盖检查拆到 `check-agent-course-review.yml`（`--lesson review`）。

| 章节 | 旧场景 → 新场景 | 测试 |
| --- | --- | --- |
| R19 MCP 外部工具 | 25 → 17 | 4（含 1 个起子进程的集成测试） |
| P05 固定工作流与目标控制 | 22 → 12 | 4 |
| P03 模型协议与质量评估 | 27 + 24 次任务 → 33 | 4 |
| P06 Agent RSI | 7 类 × 9 次 → 10 | 4 |
| P01 PostgreSQL 检查点 | 25 → 11（+ 37 项上游一致性测试） | 3 |
| P02 外部操作的可靠性 | 29 + 6 → 15（按 D-10 整章重写） | 3 |
| P04 生产准入与演练 | 24 → 9（按 D-15 保留 PG 演练） | 3 |
| R20 完整 Agent 集成 | 18 → 10 | 3 |

**与 6.6 计划的偏离：** P03 用 `DeepSeekClient`（旧版真实端点就是 DeepSeek，且只依赖 reqwest），不用 `OpenAIClient::compatible`；P01 / P04 由程序自己建临时集群，CI 改用 runner 预装的 PostgreSQL（D-16 的执行时调整）；P02 的 `stores.rs` 与 P01 同形而不是同一份双后端文件；R20 没有接入 K01 的 RAG、技能、记忆、清单与插件。

**跨课程影响：** TinyLLM 第 44 章的 Python 移植依赖旧版 P03 的 `lab.py` 与 `cases.json`，两者冻结到 `scripts/data/tinyllm/p03-v1/`，`verify-tinyllm-agent-port.py` 改读那里，第 44 章正文改指 git 标签 `learn-agent-rust-v1`。

**其他：** `index.md`、`setup.md`、`graph-orchestration.md`、`architecture.md`、`tools-and-graph.md`、`knowledge-and-capabilities.md` 的迁移状态改为“全书已迁移”，`setup.md` 第 5 节改成旧版两库的简短说明；总览页实践状态表补齐 R19、R20、P01–P06；统一代码库的 `run.py` 在没有 `P01_PG_BIN` / `P04_PG_BIN` 时取 PATH 里 postgres 的目录，README 去掉 lab.py 与 PostgreSQL 18 的说法。新增上游问题 #18、#19。沙盒 /sessions 只有约 10 GB，阶段中写满过两次，每章验证后要删 `~/.cache/lar/learn-agent-*-target`。

**审查（2026-11-30 补跑）：** P03、P06、P01、P02、P04、R20 六章的审查子代理起初遇 API 限流（429），限流解除后补跑，按发现逐章修正后重跑验证器、配图、源码参考与审计，八章（连同因验证器改动而重审的 R19、P05）`verify-agent-experiments.py` 全部 PASS，全书代码库重新打包并 `--check` 通过（887 个文件），P02 的下载包离线检查通过。主要修正：P03 精确匹配不分大小写、`usage=unknown`、墙钟只在调用前检查、可重试错误集合、α=0.05 的说明，字段评审要求非空轮次；P06 预算只按已评估的候选扣、PromptOptimizer 的停止条件，替身优化器出错不再 panic；P01 动作账本一列（工具前退出没有账本行、工具中退出只有“已开始”）、SQLite 认领用 `BEGIN IMMEDIATE` 排队、immediate stop 不考验 fsync、`strict_resume` 的真实含义，栅栏超时直接失败、等待暂停加期限；P02 `before_send` 改成一条带条件的 `UPDATE`，没发出去时工具返回“拒绝”类错误（返回 `Ok` 会被账本记成成功），最后的检查用场景里最大的时刻，键保留期从服务第一次处理算起，重发是主控的决定；P04 冻结要 `attach_audit` 才记审计、删掉最新检查点及其记录要靠外部锚点才能发现、每个回合结束都签检查点、`failed_exit=0` 的含义、回退结论改成有条件；R20 只读重试来自父 Agent 的 `tool_timeout` 与 `default_retry_budget`（`McpToolset` 只映射注解）、终态注入用的是对不上的纪元（+1）、审查者第 2 次模型调用是整次运行的第 4 次、批准占位下次运行再批准会再执行一次，旧场景对应表补齐。

### 阶段 7 · 第十一部分新章（X01–X06）

建议顺序：X01 → X02 → X04 → X03 → X05 → X06。Beta 章节动笔前重新查看对应 crate 的稳定度和迁移说明。

#### 7.1 计划（2026-11-30 制定）

**已定：** D-5（第 34–39 章，排在专题 6 之后，X06 收官）、D-6（现在基于 RC 写，Stable 章先行）。新增 `lessons.json` 部分 `frontier`（“第十一部分 · 受控的外部行动与常驻运行”），第十部分的 `transition` 改为引向第十一部分。

**共用设施：** 照阶段 6 的做法新建 `scripts/verify-agent-frontier-adk.py`（`LESSONS` 表、`extra=`、`files=`，机制与 `verify-agent-capstone-adk.py` 相同）、`scripts/learn-agent-rust-frontier-adk-figures.py`（`generate-learn-agent-rust-figures.py` 加 `FRONTIER_ADK` 元组）、CI `check-agent-frontier.yml`。每章仍走：调研与探针 → 工程 → 验证器 → 正文 → 配图 → 源码对照 → 登记 → 审查子代理 → 审计。这些是新章，没有旧版场景映射表，改为“本章验证了什么、没验证什么”。

**调研方式：** 原计划三个调研子代理并行，2026-11-30 遇 API 限流（429，约 2.5 小时）全部中断，改为每章动笔前自己读源码并在 `/tmp` 做探针（`/tmp` 与 `/sessions` 是两块盘；探针工程拷 ADK 工作区的 `Cargo.lock` 可免去长时间的索引解析）。

**逐章方案：**

- **X01 沙盒与代码执行（第 34 章，`sandboxed-execution`，Stable）**：adk-sandbox（`process` + `sandbox-native` + `wasm`）。探针实测（Linux / bubblewrap）：`ProcessBackend` 清空环境（只剩 sh 的默认 PATH 与 PWD）、超时杀整个进程组（后台子进程留下的文件不出现）、输出在读取时截到 1 MB 并加标记；**不**限制文件与网络（能读实验目录里的“密钥”、能连回环端口）。加 bubblewrap：网络 `Denied` 时连不上回环端口、写策略外路径得到只读文件系统；Linux 上策略要允许 `/` 只读（merged-/usr，只允许 `/usr` 时 `execvp sh` 失败），这时 `/run`、`/tmp`、`/var/tmp`、`/dev/shm` 被空 tmpfs 盖住，**但只在网络 Denied 时**：同一策略改成 `allow_network()` 后 `/tmp` 下的密钥又能读到。macOS Seatbelt 的读规则不同（家目录、`/tmp`、`$TMPDIR` 默认不可读，与网络无关），策略要按平台写，结果表以 Linux 为准、正文注明 macOS 差异（沙盒里未实测）。`WasmBackend`：WAT 直接执行、epoch 超时、`memory.grow` 超限返回 -1（模块自己决定是否 trap）、初始内存过大得到 `MemoryExceeded`，没有 WASI 文件与网络。`SandboxTool`：名为 `sandbox_exec`、默认效果 NonIdempotent、需要 `code:execute` scope（只有 adk-auth 的 ScopeGuard 才检查）；执行失败与超时都以 `Ok({"status": ...})` 返回（账本记成功，与 P02 的教训对照）；冻结时拒绝并中途结束执行、超时被裁到运行预算剩余的墙钟时间；工具不能传 env 与内存上限。场景草案：plain-process、timeout-kills-group、output-cap、enforced-network、enforced-files、open-network-exposes-tmp、wasm-limits、freeze-mid-exec、budget-cut、approval、timeout-is-ok。CI 的 Ubuntu 24.04 限制非特权 user namespace，工作流要先 `sysctl kernel.apparmor_restrict_unprivileged_userns=0`。验证器只在 Linux 上生成证据。
- **X02 浏览器操作（第 35 章，Stable）**：adk-browser（WebDriver）。动笔前调研：有没有可注入的假驱动；沙盒与 CI 没有 chromedriver，离线部分可能只能用进程内的假 WebDriver HTTP 服务（要在正文说明它测的是什么）。
- **X04 Agent 间协议（第 37 章，Stable / Beta）**：adk-server A2A v1 为主（回环地址上两个进程互调、Agent Card、任务状态、取消、远端错误与超时、身份与预算不跨边界），adk-acp（Beta）为对照。
- **X03 Computer Use（第 36 章，Beta）**：adk-computer-use 进程内 `ComputerUseRuntime` + 参考图 + 自写假桌面执行器（4.2 节的教学要点）。
- **X05 常驻 Agent（第 38 章，Beta）**：adk-kernel 全内存、`InMemoryQueueSource`、`ManualClock`、本地 HMAC webhook、`Runner::steer`、`GovernanceControl`；与 R13 / R14 / P04 不重复。
- **X06 编码 Agent Harness（第 39 章，Beta，全书收官）**：`HarnessAgent` + `ScriptedLlm`：模式、常设批准、沙盒 bash（接 X01）、AGENTS.md 信任、plan graph、持久目标、`/rewind`；与 D04 / K02 / P05 / R18 已用部分不重复。

**风险：** wasmtime 与浏览器、A2A（axum）依赖让冷编译变慢、目标目录变大（X01 探针 target 1.3 GB）；`/sessions` 只剩约 5 GB，每章验证后删目标目录；平台差异章节（X01）只能以 Linux 证据为准。

#### 7.2 阶段 7 的执行记录（2026-11-30 起）

**X01 上线（第 34 章 `sandboxed-execution`）：** 13 个场景 × 2 次一致、3 项测试；新建共用验证器 `verify-agent-frontier-adk.py`（`x01_extra` 要求 Linux）、配图脚本 `learn-agent-rust-frontier-adk-figures.py`（`--lesson frontier`）、CI `check-agent-frontier.yml`（先装 bubblewrap、放开 AppArmor 的 userns 限制）；`lessons.json` 新增部分 `frontier`，X01 为第 34 章，专题 6 的“下一章”指向它；总览页状态表、setup 的准备表与常见问题补 bwrap。审查子代理（限流解除后）找出 13 处，已按实测修正：`/dev/null` 打不开的原因是 bwrap 普通挂载带 `nodev`（不是 user namespace）、网络命名空间里有自己的 `lo`、Seatbelt 的 Denied 网络靠 `(deny default)` 而非 `deny network*`、账本与 `already_succeeded` 的说法加限定（本章没配账本）、WASI 无预开目录与 `memory.grow` 返回 -1 改标“读源码”；并按它的推断补做实验：急停丢掉调用时只杀直接子进程，`ProcessBackend` 下后台子进程留下了文件，bubblewrap 下没有（`freeze-mid-exec` 改成两种后端对照）。新增 `setsid-escape`：`setsid` 逃得出进程组、逃不出 PID 命名空间。下载包离线检查通过；全书 41 章打包 `--check` 通过（911 个文件）。沙盒里 `npm run docs:build` 在未跟踪文件检查处停下（需先 `git add`），直接 `vitepress build` 内存不足，要在 Mac 上跑。

**上游问题（续 6.6 节编号）：**
20. adk-sandbox 的 bubblewrap 强制器只用 `--ro-bind` / `--bind`，不挂 `--dev`：沙盒里 `/dev/null`、`/dev/urandom` 等设备节点打不开（挂载带 `nodev`），模型常写的 `>/dev/null` 直接失败（X01 `dev-null`）。
21. `SandboxTool` 在急停时丢掉执行的 future，只触发 `kill_on_drop` 杀直接子进程；整组杀只在超时与正常结束两条路径（`child_io.rs`），后台子进程在冻结后存活（X01 `freeze-mid-exec`）。
22. `LinuxEnforcer::probe` 失败时提示检查 `kernel.unprivileged_userns_clone`，Ubuntu 24.04 的实际原因是 `kernel.apparmor_restrict_unprivileged_userns`（文档问题）。

**X02–X06 上线（2026-11-30 ~ 12-01）：** 第 35–39 章依次上线，每章一轮审查子代理并按源码修正，审计逐章 PASS；第十一部分全部完成，全书 46 章打包 `--check` 通过（1021 个文件）。要点：X02 的浏览器是讲 W3C WebDriver 的替身（thirtyfour 的元素键是 `element-6066-11e4-a52e-…`），网址来源限制要排除浏览器工具集所有工具的结果，点击不经过来源检查与落点检查；X03 参考图对着假桌面，执行后才发现的回执不符撤不回，`ComputerUseRuntime` 没有释放租约的方法；X04 的 0.3 版 `RemoteA2aAgent` 只发本轮第一段文字、把传输错误当成普通事件交出，经 `AgentTool` 成了状态为成功的 `No response from agent`，远端 `Failed` 的消息被当成回答文字；X05 的内核工作者按真实时间轮询（2 s / 5 s），在线跳过的整点只把最近一个交给策略，Skip 有 60 秒宽限；X06 的说明文件在构建时读入，信任绑定内容摘要。CI：commit `4ed6167` 在 X03 / X04 审计与 X04 产物更新之前提交，导致 `package --check` 与 frontier `--check` 失败，现已重新生成；`check-agent-experiment-download.py` 的 R20 `--keep` 检查改为核对保留的工程与运行目录。

**上游问题（续）：**
23. adk-server 0.3 `RemoteA2aAgent` 不区分任务的 `Completed` 与 `Failed`，把失败消息当成回答文字；错误原文不经脱敏传给调用方（X04）。
24. `RemoteA2aAgent` 把传输错误交成 `Ok(事件)`，`AgentTool` 的失败模式不触发，只剩 `No response from agent`（X04）。
25. adk-computer-use 的 `ComputerUseRuntime` 没有释放控制租约的方法，执行前失败的路径留下占用中的单写者租约（X03）。

### 阶段 8 · 切换到 3.0.0 正式版

去掉全部 `[patch.crates-io]`，改 crates.io `=3.0.0`；全书运行 `verify-agent-experiments.py` 与 `check-agent-experiment-download.py`；技术跟踪页记录 RC → 正式版差异。若 3.0.0 发布时阶段 2–7 尚未完成，也立即切换，后续章节直接基于正式版。

### 阶段 9 · 收尾

全站搜索并清除 `graph-flow`、`langchain-rust`、`FanOutTask`、`AgentExecutor` 等旧字样（历史对照段落除外）；更新 `course-review.md`、`learning-path.md`、`experiments.md`、`technology-radar.md`、AGENTS.md 中的课程描述；重新打包全书实验代码库。

#### 9.1 阶段 9 的执行记录（2026-12-01）

**完成。** 课程描述统一为“十一部分、46 个学习节点（第 0–39 章与专题 1–6）、实验标识到 X01–X06、基于 ADK-Rust 3.0 RC 固定提交”：

- `index.md`：节点数、信息框标题、主线说明、第十一部分学习要点、实验标识列表、阶段表新增“受控的外部行动与常驻运行 · 第 34–39 章”。
- `learning-path.md`：说明与当前状态改为 46 个节点、十一个阶段；设计模式一行去掉 graph-flow；新增第 34–39 章一行。
- `setup.md`：说明、信息框与学习目标改为取 ADK-Rust 源码；OpenSSL 一段改为“各章依赖走 rustls，`libssl-dev` 只在旧版或自有工程用得到”；自检段落不再说“两库集成”。
- `graph-orchestration.md`：“全书第 0–39 章与专题 1–6 都基于它”。站点首页 `docs/index.md` 的 Learn Agent 简介重写。AGENTS.md 第 5 行改为“已基于 ADK-Rust 3.0”。
- `technology-radar.md`：“两库接线”一行换成“框架基线”；MCP 一行写明 R19/R20 都用 `McpToolset`；新增第 5 节“第十一部分：行动范围扩大以后验证到了哪一层”（逐章：验证了 / 只读源码 / 没验证），维护一节顺延为第 6 节。
- `course-review.md`：抬头改为 46 个节点、2026-12-01 更新；说明全书已在固定提交上重跑并有审计（`course-audit.json` 46/46）；第 1 节表格 MCP 一行写明迁移结果，新增两行（框架迁移、第十一部分的证据层）；第 5 节“下一轮最值得补的证据”改为 MCP 新规范其余部分、第十一部分真实环境、3.0.0 正式版复验。生成的覆盖区块未手改。
- `scripts/review-learn-agent-rust.py`：规划中设计模式章的必需小节 `## graph-flow 实现方向` 改为 `## ADK-Rust 实现方向`（目前没有规划中的章，只影响以后新增）。

**保留的旧字样（历史对照，按计划不删）：** 各章“与旧版场景的对应”表、`architecture.md` 末尾“旧版的两库分工”、`setup.md` 第 5 节、`index.md` / `graph-orchestration.md` / `setup.md` 开头一句迁移说明、`technology-radar.md` 的 v1 标签、代码库 README 与打包脚本里指向 `learn-agent-rust-v1` 的说明、`sync-learn-agent-rust-course.py` 的 `stack` 注释、`verify-learn-agent-rust-r02.py` 的注释。`experiments.md` 由打包脚本生成，已是 46 个实验单元，无需手改。

**检查：** `sync-learn-agent-rust-course.py --check`、`review-learn-agent-rust.py --check`、`learn-agent-rust-adk-refs.py --check`（46 章 0 问题）、`check-learn-agent-rust-snippets.py`（46 章 0 问题）、`generate-learn-agent-rust-figures.py --lesson review`（无变化）、`package-agent-experiments.py --check`（1021 个文件）全部通过。站点构建（`npm run docs:build`）没有在沙盒里跑，留到 Mac 上验证。

## 7. 风险与对策

| 风险 | 对策 |
| --- | --- |
| RC 期间 API 继续变化 | 全书锁同一提交；每次换基线前读 `changelog.d/` 与迁移指南，记入第 11 节 |
| Beta crate 在 3.x 小版本破坏 | Beta 章节最后写；正文标层级；升级时只重跑相关章 |
| 框架拥有循环，机制被藏起来 | 事件轨迹片段 + `requests()` 断言 + 源码引用；每章“框架没做什么”一节 |
| 默认开启的自动压缩、5 分钟审批超时等破坏确定性 | DoD 中强制显式配置；验证器连跑 3 次比对 |
| 工作区大（3.0 共 51 个可发布 crate），编译慢、zip 大 | 最小 feature；阶段 0 测量并定阈值；zip 不含 target 与第三方源码（与现状一致） |
| 本协作环境的沙盒单次命令约 180 秒、访问 GitHub 不稳定 | Claude 负责写代码、脚本、正文与检查；首次编译、生成证据、PostgreSQL 实验在你的 Mac 上运行，结果回填 |
| K01 离线 embedding 不可行 | 保留自实现 BM25 作为离线主线，adk-rag 作 live 对照 |
| 上游项目由单一组织主导 | 技术跟踪页定期记录维护状态；源码引用固定提交，日后即使上游变化书也能自洽 |

## 8. 协作分工

| 工作 | 负责 |
| --- | --- |
| 方案、正文、Rust 工程、验证器与生成脚本 | Claude（在本仓库内编写） |
| 首次 `cargo fetch` / 编译、运行验证器、PostgreSQL 与 live 实验 | lewislau（本机 macOS），把输出与报错贴回 |
| 取舍拍板（第 10 节“待决”条目） | lewislau |
| 每个阶段结束后的复核 | Claude 起草检查清单，双方确认后更新本文件 |

## 9. 进度状态

状态取值：`—` 未开始 · `进行中` · `完成` · `不适用`。

| ID | 场景映射 | 工程 | 验证器 / 证据 | 正文 | 配图 | 登记与检查 |
| --- | --- | --- | --- | --- | --- | --- |
| 阶段 0 基建 | 不适用 | 完成 | 完成（公共模块） | 不适用 | 不适用 | 完成（标签、Mac 取源码已验证）；CI 在阶段 2 补上（见 6.2 节） |
| R00 | 完成（3 种模式保留） | 完成 | 完成（3 模式 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`） |
| R01 | 完成（13 → 14，新增 `loop-limit`） | 完成 | 完成（14 场景 × 2 次一致、7 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`） |
| R02 | 完成（9 → 14） | 完成 | 完成（14 场景、9 测试、3 次重复） | 完成（已审查并修正） | 完成（3 张） | 完成（`adk3`、代码库、导读说明） |
| R03 | 完成（10 场景，口径变化见正文对应表） | 完成 | 完成（10 场景 × 2 次一致、6 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`） |
| R04 | 完成（14 → 15，见正文对应表） | 完成 | 完成（15 场景 × 2 次一致、7 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`） |
| G01 | 完成（`direct` 删除，新增 `runaway` 超步上限；探针 11 项） | 完成 | 完成（4 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| G02 | 完成（6 个多进程流程，见正文对应表） | 完成（SQLite 检查点） | 完成（6 流程 × 2 次一致、3 测试） | 完成（已审查并修正；第 6 章改名“图暂停、检查点与恢复”） | 完成 | 完成（`adk3`、CI） |
| G03 | 完成（5 场景，失败场景新增“恢复只重跑失败节点”） | 完成 | 完成（5 场景 × 2 次一致、5 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| R05 | 完成（20 → 24：新增 template-only、next-run、same-batch-naive / same-batch；invalid-json 改为 wrong-type） | 完成（会话状态 + before_model 回调 + PlanLlm） | 完成（24 场景 × 2 次一致、8 测试） | 完成（已审查并修正） | 完成（3 张） | 完成（`adk3`、CI） |
| R06 | 完成（16 → 15：child-tool-budget、gate-closed 删除；新增 transfer；见正文对应表） | 完成（AgentTool + Delegate 契约 + transfer，单文件 rustc 改为 Cargo 工程） | 完成（15 场景 × 2 次一致、7 测试，结果表写回正文） | 完成（已审查并修正） | 完成（3 张，取消生命周期图换成交接对照图） | 完成（`adk3`、CI） |
| R07 | 完成（12 → 15：stale/budget/oversize/missing/version-two 改为 changed 快照、truncated、broken-skill；新增 two-skills、resource×3、auto-inject） | 完成（adk-skill SkillToolset + ToolRegistry + SkillInjector 对照） | 完成（15 场景 × 2 次一致、8 测试，结果表写回正文） | 完成（已审查并修正） | 完成（3 张） | 完成（`adk3`、CI） |
| K01 | 完成（11 → 16：新增 zero-score、swap-embedder、collision、agent-cited / agent-uncited） | 完成（adk-rag，自写切块器与词袋 embedder） | 完成（16 场景 × 2 次一致、9 测试） | 完成（已审查并修正） | 完成（2 张） | 完成（`adk3`、CI） |
| K02 | 完成（新章，10 场景：allowlisted、needs-approval、denied、read-only、screening、secret-query、domain-filter、provider-error、empty、invented-citation） | 完成（adk-harness 受管 web_search + 离线 `FakeSearch` + 规则审批人；`live` 子命令可接 SearXNG / DeepSeek） | 完成（10 场景 × 2 次一致、6 测试，结果表写回正文） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI、全书章号顺延） |
| R08 | 完成（17 → 10：归档、占位、硬预算类场景删除；新增 intra、omit-unchecked、not-smaller） | 完成（运行间/运行内压缩 + FactSummarizer + history_max_events） | 完成（10 场景 × 2 次一致、5 测试，结果表写回正文） | 完成（已审查并修正） | 完成（3 张，消息分组图删除） | 完成（`adk3`、CI） |
| R09 | 完成（22 → 14：修订号、锁、保存失败、重放校验类删除；新增 naive-load、preload、erase） | 完成（SqliteMemoryService + 应用工具 + LoadMemoryTool / PreloadMemoryTool，每步独立子进程） | 完成（14 场景 × 2 次一致、6 测试，README 命令复跑，结果表写回正文） | 完成（已审查并修正） | 完成（3 张，旧的修订历史与存储边界图删除） | 完成（`adk3`、CI、归档改名 memory.zip） |
| R10 | 完成（14 → 13：来源格式、历史配对类删除；新增 skill-switch、skill-in-system、state-midrun、braces、agents-as-skill） | 完成（LlmAgent 组装 + 技能 pin + 预算回调 + 策略） | 完成（13 场景 × 2 次一致、6 测试，结果表写回正文） | 完成（已审查并修正） | 完成（3 张，两轮输入图换成前缀稳定图） | 完成（`adk3`、CI） |
| D01 | 完成（6 → 9：新增 workflow-new-member、workflow-missing、workflow-silent 等） | 完成 | 完成（9 场景 × 2 次一致、4 测试，共用 `verify-agent-patterns-adk.py`） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D02 | 完成（10 场景：三种路由、substring 陷阱、schema 重试、过期） | 完成 | 完成（10 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D03 | 完成（7 场景，新增 key-collision） | 完成（暂停时钟） | 完成（7 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D04 | 完成（7 场景，含计划模式 3 个） | 完成（LoopAgent + adk-harness） | 完成（7 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D05 | 完成（7 → 10，见正文对应表） | 完成（TeamSpec / CompiledTeam） | 完成（10 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D06 | 完成（7 → 8，含 3 个 adk-retry-reflect 场景） | 完成 | 完成（8 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D07 | 完成（7 → 8，另有独立进程记录） | 完成（SQLite 会话 + 审批记录） | 完成（8 场景 × 2 次一致、4 测试、多进程记录） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| D08 | 完成（9 → 7，另有 live fixture 与对照自检） | 完成（含 `live_fixture.py`、`model_compare.py`） | 完成（7 场景 × 2 次一致、4 测试、live fixture、36 项对照自检） | 完成（已审查并修正） | 完成 | 完成（`adk3`、CI） |
| R11 | 完成（21 → 14：应用自写的重试器、熔断器删除；新增 model-fallback、refusal、empty-answer） | 完成（LlmAgent 重试预算 + 超时 + 熔断 + FallbackLlm，暂停时钟） | 完成（14 场景 × 2 次一致、4 测试，共用 `verify-agent-longrun-adk.py`） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI `check-agent-longrun.yml`） |
| R12 | 完成（26 → 14：任务板只留依赖；新增 duplicate-submit、recovery-exhausted） | 完成（JSON 任务板 + SqliteRunStore，ManualClock） | 完成（14 场景 × 2 次一致、4 测试、10 个独立进程的 disk 记录） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R13 | 完成（14 → 10：新增 crash-resume、model-retry） | 完成（DurableWorker + InMemoryRunStore + 动作账本，暂停时钟） | 完成（10 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R14 | 完成（27 → 14：游标、事务、存储损坏类删除；新增 missed-catch-up、re-register、paused、overlap、one-shot、lost-race） | 完成（SqliteScheduleStore + DurableScheduler + SqliteRunStore，ManualClock） | 完成（14 场景 × 2 次一致、4 测试、5 个独立进程的 disk 记录） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R15 | 完成（22 → 9：邮箱、回执、消息校验移到 R16；常驻队友改为按边投影上下文；新增写回、冲突、钩子、黑板场景） | 完成（TeamSpec + BlackboardSpec + TeamLifecycleHook + 应用插件） | 完成（9 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R16 | 完成（28 → 14：关闭握手、消息格式类删除；新增委派边的审批、重试与备用、超时、熔断） | 完成（TeamSpec 关系策略 + InMemoryApprovalStore + 外壳 Agent；应用协议四个工具） | 完成（14 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R17 | 完成（25 → 8：自写队列、输入校验、存储损坏类删除；新增 kill-takeover、stall-fenced、三个 LeaseStore 场景） | 完成（多个 DurableWorker 子进程共用 SQLite 运行队列/会话/账本，真实时钟 2 秒租约；SqliteLeaseStore + 写入端纪元检查） | 完成（8 场景 × 2 次一致、5 测试含 1 个起子进程的集成测试、6 个独立进程的 disk 记录） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| R18 | 完成（19 → 12：写入线程、重复绑定类删除；新增越界、符号链接、只读、过期编辑、过期续租） | 完成（应用 worktree 管理器 + 真实 git；DevToolset Beta；LeaseStore + ToolPolicy） | 完成（12 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI，原来没有工作流） |
| R19 | 完成（25 → 17：自写适配器类删除；新增三种握手与回退、注解与自称只读的写、关闭回收） | 完成（McpToolset + rmcp 3.10 服务端，本程序自己当 stdio 服务器） | 完成（17 场景 × 2 次一致、4 测试含 1 个起子进程的集成测试；共用 `verify-agent-capstone-adk.py`） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI `check-agent-capstone.yml`；技术跟踪页第 1、2 节更新） |
| R20 | 完成（18 → 10：上下文预算、来源校验、调用 ID、模型错误、取消类删除，指向前章；新增篡改的外部数据、批准后中途退出） | 完成（Runner 组装 SqliteRunStore、McpToolset、审查 AgentTool、RunBudget、ToolPolicy + 审批、SQLite 会话与账本；应用管 worktree、验收、终态） | 完成（10 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张，旧 3 张删除；上游参考图保留） | 完成（`adk3`、CI 并入 `check-agent-capstone.yml`） |
| P01 | 完成（25 → 11 + 37 项上游一致性测试：自写快照、保存身份、格式校验类删除；新增并发建表、工具前退出、一轮中途停库、三工作者认领） | 完成（五个 ADK PostgreSQL 存储共用一个池；程序自建临时集群，每步一个子进程） | 完成（11 场景 × 2 次一致、3 单元测试、37 项一致性测试对着临时集群） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI 并入 `check-agent-capstone.yml`，`P01_PG_BIN` 取 runner 预装版本） |
| P02 | 完成（按 D-10 整章重写：29 + 6 → 15；本地事务中间切开、租户、查询故障、时钟回退类删除） | 完成（一个工程：Runner + 非幂等工具 + SQLite 会话 / 账本；应用 Outbox；SQLite 工单服务；每步一个子进程） | 完成（15 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张，旧 4 张删除） | 完成（`adk3`、CI 并入 `check-agent-capstone.yml`；`adk/` 子工程与两个旧验证器删除） |
| P03 | 完成（27 + 24 → 33：重定向、Content-Type、缺 ID、并行、重复 ID、时延类删除；新增重试与总期限、应用检查层、成本上限、相似度、A/B、用量记 0） | 完成（DeepSeekClient 非流式 + 同进程 Rust 夹具；adk-eval Evaluator / AbComparator / CostTracker） | 完成（33 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI `check-agent-capstone.yml`；TinyLLM 第 44 章改指旧版，旧 `lab.py` / `cases.json` 冻结到 `scripts/data/tinyllm/p03-v1/`） |
| P04 | 完成（24 → 9：授权与审批、容量准入、租约 fencing 指向第 3 / 22 / 25 / 30 章；新增急停三场景、审计 Block / 签名篡改检测；按 D-15 保留 PG 演练） | 完成（GovernanceControl 镜像 + PostgresGovernanceStateStore；AuditTrail + adk-auth 签名日志；两个临时集群） | 完成（9 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张，旧 3 张删除） | 完成（`adk3`、CI 并入 `check-agent-capstone.yml`） |
| P05 | 完成（22 → 12：工具、模型失败与取消类删除，指向第 24、26 章；新增 continue-budget 与三个目标引擎对照） | 完成（外层应用步骤 + LoopAgent（执行者 + 验收者）+ RunBudget；对照 adk-harness Beta 的 UntilCheckAgent） | 完成（12 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI `check-agent-capstone.yml`） |
| P06 | 完成（7 类 × 9 次 → 10：顺序种子删除；新增逐题回归、PromptOptimizer 过拟合、显著性当发布门） | 完成（CustomAgent 候选 + adk-eval Evaluator / BaselineStore / PromptOptimizer / AbComparator；晋升门、修订文件、CURRENT 指针为应用代码） | 完成（10 场景 × 2 次一致、4 测试） | 完成（已审查并修正） | 完成（2 张：概念图迁入新脚本、1 张数据图） | 完成（`adk3`、CI 并入 `check-agent-capstone.yml`；课程审查 CI 拆为 `check-agent-course-review.yml`，review 图改用 `--lesson review`） |
| X01 | 不适用（新章，13 场景：进程后端、进程组与 `setsid`、输出上限、bubblewrap 网络 / 文件 / `/dev/null` / 网络模式、文字审查、WebAssembly、急停、预算） | 完成（`SandboxTool` + `ProcessBackend` / bubblewrap / `WasmBackend`，`/tmp` 实验目录 + 回环服务） | 完成（13 场景 × 2 次一致、3 测试，只在 Linux 生成证据；共用 `verify-agent-frontier-adk.py`） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI `check-agent-frontier.yml`、部分 `frontier`） |
| X02 | 不适用（新章，13 场景：读页、协议 / 私有地址 / 解析不到、隐藏原因、跳转落点、网页注入、网址来源限制两档、应用直调、档位、输入审批、会话重建） | 完成（BrowserToolset + 自写 WebDriver 替身 `src/webdriver.rs`） | 完成（13 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| X03 | 不适用（新章，12 场景：三种结局、拒绝、批准中断 / 恢复 / 摘要不符 / 换预览 / 过期、租约与回执不符、缺权限） | 完成（参考图 + 自写假桌面 `ComputerUseRuntime`，无模型） | 完成（12 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| X04 | 不适用（新章，11 场景：名片、委派、上下文隔离与泄露、预算边界、远端失败、服务不在、主机名检查、名片端点、ACP 默认拒绝与放行） | 完成（adk-server A2A 0.3 子进程 + RemoteA2aAgent；adk-acp AcpServer / AcpAgentTool） | 完成（11 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| X05 | 不适用（新章，9 场景：睡眠与唤醒、重复投递、不匹配、kill、resume、冻结、Skip / FireOnce、插话） | 完成（内存 adk-kernel + ManualClock + WakeRouter::submit） | 完成（9 场景 × 2 次一致、3 测试，只录 5 条轨迹） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI） |
| X06 | 不适用（新章，8 场景：三种模式、受保护路径、常设规则、拒绝附理由、过期编辑、工作区信任） | 完成（HarnessAgent + 临时工作区 + 规则批准者） | 完成（8 场景 × 2 次一致、3 测试） | 完成（已审查并修正） | 完成（1 张） | 完成（`adk3`、CI；全书收官，`next: false`） |
| 导读与总览页 | 不适用 | 不适用 | 不适用 | 完成（阶段 9：`index`、`architecture`、`setup`、`graph-orchestration`、`learning-path`、`course-review`、`technology-radar`、站点首页与 AGENTS.md 的课程描述统一为 46 个节点；旧字样只留在历史对照段落，见 9.1 节） | 不适用 | 完成（总览页实践状态表 46 章） |
| 切换 3.0.0 正式版 | 不适用 | — | — | — | 不适用 | — |

## 10. 决策记录

### 已定

- **D-0（2026-11-27）全书迁移到 ADK-Rust 3.0，移除 graph-flow 与 langchain-rust。** 理由：langchain-rust 用户与生态偏弱（crates.io 近 90 天下载约 1.25 万，adk-rust 主 crate 约 2.45 万，另有 60 余个子 crate）；graph-flow 单人维护、约 1.3k 行；adk 3.0 新增的受控工具路径、持久运行、跨重启审批、action ledger、预算、harness、kernel 与本书后半部分主题高度重合。目标版本直接选 3.0（RC 期间锁提交，发布后切正式版），不先写 2.3 再升级。
- **D-1（2026-11-27）计划文件放在仓库根目录 `agent.md`。** 根目录不在 VitePress `srcDir` 内，不会发布；与 `AGENTS.md`（仓库协作约束）分开维护。

- **D-2（2026-11-27）全书纯 adk，不保留手写循环对照。** R00 / R01 也直接从 `LlmAgent` + `ScriptedLlm` 讲起。由此带来的要求：第 1 章必须用事件流轨迹和 `ScriptedLlm::requests()` 把“请求 → 工具调用 → 结果回传 → 再请求”的每一步完整展示出来，并配源码引用说明 Runner 在哪里执行这几步，替代原来手写循环承担的教学作用。
- **D-4（2026-11-27）旧版归档：git 标签 `learn-agent-rust-v1` + `experiments.md` 留归档说明。** 标签由 lewislau 在迁移改动提交前打在当前 HEAD；旧版不再维护。
- **D-9（2026-11-27）逐章合并上线。** 迁完一章上线一章，站点在迁移期间新旧混排。由此 `lessons.json` 的 `stack` 字段（阶段 0 第 6 步）成为必需：课程地图、总览目录与各章顶部必须显示该章基于 v1 还是 ADK-Rust 3.0；全书导读页（index、architecture、setup）在第一章迁移上线时就要改写成“迁移进行中”的口径，不能继续声称全书基于 graph-flow。

- **D-3（2026-11-27）读者工程用 path patch，ADK-Rust 源码放在章节目录旁边。** 每章 `.cargo/config.toml` 写 `../adk-rust/<crate>`，Cargo.toml 不带 `[patch]`。理由（阶段 0 实测）：git + rev patch 的锁文件记录 git 来源，各机器不一致，`--locked` 会失败；git 与 path 两种 patch 不能叠加；path patch 的锁文件不记录路径，任何机器都相同。代价是读者先运行一次 `fetch-adk-rust.py`（全书代码库的 `run.py doctor` 代办）。替代了阶段 0 之前“建议 git + rev”的意见。
- **D-7（2026-11-27）课程工具链继续用 Rust 1.99.1。** 实测能编译、clippy 通过；上游 3 条 `fetch_update` 弃用警告会出现在 cargo 输出里，`setup.md` 要说明。

- **D-2 补充（2026-11-27）第 1 章用自写的规则模型 `RuleLlm`，不用 `ScriptedLlm`。** 理由：第 1 章要证明“回答来自真实读到的内容”（`changed-readme` 场景改了 README，回答跟着变），固定脚本做不到；`RuleLlm` 同样实现 `Llm` trait，并自己记录收到的每次请求，起到 `requests()` 的作用。其余章节默认仍用 `ScriptedLlm`。
- **D-10（2026-11-27）专题 2 整章用 ADK-Rust 重写（方案 b）。** 替代此前先行实现的方案 a（保留原实验 + 第 9 节）。现状保留到重写完成：站点上的专题 2 仍是“原 29 场景 + 第 9 节 ADK 部分”，能正常构建和下载。重写安排在阶段 6，与 P01 一起做：两章都用到 ADK 的持久存储（会话、动作账本、检查点、run store），一起设计可以共用同一套 SQLite / PostgreSQL 布局。重写要求：原 29 个故障窗口逐个映射到“经过 Runner 的工具调用”，第 9 节的 6 个场景并入；Outbox、对账、幂等保留期等应用合同仍要有可运行的实验，不能因为换成框架而丢掉。

- **D-8（2026-11-27）K01 能完全离线使用 adk-rag，结论：可以。** 沙盒探针实测（`--offline` 构建并运行）：`adk-rag` 默认特性只有核心 trait、`InMemoryVectorStore` 和切块器，不引入任何网络依赖；`EmbeddingProvider` 只需实现 `embed` 与 `dimensions`，自写确定性 embedder 即可；`RagPipeline::scoped(Scope)` 原生按范围隔离（检索只在该范围内打分）；`RagTool` 把检索作为 `rag_search` 工具交给 `LlmAgent`，范围由宿主固定、模型无法指定，并把结果记为 `GroundingSource`；`adk-agent` 的 `guardrails` 特性提供 `CitationRequired`，最终回答没有链接到本轮检索来源就被拦下（运行以 `guardrail.output_blocked` 结束）。实测到的两个教学点：默认 `similarity_threshold = 0.0` 会把零分结果也返回（要设大于 0 的阈值）；哈希型玩具 embedder 维度太小会碰撞，无关查询也能得到高分。真实语义向量只能靠 `onnx` 特性（首次要下载模型与 onnxruntime）或在线 provider，不进入离线实验，正文只作说明。

- **D-11（2026-11-28）新增联网搜索章 K02，作为第 12 章紧跟 RAG。** lewislau 认为“非常重要”。原第 12–32 章顺延为 13–33（`lessons.json` 的 `chapter`、各页标题与前后导航、正文里的“第 N 章”引用由脚本按链接目标与数值统一改写，TinyLLM 等其他书里指向本课程的链接一并改）。实验用离线的假搜索后端进验证器；另附可选的真实服务商搜索演示，需要读者自己的 API key，不进验证。

- **D-12（2026-11-28）R13 / R14 / R17 用 adk-server 的 `background`（`DurableWorker`、`DurableScheduler`）：** 它是 Stable，是框架真正的后台与调度实现，但会带进 axum、tower 等依赖，章节工程冷编译更慢、下载包的 `Cargo.lock` 更大。已定：用。只用 adk-core 的存储接口、工作循环自己写，等于又回到“应用自建”，失去迁移的意义。
- **D-13（2026-11-28）R15 旧版的有界邮箱与收件回执怎么处理：** `TeamSpec` 是“委派 = 调用并等结果”，没有邮箱。已定：R15 只讲 `TeamSpec` 已有的（私有历史、共享预算、状态写键与冲突、生命周期钩子、终止）；邮箱、回执、背压这些消息契约移到 R16，作为“框架没提供、在 ADK 之上自建”的协议层一起验证。
- **D-14（2026-11-28）R18 的深度：** adk-devtools 是 Beta，且不管 git worktree。已定：worktree 创建、绑定、清理检查继续用应用代码和真实 git；Agent 的文件工具用 `DevToolset` 限定在各自的 worktree；所有权改用 `LeaseStore` 的纪元。正文标 Beta，3.2 前不扩写。

- **D-15（2026-11-29）P04 保留真实 PostgreSQL 演练：** 前半用框架的准入设施（冻结、签名审计、预算、遥测），后半保留迁移前滚 / 回滚、旧读者拒绝、备份恢复到另一个集群的 PostgreSQL 演练（框架不管迁移与备份），`requires_postgres` 仍为真。
- **D-16（2026-11-29）PostgreSQL 不锁主版本：** 验证器只记录版本、按用到的特性检查下限；沙盒用 14 验证，Mac 上是 18；CI 用 `postgres:17` 服务容器跑 P01 / P04。
  - **执行时调整（2026-11-29，P01）：** P01 要 `pg_ctl -m immediate` 停掉再重启数据库，服务容器做不到，所以改为程序自己用 `P01_PG_BIN` 的 `initdb` / `pg_ctl` 建临时集群；CI 用 runner 预装的服务端工具（`/usr/lib/postgresql/*/bin` 里最新的一个），不再用 `postgres:17` 服务容器。版本只打印在验证日志里，不写进受检的证据文件（否则不同机器的 `--check` 会对不上）。
- **D-5（2026-11-30）第十一部分编号为第 34–39 章，排在专题 6 之后。** 新增“第十一部分 · 受控的外部行动与常驻运行”，接在第十部分（P06）后面；章号延续主线：X01 第 34 章、X02 第 35 章、X03 第 36 章、X04 第 37 章、X05 第 38 章、X06 第 39 章，X06 编码 Agent Harness 作为全书收官。已有章节与链接不动。
- **D-6（2026-11-30）Beta 章节现在就基于 RC 写，Stable 章先行。** 顺序 X01 → X02 → X04 → X03 → X05 → X06；Beta 章（X03、X05、X06，X04 的 ACP 部分）正文标明层级，动笔前重新查看该 crate 的 STABILITY 说明与迁移记录；做法与 R18（DevToolset Beta，D-14）一致。

### 待决（需要 lewislau 拍板）

- ~~**D-11 是否新增“联网搜索”专题**~~（已定，见上）：目前没有章节讲联网搜索。ADK-Rust 有服务商执行的 `GoogleSearchTool`（Gemini）、`WebSearchTool`（Anthropic）与各家原生搜索（都要 API key），以及 adk-harness 的 `web_search`（由应用实现 `SearchProvider`，结果放进标明不可信的区块）。建议：用 `web_search` 配一个假的 `SearchProvider` 写一章离线可复现的实验（不可信结果、带链接引用、结果里的注入），真实服务商搜索作为可选演示。



## 11. 更新日志

- **2026-11-27** 创建本计划。核对 adk-rust `main` @ `98515241…`（2026-11-26）的 `README.md`、`STABILITY.md`、`docs/official_docs/migration/2.x-to-3.0.md`、`core/durable-runtime.md`、`security/tool-authorization.md`、`harness/`、`kernel/`、`computer-use/index.md`、`quickstart.md`，以及 `adk-model/src/scripted.rs`；crates.io 上 adk-rust、graph-flow、langchain-rust 的版本与下载数据。部分细节由子代理阅读源码文档后汇总，标注“推断”的条目需在阶段 0 实测。
- **2026-11-27** 记录 D-2（全书纯 adk）、D-4（标签 + 归档链接）、D-9（逐章合并）。开始阶段 0：在沙盒装好 Rust 1.99.1，按文件取到基线源码，探针工程编译运行通过（测量见 6.0 节）；新增 `learn-agent-rust-adk.json`、`fetch-adk-rust.py`、`learn_agent_rust_adk.py`、`check-learn-agent-rust-snippets.py`、`learn-agent-rust-adk-refs.py`、`snippets/adk-trace.rs`；`lessons.json` 加 `stack` 字段并接入同步脚本与课程地图。实测推翻了阶段 0 之前对 D-3 的建议（git + rev 改为 path patch），D-3 与 D-7 更新了建议，等待拍板。
- **2026-11-27** lewislau 确认 D-3（path patch）与 D-7（Rust 1.99.1），已移到“已定”。核对：标签 `learn-agent-rust-v1` → `e8707197ad15`；Mac 上 `.cache/adk-rust` 为 git 检出的基线提交，`--check` 通过。阶段 0 完成。
- **2026-11-27** 阶段 1 试点。R02 全部迁移上线（工程、验证器、正文、配图、源码引用、全书代码库、导读页迁移说明），独立审查后修正 11 处；P02 ADK 部分工程与验证器完成，未接入正文。5 条继续条件全部满足，结论 GO（6.1 节）。脚本改动：`check-learn-agent-rust-snippets.py --sync` 改为在临时副本里运行 cargo 并写回锁文件；轨迹片段加 `#![allow(dead_code)]`、错误码、只给非 user 作者标 final；`verify-agent-experiments.py --lesson ID` 只重跑并更新指定章的检查记录（逐章上线用）；`templates/agent-experiments-run.py` 新增 `fetch-adk`、为 `adk3` 章节在临时目录旁链接源码；`package-agent-experiments.py` 打包 `fetch-adk-rust.py` 与基线文件、标注 ADK 章节、实验页加迁移与 v1 归档说明；`check-agent-experiment-download.py` 先取或链接 adk 源码；CI 缓存键加入基线文件。新增待决 D-10。
- **2026-11-27** 按 D-10 方案（a）完成 P02：ADK 工程移到 `code/side-effect-reliability/adk/`，`patch_config` 支持子目录深度，`check-learn-agent-rust-snippets.py` 检查章节内所有带 `.cargo/config.toml` 的工程，`run.py` 会检查并构建章节内的 ADK 子工程，P02 主验证器打包 `adk/` 与取源码脚本并先调用 ADK 验证器；P02 标为 `adk3`，导读页迁移说明加上专题 2。专题 2 正文新增第 9 节、目标、常见误区、结论与第 6 道检查题，审查后修正 7 处。阶段 1 完成。

- **2026-11-27** 阶段 2 进行中。R00、R01、R03、R04 已迁移（工程、验证器、正文、配图、源码引用、全书代码库），本次在沙盒（Linux）里把 R00–R04、R02、P02 的验证器全部 `--check` 复跑通过，证明 Mac 上生成的产物跨平台逐字节一致。两个审查子代理对 R00/R01、R03/R04 找出必改 7 处、应改 22 处，已修正：R01 源码引用补全循环各步位置、新增 `loop-limit` 场景与 `--max-iterations`、补旧版场景对应表、说明自动压缩与两份历史；R03 改正“批准绑定调用 ID”的错误（指纹不含调用 ID）、补“多出的决定等于预先批准”、补对应表；R04 引用文档给出扣下结果的理由、修正 `after_tool` / `after_agent` 运行条件、panic 保护只覆盖 `before_tool`、补对应表；R00 说明 `tool.not_found (file.missing)`。`architecture.md` 按 ADK-Rust 重写，`setup.md` 新增第 4 节“准备 ADK-Rust 3.0 源码”，总览页实践状态表与迁移说明更新。剩余：G01–G03 与图编排导读。
- **2026-11-27** 阶段 2 完成。G01–G03 迁移到 adk-graph：三个工程（`graph-state-lab`、`graph-resume-lab`、`graph-parallel-lab`）、验证器 `verify-agent-orchestration.py` 重写（`--lab`，G02 每条命令一个独立进程）、三章正文重写（保留迁移思考原文，G02 问题里的 CAS 改为 CheckpointConflict）、四张配图、源码引用（`learn-agent-rust-adk-refs.py` 新增三章 SPEC，共 9 章）、`lessons.json` / `experiments.json` / `review-prompts.json` 登记、全书代码库重新打包。`graph-orchestration.md` 改写为 LangGraph ↔ adk-graph 导读；第 6 章改名“图暂停、检查点与恢复”。审查后修正：递归上限按整次运行累计、“整步重跑”只在崩溃时成立、汇合只看无条件入边、`typo_channel` 探针改为只写错名字、路由函数不再比较 `Option`、G02 README 与正文补可直接复制的运行命令、冲突实验屏障的注释、子图映射与检查点要求。CI 三个工作流补取 adk 源码（6.2 节）。`course-conventions.md` 的 G01–G03、R04 段落更新。验证：三实验 `--check`、`verify-agent-experiments.py --lesson G01/G02/G03`、`package --check`、下载包逐章 `--offline` 测试、sync / review / snippets / refs `--check`、站点构建全部通过。

- **2026-11-28** 阶段 3 完成（6.3 节）：R05、R06、R07、K01、R08、R09、R10 迁移上线，每章一轮审查子代理并修正；D-8 已定；新增待决 D-11（联网搜索专题）。全书代码库打包被 P01 过期记录阻塞，等 Mac 上复跑。
- **2026-11-28** 按 D-11 新增第 12 章 K02 联网搜索（adk-harness 受管 `web_search`，10 场景、6 测试、审查后修正 14 处），原第 12–32 章顺延为 13–33（审查确认链接与标题无错位）。`verify-agent-experiments.py --lesson` 修正：新章节的检查记录也写入（原先只替换已有行）。14 个工作流的 `actions/cache` 升到 v5（Node 24，消除 Node 20 弃用警告）。全书代码库打包仍只差 P01 的检查记录（需 PostgreSQL 18，在 Mac 上复跑）。开始阶段 4。

- **2026-11-28** 阶段 4 完成（6.4 节）：D01–D08 迁移上线（66 场景、32 测试），每章审查后修正；旧验证器删除；第五部分导读重写并加 ADK 对照与 workflow agents / adk-graph 选择；全书代码库重新打包并 `--check` 通过。新增上游问题 #8–#10。

- **2026-11-28** 制定阶段 5 计划（5.1 节）：核实 3.0 的错误分类与重试、`DurableRunStore`、`DurableWorker` / `DurableScheduler`、`ScheduleStore`、`LeaseStore`、团队设施与 adk-devtools；逐章方案、共用验证器与顺序；新增 D-12 ~ D-14，lewislau 同日同意。

- **2026-11-28** 阶段 5：R11–R14 迁移上线，每章一轮审查并修正，`verify-agent-experiments.py --lesson` 逐章 PASS。共用验证器 `verify-agent-longrun-adk.py`、配图脚本 `learn-agent-rust-longrun-adk-figures.py`、CI `check-agent-longrun.yml`。R14 发现：存储的 upsert 不解析 cron（坏 cron 到第一次 tick 才被暂停），启动时重新注册必须沿用存着的下一次触发时刻与暂停标记；上游文档小问题 #11：`SchedulerTick::rejected` 注释写“`Skip` policy”，实际是 `OnConflict::Reject`。
- **2026-11-28** R17 迁移上线：工作者场景由程序另起子进程，各跑一个 `DurableWorker`，真实时钟、2 秒租约、SIGKILL 与同步卡住；`LeaseStore` 场景配应用自写的纪元写入端。发现：卡住的工作者醒来时，工具里的外部写入已经落地；框架在工具返回后、过租约栅栏前先写动作账本的结果（`complete`），所以旧执行者很可能把账本那一条记成成功，而会话里接管方已答成 `outcome_unknown`（与心跳谁先完成有竞争，未打印），记为上游问题 #12：接管时只在会话里答 `outcome_unknown`、不写账本，账本的 `complete` 不带纪元。同步阻塞的工具会让心跳一起停（心跳与执行在同一个 `select!` 里）。
- **2026-11-28** R15 迁移上线（按 D-13 只讲 TeamSpec 的边界，邮箱与回执移到 R16）。新增上游问题：#13 `AgentTool` 转发子事件时保留 `state_delta`，Runner 直接写进调用方会话，绕过 `stateWriteKeys` / `RejectConflicts`（章节用 `on_event` 插件绕开）；#14 `RejectConflicts` 只比较已写入调用方会话的值，并行兄弟委派能否被拦取决于时序（替身模型下都通过）；#15 第二轮起 Runner 直接把用户输入交给上一轮最后发言的成员，团队根与 `Team` 层生命周期钩子不再执行。其他事实：委派历史投影复制已完成对话（含本轮用户话），`last n` 截取后由委派请求顶替最后一条用户消息；别的成员的话以用户角色加引用标记出现。
- **2026-11-28** R16 迁移上线（关系策略 + 应用协议；邮箱按 D-13 并入）。新增上游问题：#16 挂起的委派审批记在那一轮起点的执行身份下，第二轮 Runner 从成员开始（#15）时恢复被拒、决定作废，新调用的指纹含新身份又要再批；绕法是不支持转交的外壳 Agent 让每轮从同一起点开始（只转发 `run`，真实项目要转发其他钩子）；#17 `timeoutMs` 文档写 per-attempt，实际经 `timeout_override` 由调用方 LlmAgent 对整次委派计时，超时答 `outcome_unknown`，`retryThenFallback` 不接手。熔断状态随委派工具每轮重建，`resetAfterMs` 用真实时钟。
- **2026-11-28** R18 迁移上线（按 D-14，adk-devtools 标 Beta）。事实：`DevToolset` 只读时不提供写工具、bash 两处开关都要允许；路径先按字面再沿符号链接检查；`edit_file` 要求同会话同 Agent 读过且未变（`devtools.not_read` / `devtools.stale`），`write_file` 默认不查，带 `expect_sha256` 才查；读写记录默认在 `Workspace` 内存里。工具策略里用 `LeaseStore` 核对纪元，`current()` 对过期未被获取的租约返回 `None`，要先 `renew`。git 命令需 `env_clear()`，防止继承的 `GIT_DIR` 等把命令引到别的仓库。
- **2026-11-29** 阶段 5 完成（6.5 节）：R11–R18 全部迁移上线，八章审计逐章 PASS，全书代码库重新打包并 `--check` 通过；新增上游问题 #11–#17。
- **2026-11-29** 制定阶段 6 计划（6.6 节）：两份调研（R19/R20/P01/P02、P03–P06），沙盒里解出 PostgreSQL 14 可用；新增 D-15、D-16，lewislau 同日选择推荐项。
- **2026-11-29** R19 迁移上线（阶段 6 第一章）：共用验证器 `verify-agent-capstone-adk.py`、配图脚本 `learn-agent-rust-capstone-adk-figures.py`、CI `check-agent-capstone.yml`。事实：默认 `initialize` 对新版服务器谈下 2025-11-25；rmcp 3.10 的 `Auto` 在普通 JSON-RPC 错误或 10 秒无响应时回退，对方回“版本不支持”时只在客户端偏好版本里重协商、不回退到 `legacy_version`；注解决定重试与并发，宿主按自己的名单要求写操作审批，批准后的重试仍按注解（自称只读的写批准一次写三次）；取消通知是建议性的；rmcp 跳过非法 JSON 行。上游问题 #18：adk-tool `mcp/mod.rs` 文档说 `Auto` 只在 `METHOD_NOT_FOUND` 回退且探测无超时，与 rmcp 3.10 不符。
- **2026-11-29** P05 迁移上线：外层四步（准备冻结合同 → 执行循环 → 独立验收 → 完成或交接）是应用代码，不用 `SequentialAgent`（内层上报会让外层也停，见 D08）；循环是 `LoopAgent`，验收者每轮重读文件，满足 / 受阻 / 停滞（对的字段没超过此前最好）就上报。事实：`LoopAgent` 轮数用完时安静结束；`RunBudget` 在调用前检查、达到上限即拒；`Runner` 只在 `RunConfig::budget_tracker` 为空时每次运行新建计数器，调用方可传入同一个计数器跨运行共用（内存里）；`UntilCheckAgent` 可同时配 `until` 与评分标准（命令通过后才评分），完成、轮数或评分次数用完、被取消都上报；目标引擎的停滞检测要挂 adk-kernel，且是挂起而非上报；`GoalStatus` 只有四种。
- **2026-11-29** P03 迁移上线：客户端用 adk-model `DeepSeekClient`（feature `deepseek`，比 6.6 计划的 `OpenAIClient::compatible` 轻，且旧版 live 端点就是 DeepSeek），`StreamingMode::None`；夹具改为同进程 Rust（`src/fixture.rs`）。事实：默认重试 3 次（250 ms 起翻倍），429 / 5xx / 响应头超时都重试，读正文时的空闲超时不重试；只有连接与空闲超时，无总期限，`RunBudget` 墙钟只在调用前查；不跟随重定向；非流式正文无大小上限；回答的 `model` 字段被丢弃、消息 `role` 不查、负数用量照收；`finish_reason=length` → `MaxTokens` 但这一轮照常结束；空 choices → `model.empty_response`；坏参数 not_run 并告诉模型；未知工具回 `Tool X not found`；成本上限 + 没报用量 → `budget.cost_unknown`。adk-eval：`EvaluationConfig::default()` 的 `collect_turn_details` 是 false（serde 默认 true）；Jaccard 按空白切词；`custom` 判分项不被计算；`AbComparator` 任一边出错的用例整对跳过、`total_cases` 照算全部；Wilcoxon 正态近似 3 对全胜 p=0.181，6 对才 <0.05；`CostTracker` 把没报的用量记 0。TinyLLM 第 44 章依赖旧 P03 的 `lab.py`：冻结到 `scripts/data/tinyllm/p03-v1/`，`verify-tinyllm-agent-port.py` 改读那里，正文改指 git 标签 `learn-agent-rust-v1`。
- **2026-11-29** P06 迁移上线：五种候选策略各是一个 `CustomAgent`，三个 `.test.json`（开发 / 验证 / 测试），`Evaluator` 逐字判分；晋升门是应用代码（结构检查在判分前、判分扣额度、开发不退步且验证严格提高、`BaselineStore::check_regressions` 逐题对照发布基线）。新增 NoNegative：总分过门但两道旧题变错，被基线拒绝。事实：`BaselineStore` 没有基线文件时报错不放行，缺用例也算回归；`PromptOptimizer` 只在一个评估集上爬坡、分数 > 最好才保留、到 `target_threshold`（默认 0.9）就停并写输出文件，评分是各判分项平均；本章替身优化模型提 Trim→Memorize 即停在 Memorize（验证 1/4）。旧 `learn-agent-rust-review-figures.py` 同时生成 review-*.svg：P06 部分移走，review 图改由 `--lesson review` 生成；`check-agent-rsi.yml` 改为 `check-agent-course-review.yml`（只做覆盖与 review 图检查）。
- **2026-11-29** P01 迁移上线：`src/stores.rs` 一个 `PgPool` 接 `PostgresSessionService` / `PostgresActionLedger` / `PostgresRunStore` / `PostgresLeaseStore` / `PostgresCheckpointer`（adk-session、adk-graph feature `postgres`，sqlx 0.9；`sqlx::query` 的动态字符串要包 `AssertSqlSafe`）。程序自建临时集群（`src/cluster.rs`），主控起子进程跑每一步，并发组按输出排序记录以保持确定。事实：每个事件一产生就写进会话；`recover_unanswered_calls` 有完成记录回 `already_succeeded`（只带摘要），否则一律 `outcome_unknown`，工具前与工具中退出分不开；数据库在工具后停掉，结果写不进会话（`session.legacy`），恢复同样 `outcome_unknown`；sqlx 池默认获取超时 30 秒，本章设 2 秒；两进程同时恢复一个暂停，输家在保存 approve 这一步时 `checkpoint_conflict`（节点已运行过）；`PostgresRunStore` 认领 `FOR UPDATE OF r SKIP LOCKED`，三工作者一个拿到；`migrate()` 各取咨询锁，四进程并发建表都成功；上游一致性测试四套 37 项在 PG14 上通过。P02 的 stores.rs 与本章共用接口：P01 只有 PostgreSQL 一半，P02 再加 SQLite。
- **2026-11-29** P02 按 D-10 整章重写上线：`create_ticket` 显式 `ToolEffect::NonIdempotent`，业务身份放在应用的 Outbox（与会话同一个 SQLite 文件），工单服务是另一个 SQLite 文件，`BEGIN IMMEDIATE` 里查键、建工单、存回执（sqlx `pool.begin_with`）。事实：框架幂等键含随机运行 ID，轨迹里遮成 `x`；四个进程同时首次打开同一个 SQLite 文件会偶发失败（切 WAL 要独占），并发场景先由一个进程建表；`stores.rs` 与 P01 同形，P01 是 PostgreSQL 版，不做同一份文件的双后端（避免一章同时编译两套 sqlx 驱动）。
- **2026-11-30** P04 迁移上线：数据面 / 控制面两个临时集群。事实：`GovernanceControl::mirrored`（`GovernanceMirrorConfig` 是 non_exhaustive，用 `with_poll_interval` / `with_max_staleness`）在每次模型与工具调用前检查，冻结不打断正在跑的工具；控制面读不到超过 `max_staleness` 返回 `governance.stale`（默认失败即关闭）；`AuditTrail` 挂在 `RunConfig::audit`，受控路径对每次工具调用写 `Allowed` 决定，`Block` 下写不进去返回 `audit.record_failed`；`AuditTrail` / `AuditFailureMode` 在 `adk_core::audit_log`，不在根；adk-auth `signed-audit`：`Ed25519Signer::from_seed`、`verifier_key().parse::<NoteVerifier>()`、`AuditLog::checkpoint()` 签检查点，改一条记录报 ChainBroken / LeafHashMismatch / RootMismatch；会话迁移注册表 `_adk_session_migrations` 有更高版本时 `migrate()` 报 `schema version mismatch`，读写路径本身不查。
- **2026-11-30** R20 迁移上线：一个任务走完 SqliteRunStore 入队（幂等键两次只一个）与认领 → git worktree → Runner（McpToolset 自服务、`AgentTool` 审查者共用 `RunBudget`、`write_report` 非幂等 + `ToolPolicy` 批准 + 心跳查纪元、SQLite 会话与账本）→ 应用验收 → `finish`。事实：`AgentTool` 子 Agent 的预算错误作为工具结果交回父 Agent，父 Agent 下一次调用同样被拦；写后检查失败时框架扣下结果（`result_withheld`，“不要为这个请求再调用它”）；丢了租约的工作者 `heartbeat` 与 `finish` 都返回 `run_store.stale_epoch`；新增上游问题 #19（批准占位让恢复看不到中途退出的调用）。偏离 6.6 计划：没有接入 K01 的 RAG、技能、记忆、清单与插件，本章只选能在一个任务里讲清接缝的部件；`RunRecord` 的 ID 字段是 `run_id`，`RunOutcome::Failed` 用 `backoff`。磁盘：/sessions 只有约 10 GB，`~/.cache/lar/dev` 涨到 3.4 GB 时写满，需随时清理。
- **2026-11-30** 阶段 6 完成（6.7 节）：R19、P05、P03、P06、P01、P02、P04、R20 全部迁移上线并审查修正，审计逐章 PASS，全书 40 章都是 `adk3`，代码库重新打包并 `--check` 通过。事实补充：tool 错误用 `AdkError::tool` 时模型只看到 `tool.internal (tool.legacy)`，要让模型看到原因得用“拒绝”类别（`InvalidInput` / `Forbidden` / `NotFound` / `Unsupported` / `Conflict` / `ResourceExhausted`）；非幂等工具返回 `Ok` 会被账本记成成功；`ExecutionConfig::strict_resume` 只要求按暂停 ID 回答，不检查图版本；`DurableRunStore::heartbeat` 返回 `bool`（是否请求取消）。
- **2026-11-30** 更新第 9 节进度表：R07 行改为实际状态（15 场景、8 测试、已审查并修正；此前这一行被误写进第 4 节章节表，第 4 节的 R07 行已恢复）；“导读与总览页”改为进行中，余下页面留到阶段 9。
- **2026-11-30** 阶段 7 开始：D-5（第 34–39 章，排在专题 6 之后）、D-6（Beta 章现在写，Stable 先行）已定，7.1 节计划；X01 沙盒与代码执行上线（7.2 节），新增上游问题 #20–#22。调研子代理遇 429 中断，改为自己读源码 + `/tmp` 探针；审查子代理在限流解除后跑完。
- **2026-12-01** 阶段 7 完成：X02–X06（第 35–39 章）上线并审查修正，全书 46 章；新增上游问题 #23–#25；修复两个 CI 失败（提交时产物与审计未更新）。
- **2026-12-01** 阶段 9 完成（9.1 节）：导读、学习路径、环境、审查、技术跟踪（新增第十一部分证据层一节）、站点首页与 AGENTS.md 的课程描述统一为 46 个节点；旧字样只留在历史对照段落；全部检查与打包 `--check` 通过。只剩阶段 8（等 3.0.0 正式版）。

## 12. 资料来源

- ADK-Rust 仓库与 README：https://github.com/zavora-ai/adk-rust
- 稳定度与弃用政策：https://github.com/zavora-ai/adk-rust/blob/main/STABILITY.md
- 2.x → 3.0 迁移指南：https://github.com/zavora-ai/adk-rust/blob/main/docs/official_docs/migration/2.x-to-3.0.md
- 3.0 新特性：https://github.com/zavora-ai/adk-rust/blob/main/docs/official_docs/whats-new-3.0.md
- 持久运行：https://github.com/zavora-ai/adk-rust/blob/main/docs/official_docs/core/durable-runtime.md
- 工具授权：https://github.com/zavora-ai/adk-rust/blob/main/docs/official_docs/security/tool-authorization.md
- Computer Use：https://github.com/zavora-ai/adk-rust/blob/main/docs/official_docs/computer-use/index.md
- `ScriptedLlm` 源码：https://github.com/zavora-ai/adk-rust/blob/main/adk-model/src/scripted.rs
- 官网文档（截至 2026-11-27 仍对应 2.1）：https://adk-rust.com/zh-CN/docs
- crates.io：https://crates.io/crates/adk-rust · https://crates.io/crates/graph-flow · https://crates.io/crates/langchain-rust
