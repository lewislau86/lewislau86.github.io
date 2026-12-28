---
title: "Flag：按通道、配置与环境解析实验能力"
description: "理解 dev 源码存在与发布版默认开启之间的差别。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Flag：按通道、配置与环境解析实验能力

[全书总览](./index.md) · [上一篇](./env.md) · [下一篇](./global.md)

::: tip 本章学习目标
理解 dev 源码存在与发布版默认开启之间的差别。
:::

<OpenCodeMap active="flag" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 开关不再是一组固定布尔常量

`core/src/flag.ts` 暴露 current、changes、all、enabled，解析由 `flag/resolve.ts` 完成。每项状态同时记录 enabled 与来源 env/config/default，便于解释为什么一项能力生效。

## 解析顺序

`OPENCODE_FLAGS` 可以列出开关，以前导减号关闭；配置中的 experimental 字段与 all_flags 参与默认选择；通道也影响默认值。local/dev 与发布通道不同，所以“在 dev 源码里看见了接口”不代表安装包默认开启。

还有两类例外：opt-in-only 不被通配开启，默认保持关闭；local-only 在 local/dev 之外被强制关闭。`all` 不是无条件打开一切。

## 动态更新

Flag 服务订阅 Config 更新，重新解析并发布变化集合。内置插件可以监听特定 flag 后 reload 自己的域，例如 Agent 对 full_codemode 的响应。排查问题要看最终开关值、来源和构建通道，不只 grep 环境变量。

本书介绍 Code Mode、MCP 扩展等能力时都以固定提交的实现为依据，并保留实验标记；没有用 dev 分支默认值替发布版做承诺。

## 记忆与全文检索的开关

`home_memory` 和 `sqlite_fts` 是当前固定 dev 源码的实验功能。普通开关在 local/dev 默认开启、发布渠道默认关闭；显式环境与配置可覆盖。前者还有本地 Environment 门控，后者关闭工具贡献后，已有 SQLite 触发器仍可更新索引。分别见[共享记忆门控](./home-memory.md)和[索引生命期](./session-search.md)。

::: warning 常见误区
开关定义存在不等于功能默认启用；all 仍受 opt-in-only 和 local-only 约束。
:::

## 本章结论

理解 dev 源码存在与发布版默认开启之间的差别。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

同一份配置为什么在 dev 与发布构建中可能表现不同？

<details><summary>参考答案</summary>

开关默认值和 local-only 限制依赖构建通道；必须结合最终解析值与来源查看。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [开关查询接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/flag.ts#L16-L81) · `packages/core/src/flag.ts`
- [解析顺序与例外](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/flag/resolve.ts#L33-L64) · `packages/core/src/flag/resolve.ts`
- [开关注册与分类](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/flag.ts#L4-L55) · `packages/schema/src/config/flag.ts`
- [插件响应开关变化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/agent.ts#L57-L122) · `packages/core/src/plugin/agent.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Global · 全局路径 →](./global.md)
