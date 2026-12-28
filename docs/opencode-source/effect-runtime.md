---
title: "Effect 与 Scope：读懂新版服务组装"
description: "掌握 Service、Layer、Scope、Fiber 与注册状态在本书中的作用。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Effect 与 Scope：读懂新版服务组装

[全书总览](./index.md) · [上一篇](./prompt-assembly.md) · [下一篇](./session.md)

::: tip 本章学习目标
掌握 Service、Layer、Scope、Fiber 与注册状态在本书中的作用。
:::

<OpenCodeMap active="effect-runtime" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 先看服务契约，再看实现 Layer

新版 Core 大量采用 Effect。`Context.Service` 声明依赖键和接口，Layer 负责构造实现，`Effect.gen` 中的 yield* 获取依赖并串联操作。阅读时先看 Interface，再看 Layer 取得了哪些服务，最后追实际方法。

这能把“函数参数少”与“没有依赖”区分开：某方法可能隐式需要数据库、权限、环境和插件服务，而这些都在 Layer 中组装。

## global 与 Location 两层

Util 的 app-node.ts 定义 global 和 location 服务图；Location 可以使用 global 依赖。数据库、部分宿主管理服务与每个目录下的能力注册表，不必有相同生命周期。

服务在正确 Scope 中构造，释放时会取消订阅、关闭 Fiber、移除注册。测试可以替换节点或提供手工 Layer，而不需要真实模型、终端和文件系统一起启动。

## Fiber、取消和业务失败

Fiber 是运行中的 Effect 工作。用户取消、服务关闭、权限拒绝与网络错误有不同语义：例如 SessionExecution 把 user 和 shutdown 的中断原因区分开，SessionStep 负责结算工具与步骤终态。

阅读 catchCause、uninterruptibleMask 与 forkScoped 时，重点问“哪一段必须完成结算”“取消能传播到哪里”，不要把它们当成普通 Promise.catch 的语法替换。

## State 的同步重建

State 不是数据库。它保存可重放的同步 transform，变更后从 initial 重建；通知与资源协调在读取之外。Plugin Scope 关闭会移除它的贡献，失败组也有隔离处理。

掌握这几个约定后，再读 [Plugin](./plugin.md)、[Session](./session.md) 和 [Config](./config.md)，比逐个记住 Effect API 更实用。

::: warning 常见误区
State 注册表与 SQLite 持久状态不同；Fiber 取消也不意味着所有副作用已经撤销。
:::

## 本章结论

掌握 Service、Layer、Scope、Fiber 与注册状态在本书中的作用。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么读 Service 接口后还要看 Layer 的依赖列表？

<details><summary>参考答案</summary>

接口描述可做什么，Layer 决定实际使用的数据库、环境、插件和资源生命周期，决定行为发生的上下文。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [服务层级](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/effect/app-node.ts#L3-L14) · `packages/util/src/effect/app-node.ts`
- [服务图构造](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/effect/layer-node.ts#L286-L351) · `packages/util/src/effect/layer-node.ts`
- [同步注册状态](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/state.ts#L179-L244) · `packages/core/src/state.ts`
- [执行终态](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/execution.ts#L88-L153) · `packages/core/src/session/execution.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Session · 会话 →](./session.md)
