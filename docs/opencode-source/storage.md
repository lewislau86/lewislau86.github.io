---
title: "Storage：SQLite、事件日志与消息投影"
description: "替换旧 JSON 文件存储模型，理解当前事实、投影和查询的关系。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Storage：SQLite、事件日志与消息投影

[全书总览](./index.md) · [上一篇](./file.md) · [下一篇](./snapshot.md)

::: tip 本章学习目标
替换旧 JSON 文件存储模型，理解当前事实、投影和查询的关系。
:::

<OpenCodeMap active="storage" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 主存储已经是 SQLite

新版数据库实现位于 `core/src/database/`。会话表、消息表与部件表定义在 `session/sql.ts`，通用键值数据使用 `kv.ts` 与 `kv/sql.ts`。原书 `storage.ts` 以路径数组读写 JSON 的 API 不能继续当现行接口。

![持久事件经 Bus 事务和投影器更新会话表，查询服务和客户端分别读取当前状态与事件流。](/opencode-source/figures/event-storage.svg)

## 事实与投影怎样协作

Bus 对 durable 事件分配顺序并调用注册的 projector 更新领域状态；在开启日志持久化时另行保留事件载荷。`SessionProjector` 处理会话事件，`SessionStore` 查询投影后的会话与消息。不是所有 UI 更新都必然形成持久事件，事件定义决定是否记录。

`Bus.configured` 的 `persist` 默认是 false，Server 通过 `options.events.persist` 传入宿主选择。durable 描述事件类别与事务语义，不保证日志载荷一定留存；不开历史日志时，序号和当前投影仍可保存。读取历史事件与重放能力必须结合宿主配置确认。

这套机制在保留日志时支持相应重放与追赶订阅，也要求事件顺序和投影事务保持一致。客户端重连不能直接用“收到几段文本”推算服务端是否完成。

## 数据库初始化与运行时

`database/database.ts` 按运行时使用对应 SQLite 后端，执行迁移并设置适用的 pragma。普通连接使用 WAL、外键等设置；原生管理事务的环境会跳过不支持的调优项。内存数据库与用户文件数据库的初始化条件也不同，避免测试自动读取用户旧凭证。

CLI 的 `database-path.ts` 根据通道与 `OPENCODE_DB` 选择文件，常用通道使用 opencode.db，其他构建可能隔离到通道文件。嵌入式 SDK 则可以选择自己的数据库配置，不能把 CLI 默认路径推广到所有宿主。

## KV 与文件资源

KV 提供 get、set、remove、scan，保存在 SQLite 表中。大文件、附件、Blob 和 Git 快照另有服务管理；“主数据在 SQLite”不代表所有二进制内容都塞在同一条消息 JSON 中。

不要把删除数据库当作通用修复操作。学习迁移时阅读 `database/migration.ts` 与 v1-migration，实现与旧 JSON 结构对照即可。

## 原始历史与派生索引

历史全文索引是由源表、视图、触发器及后台回填维护的派生结构；关闭工具开关不等于删除已建立的索引。Home Memory 文件工作区又是另一条存储路径。参见[历史检索](./session-search.md)与[共享工作区](./home-memory.md)。

::: warning 常见误区
事件日志与当前消息表承担不同职责；本机 CLI 默认路径也不是所有 SDK 和云运行时的默认值。
:::

## 本章结论

替换旧 JSON 文件存储模型，理解当前事实、投影和查询的关系。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么既要事件日志又要消息投影表？

<details><summary>参考答案</summary>

日志保留可重放的领域事实，投影表提供适合查询的当前状态；它们解决恢复和读取的不同需求。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [初始化、pragma 与迁移](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/database/database.ts#L35-L100) · `packages/core/src/database/database.ts`
- [当前会话表](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/sql.ts#L39-L104) · `packages/core/src/session/sql.ts`
- [事件服务契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L182-L247) · `packages/core/src/bus.ts`
- [会话投影](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/projector.ts#L46-L111) · `packages/core/src/session/projector.ts`
- [SQLite KV](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/kv.ts#L27-L92) · `packages/core/src/kv.ts`
- [CLI 数据库选择](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/database-path.ts#L4-L13) · `packages/cli/src/database-path.ts`

- [日志载荷持久化默认值](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L226-L266) · `packages/core/src/bus.ts`

- [宿主传入日志保留选项](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/routes.ts#L208-L248) · `packages/server/src/routes.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Snapshot · 文件快照 →](./snapshot.md)
