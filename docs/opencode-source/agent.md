---
title: "Agent：行为配置与插件贡献的角色"
description: "理解 Agent 注册、默认选择和子 Agent 边界，不把角色名等同于权限保证。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Agent：行为配置与插件贡献的角色

[全书总览](./index.md) · [上一篇](./ai-runtime.md) · [下一篇](./permission.md)

::: tip 本章学习目标
理解 Agent 注册、默认选择和子 Agent 边界，不把角色名等同于权限保证。
:::

<OpenCodeMap active="agent" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Agent 本身不是另一个模型进程

`core/src/agent.ts` 维护 Agent 领域状态，提供 get、resolve、select、list 等接口。Agent 描述 system、模型相关设置、权限、步数与显示属性；运行仍由 Session 与 Runner 完成。

内置角色由 `plugin/agent.ts` 通过 transform 贡献。默认 ID 为 `build`；`general` 与 `explore` 是子 Agent；title、summary、compaction 等内部角色还参与辅助请求。计划行为另看 `plugin/plan.ts`，不能只凭旧角色清单判断完整功能。

## 默认 Agent 怎样选择

选择逻辑先尝试配置指定且可选择的 Agent，再找 build，再从已有角色中找可选项。隐藏或 `mode: subagent` 的角色不会成为普通默认主 Agent。`select` 还保留请求的 ID 与可能缺失的信息，让上层决定如何报告不存在的角色。

## 配置、注册与运行上下文

`State.create` 在读取时按注册顺序应用 transform，并从新的空状态重建。内置插件、用户配置与扩展插件共同贡献角色；卸载某插件后，其 Scope 管理的贡献可以移除。

`explore` 的 system 要求只读研究，同时 permissions 限制可达工具。两者作用不同：提示词表达意图，执行权限形成应用控制。即使开放 shell 供搜索，也要继续阅读命令扫描和具体资源策略。

子 Agent 相关任务要同时看 `tool/plugin/subagent.ts`、`session/subagent-job.ts` 与 Job：父子关系、后台报告与恢复都不由 Agent.Info 一项完成。Code Mode 的 agent 调用还受功能开关影响。

::: warning 常见误区
角色写着“只读”不构成操作系统隔离保证。判断可执行操作需要看实际权限、工具执行器和环境。
:::

## 本章结论

理解 Agent 注册、默认选择和子 Agent 边界，不把角色名等同于权限保证。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 subagent 角色不会被选为默认主 Agent？

<details><summary>参考答案</summary>

默认选择显式过滤子 Agent 和隐藏角色。它们服务于委派或内部请求，与用户常规选择入口不同。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [默认角色选择](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/agent.ts#L53-L115) · `packages/core/src/agent.ts`
- [内置角色注册](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/agent.ts#L53-L118) · `packages/core/src/plugin/agent.ts`
- [子 Agent 工具](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/subagent.ts#L60-L125) · `packages/core/src/tool/plugin/subagent.ts`
- [子 Agent Job](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/subagent-job.ts#L16-L81) · `packages/core/src/session/subagent-job.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Permission · 权限 →](./permission.md)
