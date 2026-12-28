---
title: "MCP：连接生命周期、工具、资源与能力协商"
description: "从新版 MCP 连接接口理解外部能力如何进入会话。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# MCP：连接生命周期、工具、资源与能力协商

[全书总览](./index.md) · [上一篇](./auth.md) · [下一篇](./plugin.md)

::: tip 本章学习目标
从新版 MCP 连接接口理解外部能力如何进入会话。
:::

<OpenCodeMap active="mcp" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## MCP 已是独立服务体系

当前入口在 `core/src/mcp/index.ts`，连接适配主要看 `mcp/client.ts`，外部工具封装在 `tool/mcp.ts`。配置通过 config/plugin/mcp.ts 贡献，模型工具最终仍进入本轮 Tool 快照。

连接接口支持 tools、prompts、resources、resource templates、工具调用和资源读取，并订阅服务能力变化。连接关闭要释放传输与子进程，不能只从 UI 列表删一行。

## 本地服务也要问“本地于谁”

stdio 进程经 Location 的 Environment 启动，所以可以运行在该 Location 的目标环境，而非一律在服务端宿主机。工作目录、roots 与子进程变量需要沿连接参数确认。

远程服务还有认证、会话过期、重新连接与状态变化。工具调用结果同时保留模型内容和供 MCP App 使用的 blocks 等信息，不能只读取一个 text 字段。

## 新能力要看协商，不只看源码存在

client.ts 同时处理旧 initialize 握手与较新的协议路径，Connection 暴露实际协商的 protocolVersion。MCP Events、Skills、Apps 在源码中标注实验能力，并有对应启用条件；不能把 dev 分支存在这些接口写成所有服务器都支持。

外部服务发起 elicitation 时还要进入表单或认证交互，不能把需求直接当作模型输出执行。调用是否授权继续由 Tool/Permission 及具体资源路径决定。

::: warning 常见误区
MCP 连通只证明连接可建立；能力清单、协议协商、用户授权和实际工具执行都需要继续确认。
:::

## 本章结论

从新版 MCP 连接接口理解外部能力如何进入会话。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

stdio MCP 服务是否必然在 OpenCode server 的宿主机运行？

<details><summary>参考答案</summary>

不必然。当前连接代码通过 Location 的 Environment 启动，应按所选环境确认执行位置。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [MCP 服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/mcp/index.ts#L212-L277) · `packages/core/src/mcp/index.ts`
- [连接能力与协商](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/mcp/client.ts#L306-L371) · `packages/core/src/mcp/client.ts`
- [环境与连接生命周期](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/mcp/client.ts#L419-L484) · `packages/core/src/mcp/client.ts`
- [工具封装](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/mcp.ts#L37-L102) · `packages/core/src/tool/mcp.ts`
- [配置注册](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/mcp.ts#L42-L61) · `packages/core/src/config/plugin/mcp.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Plugin · 插件 →](./plugin.md)
