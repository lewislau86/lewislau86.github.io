---
title: "记忆全景：保存、找回与本轮使用"
description: "区分历史、长期记忆、技能、全文索引和当前上下文，并追踪一条项目偏好的来源与使用时点。"
pageClass: opencode-book
---

# 记忆全景：保存、找回与本轮使用

[全书总览](./index.md) · [上一篇](./util.md) · [下一篇](./home-memory.md)

::: tip 本章学习目标
区分历史、长期记忆、技能、全文索引和当前上下文，并追踪一条项目偏好的来源与使用时点。
:::

<OpenCodeMap active="memory-overview" />

::: info 源码基线与证据范围
固定官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)（2026-12-28）。以下解释来自固定源码；贯穿示例是人工构造的教学材料，未调用模型验证记忆提炼效果。[版本与运行验证范围](./version-guide.md)。
:::

## 换一个会话，还记得用哪个包管理器吗？

设想一个人工构造的对话：用户先说“示例使用 npm”，后来在 `demo-web` 项目中补充“这个项目改用 pnpm，其他项目照旧”。下一次进入 `demo-web`，Agent 应该用 pnpm；进入别的项目，则不能把局部更正推广成全局规定。

这里至少有三个问题：原话还在吗？有没有整理成便于复用的记录？本轮模型真的读取了吗？数据库保存了原话，只回答第一个问题。OpenCode 将这几件事交给不同模块，阅读源码时先沿着数据走，才能判断“记住了”具体指什么。

[![原始会话保留证据，全文索引帮助找回，Home Memory 和 Skill 保存整理结果；Reference 只公告入口，实际读取的内容才进入当前上下文。](/opencode-source/figures/memory-layers.svg)](/opencode-source/figures/memory-layers.svg)

读图：上半部是留存与整理，下半部是本轮使用。箭头表示可能的数据路径，不表示每次请求都会自动完成所有步骤。[打开原图](/opencode-source/figures/memory-layers.svg)。

## 五种对象，各自回答一个问题

| 对象 | 主要保存什么 | 何时对本轮有用 | 本例中的内容 |
| --- | --- | --- | --- |
| 原始会话历史 | 用户消息、助手消息和工具记录等持久事实 | 进入活动历史，或被工具回读后 | 两次要求及其发生目录 |
| Home Memory | 共享文件工作区里的持久笔记、文档和脚本 | Agent 按需读文件后 | 全局 npm 偏好、demo-web 的 pnpm 例外 |
| Skill | 可发现、可按需读取的工作流程及附属资源 | 被提及或通过工具加载后 | “修改依赖后如何验证”流程 |
| Session Search 索引 | 标题、用户/助手文本、完成的压缩摘要的全文索引 | search 找到来源，再 read 展开 | 包含 pnpm 的消息位置 |
| 当前上下文 | 本轮选定的历史、指令、工具定义和读取结果 | 模型请求实际组装时 | 项目例外、当前任务和必要证据 |

全文索引是一种派生数据，不是模型学到的知识。Skill 把经验组织成可执行的步骤，也不等于改动了模型权重。[Prompt 章](./prompt-assembly.md)解释这些材料怎样进入请求；本专题关注材料从哪里来、是否适用、怎样压缩。

## 沿同一条更正走一遍

第一步是保存证据。两次对话各有消息与会话来源，后续检索可以确认“这个项目”究竟指哪个目录。不要只凭一句孤立的“改用 pnpm”推断所有项目都变化了。

第二步是整理。以下是**人工预写的笔记示意**，不代表模型已经成功产生这些文件：

| 建议组织位置 | 示意笔记 | 核查要求 |
| --- | --- | --- |
| `files/memory/preferences.md` | 示例默认使用 npm；存在项目例外时遵循例外 | 保存适用范围与来源线索 |
| `files/memory/projects/demo-web/package-manager.md` | demo-web 改用 pnpm；更正替代本项目旧要求 | 核对项目名、原始会话与当前仓库事实 |

这是便于 grep 的一种写法，源码没有强制这些文件名，也没有固定的事实 Schema。项目团队共同遵守的规则应写进项目自己的 `AGENTS.md`；共享个人笔记不能替代仓库规范。

第三步是下轮使用。Home Memory 注册名为 `files` 的 Reference，提示模型这里有持久资料，但不会把目录中所有正文自动装进请求。只有实际读到项目笔记，或 search/read 回读到原话，这条更正才有机会影响本轮回答。是否最终选对包管理器，还要看模型执行及仓库里的 lockfile、脚本等现实证据。

## 长期整理和短期压缩，方向不同

Home Memory 关注跨会话可复用的事实与工作流程；上下文压缩关注“眼前这件事怎样继续”。前者适合保留稳定偏好，后者要保留任务目标、决定和未完成事项。

压缩之后，原始对话可以仍在数据库，但当前模型主要看到摘要、保留区及后续消息。若摘要漏了“其他项目照旧”，应回读原始来源再修正判断；不能因为数据库有旧消息，就假定模型已经看过。

## 按问题进入源码

从 [Home Memory](./home-memory.md) 看共享目录与 Reference；从 [后台整理](./memory-maintenance.md) 看材料怎样采集、请求怎样入队；从 [历史检索](./session-search.md) 找原始证据；从 [上下文压缩](./context-compaction.md) 看本轮保留什么。已有的 [Storage](./storage.md)、[Skill](./skill.md) 和 [Session](./session.md) 提供各自基础机制。

::: warning 常见误区
保存原话、建立索引、整理笔记、模型读取和回答正确是不同的验收点。目录里出现一份人工笔记，不能证明后台模型成功提炼了记忆；搜索命中也不能证明这条偏好仍然有效。
:::

## 本章结论

OpenCode 的记忆由多条读写路径协作完成。判断是否“记住”，要同时问来源、范围、读取时点和最终行为。本专题用一条项目更正贯穿这些路径，并将模型效果留给独立实验。

## 检查理解

新会话能列出 files Reference，是否足以证明它知道 demo-web 使用 pnpm？

<details><summary>参考答案</summary>

不足。Reference 公告名称、路径和说明；还要核对是否读过相应内容、是否回读来源，以及本次操作是否遵循项目范围。

</details>

## 参考资料

以下链接均固定到同一源码提交。机制测试的实际执行范围另见[版本与验证记录](./version-guide.md#memory-validation)。

- [共享工作区说明与注册](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L42-L103) · `packages/core/src/plugin/home-memory.ts`
- [Reference 公告内容](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/reference/instructions.ts#L8-L30) · `packages/core/src/reference/instructions.ts`
- [活动上下文的加载入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/store.ts#L240-L253) · `packages/core/src/session/store.ts`
- [全文索引覆盖范围](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-index.ts#L10-L46) · `packages/core/src/session/search-index.ts`
- [技能内容与按需加载](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/skill.ts#L75-L140) · `packages/core/src/skill.ts`
- [压缩边界后的活动历史](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/history.ts#L280-L307) · `packages/core/src/session/history.ts`

[逐章源码核对索引](./source-index.md) · [下一篇 →](./home-memory.md)
