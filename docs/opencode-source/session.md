---
title: "Session：输入队列、执行协调与模型步骤"
description: "分清输入接纳、执行占有、模型步骤和事件投影四种职责。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Session：输入队列、执行协调与模型步骤

[全书总览](./index.md) · [上一篇](./effect-runtime.md) · [下一篇](./tool.md)

::: tip 本章学习目标
分清输入接纳、执行占有、模型步骤和事件投影四种职责。
:::

<OpenCodeMap active="session" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Session 是领域对象，Runner 是执行者

新版的入口是 `packages/core/src/session.ts`，它对外提供创建、查询、输入、取消、分叉、压缩等能力。不要再从旧 `session/index.ts` 寻找全部实现；具体工作已经拆到 `session/` 下的服务中。

| 模块 | 负责的边界 | 阅读时的问题 |
| --- | --- | --- |
| `prompt.ts`、`inbox.ts` | 整理并接纳输入 | 输入何时被持久记录？ |
| `execution.ts`、`run-coordinator.ts` | 唤醒、执行占有、中断 | 同一会话能否重复启动？ |
| `runner/llm.ts` | 步骤循环与恢复决策 | 下一步该接纳什么工作？ |
| `runner/step.ts` | 单次请求、流、工具与收尾 | 一次尝试怎样结束？ |
| `event.ts`、`projector.ts`、`store.ts` | 事实、投影、查询 | UI 显示的数据来自哪里？ |

![从持久输入到模型步骤，再回到事件和历史的会话执行图。](/opencode-source/figures/tool-loop.svg)

## 输入怎样进入当前工作

`SessionPrompt.prepare` 会等待插件激活，触发 `session.prompt` 钩子，然后物化附件与技能。它返回 Inbox 项，默认 delivery 是 `steer`；后续接纳与唤醒由会话层继续完成。不能把 prepare 返回当成工具或模型调用完成。

Inbox 区分排队输入、引导当前执行的输入和压缩、移动等控制工作。Runner 的 `reach()` 决定某个边界能取什么：执行到一半的步骤边界只接纳适合的工作，继续旧轮次时不会任意吞掉下一轮排队提示。这是“任务还在跑时用户又发了一句”能够被正确处理的基础。

## Execution 怎样避免重复 drain

`SessionExecution` 将 Session ID 路由到选定实例的 Runner。`wake` 会记录 doorbell 并尝试启动，`poke` 只检查已有 doorbell；多个唤醒可以合并。`resume` 在空闲时启动，已有执行时加入当前执行。

`interrupt` 返回表示中断已被接纳，清理仍可能在执行 Fiber 中继续。需要等到本进程不再拥有该会话的执行，调用方应使用 `awaitIdle`。这两个时点对停止按钮、服务退出和后续重启都很重要。

## 一步内部：先准备，再尝试，再决定是否继续

`runner/llm.ts` 的 `runStep` 等待插件状态稳定，选择 Agent、模型、工具与历史，并检查是否需要压缩。压缩完成后重新加载上下文；它不是简单截掉数组前几条。

`SessionModelRequest.baseTranscript` 组装基础请求，`context.request.primary` 允许上下文与模型请求钩子参与，`SessionStep.attempt` 才真正消费 AI 流事件、调度工具并发布状态。步骤结果包含 Completed、Retry、RecoverFull、TrimMedia、OutputLimit 等分支，Runner 根据原因继续或结束。

重试也有边界：一次尝试已产生的持久输出、工具副作用和可恢复的模型错误不能一概当作“从头再来”。阅读恢复分支时，结合 `runner/retry.ts` 与步骤事件检查。

## 消息、事件与压缩

消息类型在 Schema 包定义，Core 负责存取和投影。会话、消息、部件等数据以 SQLite 表保存；Bus 的事件日志可支持重放和追赶订阅，但日志载荷是否保留由宿主的 persist 选项决定，默认不可推定为已开启。旧书中的 `storage/session/<id>/info.json` 不再是本章的当前存储模型。

压缩另由 `session/compaction.ts` 管理，包括估算、自动与手动压缩、后台预计算等。正文不沿用旧快照的固定 token 常量；当前阈值还受模型能力与配置影响。继续阅读 [Storage](./storage.md) 与 [Prompt](./prompt-assembly.md) 可分别看到持久与请求两侧。

## 历史留存、回读与活动上下文

会话持久化不代表全部消息每次都进入模型。压缩后活动历史按边界重建；需要原始证据时可用 search 定位、read 展开压缩前的消息。先读[记忆全景](./memory-overview.md)，再对照[历史检索](./session-search.md)和[上下文压缩](./context-compaction.md)。

::: warning 常见误区
事件重放、工具恢复和重新调用模型是不同过程。不要把可重启执行解释为每个工具都可安全重复执行。
:::

## 本章结论

分清输入接纳、执行占有、模型步骤和事件投影四种职责。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 interrupt 完成后还可能需要 awaitIdle？

<details><summary>参考答案</summary>

interrupt 只保证停止请求被接纳；工具取消、事件结算和资源释放仍在执行 Fiber 中发生。awaitIdle 等待本进程的执行占有结束。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [Session 对外接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session.ts#L138-L203) · `packages/core/src/session.ts`
- [输入整理与默认 delivery](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/prompt.ts#L34-L99) · `packages/core/src/session/prompt.ts`
- [Inbox 接纳边界](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/index.ts#L42-L63) · `packages/core/src/session/runner/index.ts`
- [唤醒与中断语义](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/execution.ts#L24-L89) · `packages/core/src/session/execution.ts`
- [上下文、压缩与步骤循环](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/llm.ts#L311-L376) · `packages/core/src/session/runner/llm.ts`
- [单次尝试](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/step.ts#L81-L146) · `packages/core/src/session/runner/step.ts`
- [上游执行测试，供对照阅读](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/test/session-execution.test.ts#L90-L155) · `packages/core/test/session-execution.test.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Tool · 工具 →](./tool.md)
