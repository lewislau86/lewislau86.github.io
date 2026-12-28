---
title: "Env：进程变量、会话变量与执行环境"
description: "避免把 Environment、环境变量和凭证管理误认为同一模块。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Env：进程变量、会话变量与执行环境

[全书总览](./index.md) · [上一篇](./bus.md) · [下一篇](./flag.md)

::: tip 本章学习目标
避免把 Environment、环境变量和凭证管理误认为同一模块。
:::

<OpenCodeMap active="env" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 三种名字相近的概念

旧书的 env 模块在当前 Core 中没有对应同名服务。新版需要分别看进程环境、SessionEnvironment 与 Environment。

| 对象 | 保存什么 | 生命周期 |
| --- | --- | --- |
| `process.env` 与 CLI 配置 | 启动变量、代理与运行选项 | 进程 |
| `SessionEnvironment` | 某会话临时变量映射 | 当前宿主内存 |
| `Environment` | 文件、进程、路径及目标机器能力 | 对应 Location / 执行环境 |
| `Credential` | 账户认证值与激活选择 | 数据库中的凭证记录 |

`SessionEnvironment` 当前是按 Session ID 管理的 Map，并无本章可据以声称重启持久保存的实现。子进程最终接收哪些变量，要继续看 Shell、Environment driver 和会话衔接。

## 配置替换不是通用秘密存储

`ConfigVariable` 的 `{env:NAME}` 从提供的 env 或 process.env 替换配置文本；`{file:path}` 读取来源相关文件。缺失值可能为空，不能把配置解析成功视为密钥已加载。

`env-secret/sql.ts` 明确注明 env_secrets 实验已移除，表为降级兼容保留。不要据这张旧表写出当前秘密注入功能。

## 定位问题时先问变量在哪一侧

本机 CLI 的变量、后台服务启动变量与远程机器的变量可能不同。模型认证失败看 Credential/Integration；shell 找不到程序看目标环境的 PATH；功能没开看 Flag。先分清作用域，再改配置。

::: warning 常见误区
会话变量 Map 不是持久凭证库；残留的 env_secret 表不证明旧实验仍启用。
:::

## 本章结论

避免把 Environment、环境变量和凭证管理误认为同一模块。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

重启服务后会话临时变量一定还在吗？

<details><summary>参考答案</summary>

不能这样认为。当前 SessionEnvironment 用宿主内存 Map 保存，需与持久凭证和启动配置分开。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [临时变量 Map](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/environment.ts#L18-L33) · `packages/core/src/session/environment.ts`
- [执行环境](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/environment/index.ts#L65-L130) · `packages/core/src/environment/index.ts`
- [配置变量替换](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/variable.ts#L34-L99) · `packages/core/src/config/variable.ts`
- [已移除实验的兼容表](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/env-secret/sql.ts#L6-L21) · `packages/core/src/env-secret/sql.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Flag · 功能开关 →](./flag.md)
