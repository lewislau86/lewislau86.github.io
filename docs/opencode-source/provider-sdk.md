---
title: "Client、SDK 与 Provider SDK：三个不同的 SDK"
description: "找到当前远程客户端、进程内嵌入和模型兼容桥接的入口。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Client、SDK 与 Provider SDK：三个不同的 SDK

[全书总览](./index.md) · [上一篇](./format.md) · [下一篇](./config.md)

::: tip 本章学习目标
找到当前远程客户端、进程内嵌入和模型兼容桥接的入口。
:::

<OpenCodeMap active="provider-sdk" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 先纠正旧附录的范围

原书这一页是旧 Copilot 兼容包的英文 README。新版将 Provider 接入、HTTP 客户端和进程内 SDK 明确分开，旧附录已保存在原书 zip；本页改为中文入口说明，避免把一个模型兼容包当成整个 OpenCode SDK。

![Client 面向 HTTP，SDK 可组装进程内运行，Provider package 面向模型协议。](/opencode-source/figures/service-boundary.svg)

| 包 | 面向谁 | 重点源码 |
| --- | --- | --- |
| `@opencode/client` | 访问已经运行的服务 | `src/promise`、`src/effect`、生成 API |
| `@opencode/sdk` | 在程序中创建和控制 OpenCode 宿主 | `src/opencode.ts`、`src/effect/opencode.ts` |
| `@opencode/plugin` | 给宿主扩展领域能力与 hook | Promise / Effect API |
| `@opencode/ai` provider 包 | 访问具体模型协议 | `providers/`、`protocols/` |

## Client 与协议共同演进

Client 包导出 Promise、Effect、Solid 等入口，API 类型来自生成流程。对照 Protocol 的路径与错误类型，比复制旧版手写 fetch 更容易保持一致。生成代码并非本书手改的教程实验。

## SDK 是宿主组装层

SDK 引用 Core、Server、Client 和 Plugin 等包，提供创建运行实例的封装，还支持环境与运行时相关入口。读取它时要同时看创建选项、资源释放与持久化配置；内存实例不能自动等同于 CLI 后台服务。

Provider 的 AISDK 桥接则是在模型执行侧适配包与协议，和 OpenCode 的 HTTP 客户端没有直接替代关系。故障时先说清“哪个 SDK 连接哪一侧”，再定位。

::: warning 常见误区
OpenCode SDK、HTTP Client 与模型 provider SDK 解决不同问题，旧包名和旧生成接口不可混用。
:::

## 本章结论

找到当前远程客户端、进程内嵌入和模型兼容桥接的入口。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

已经有 HTTP 服务时，为什么通常先读 Client 而不是直接组装 Core？

<details><summary>参考答案</summary>

Client 通过协议访问现有宿主，不必在调用方再创建一套 Core 生命周期、插件与数据库。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [Client 公开入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/client/package.json#L18-L64) · `packages/client/package.json`
- [SDK 公开入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/sdk/package.json#L18-L51) · `packages/sdk/package.json`
- [Promise 宿主封装](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/sdk/src/opencode.ts#L11-L42) · `packages/sdk/src/opencode.ts`
- [Effect 宿主封装](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/sdk/src/effect/opencode.ts#L46-L62) · `packages/sdk/src/effect/opencode.ts`
- [Provider 兼容桥接](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/aisdk-native.ts#L7-L72) · `packages/core/src/aisdk-native.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Config · 配置加载 →](./config.md)
