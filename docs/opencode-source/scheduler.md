---
title: "从 Scheduler 到 Automation、Job 与执行协调"
description: "把定时触发、后台任务和当前会话执行分别定位到新版服务。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# 从 Scheduler 到 Automation、Job 与执行协调

[全书总览](./index.md) · [上一篇](./command.md) · [下一篇](./cli.md)

::: tip 本章学习目标
把定时触发、后台任务和当前会话执行分别定位到新版服务。
:::

<OpenCodeMap active="scheduler" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 旧目录没有一对一替代

当前 Core 中没有原书那个 scheduler 模块。新版至少要分清三件事：Automation 管理定时或事件触发的工作，Job 管理运行中的后台任务，SessionExecution 管理会话 drain 的启动和停止。

| 问题 | 现在看哪里 |
| --- | --- |
| 到时运行、暂停或恢复一个自动化 | `automation.ts`、`automation/` |
| 等一个任务、放到后台、取消或接收完成通知 | `job.ts`、`job/` |
| 唤醒某个会话并避免重复执行 | `session/execution.ts`、`run-coordinator.ts` |
| 重启后如何恢复某类工作 | 各自的 SQL、恢复描述与执行实现 |

## Automation 的生命周期

Automation 提供 create、update、pause、resume、runNow、remove、tick 等操作。timer 自动化可以立即试跑且不改变原日程，event watch 的语义不同，不能统一当作 cron。

服务重新读取配置与持久状态，决定是否可运行、何时再试以及是否过期。无人值守检查与后续会话提示并非同一权限上下文；需要询问用户的操作不会因为定时器触发就自动获准。

## Job 不是可随意重跑的 Promise

Job 记录后台工作、进度、等待、取消及完成通知。部分任务携带恢复描述，可在重启后重新水合到运行注册表；子 Agent 还有报告与确认状态。恢复能力取决于具体任务契约。

读旧书调度示例时，可以保留“触发与执行分离”的思想，接口应从本章固定源码重新查，不使用旧 Scheduler.register 的写法。

::: warning 常见误区
Automation、Job 与 SessionExecution 都涉及时间和并发，却有不同持久状态与所有权。不能合并成一个全局定时器理解。
:::

## 本章结论

把定时触发、后台任务和当前会话执行分别定位到新版服务。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

后台 Job 与 timer Automation 的主要差别是什么？

<details><summary>参考答案</summary>

Automation 描述何时、为何触发；Job 描述已经运行的工作及其等待、进度、取消与结果。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [自动化生命周期](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/automation.ts#L111-L176) · `packages/core/src/automation.ts`
- [后台任务接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/job.ts#L195-L260) · `packages/core/src/job.ts`
- [会话执行协调](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/execution.ts#L24-L89) · `packages/core/src/session/execution.ts`
- [无人值守权限](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission.ts#L81-L146) · `packages/core/src/permission.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：CLI · 命令行 →](./cli.md)
