---
title: "CLI：命令树、延迟 Handler 与服务连接"
description: "从新版启动文件找到命令定义、业务处理器和连接方式。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# CLI：命令树、延迟 Handler 与服务连接

[全书总览](./index.md) · [上一篇](./scheduler.md) · [下一篇](./server.md)

::: tip 本章学习目标
从新版启动文件找到命令定义、业务处理器和连接方式。
:::

<OpenCodeMap active="cli" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 当前入口在 packages/cli

`packages/cli/src/index.ts` 初始化运行时，组装 Commands 与延迟加载的 Handlers，再用 Effect 的运行环境启动。旧书的 yargs 入口与 `packages/opencode/src/cli/cmd` 路径不再适用。

命令规格放在 `commands/commands.ts`，具体执行放在 `commands/handlers/`。这种分离让帮助、参数定义与实际处理共享一棵命令树，同时避免启动时加载全部功能。

## 运行和服务是不同生命周期

`run` 处理非交互输入，`serve` 启动服务，`service` 子命令管理后台服务，默认入口负责用户交互连接。`services/server-connection.ts` 与 `server-process.ts` 解释客户端如何找到或启动服务；不要认为每开一个 UI 就新建一套会话数据库。

源码中可见 models、auth、mcp、plugin、session、machine、pair 等命令。它们的精确参数以固定提交的 Commands 为准；旧书里的命令不保证原样保留。

## 启动时还做了什么

入口合并大小写两种 NO_PROXY，避免本地服务走代理；记录日志前会遮蔽特定参数值；服务、全局路径、观察性和退出处理以 Layer 组装。排查“模型没调用”应先区分参数解析失败、服务连接失败与 Core 执行失败。

开发入口在仓库 package.json 的 `dev` 脚本。当前锁定 packageManager 为 Bun 1.4.4；本书没有在当前环境安装并启动整套上游工程。

::: warning 常见误区
源码包版本、CLI 编译通道和本机已安装二进制不一定相同。复现时先固定提交，再核对实际命令版本。
:::

## 本章结论

从新版启动文件找到命令定义、业务处理器和连接方式。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么命令定义与 handler 要分开读？

<details><summary>参考答案</summary>

定义回答参数和入口是什么，handler 回答实际调用哪项服务；只有两者结合才能追到运行链路。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [启动与延迟处理器](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/index.ts#L67-L132) · `packages/cli/src/index.ts`
- [命令规格](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/commands.ts#L654-L654) · `packages/cli/src/commands/commands.ts`
- [服务连接](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/services/server-connection.ts#L27-L92) · `packages/cli/src/services/server-connection.ts`
- [仓库运行条件](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/package.json#L8-L73) · `package.json`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Server · HTTP 服务 →](./server.md)
