---
title: "Bus：瞬时通知、持久事件与重放"
description: "理解新版 Bus 的持久化、投影与订阅边界。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Bus：瞬时通知、持久事件与重放

[全书总览](./index.md) · [上一篇](./config.md) · [下一篇](./env.md)

::: tip 本章学习目标
理解新版 Bus 的持久化、投影与订阅边界。
:::

<OpenCodeMap active="bus" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 已不是一个内存 EventEmitter

`core/src/bus.ts` 同时处理 ephemeral 与 durable 事件。前者用于瞬时通知，后者带聚合标识、顺序和版本，参与事务与投影。事件定义决定其类别，宿主配置决定是否保留日志载荷，不能由 UI 上是否看得见判断。

持久事件有 aggregateID 与 seq；同一会话的事件、消息和 Inbox 顺序需要协调。`latestSequence` 会考虑仍存在的投影和待处理工作，防止游标回退后重用已占用序号。

## 日志保留由宿主选择

`configured({ persist })` 的默认值是 false。只有显式启用时才把事件载荷保留到日志表；不开载荷持久化也仍要维护序号并应用投影。Server 从 `options.events.persist` 取得选择，workerd 宿主则有显式启用的组装。

因此 durable 事件、SQLite 当前状态、完整历史日志是三个相关但不同的事实。不能承诺任意默认本地实例都能从完整日志重建所有状态。

## 发布与投影的事务关系

publish 可以携带 commit 回调，将本地操作性投影与新事件原子提交。失败时回滚且不发布，不能把“先通知前端再写数据库”当作等价实现。

`project` 注册投影器，`listen` 注册监听；`log`、`replay` 等处理持久流。它们各自的 Scope 与取消关系影响服务关闭和客户端断线。

![事件日志与会话投影在同一状态链中协作。](/opencode-source/figures/event-storage.svg)

## 重放与实时之间的接缝

在宿主保留日志的前提下，客户端追赶历史后再接 live，需要明确捕获边界与同步标记。仅有一个 onmessage 回调不能解决断线漏消息问题。沿 `server/event-feed.ts` 与 `protocol/groups/event.ts` 阅读传输契约，再回看 Bus 的日志游标。

重放事件也不同于重新执行工具：重建状态不应被误解成重复运行曾经的 shell 或写文件副作用。

::: warning 常见误区
重放领域事实不等于重做外部操作；ephemeral 通知也不能当作持久恢复记录。
:::

## 本章结论

理解新版 Bus 的持久化、投影与订阅边界。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为何发布前的事务失败不应给客户端发成功事件？

<details><summary>参考答案</summary>

客户端可能据此展示一个数据库并不承认的状态，重连后又回退，破坏状态一致性。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [原子 commit 契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L121-L186) · `packages/core/src/bus.ts`
- [序号计算](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L34-L99) · `packages/core/src/bus.ts`
- [会话事件投影](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/projector.ts#L46-L111) · `packages/core/src/session/projector.ts`
- [对外事件流](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/event-feed.ts#L23-L88) · `packages/server/src/event-feed.ts`
- [事件协议](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/groups/event.ts#L85-L94) · `packages/protocol/src/groups/event.ts`

- [日志载荷持久化默认值](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L226-L266) · `packages/core/src/bus.ts`

- [宿主传入日志保留选项](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/routes.ts#L208-L248) · `packages/server/src/routes.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Env · 环境变量 →](./env.md)
