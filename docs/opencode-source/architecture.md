---
title: "架构总览：从单包到服务与运行时分层"
description: "能在新版仓库中找到请求入口、执行核心、协议边界和持久状态。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# 架构总览：从单包到服务与运行时分层

[全书总览](./index.md) · [上一篇](./version-guide.md) · [下一篇](./prompt-assembly.md)

::: tip 本章学习目标
能在新版仓库中找到请求入口、执行核心、协议边界和持久状态。
:::

<OpenCodeMap active="architecture" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 先看仓库，再看一次请求

原书围绕 `packages/opencode/src` 展开；这一目录已不在本次固定提交中。新版把领域逻辑、HTTP 契约、服务实现、终端入口和模型协议拆开。读旧目录树之前，先建立下面这张地图。

![新版 OpenCode 的包边界：CLI 与客户端经 Protocol、Server 进入 Core，Core 使用 AI、Plugin、Schema 与 Util。](/opencode-source/figures/architecture.svg)

图中是职责关系，不是每个包都必须经过的串行调用链。例如进程内 SDK 可以组装 Core 服务；远程客户端则通过 HTTP 契约进入 Server。

| 位置 | 负责什么 | 推荐入口 |
| --- | --- | --- |
| `packages/cli` | 参数、命令、服务连接、ACP | `src/index.ts`、`commands/commands.ts` |
| `packages/protocol` | HTTP 路径、输入输出 Schema、中间件位置 | `src/api.ts`、`groups/session.ts` |
| `packages/server` | 路由实现、授权、Location 解析、事件输出 | `src/api.ts`、`handlers/session.ts` |
| `packages/core` | 会话、权限、工具、配置、环境、持久化 | `src/session.ts`、`session/runner/llm.ts` |
| `packages/ai` | 模型请求、协议编解码、传输、工具事件 | `src/ai.ts`、`route/`、`protocols/` |
| `packages/plugin` | Effect 与 Promise 两种插件接口 | `src/effect/README.md`、`src/README.md` |
| `packages/schema`、`packages/util` | 共享领域类型、路径、进程与平台服务 | `src/session.ts`、`src/effect/app-node.ts` |

仓库另有 `cli-rs`、`ai-rs`、桌面与 UI 等工程。本书主线追踪 TypeScript 的 CLI → Server → Core 链路，Rust AI 工程的定位见 [AI 运行时](./ai-runtime.md)，不能因为最新提交修改了 Rust 文件，就认定 TypeScript 已被全部替换。

## 从“用户提交”到“真正执行”

一个重要变化是输入接纳与执行分开。`SessionPrompt.prepare` 处理输入及附件，Inbox 保存待处理工作；Execution 负责唤醒、占有执行和中断；Runner 在合适边界取工作、准备上下文、运行模型步骤。

![输入先接纳至 Inbox，经 Execution 唤醒 Runner；每步准备请求，消费模型事件并执行工具，事件投影更新会话状态。](/opencode-source/figures/tool-loop.svg)

读图时抓住三个边界：**接纳成功**不等于模型已经开始；**模型提出工具调用**不等于副作用已经发生；**前端收到了事件**不等于它拥有执行权。它们分别由 Inbox、权限与工具执行器、服务端状态负责。

## 状态为何不只是一份 messages 数组

`SessionEvent` 描述领域事实，`Bus` 可记录持久事件，`SessionProjector` 将事件应用到会话与消息表，`SessionStore` 提供查询。运行协调器还维护进程内执行状态。学习时应同时追踪“内存里谁正在跑”和“数据库里承认发生了什么”。

这也解释了新版出现的重启恢复、队列输入、后台任务和跨 Location 继续执行：它们需要比旧版简单循环更明确的状态边界。

## 建议的源码阅读方法

先从 `protocol/groups/session.ts` 找一个操作，追到 `server/handlers/session.ts`，再进入 `core/session.ts`。处理执行问题时继续读 `execution.ts`、`runner/llm.ts` 和 `runner/step.ts`；处理存储问题时转到 `event.ts`、`projector.ts`、`sql.ts`。

每次只追一条行为，例如“运行中追加输入”或“用户拒绝工具”，比一次读完全部工具更容易看清控制关系。

::: warning 常见误区
目录迁移不是机械替换路径。旧 Processor、Storage、Auth 等职责已经拆分，不能把旧代码中的函数名直接套进新版。
:::

## 本章结论

能在新版仓库中找到请求入口、执行核心、协议边界和持久状态。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

HTTP 契约为什么不直接放在 Core 里？

<details><summary>参考答案</summary>

协议描述传输边界，Core 实现领域行为。分开后不同客户端可以共享契约，进程内嵌入也不必依赖 HTTP 服务。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [协议组合与中间件](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) · `packages/protocol/src/api.ts`
- [会话 HTTP 实现](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/handlers/session.ts#L52-L117) · `packages/server/src/handlers/session.ts`
- [执行职责](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/execution.ts#L24-L89) · `packages/core/src/session/execution.ts`
- [Runner 主循环](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/llm.ts#L100-L165) · `packages/core/src/session/runner/llm.ts`
- [事件投影](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/projector.ts#L46-L111) · `packages/core/src/session/projector.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Prompt · 完整组装流程 →](./prompt-assembly.md)
