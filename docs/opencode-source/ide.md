---
title: "IDE：编辑器扩展、终端与 ACP 的不同接法"
description: "找到当前 VS Code 扩展的位置，并区别终端嵌入与协议客户端。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# IDE：编辑器扩展、终端与 ACP 的不同接法

[全书总览](./index.md) · [上一篇](./acp.md) · [下一篇](./pty.md)

::: tip 本章学习目标
找到当前 VS Code 扩展的位置，并区别终端嵌入与协议客户端。
:::

<OpenCodeMap active="ide" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 编辑器集成不在旧 ide 目录

官方仓库保留 `sdks/vscode/src/extension.ts`。扩展会查找已有 OpenCode 终端，或新建终端运行 `opencode`；启动时设置 `OPENCODE_CALLER=vscode`。它不是把 Core 整体装进扩展进程。

扩展提供打开终端、打开新终端和插入活动文件引用等命令。活动文件使用工作区相对路径，选区会转换成从 1 开始的行号，并处理“选区结束在下一行行首”的边界。

## 文件提及只是上下文入口

插入 `@文件路径#行号` 能帮助会话定位内容，但引用本身不表示文件已读、已获写权限或已经被模型使用。后续仍要经过用户输入、附件或工具处理链。

更完整的编辑器 Agent 接口还可通过 [ACP](./acp.md) 建立。终端扩展与 ACP 客户端的能力、状态同步和交互方式不能互相推定。

## 阅读与验证范围

本章核对的是仓库扩展源码与 CLI/ACP 入口，没有启动 VS Code 实测快捷键，也不保证旧书截图和当前扩展 UI 一致。若排查按键无反应，先确认编辑器命令注册，再确认终端可执行文件与服务连接。

::: warning 常见误区
“IDE 集成”不意味着编辑器 API 能越过工具权限；文件提及也不是读取完成的证据。
:::

## 本章结论

找到当前 VS Code 扩展的位置，并区别终端嵌入与协议客户端。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

扩展插入了文件行号，是否说明模型已收到文件内容？

<details><summary>参考答案</summary>

不能。那只是定位信息，内容还需要后续输入物化或读取工具进入上下文。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [命令注册与终端](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/sdks/vscode/src/extension.ts#L8-L73) · `sdks/vscode/src/extension.ts`
- [文件选区引用](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/sdks/vscode/src/extension.ts#L64-L102) · `sdks/vscode/src/extension.ts`
- [默认 CLI 入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/default.ts#L20-L85) · `packages/cli/src/commands/handlers/default.ts`
- [另一种客户端接法](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/acp/agent.ts#L26-L91) · `packages/cli/src/acp/agent.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：PTY · 伪终端 →](./pty.md)
