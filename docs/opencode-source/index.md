---
title: OpenCode 源码中文详解
description: 基于官方固定源码研读 OpenCode 的会话、工具、权限、插件、模型协议与工程实现。
pageClass: opencode-book
---

# OpenCode 源码中文详解

一句“帮我修改这段代码”，怎样变成一次有上下文、受权限控制、可记录与恢复的实际操作？本书从 OpenCode 的会话主线出发，沿代码理解一个编码 Agent 的运行机制。

本站以 [Ubik42 原书](https://github.com/Ubik42/OpencodeSrcChineseDoc/tree/33c65dbaeb347bf53054d1358ff86cfd0cc34d52) 为基础，结合官方源码重新校订全部 39 个主题，并补充 **Effect 生命周期、AI 协议运行时、Code Mode 与记忆上下文专题**。页面共用本站主题、课程地图、阅读笔记与搜索；原书完整保留为下载归档。

::: info 当前源码基线
**2026 年 12 月 28 日**核对，固定官方 `dev` 提交 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)。最新发布版为 v2.6.7，和开发分支分开标注。本书以固定源码研读为主，记忆专题另有 116 项离线机制测试；真实模型效果与跨平台能力单独保留验证边界。[版本与新旧结构 →](./version-guide.md)
:::

<OpenCodeMap />

[先看架构 →](./architecture.md) · [追踪会话执行 →](./session.md) · [理解工具权限 →](./permission.md) · [逐章源码索引 →](./source-index.md)

## 先建立一张架构地图

[![新版 OpenCode 由 CLI、Client、Protocol、Server、Core 与 AI 等包协作，配置与插件贡献能力，事件和数据库保存状态。](/opencode-source/figures/architecture.svg)](/opencode-source/figures/architecture.svg)

先找中间的 Session、Tool、Permission，再向上追客户端怎样进入，向下看模型、文件与持久化依赖。图是职责地图，进程内 SDK 可以直接组装服务；并非每次调用都经过全部方框。

## 选择一条阅读主线

| 想弄清什么 | 建议顺序 |
| --- | --- |
| 一次请求怎样跑完 | [架构](./architecture.md) → [Effect](./effect-runtime.md) → [Session](./session.md) → [Tool](./tool.md) |
| 模型最终收到了什么 | [Agent](./agent.md) → [Prompt](./prompt-assembly.md) → [Provider](./provider.md) → [AI](./ai-runtime.md) |
| 谁能做什么、在哪检查 | [Permission](./permission.md) → [Shell](./shell.md) → [File](./file.md) → [Config](./config.md) |
| 怎样组合和扩展能力 | [Plugin](./plugin.md) → [Skill](./skill.md) → [MCP](./mcp.md) → [Code Mode](./codemode.md) |
| 怎样持久化、恢复和并行工作 | [Storage](./storage.md) → [Bus](./bus.md) → [Snapshot](./snapshot.md) → [Worktree](./worktree.md) → [Job](./scheduler.md) |
| 怎样保存经验与找回上下文 | [记忆全景](./memory-overview.md) → [Home Memory](./home-memory.md) → [维护](./memory-maintenance.md) → [检索](./session-search.md) → [压缩](./context-compaction.md) |
| 怎样接客户端或嵌入应用 | [Server](./server.md) → [Client / SDK](./provider-sdk.md) → [ACP](./acp.md) → [IDE](./ide.md) |

[![用户输入进入持久 Inbox，Execution 唤醒 Runner，模型与工具步骤发布事件，更新后的历史供下一轮使用。](/opencode-source/figures/tool-loop.svg)](/opencode-source/figures/tool-loop.svg)

重点区分“输入已接纳”“模型开始请求”“工具得到授权”“副作用完成”和“状态已结算”。沿着这条链读，比按目录一次记住全部 API 更容易理解运行边界。

## 记忆与上下文专题

[![历史、记忆笔记、技能、检索索引与当前上下文通过不同路径协作；入口公告与正文读取分别发生。](/opencode-source/figures/memory-layers.svg)](/opencode-source/figures/memory-layers.svg)

从 [Session](./session.md)、[Prompt](./prompt-assembly.md) 和 [Storage](./storage.md) 进入新专题：[记忆全景](./memory-overview.md) → [共享工作区](./home-memory.md) → [后台整理](./memory-maintenance.md) → [历史检索](./session-search.md) → [上下文压缩](./context-compaction.md)。五章用同一条人工项目偏好更正贯穿，分别核对存储、读取、水位和语义效果。[打开原图](/opencode-source/figures/memory-layers.svg)。

## 与本站课程怎样搭配

[Learn Agent by Rust](/learn-agent-rust/) 围绕独立实验练习 Agent 工程，本书研读实际编码助手的实现；[智能体内容安全审核技术研究](/qwen3guard/) 讨论模型内容与工具调用的审核边界。它们可以对照阅读，但不同项目的接口、权限与验证结果不互相代替。

## 版本、原书与下载

当前正文直接在本站维护，47 篇主题讲解加版本说明、源码索引与总览，共 50 页。全部源码链接固定到同一提交；LSP、Share 等兼容痕迹与当前执行能力分别说明。配图由脚本生成，没有引用未实测性能数字。

原书作者注明源码为 2026 年 1 月快照，并说明中文文档由 AI 生成。原文与保存的源码完整保留在归档包；本站正文已重新校订，不能用原书导入器覆盖。

[版本与验证范围](./version-guide.md) · [下载原书归档](/opencode-source/opencode-source-snapshot.zip) · [官方固定源码](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) · [MIT 文档许可](/opencode-source/LICENSE.txt) · [MIT 源码许可](/opencode-source/LICENSE-opencode.txt)

<!-- toc -->

## 全书目录

## 开篇 · 建立整体印象 {#part-1}

- [版本基线与新旧结构](./version-guide.md)
- [架构总览与调用链](./architecture.md)
- [Prompt · 完整组装流程](./prompt-assembly.md)
- [Effect · 服务与生命周期](./effect-runtime.md)

## 第一部分 · 会话与执行核心 {#part-2}

- [Session · 会话](./session.md)
- [Tool · 工具](./tool.md)
- [Code Mode · 工具编排](./codemode.md)
- [Provider · 模型连接](./provider.md)
- [AI · 协议与传输](./ai-runtime.md)
- [Agent · 行为配置](./agent.md)
- [Permission · 权限](./permission.md)
- [Question / Form · 用户交互](./question.md)
- [Skill · 技能](./skill.md)
- [Command · 内置命令](./command.md)
- [Automation / Job · 调度与后台任务](./scheduler.md)

## 第二部分 · 用户入口与交互 {#part-3}

- [CLI · 命令行](./cli.md)
- [Server · HTTP 服务](./server.md)
- [ACP · 客户端协议](./acp.md)
- [IDE · 编辑器集成](./ide.md)
- [PTY · 伪终端](./pty.md)
- [Shell · 命令执行](./shell.md)
- [Share · 兼容字段与会话导出](./share.md)

## 第三部分 · 项目、文件与持久化 {#part-4}

- [Project · 项目识别](./project.md)
- [File · 文件操作](./file.md)
- [Storage · SQLite 与事件投影](./storage.md)
- [Snapshot · 文件快照](./snapshot.md)
- [Patch · 补丁](./patch.md)
- [Worktree · 工作区隔离](./worktree.md)

## 第四部分 · 外部服务与扩展 {#part-5}

- [Auth · 凭证与服务认证](./auth.md)
- [MCP · 外部工具协议](./mcp.md)
- [Plugin · 插件](./plugin.md)
- [LSP · 当前实现边界](./lsp.md)
- [Format · 代码格式化](./format.md)
- [Client / SDK · 接入边界](./provider-sdk.md)

## 第五部分 · 配置与基础设施 {#part-6}

- [Config · 配置加载](./config.md)
- [Bus · 事件总线](./bus.md)
- [Env · 环境变量](./env.md)
- [Flag · 功能开关](./flag.md)
- [Global · 全局路径](./global.md)
- [Installation · 安装信息](./installation.md)
- [Bun · 运行时封装](./bun.md)
- [ID · 标识符](./id.md)
- [Util · 通用工具](./util.md)

## 第六部分 · 记忆与上下文 {#part-7}

- [记忆全景：保存、找回与本轮使用](./memory-overview.md)
- [Home Memory：共享工作区与按需读取](./home-memory.md)
- [后台整理：材料、水位与技能维护](./memory-maintenance.md)
- [历史检索：从关键词命中到原始证据](./session-search.md)
- [上下文压缩：保留、摘要与后台预计算](./context-compaction.md)

## 附录 · 源码与维护 {#part-8}

- [逐章源码核对索引](./source-index.md)
