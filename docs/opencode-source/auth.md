---
title: "Auth：凭证、集成连接与服务认证"
description: "把模型账户凭证与访问 OpenCode 服务的认证分开理解。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Auth：凭证、集成连接与服务认证

[全书总览](./index.md) · [上一篇](./worktree.md) · [下一篇](./mcp.md)

::: tip 本章学习目标
把模型账户凭证与访问 OpenCode 服务的认证分开理解。
:::

<OpenCodeMap active="auth" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 旧 auth.json 模型不再覆盖当前系统

模型账户主要由 `core/src/credential.ts`、`integration.ts` 和 oauth 路径管理。Credential 支持 key、oauth 与 external 值，允许同一 Integration 有多个记录并选择激活项。

数据以数据库服务保存。旧 auth.json 仍可能出现在迁移路径，但不能继续把它写成新版唯一凭证存储。初始化内存或注入数据库时也不会自动导入用户旧凭证。

## 集成与凭证为什么分开

Integration 描述登录方式、环境变量接入与连接，Credential 保存具体认证值和账户 metadata。Provider 的可用性通过集成与连接状态决定，不能把任意 token 都直接写到模型 options。

刷新失败也不是随意切换另一个账户的理由。`invalidated` 的语义是保留被选记录并标记不可用，直到重新登录替换；这能避免用户在不知情时切到账户 B。

## 另一条认证线：Server

`server/src/auth.ts` 与 Authorization 中间件处理进入 OpenCode 服务的连接。服务密码、配对与票据属于这一侧，和模型 API Key、OAuth refresh token 不同。

CLI 的 auth handlers 提供登录、导出、导入与切换等入口。排查故障时先确认是连不上 OpenCode，还是 OpenCode 连不上 provider，再决定追哪条实现。

::: warning 常见误区
凭证持久保存不自动等于操作系统密钥链加密；服务连接认证也不能替代模型账户授权。
:::

## 本章结论

把模型账户凭证与访问 OpenCode 服务的认证分开理解。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

OAuth 刷新被拒绝后，为何不直接使用另一个已有账户？

<details><summary>参考答案</summary>

那可能违背用户选择，影响计费和组织边界。当前实现保留选中记录但使其不可用，等待明确重新登录。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [刷新失败后的状态](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/credential.ts#L40-L105) · `packages/core/src/credential.ts`
- [凭证管理接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/credential.ts#L58-L123) · `packages/core/src/credential.ts`
- [接入与连接](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/integration.ts#L195-L260) · `packages/core/src/integration.ts`
- [旧凭证导入范围](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/database/database.ts#L33-L98) · `packages/core/src/database/database.ts`
- [服务认证配置](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/auth.ts#L11-L76) · `packages/server/src/auth.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：MCP · 外部工具协议 →](./mcp.md)
