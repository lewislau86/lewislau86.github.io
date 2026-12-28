---
title: "Snapshot：文件树、步骤边界与选择性恢复"
description: "理解新版快照接口及其不可用条件，避免把快照等同于完整系统回滚。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Snapshot：文件树、步骤边界与选择性恢复

[全书总览](./index.md) · [上一篇](./storage.md) · [下一篇](./patch.md)

::: tip 本章学习目标
理解新版快照接口及其不可用条件，避免把快照等同于完整系统回滚。
:::

<OpenCodeMap active="snapshot" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 快照保存的是文件树

`core/src/snapshot.ts` 提供 capture、files、diff、restore，基于内容寻址的树描述文件状态。它与保存聊天历史的 SQLite 不同，执行 `snapshot.capture` 不会把对话、数据库和外部服务一起备份。

capture 返回的 ID 可能是 undefined：功能禁用、环境不支持或尽力捕获失败时都可能如此。非本地 Environment 直接使用 noop 服务，不能据本地能力推断远端也有快照。

## 步骤怎样使用快照

`SessionStep.attempt` 在 provider 请求进行时并行捕获起始快照，保证本地工具运行前具备所需边界，同时避免捕获工作直接阻塞网络请求启动。后续事件记录相关信息，SessionDiff 与 Revert 再计算和使用变化。

restore 的输入是“相对项目路径 → 树 ID”的映射；只处理列出的路径。某路径在选定树中不存在时会删除该路径，其余路径不动。这和对整个工作区运行 git reset 不是同一语义。

## 学习撤销时看两条线

一条是消息历史如何确定撤销边界，另一条是文件状态如何计算并恢复。`session/revert.ts` 与 `session/diff.ts` 将它们关联起来。若命令改了数据库或调用了远程 API，文件快照不能替它撤销那些副作用。

::: warning 常见误区
捕获失败可以返回 undefined；文件恢复不覆盖外部系统副作用，也不是所有 Environment 都支持。
:::

## 本章结论

理解新版快照接口及其不可用条件，避免把快照等同于完整系统回滚。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 restore 接收逐文件映射，而不是一个“回到过去”按钮？

<details><summary>参考答案</summary>

恢复需要明确每条路径对应的目标树，并保持未列出的文件不变，才能表达选择性撤销。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [快照接口与可空捕获](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/snapshot.ts#L44-L109) · `packages/core/src/snapshot.ts`
- [非本地边界](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/snapshot.ts#L86-L151) · `packages/core/src/snapshot.ts`
- [步骤起始快照](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/step.ts#L90-L155) · `packages/core/src/session/runner/step.ts`
- [撤销实现](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/revert.ts#L23-L88) · `packages/core/src/session/revert.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Patch · 补丁 →](./patch.md)
