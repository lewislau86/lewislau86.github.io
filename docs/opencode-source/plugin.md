---
title: "Plugin：Transform、Runtime Hook 与 Scope"
description: "理解新版插件 API 的注册、请求拦截和卸载语义。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Plugin：Transform、Runtime Hook 与 Scope

[全书总览](./index.md) · [上一篇](./mcp.md) · [下一篇](./lsp.md)

::: tip 本章学习目标
理解新版插件 API 的注册、请求拦截和卸载语义。
:::

<OpenCodeMap active="plugin" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 两种接口，共同的生命周期

`@opencode/plugin` 提供 Promise 的 setup，`@opencode/plugin/effect` 提供 Effect 的 effect。两者都能向领域注册 transform，并安装运行时 hook。旧书返回一组固定 hook 名称的示例不再适用于全部新版接口。

![插件加载后建立 Scope，注册 Transform 与 Runtime Hook；卸载移除贡献并释放资源。](/opencode-source/figures/plugin-lifecycle.svg)

## Transform 修改可用能力

Agent、Tool、Provider、Model、Skill 等域接收同步 editor 回调。需要异步数据时先读取，再注册 transform 或触发 reload；不能在同步 editor 内 await 网络请求。

`State.create` 从初始状态按顺序重放贡献，旧的读取结果不会被原地修改。读取重建与通知、资源协调分开，避免一次 get 隐式启动复杂异步工作。

## Hook 拦截正在发生的操作

Session 的 context、prompt、model.request、http.request 等钩子介入不同阶段，Tool 的 execute.before 等钩子介入工具路径。只有符合钩子契约的修改才会反映到实际请求；改显示文字不等于注册新执行器。

`plugin/hooks.ts` 定义域、注册与触发，对钩子的失败通道也有限制。实现插件前应读对应接口类型，不能假定任意抛错都有同样的拦截语义。

## 卸载和失败不是简单删数组

注册属于插件 Scope，关闭 Scope 时自动移除贡献；也可以提前 dispose。Promise setup 可返回清理回调，宿主在替换或卸载时等待清理。Core 还用 generation、supervisor 与 activation 处理激活和失败恢复，Session 步骤会等待插件状态稳定。

插件运行在宿主进程内。使用 Tool/Permission 能约束规范调用路径，却不能把任意第三方 JavaScript 插件理解为天然沙箱。安装来源与宿主权限仍属于独立边界。

## Home Memory：生命周期中的实际例子

内置 Home Memory 插件在实验开关及本地环境满足条件时注册 files Reference，并在 Scope 内运行维护循环。location 卸载会影响循环的存续，不能把它理解为系统级 cron。具体目录见[Home Memory](./home-memory.md)，接纳水位与进程内锁见[后台整理](./memory-maintenance.md)。

::: warning 常见误区
Transform 回调必须同步，异步准备放在注册之前；插件 Scope 清理也不等于任意外部副作用已撤销。
:::

## 本章结论

理解新版插件 API 的注册、请求拦截和卸载语义。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 transform 的异步读取应在回调外完成？

<details><summary>参考答案</summary>

状态读取会同步重放 transform 来重建值，异步回调会破坏这一契约；异步数据应先加载，再注册或 reload。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [Promise API](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/plugin/src/README.md#L12-L77) · `packages/plugin/src/README.md`
- [Effect API 与同步变换](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/plugin/src/effect/README.md#L32-L97) · `packages/plugin/src/effect/README.md`
- [注册状态重建](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/state.ts#L179-L244) · `packages/core/src/state.ts`
- [运行时钩子](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/hooks.ts#L48-L113) · `packages/core/src/plugin/hooks.ts`
- [激活与关闭](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/service.ts#L9-L45) · `packages/core/src/plugin/service.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：LSP · 当前实现边界 →](./lsp.md)
