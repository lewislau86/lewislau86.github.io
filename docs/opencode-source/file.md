---
title: "File：目标解析、访问授权与文件变更"
description: "沿新版 FileAccess 和 Environment 理解本地与远程文件读写。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# File：目标解析、访问授权与文件变更

[全书总览](./index.md) · [上一篇](./project.md) · [下一篇](./storage.md)

::: tip 本章学习目标
沿新版 FileAccess 和 Environment 理解本地与远程文件读写。
:::

<OpenCodeMap active="file" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 旧 File 模块拆成多层

浏览目录与搜索看 `filesystem.ts`、`filesystem/`，模型读写工具看 `tool/plugin/read.ts`、edit.ts、write.ts。目标解析与访问控制由 `file-access.ts` 负责，写入公共路径在 `file-write.ts`、`file-mutation.ts`。

一项文件操作至少包含：解析目标环境和路径、判断外部目录及资源权限、执行读取或写入、记录与后处理。不能只把 node:fs 的调用当作全部实现。

## 相对哪个目录，在哪台机器

FileAccess.Target 同时携带路径和环境。相对路径可能根据会话 cwd 解析，带环境前缀的资源要路由到对应机器或 workspace。远程文件服务有自己的 path 规则，服务端本机的大小写与 home 不一定适用。

Read 工具还可能触发目录指令发现，把与文件相关的局部约定加入会话上下文；这是读取代码与 AGENTS 指令衔接的重要位置。

## 写入后的状态

Edit、Write、Patch 各有输入与匹配语义，最终通过文件服务完成副作用。格式化器、diff 和快照分别处理写后格式、展示变化与回退材料。格式化成功不等于程序语义通过测试，快照捕获也可能不可用。

从源码学习时选一个具体场景，例如“写入另一台机器的文件”，依次追目标解析、授权和环境执行。仅查到本地 fs.writeFile 不足以解释整个功能。

::: warning 常见误区
路径字符串不能脱离 Environment 解读；工具返回的文字也不能代替实际写入结果与验证。
:::

## 本章结论

沿新版 FileAccess 和 Environment 理解本地与远程文件读写。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么文件工具需要 Target 对象，而不只传绝对路径？

<details><summary>参考答案</summary>

同一路径形式可能属于不同机器或工作区。Target 绑定环境及路径，保证解析、授权和执行指向同一资源。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [目标与权限](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/file-access.ts#L103-L168) · `packages/core/src/file-access.ts`
- [文件浏览服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/filesystem.ts#L99-L164) · `packages/core/src/filesystem.ts`
- [写入公共路径](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/file-write.ts#L25-L90) · `packages/core/src/file-write.ts`
- [读取工具与指令发现](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/read.ts#L45-L110) · `packages/core/src/tool/plugin/read.ts`
- [定点修改](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/edit.ts#L282-L347) · `packages/core/src/tool/plugin/edit.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Storage · SQLite 与事件投影 →](./storage.md)
