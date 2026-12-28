---
title: "Command：终端命令与会话命令是两个入口"
description: "分清 CLI 子命令、会话内命令和 Shell 命令的执行位置。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Command：终端命令与会话命令是两个入口

[全书总览](./index.md) · [上一篇](./skill.md) · [下一篇](./scheduler.md)

::: tip 本章学习目标
分清 CLI 子命令、会话内命令和 Shell 命令的执行位置。
:::

<OpenCodeMap active="command" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 三种“命令”

`opencode run` 是 CLI 子命令；会话中的命令由 Core Command 服务注册和执行；shell 工具运行操作系统命令。它们可能串联，但不是同一张注册表。

Core `command.ts` 的 Definition 现在包含 execute 回调，调用输入有 sessionID、结构化 prompt 与 delivery。命令不只是一段模板字符串。内置命令由 `plugin/command.ts` 贡献，配置命令由 `config/plugin/command.ts` 转换，历史格式则经 v1 迁移逻辑整理。

## 从参数到会话工作

`parseArguments` 会处理完整引用的参数和图像占位符，不能简单用空格 split 代替。`session/command.ts` 把命令执行衔接到当前会话；delivery 决定内容怎样进入运行中的工作。

CLI 的命令树在 `cli/src/commands/commands.ts`，启动时在 index.ts 绑定延迟加载的 handler。排查命令不存在，先确认它属于 CLI 树还是会话内 Command 服务。

自定义命令中若包含 Shell 或文件操作，权限要沿最终工具路径理解。命令注册成功并不意味着模板里的所有操作都可无交互执行。

::: warning 常见误区
会话命令、CLI 参数与 shell 引用规则不同，不能相互套用；参数解析也不等于完成权限检查。
:::

## 本章结论

分清 CLI 子命令、会话内命令和 Shell 命令的执行位置。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

输入 /review 与终端运行 opencode run，会走同一注册表吗？

<details><summary>参考答案</summary>

不会。前者进入会话命令域，后者先由 CLI 参数树和 handler 处理，再调用服务。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [命令定义](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/command.ts#L22-L87) · `packages/core/src/command.ts`
- [参数解析](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/command.ts#L107-L120) · `packages/core/src/command.ts`
- [会话衔接](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/command.ts#L11-L38) · `packages/core/src/session/command.ts`
- [配置命令](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/command.ts#L24-L89) · `packages/core/src/config/plugin/command.ts`
- [CLI 命令树](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/commands.ts#L654-L654) · `packages/cli/src/commands/commands.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Automation / Job · 调度与后台任务 →](./scheduler.md)
