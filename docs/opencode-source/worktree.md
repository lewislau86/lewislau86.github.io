---
title: "Worktree：策略化代码副本与 Workspace 的边界"
description: "理解工作树服务、可扩展策略及其与执行隔离的区别。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Worktree：策略化代码副本与 Workspace 的边界

[全书总览](./index.md) · [上一篇](./patch.md) · [下一篇](./auth.md)

::: tip 本章学习目标
理解工作树服务、可扩展策略及其与执行隔离的区别。
:::

<OpenCodeMap active="worktree" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 不再只是一条 git worktree 命令

`core/src/worktree.ts` 提供 list、create、remove、refresh，创建过程可选择 Strategy；策略注册在 `worktree/strategies.ts`，Git 与普通目录的实现分别位于 git.ts、directory.ts。

工作树记录与项目身份关联，操作还要处理来源目录不存在、目标已存在、目录非法、策略不可用等情况。API 调用成功前，不应由 UI 自行认定新副本已准备就绪。

## 策略和运行环境各管一层

Worktree 策略决定代码副本如何建立与移除；Location 决定使用该副本时的配置和服务；Environment 决定命令在哪里运行。Workspace 则还有自己的 driver/provider 与持久记录。

一份独立分支可以减少代码改动冲突，但仍可能共享环境变量、系统账户、网络、外部数据库或服务。需要强隔离时要检查实际环境承载，不能只看目录名称。

## 多任务协作怎么读

先看创建策略返回什么，再看 Session 如何绑定 Location，最后检查删除前的使用关系与错误。不要把旧书中任意 rm 目录的示例当作当前清理 API；删除工作副本应使用当前服务契约。

::: warning 常见误区
Git worktree 是代码副本与分支管理机制，不自动提供进程、网络或凭证隔离。
:::

## 本章结论

理解工作树服务、可扩展策略及其与执行隔离的区别。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

独立 worktree 为什么仍可能影响同一数据库？

<details><summary>参考答案</summary>

两份代码副本可以使用相同环境和连接配置；代码目录分离没有改变数据库访问权限。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [工作树服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/worktree.ts#L94-L159) · `packages/core/src/worktree.ts`
- [策略注册](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/worktree/strategies.ts#L31-L74) · `packages/core/src/worktree/strategies.ts`
- [Git 策略](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/worktree/git.ts#L10-L39) · `packages/core/src/worktree/git.ts`
- [Workspace 层](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/workspace.ts#L112-L177) · `packages/core/src/workspace.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Auth · 凭证与服务认证 →](./auth.md)
