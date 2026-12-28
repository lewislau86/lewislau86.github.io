---
title: "ACP：客户端协议到会话服务的翻译层"
description: "理解新版 ACP 的能力协商、内容转换、权限与交互适配。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# ACP：客户端协议到会话服务的翻译层

[全书总览](./index.md) · [上一篇](./server.md) · [下一篇](./ide.md)

::: tip 本章学习目标
理解新版 ACP 的能力协商、内容转换、权限与交互适配。
:::

<OpenCodeMap active="acp" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## ACP 在 CLI 包中实现

`packages/cli/src/acp/` 是当前协议适配目录。CLI 的 acp handler 负责启动，agent、service、sessions、prompt、turn 等文件负责把客户端操作接到 OpenCode 服务。

ACP 不是 MCP。前者连接编辑器等 Agent 客户端，后者向 Agent 提供工具和资源。它们在同一次工作里可以共存，但消息类型和授权交互不同。

## 不只是转发文本

适配层要转换文件与消息内容、会话标识、模型和模式选项、工具更新、用户授权以及表单交互。`permission.ts`、`elicitation.ts` 与 `translate.ts` 分别解释这些转换。

`capabilities.ts` 从客户端声明解析 child session updates、form elicitation、compaction 等能力。不能假定每个客户端都能显示完整表单或所有子会话更新；不支持的能力需要在适配层处理。

## 一轮执行怎样闭合

从 `acp/prompt.ts` 和 `turn.ts` 观察输入提交，再沿会话更新检查输出、工具状态与终态。取消也必须传到服务端，并将待答复交互结算，不能只关闭本地文本流。

原书中位于旧单包的 ACP 示例保存在下载归档。本章当前入口以固定源码链接为准，具体协议版本还受该包依赖与协商结果约束。

::: warning 常见误区
ACP 适配成功不等于所有客户端能力都已实现。能力协商、用户交互和取消路径要分开核对。
:::

## 本章结论

理解新版 ACP 的能力协商、内容转换、权限与交互适配。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

ACP 与 MCP 在同一 Agent 中分别连接哪一侧？

<details><summary>参考答案</summary>

ACP 面向使用 Agent 的客户端；MCP 面向供 Agent 使用的工具、提示与资源服务。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [ACP 启动](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/acp.ts#L13-L59) · `packages/cli/src/commands/handlers/acp.ts`
- [协议 Agent](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/acp/agent.ts#L26-L91) · `packages/cli/src/acp/agent.ts`
- [能力协商](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/acp/capabilities.ts#L7-L17) · `packages/cli/src/acp/capabilities.ts`
- [权限转换](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/acp/permission.ts#L47-L112) · `packages/cli/src/acp/permission.ts`
- [轮次管理](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/acp/turn.ts#L38-L103) · `packages/cli/src/acp/turn.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：IDE · 编辑器集成 →](./ide.md)
