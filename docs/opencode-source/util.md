---
title: "Util：共享能力、平台服务与纯函数"
description: "按职责阅读新版工具库，避免把所有辅助逻辑都当作无状态函数。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Util：共享能力、平台服务与纯函数

[全书总览](./index.md) · [上一篇](./id.md) · [下一篇](./memory-overview.md)

::: tip 本章学习目标
按职责阅读新版工具库，避免把所有辅助逻辑都当作无状态函数。
:::

<OpenCodeMap active="util" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Util 已成为共享包

`packages/util` 承载路径、进程、模块加载、日志、重试、编码和 Effect 服务组装；Core 内仍有领域相关 util，例如 wildcard、token、canonical-json。这两层依赖方向不同。

| 类别 | 示例 | 阅读重点 |
| --- | --- | --- |
| 纯函数 | path、base64、duration | 输入输出与边界值 |
| 平台能力 | process、fs-util、runtime-import | 宿主权限与运行时差异 |
| 生命周期 | effect/app-node、layer-node | 服务依赖、作用域与替换 |
| 观察性 | observability | 日志、追踪与配置 |
| 领域辅助 | Core 的 wildcard、token | 与权限和上下文的具体约束 |

## 路径函数为何值得单独读

路径比较会遇到大小写、分隔符、相对路径、远程环境和符号链接。通用 lexical 比较与真实文件系统解析不是同一保证；调用权限和文件工具时，应确认上层需要哪种语义。

## 从测试理解契约

Util 的不少纯函数有同目录测试。阅读时先看一个目标行为及边界例，再追调用者，通常比一次读完整个工具库更有效。本次校订核对源码与测试入口，没有运行全部上游测试。

如果辅助函数持有服务、子进程或 Scope，就需要看构造和释放；不能因为文件夹叫 util 就忽略资源生命周期。

::: warning 常见误区
工具库中的进程和文件服务并非纯函数；路径字符串相等也不等于指向同一物理文件。
:::

## 本章结论

按职责阅读新版工具库，避免把所有辅助逻辑都当作无状态函数。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 util 代码也可能需要 Scope？

<details><summary>参考答案</summary>

它可能创建文件观察器、子进程或订阅，必须随宿主释放，不能只讨论返回值。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [路径契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/path.ts#L1-L66) · `packages/util/src/path.ts`
- [进程能力](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/process.ts#L57-L122) · `packages/util/src/process.ts`
- [服务层级](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/effect/app-node.ts#L3-L14) · `packages/util/src/effect/app-node.ts`
- [观察性入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/observability.ts#L20-L57) · `packages/util/src/observability.ts`
- [领域匹配辅助](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/util/wildcard.ts#L4-L15) · `packages/core/src/util/wildcard.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：记忆全景 →](./memory-overview.md)
