---
title: 技术跟踪与迁移边界
description: 截至 2026-11-08 的一手资料核对（框架基线与第十一部分更新于 2026-12-01）：ADK-Rust 3.0 基线、MCP、Agent Skills、长任务 Harness、独立评估、Agent RSI，以及沙盒、浏览器、Computer Use、A2A / ACP、Kernel 与 Harness 的验证边界。
prev: false
next: false
pageClass: learn-agent-rust-course
---

# 技术跟踪与迁移边界

[课程总览](./index.md) · [全书审查](./course-review.md) · [Agent RSI](./agent-rsi.md)

**资料核对日期：2026-11-08；MCP 迁移状态更新于 2026-11-29；框架基线与第十一部分更新于 2026-12-01。** 本页记录查阅到的规范版本、研究版本和对本书的具体影响；它是一个有日期的快照。下次更新需要重新打开一手来源，不能把这里的“当前”理解成永久结论。

本书保留两条线：固定版本的实验用于复现，技术跟踪用于判断哪些假设需要重新检验。升级依赖、切换模型和增添新机制，都应该留下前后对照证据。

![一手资料先形成迁移假设，通过隔离对照和故障验证后才能进入课程基线。](/learn-agent-rust/figures/review-technology-migration.svg)

从左到右读：读到新规范只完成第一步。旧版能运行、新版有文档与新版实验通过，是三个不同的事实。

## 1. 版本与证据分开记录

| 主题 | 本书可复现基线 | 本次核对的一手资料 | 影响与处理 |
| --- | --- | --- | --- |
| 框架基线 | ADK-Rust 3.0 发布候选版，固定提交 `98515241…`（2026-11-26），各章通过 path patch 使用源码，各包保留 Cargo.lock；迁移前的 graph-flow `9bbca193…` 与 langchain-rust `5fc3f5ac…` 版本保留在 git 标签 `learn-agent-rust-v1` | [ADK-Rust 仓库](https://github.com/zavora-ai/adk-rust)、[STABILITY.md](https://github.com/zavora-ai/adk-rust/blob/main/STABILITY.md) | 3.0.0 正式版发布前，全书锁在同一提交；正式版发布后改用 crates.io 版本，全书重跑验证与审计（迁移计划的阶段 8）。Beta 的 crate（adk-harness、adk-kernel、adk-computer-use、adk-acp、adk-devtools）在正文里标明层级。准备步骤见[环境准备](./setup.md#install-adk)。 |
| MCP | R19 与 R20 都基于 ADK-Rust 3.0 的 `McpToolset`（rmcp 3.10.0），R19 验证了 2025-11-25 的 `initialize` 与 2026-07-28 的 `server/discover` 两种握手 | [规范 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)、[变更清单](https://modelcontextprotocol.io/specification/2026-07-28/changelog) | 生命周期与回退已在 R19 验证（仅 stdio）；HTTP 状态、`resultType` / `input_required`、订阅与 tasks 扩展尚未验证，见下一节。 |
| Agent Skills | R07 验证目录发现、版本、正文注入与宿主权限 | [Agent Skills 规范](https://agentskills.io/specification)，于本页日期查阅的可变页面 | 把格式兼容、按需加载和宿主执行权分别验收；allowed-tools 仍标注 Experimental。 |
| 长任务 Harness | R08 压缩、R09 事实记忆、P01 检查点、P05 目标控制 | Anthropic [2025-11-26 长任务实践](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)、[2026-03-24 Harness 设计](https://www.anthropic.com/research/harness-design-long-running-apps) | 关注交接材料、独立验收以及新模型下哪些支架仍有必要；不要把全部机制默认打开。 |
| Agent 评估 | P03 的本地协议与固定任务夹具 | Anthropic [2026-01-09 Agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 保留任务、试验、判分器、轨迹和最终效果；协议通过与真实模型完成率分别报告。 |
| RSI 研究 | P06 的有限策略门控实验 | DGM、Hyperagents、Skill∞，版本见第 4 节 | 将任务层改进与元改进分开；本书实验不宣称实现开放式 RSI。 |

源码短哈希只为便于阅读，完整固定值在[课程架构](./architecture.md#reference-assets)与各工程依赖中。上表没有给真实 provider 的质量、价格或框架维护状态作未经验证的判断。

## 2. MCP：2025-11-25 到 2026-07-28 需要重验什么？ {#mcp-migration}

R19 已迁移到 ADK-Rust 3.0：客户端是 adk-tool 的 `McpToolset`（rmcp 3.10.0），支持 `initialize` 与 2026-07-28 的 `server/discover` 两种生命周期。官方当前规范改变了不止握手这一处合同。以下对照来自 [2026-07-28 变更清单](https://modelcontextprotocol.io/specification/2026-07-28/changelog)，不能用更新字符串代替实现迁移。

| 变化位置 | 2026-07-28 的变化 | Rust 迁移时的最小验收 |
| --- | --- | --- |
| 初始化与能力 | 移除 initialize / initialized；每个请求在 `_meta` 携带版本与客户端能力，新增 server/discover | discovery、缺失元数据、版本不匹配与旧服务兼容分别测试。 |
| HTTP 状态 | 移除协议级会话与 Mcp-Session-Id；跨调用业务状态使用显式 handle | 把业务会话身份与传输连接拆开；重连后重新核对权限和操作身份。 |
| 返回值 | 结果携带 resultType；MRTR 用 input_required 表达多轮补充输入 | 普通完成、补充输入、旧服务缺字段与未知类型分别解析；补输入继续沿用累计预算。 |
| 通知 | subscriptions/listen 取代旧订阅入口；请求相关通知与订阅通知分流 | 测试来源关联、取消、断连与订阅资源回收。 |
| 长任务 | tasks 从核心协议移到官方扩展，接口也有重新设计 | 明确扩展支持；不能直接把协议 task 映射成 R12 的业务任务所有权。 |
| HTTP 流中断 | 移除 SSE 恢复与消息重送；重新发起请求使用新 request ID | 新 RPC 身份下仍复用原业务 operation_id；按 P02 合同判断能否重放。 |

这里最后一行直接连接本书可靠性主线：传输重发的身份会变，业务意图的身份应按幂等合同保持稳定。新版协议的存在没有消除“动作完成而回执丢失”的窗口。

**迁移状态（2026-11-29）：** 第一行“初始化与能力”里的握手与回退已在 R19 验证：`Discover` 模式对新版服务器握手成功、对旧版失败；`Auto` 在对方用普通错误回答（如“没有这个方法”）时回退到 `initialize`，对方回“版本不支持”时不回退；默认的 `initialize` 对新旧服务器都能用。缺失元数据、每个请求的 `_meta` 没有单独测试。发现、schema 上限、权限、超时、实际效果与进程回收也已在新 SDK 上复验（仅 stdio 子进程）。其余几行（HTTP 状态、`resultType` / `input_required`、`subscriptions/listen`、tasks 扩展、HTTP 流中断）ADK-Rust 有对应实现（如 `ParkedMcpCall` / `reissue`、`McpTaskConfig`），但本书实验没有验证；R20 的跨机制场景待迁移后重跑。

## 3. 让 Harness 随证据演化

[Agent Skills 规范](https://agentskills.io/specification)采用元数据、正文与资源逐级加载，建议控制主文档规模。R07 的目录先发现、正文后加载与此相连；兼容一个文件格式不代表各宿主对权限字段采用相同解释。R10 仍需保留来源，R03 仍在动作前执行授权。

Anthropic 的 [2025 长任务文章](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)展示初始化、逐项推进与清晰交接材料；[2026 Harness 文章](https://www.anthropic.com/research/harness-design-long-running-apps)进一步讨论生成与评估分工，以及随模型能力变化逐项移除不再有用的支架。这些是作者在具体应用上的经验，不能推导出“更多 Agent 一定更好”。

给自己的系统做一次小型消融：固定任务、模型版本与额度，分别运行基础循环、加入技能、加入审查者三个配置。每次只改变一个因素，同时记录产物验收、调用次数、费用与失败轨迹。模型更换后重新做，而不是沿用旧结论。**这是建议的后续实验，本书尚未提供这组三配置的真实模型结果。**

[P03](./model-evaluation.md)提供独立判分入口；它的确定性重复验证复现性。[Agent evals 文章](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)强调保留轨迹与环境效果，正好帮助回答“为何成功/失败”，而不只得出一个总分。

## 4. RSI 研究：追踪可改变的对象 {#rsi-research}

| 一手资料 | 本次查阅版本 | 改变的对象与阅读重点 | 证据地位 |
| --- | --- | --- | --- |
| [AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) | 2025-05-14 官方介绍 | 候选算法程序与自动评估器；先问目标是否可执行验证。 | 官方系统报告，不能直接推断搜索器自身递归改进。 |
| [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954v3) | v3，2026-03-12；初稿 2025-05-29 | 修改 Agent 代码，保存候选档案，以编程任务作经验验证。 | 原论文；经验结果不等于改动有益的数学证明。 |
| [Hyperagents](https://arxiv.org/abs/2603.19461v2) | v2，2026-11-01；初稿 2026-03-19 | 任务 Agent 与元 Agent 放进可编辑程序，元改进过程也可改。 | 作者报告跨任务元改进现象；本站未独立复现。 |
| [Skill∞](https://arxiv.org/abs/2610.35434v1) | v1，2026-10-26 | 任务技能与元技能两个层次，优化技能的程序也作为技能被改进。 | 近期预印本；本文不把其报告当成已独立验证的通用结论。 |

研究细节及其与 Rust 实验的区别见[专题 6](./agent-rsi.md)。本书选择这些资料，是因为它们明确指出了改进对象、搜索方式与评估边界；这份清单不声称覆盖全部最新论文。

## 5. 第十一部分：行动范围扩大以后验证到了哪一层 {#frontier}

第 34–39 章用到的 ADK-Rust 能力，有一半是 Beta 层级，而且很多行为依赖平台和外部服务。下表记录每章的证据停在哪一层，没写进“已验证”的就不能当作结论。

| 章节 | 已在本书环境验证（Linux，固定提交） | 只读了源码或文档 | 没有验证 |
| --- | --- | --- | --- |
| [第 34 章 沙盒](./sandboxed-execution.md) | `ProcessBackend`、bubblewrap 强制、`WasmBackend`、急停与预算 | macOS Seatbelt 的读写与网络规则 | Windows 受限令牌、出网代理、Docker 与远程沙盒 |
| [第 35 章 浏览器](./browser-automation.md) | 工具档位、网址策略、网址来源限制（对一个讲 WebDriver 协议的替身） | 点击之后不查来源与落点 | 真实浏览器的渲染、脚本、跳转与 DNS 重绑定 |
| [第 36 章 Computer Use](./computer-use.md)（Beta） | 参考图的分路、批准绑定摘要、执行前后的核对（对一个假桌面） | `ComputerUseToolset` 与 `McpComputerActuator` | 真实桌面；`computer-use-mcp` 尚未发布参考图需要的受控工具 |
| [第 37 章 A2A 与 ACP](./agent-protocols.md)（ACP 为 Beta） | A2A 0.3 跨进程调用、名片、主机名检查；ACP v1 权限请求 | A2A v1 会转发会话历史 | A2A v1、认证桥、推送通知；真实编辑器 |
| [第 38 章 常驻 Agent](./resident-agents.md)（Beta） | 内存里的内核：睡眠与唤醒、去重、急停、在线跳过的整点、插话 | 停机补发、多副本急停 | `adk-rust up` 的后台服务、真实事件来源、议程与分区 |
| [第 39 章 编码 Harness](./coding-harness.md)（Beta） | 模式、常设规则、受保护路径、过期编辑、工作区信任 | 审计记录、拒绝规则 | OS 沙盒里的 shell、计划图、目标、快照与回退、团队；真实模型完成编码任务 |

这几章还记下了一批上游问题（比如 bubblewrap 强制器不挂 `/dev`、急停只结束直接子进程、0.3 版 A2A 客户端把远端失败当成回答文字），记录在网站仓库的迁移计划 `agent.md` 里。3.0.0 正式版发布以后要逐项重验：问题修好了，对应章节的结论也要跟着改。

## 6. 下一次更新怎样进入正文 {#maintenance}

先记录来源 URL、查阅日期、规范或论文版本及影响章节，再写出“旧机制会在哪个具体输入下失效”的迁移假设。在独立实验中固定任务与预算，保留旧结果，运行新版正常和故障路径。最后更新源码、锁文件、输出、配图、正文与下载包，并在这里标明迁移是否已经验收。

遇到真实服务价格或行为变化时，连同模型实际标识、请求参数、usage、墙钟时间和计价日期保存；缺少数据就保留未知，不用本地夹具填补。

回到[全书审查](./course-review.md)，或继续[Agent RSI：让改进经得起独立验收](./agent-rsi.md)。
