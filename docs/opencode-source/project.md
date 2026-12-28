---
title: "Project、Location 与 Environment：三个不同坐标"
description: "区分项目身份、服务作用域和文件命令实际运行的环境。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Project、Location 与 Environment：三个不同坐标

[全书总览](./index.md) · [上一篇](./share.md) · [下一篇](./file.md)

::: tip 本章学习目标
区分项目身份、服务作用域和文件命令实际运行的环境。
:::

<OpenCodeMap active="project" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 只记一个 cwd 已经不够

Project 表示仓库或项目身份，Location 表示一处配置与服务作用域，Environment 表示文件和命令实际运行的平面。新版还有 Workspace、Machine 和 Worktree，不能把它们都翻译成同一个“工作目录”。

| 概念 | 回答的问题 |
| --- | --- |
| Project | 这些会话属于哪个项目？ |
| Location | 这次请求使用哪套目录、配置和服务？ |
| Environment | 文件与命令在哪里执行、使用什么路径规则？ |
| Worktree | 这份代码副本怎样建立和清理？ |
| Workspace / Machine | 是否由其他运行环境或已连接机器承载？ |

## 项目识别不只看第一个提交

`project.ts` 提供 root、resolve、activate、sweep 等能力，还处理 remote 解析和项目 ID。源码明确考虑克隆共享身份、规范目录不可用等情况。原书的单一 Git 初始提交规则不能覆盖当前全部行为。

会话持久化项目、目录、workspace 等信息；请求进入 Server 后再选择对应 Location。Location 的服务作用域决定配置发现、插件激活、工具注册和文件服务的生命周期。

## 为什么路径规则属于 Environment

远程 Windows 路径、POSIX workspace 和服务器本机路径可能同时出现。Environment 提供 files、进程能力、home 与 path 等属性；调用方必须按目标环境解析，而非对所有路径调用服务器的 path.resolve。

阅读多机器文件操作时，结合 [File](./file.md)、[Permission](./permission.md) 与 [Worktree](./worktree.md)。代码副本隔离、路径定位和操作授权各解决不同问题。

::: warning 常见误区
Project ID 不是磁盘目录；Location 不必等于当前 shell cwd；Worktree 也不自动构成进程沙箱。
:::

## 本章结论

区分项目身份、服务作用域和文件命令实际运行的环境。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

同一个项目为什么会有多个 Location？

<details><summary>参考答案</summary>

不同目录、副本或执行环境可能需要各自配置与服务生命周期，同时仍归属同一项目身份。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [项目解析结果](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/project.ts#L46-L111) · `packages/core/src/project.ts`
- [项目服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/project.ts#L162-L227) · `packages/core/src/project.ts`
- [Location 定义](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/location.ts#L13-L50) · `packages/core/src/location.ts`
- [执行环境属性](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/environment/index.ts#L65-L130) · `packages/core/src/environment/index.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：File · 文件操作 →](./file.md)
