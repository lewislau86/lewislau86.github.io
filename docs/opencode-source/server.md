---
title: "Server：类型化协议与领域服务之间的适配层"
description: "从当前 /api 契约追到 Handler，并区分连接认证与工具权限。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Server：类型化协议与领域服务之间的适配层

[全书总览](./index.md) · [上一篇](./cli.md) · [下一篇](./acp.md)

::: tip 本章学习目标
从当前 /api 契约追到 Handler，并区分连接认证与工具权限。
:::

<OpenCodeMap active="server" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 契约与实现分在两个包

新版协议由 `packages/protocol/src/api.ts` 组合，具体 Group 定义路径、输入输出和错误。`packages/server/src/api.ts` 绑定 Location、Session 等中间件身份，`handlers/` 实现行为。

![Protocol 声明契约，Server 解析请求并绑定 Core，Client 和 SDK 各有不同入口。](/opencode-source/figures/service-boundary.svg)

例如追踪会话操作，从 `protocol/groups/session.ts` 找 endpoint，再到 `server/handlers/session.ts`，最后进入 Core Session。旧书的 Hono 路由表不是本次版本的当前接口表。

## Location 是请求的重要上下文

同一服务可处理不同项目目录与执行环境。路由中间件负责将请求关联到 Location 或具体 Session 的 Location；这决定配置、插件、文件与工具服务的作用域。仅凭当前终端目录不能推断远程请求的工作目录。

Form、Session、Permission 并非全部使用相同的中间件位置。协议包明确组合它们，服务端注入具体实现，避免 Core 反向依赖传输层。

## 两层安全判断

连接认证决定“谁能进入该服务”，由 Authorization 与 ServerAuth 等路径处理；Permission 决定“某次工具操作是否允许”。两者不能互相替代。CORS、请求来源检查、配对和媒体票据也各有明确作用范围。

服务密码、会话连接令牌与特定文件票据的使用方式不同。本书只解释职责边界，不把一个票据当成所有接口的通行证。

## 事件如何回到客户端

`event-feed.ts` 和事件 handler 将 Core 事件流对外输出；客户端按协议解码。读取当前状态与订阅后续事件要处理同步边界和断线恢复，不能仅靠前端追加文本模拟完整会话。

需要自己接入时优先读 [Client 与 SDK](./provider-sdk.md)，不要在新项目里复制原书的旧 URL 清单。

::: warning 常见误区
HTTP 认证通过不代表允许任意工具调用；工具被允许也不代表远程连接已经受保护。
:::

## 本章结论

从当前 /api 契约追到 Handler，并区分连接认证与工具权限。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 Session 请求不能简单使用调用者当前 cwd？

<details><summary>参考答案</summary>

会话已绑定自己的 Location，服务端必须据此选择配置、插件与环境，远程请求也可能来自另一台机器。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [协议与中间件组合](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) · `packages/protocol/src/api.ts`
- [服务端绑定](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/api.ts#L6-L12) · `packages/server/src/api.ts`
- [Session handler](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/handlers/session.ts#L52-L117) · `packages/server/src/handlers/session.ts`
- [连接授权](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/middleware/authorization.ts#L20-L85) · `packages/server/src/middleware/authorization.ts`
- [事件输出](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/server/src/event-feed.ts#L23-L88) · `packages/server/src/event-feed.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：ACP · 客户端协议 →](./acp.md)
