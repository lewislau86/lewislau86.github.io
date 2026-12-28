---
title: "Installation：版本、通道与更新流程"
description: "分清源码提交、包版本、编译版本和用户实际安装产物。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Installation：版本、通道与更新流程

[全书总览](./index.md) · [上一篇](./global.md) · [下一篇](./bun.md)

::: tip 本章学习目标
分清源码提交、包版本、编译版本和用户实际安装产物。
:::

<OpenCodeMap active="installation" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 不再围绕旧 Installation 单模块

新版版本信息集中在 `cli/src/version.ts`，升级入口是 `commands/handlers/upgrade.ts`，更新服务在 `services/updater.ts` 等文件，打包脚本则位于仓库 script/ 与各包 script/。

根 package.json 的版本为 2.6.7，但本书固定的是该版本发布之后的 dev 提交。包版本不等于源码内容完全对应同一个 release；获取最新代码时必须同时记录 SHA。

## 编译通道会改变行为

version.ts 从构建常量获得 version、channel 和 artifact，未注入时会退到 local 等开发值。开关默认、数据库文件名与更新路径都可能受 channel 影响。

因此故障报告至少要区分：源仓库 SHA、安装二进制版本、构建通道与平台。只提供“最新版”无法复现。

## 更新不是一条通用替换命令

升级 handler 与 Updater 根据安装和服务状态协调更新，桌面与 CLI 的产物也有各自流程。本章没有执行安装、替换用户二进制或重启真实 OpenCode 服务，只核对了实现入口。

阅读构建脚本时先确认目标产物和平台，不把从源码启动成功视为可分发安装包验收通过。

::: warning 常见误区
dev HEAD 的 package.json 仍可能与 latest release 同号，必须用固定提交区分实际内容。
:::

## 本章结论

分清源码提交、包版本、编译版本和用户实际安装产物。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么版本号同为 2.6.7，源码行为仍可能不同？

<details><summary>参考答案</summary>

开发分支可在发布后继续提交而暂不改包版本；完整 SHA 才能锁定本书分析的具体内容。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [构建版本与通道](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/version.ts#L8-L28) · `packages/cli/src/version.ts`
- [升级入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/upgrade.ts#L10-L75) · `packages/cli/src/commands/handlers/upgrade.ts`
- [更新服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/services/updater.ts#L111-L176) · `packages/cli/src/services/updater.ts`
- [根包版本](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/package.json#L5-L70) · `package.json`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Bun · 运行时封装 →](./bun.md)
