---
title: "ID：有序标识、Schema 类型与用途边界"
description: "找到新版标识符生成器，理解排序与安全用途的区别。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# ID：有序标识、Schema 类型与用途边界

[全书总览](./index.md) · [上一篇](./bun.md) · [下一篇](./util.md)

::: tip 本章学习目标
找到新版标识符生成器，理解排序与安全用途的区别。
:::

<OpenCodeMap active="id" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 生成器移到 Schema 包

当前 `packages/schema/src/identifier.ts` 提供 ascending、descending 与 create。领域 ID 再由对应 Schema 约束和包装，Session、Tool Call、Project 等不会因为底层都是字符串就可互换。

生成内容包含时间相关前缀、计数和随机后缀。计数处理同一毫秒内的多次生成，descending 调整排序方向；具体长度和位布局以固定源码为准，正文不沿用旧版常量。

## 排序不等于完整因果

ID 可以帮助大致排序，但会话事件的真实顺序由 seq、数据库与接纳规则维护。多进程、时钟变化和恢复不能只靠字符串比较解释。

标识符用于定位对象，不是权限凭证。访问某个 Session ID 仍要经过服务连接认证、Location 选择和相应授权；不可把 ID 的不可猜性当成访问控制。

调试类型错误时先看领域 Schema，而非强行把一切 cast 成 string。保持 ID 类型有助于在跨模块调用处暴露混用问题。

::: warning 常见误区
对象 ID 不是 bearer token；ID 排序也不能代替会话日志序号和事务顺序。
:::

## 本章结论

找到新版标识符生成器，理解排序与安全用途的区别。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么已有时间型 ID，还需要事件 seq？

<details><summary>参考答案</summary>

seq 表达同一聚合内承认的事件顺序，并参与持久化与重放；时间型 ID 不能独立提供这些语义。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [当前生成器](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/identifier.ts#L19-L40) · `packages/schema/src/identifier.ts`
- [会话 ID 类型](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/session-id.ts#L5-L12) · `packages/schema/src/session-id.ts`
- [事件顺序](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L34-L99) · `packages/core/src/bus.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Util · 通用工具 →](./util.md)
