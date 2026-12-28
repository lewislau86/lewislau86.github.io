---
title: "Code Mode：把工具组合成一次受控执行"
description: "理解 execute、嵌套权限、任务挂起与恢复如何进入新版工具系统。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Code Mode：把工具组合成一次受控执行

[全书总览](./index.md) · [上一篇](./tool.md) · [下一篇](./provider.md)

::: tip 本章学习目标
理解 execute、嵌套权限、任务挂起与恢复如何进入新版工具系统。
:::

<OpenCodeMap active="codemode" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 为什么增加这一章

原书没有覆盖当前 Code Mode 主体。新版工具系统可以把部分工具作为脚本内调用，由 execute 一次组织多项工作，减少模型为每个读取单独往返。它仍依赖工具注册表、权限与会话事件。

Core 的 `codemode/tool.ts` 组装执行能力，catalog、repl、snapshots、job-run、execution 等文件分别处理目录、脚本状态和后台恢复。公开执行运行时还有 `packages/codemode` 包，本章关注 Core 如何接入它。

## 脚本中调用，不是绕过执行器

Tool.snapshot 根据 policy 与 mode 建立本轮工具清单。Code Mode 的内部调用仍经注册表处理输入、权限状态与插件 hook；`Permission.nested` 让嵌套调用的批准请求关联到父调用行。

full Code Mode 还可提供受控文件、fetch 和 API 能力，它们经 Environment、FileAccess 等适配，不应被当作宿主完整全局对象。是否启用由 Flag 与配置决定。

## 并发与依赖

独立调用可并行，依赖前一步结果的操作必须顺序执行。把读文件和基于该文件修改的动作同时发出，会让执行结果依赖时序；脚本并不自动推断业务依赖。

系统提示也根据工具形态调整操作指导。`SessionModelRequest` 在检测到 full Code Mode 的 execute 时，会调整相应并行提示。

## durable 与恢复边界

某些工具有 start、wait、cancel 阶段，可随脚本挂起和宿主 handoff 管理。保存运行快照、恢复 wait 与重新执行副作用是不同动作。没有恢复契约的工具不能因为在脚本里就自动获得 exactly-once 保证。

本章没有把实验开关下的能力承诺为所有发布包默认开启；验证开关来源见 [Flag](./flag.md)。

::: warning 常见误区
一次 execute 可以包含多个操作，但仍需逐项授权和正确依赖顺序；恢复脚本不保证任意外部副作用恰好发生一次。
:::

## 本章结论

理解 execute、嵌套权限、任务挂起与恢复如何进入新版工具系统。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 Code Mode 中的嵌套工具还需要独立权限请求？

<details><summary>参考答案</summary>

脚本只是组合执行形式，实际资源与副作用仍属于具体工具，必须按参数检查并可追溯到父调用。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [工具快照与 mode](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool.ts#L101-L166) · `packages/core/src/tool.ts`
- [内部工具运行契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/codemode/tool.ts#L91-L156) · `packages/core/src/codemode/tool.ts`
- [嵌套批准关联](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission.ts#L203-L268) · `packages/core/src/permission.ts`
- [提示词适配](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/model-request.ts#L471-L536) · `packages/core/src/session/model-request.ts`
- [脚本运行快照](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/codemode/snapshots.ts#L46-L78) · `packages/core/src/codemode/snapshots.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Provider · 模型连接 →](./provider.md)
