---
title: "Share：保留字段、历史服务与当前导出路径"
description: "识别分享功能的兼容痕迹，并用当前可追踪的导出实现阅读数据外发。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Share：保留字段、历史服务与当前导出路径

[全书总览](./index.md) · [上一篇](./shell.md) · [下一篇](./project.md)

::: tip 本章学习目标
识别分享功能的兼容痕迹，并用当前可追踪的导出实现阅读数据外发。
:::

<OpenCodeMap active="share" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 当前不能继续照搬旧 Share API

本次固定提交没有原书 `packages/opencode/src/share` 模块，也没有在当前 Protocol API 组合中找到同名分享 Group。仓库仍保留 `share` 配置字段、数据库 share_url 列，以及 `services/legacy/src/share.ts` 等历史实现。它们的存在不能单独证明新版主链路启用了同一种公开分享服务。

因此本章不再展示旧 `Share.create`、固定外发地址或旧路由作为现行用法。原书完整内容保存在下载归档，可用于历史比较。

## 当前可追踪的替代阅读入口：会话导出

CLI 的 `commands/handlers/session/export.ts` 调用 `client.experimental.session.export`，并传递 sanitize 选项。Core `session/transfer.ts` 负责相应传输格式；它与发出公开分享链接不是一回事。

研究数据外发时，先确认导出范围、脱敏选择与输出位置，再检查接收方。字段叫 sanitize 也不能自动证明所有私人文件和业务信息都已移除，必须看具体实现与测试。

## 如何判断一个旧功能是否仍生效

按“Schema → 配置归一化 → 注册/Handler → 业务调用 → 测试”追完整链路。只有 Schema 或数据库列的命中，只能记录为兼容或持久化痕迹，不能升级为当前运行能力。

这里的结论限于固定提交的主协议与 Core/CLI 链路；没有据此推断所有桌面、云端和历史服务都不存在分享行为。

::: warning 常见误区
保留配置键或数据库列，不等于功能在当前主执行链路生效；导出 JSON 也不等于发布公开链接。
:::

## 本章结论

识别分享功能的兼容痕迹，并用当前可追踪的导出实现阅读数据外发。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为何看到 share_url 列仍不能照抄旧 Share.create？

<details><summary>参考答案</summary>

列可能为历史数据兼容保留。必须找到当前注册、协议和调用者，才能确认现行行为。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [分享配置字段](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config.ts#L43-L108) · `packages/schema/src/config.ts`
- [兼容存储列](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/sql.ts#L56-L121) · `packages/core/src/session/sql.ts`
- [当前导出入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/session/export.ts#L71-L84) · `packages/cli/src/commands/handlers/session/export.ts`
- [传输与脱敏实现](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/transfer.ts#L42-L107) · `packages/core/src/session/transfer.ts`
- [当前协议组合](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) · `packages/protocol/src/api.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Project · 项目识别 →](./project.md)
