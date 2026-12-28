---
title: "Global：路径解析、服务注入与运行时差异"
description: "找到新版数据、缓存、配置与临时目录的真实来源。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Global：路径解析、服务注入与运行时差异

[全书总览](./index.md) · [上一篇](./flag.md) · [下一篇](./installation.md)

::: tip 本章学习目标
找到新版数据、缓存、配置与临时目录的真实来源。
:::

<OpenCodeMap active="global" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Global 移到 Util

`packages/util/src/global.ts` 定义 home、data、cache、config、state、tmp、bin、log、repos 等路径，并提供可注入的服务。Core 不再独占旧 global 模块。

普通宿主的 roots 采用 XDG 环境变量或 home 下的默认目录；bin 位于 cache 下，log 和 repos 位于 data 下。CLI 可以通过 OPENCODE_CONFIG_DIR 改配置根，嵌入宿主也能用 layerWith 覆盖路径。

## 静态 Path 与实际服务

Path 提供默认解析值，Service 在获取时创建必要目录并规范化 tmp。需要比较临时路径时应使用已获取服务中的值，不能任意混用未规范化的默认字符串。

workerd 使用条件导入的 roots 实现，不是有完整用户 home 的普通机器。部署在不同运行时，路径与持久化承载都需要重新确认。

## 与数据库和快照衔接

Global.data 为常见本地数据提供根，具体数据库文件由宿主选择；Snapshot、Blob 等又有自己的组织方式。因此“数据在 Global.data”只是定位起点，不是完整目录清单。

排查本地路径可从 CLI debug paths 的实现追到 Global 服务，但不要据旧书的 macOS 路径去删除或迁移文件。

::: warning 常见误区
默认路径、被注入的服务路径和远端 Environment 路径可能不同，不能用一条本机目录覆盖解释。
:::

## 本章结论

找到新版数据、缓存、配置与临时目录的真实来源。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么某个 SDK 实例的数据不一定出现在 CLI 默认目录？

<details><summary>参考答案</summary>

宿主能注入 Global 路径并选择数据库，SDK 生命周期与 CLI 后台服务可相互独立。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [默认路径与服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/global.ts#L15-L80) · `packages/util/src/global.ts`
- [创建与 tmp 规范化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/global.ts#L63-L86) · `packages/util/src/global.ts`
- [XDG 根](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/global-roots.ts#L11-L19) · `packages/util/src/global-roots.ts`
- [workerd 根](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/global-roots.workerd.ts#L7-L16) · `packages/util/src/global-roots.workerd.ts`
- [CLI 路径入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/debug/paths.ts#L8-L23) · `packages/cli/src/commands/handlers/debug/paths.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Installation · 安装信息 →](./installation.md)
