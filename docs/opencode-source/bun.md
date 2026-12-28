---
title: "Bun 与平台适配：从封装函数到条件导入"
description: "理解新版为什么同时出现 Bun、Node 和 workerd 后端。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Bun 与平台适配：从封装函数到条件导入

[全书总览](./index.md) · [上一篇](./installation.md) · [下一篇](./id.md)

::: tip 本章学习目标
理解新版为什么同时出现 Bun、Node 和 workerd 后端。
:::

<OpenCodeMap active="bun" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Bun 仍是开发工具，但不再解释全部运行时

根 package.json 固定 Bun 作为包管理与开发工具。与此同时，Core 的 package.json 使用 imports 条件为 SQLite、PTY、文件索引、TLS 和其他平台能力选择实现，Util 也有 runtime-import 与全局路径的运行时分支。

这些条件导入发生在模块解析或打包阶段；不能通过一个 Bun 字符串搜索推断所有部署都使用相同系统调用。

## 同一个服务，不同承载

以数据库为例，调用方依赖 Database.Service，具体后端由 #sqlite 指向 bun、node 或 workerd 文件；PTY 在没有宿主进程的运行时会不可用。上层领域逻辑可复用，但平台能力不保证对等。

Npm 安装与模块解析主要看 `packages/util/src/npm.ts` 和 runtime-import。旧书 Bun.install 封装的位置和签名不能原样沿用。

## Code Mode 中的 Bun 是另一回事

Code Mode 暴露的受控 Bun 能力经 `core/src/codemode/bun.ts` 适配文件与环境，不代表任意模型脚本拿到宿主完整 Bun 全局。要理解权限，继续看 CodeModeTool 的 mode 和执行上下文。

开发工具、宿主运行时、脚本可见 API 是三个层次，复现时应逐层确认。

::: warning 常见误区
看见 Bun.file 的名字不能推定脚本获得宿主原生 API；条件导入也不证明各平台功能完全一致。
:::

## 本章结论

理解新版为什么同时出现 Bun、Node 和 workerd 后端。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 Core 不直接在每个调用点判断是否 Bun？

<details><summary>参考答案</summary>

条件导入与服务注入将平台差异收敛到适配层，领域逻辑只依赖稳定契约。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [运行时条件导入](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/package.json#L36-L101) · `packages/core/package.json`
- [模块加载适配](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/runtime-import.ts#L1-L1) · `packages/util/src/runtime-import.ts`
- [依赖安装服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/npm.ts#L35-L100) · `packages/util/src/npm.ts`
- [Code Mode 受控 API](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/codemode/bun.ts#L262-L327) · `packages/core/src/codemode/bun.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：ID · 标识符 →](./id.md)
