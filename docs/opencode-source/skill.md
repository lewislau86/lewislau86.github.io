---
title: "Skill：本地目录、虚拟资源与按需读取"
description: "理解新版 Skill 不一定对应一份本地文件，并追踪发现、读取、授权与注入。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Skill：本地目录、虚拟资源与按需读取

[全书总览](./index.md) · [上一篇](./question.md) · [下一篇](./command.md)

::: tip 本章学习目标
理解新版 Skill 不一定对应一份本地文件，并追踪发现、读取、授权与注入。
:::

<OpenCodeMap active="skill" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 注册表先描述能力，内容可以后加载

`core/src/skill.ts` 支持 DirectorySource、UrlSource、EmbeddedSource。Skill 的正文既可以直接是字符串，也可以是第一次用到时才执行的读取效果；注册表中还可保存虚拟文件与 MCP 来源信息。

因此“列出技能”不意味着已读完所有 SKILL.md，更不意味着把所有内容塞进 system。`content`、`read`、`resolve` 与 `instructions` 分别处理正文、附属文件、按 ID 寻找能力和模型可见内容。

## 两类位置

| 位置 | 内容在哪里 | 怎样引用 |
| --- | --- | --- |
| disk | 本地 Skill 文件夹 | 目录及相对文件 |
| virtual | 注册表或远端服务 | `skill://<id>/<file>` |

`parseFilePath` 与 `parseAddress` 约束路径并规范化 URI。读取虚拟 Skill 时不能自己拼一个本地路径；MCP Skill 还要遵守服务返回的版本与文件信息。

`skill/discovery.ts` 负责 URL 等发现路径中的安全相对路径检查。配置发现还覆盖 `.opencode`、`.agents`、`.claude` 体系，具体启用条件以 ConfigDiscovery 和对应配置插件为准。

## 如何进入会话

显式提及的 Skill 在 `SessionPrompt.materialize` 中 resolve，再取 instructions 和文件信息，形成输入内容；模型主动调用 skill 工具则走 `tool/plugin/skill.ts`，在执行中检查授权。

`Skill.available` 按策略过滤目录可见性，`approval` 生成实际权限资源。加载成功、对模型可见和允许执行配套操作是不同阶段。技能里的文字仍属于上下文，执行文件或脚本要经过相应工具。

## 经验怎样变成可复用流程

Home Memory 的维护提示允许修复已有技能，并将重复工作沉淀为 Skill。事实偏好适合放在记忆笔记，验证步骤适合写成技能；读取说明仍不会自动授予执行权限。见[后台整理](./memory-maintenance.md)与[经验复用和 RSI 的边界](./context-compaction.md#rsi-boundary)。

[![对话经验被整理为笔记与技能，后续任务按需读取；固定评测、晋升与回退是另外需要设计的环节。](/opencode-source/figures/memory-skill-feedback.svg)](/opencode-source/figures/memory-skill-feedback.svg)

图的蓝绿部分对应当前组织与复用路径，橙色部分是工程扩展，不能当作内置完整 RSI。[打开原图](/opencode-source/figures/memory-skill-feedback.svg)。

::: warning 常见误区
skill:// 是虚拟资源地址，不能当作磁盘路径；读取技能说明不会自动授权其附带的命令。
:::

## 本章结论

理解新版 Skill 不一定对应一份本地文件，并追踪发现、读取、授权与注入。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么 Skill 内容允许懒加载？

<details><summary>参考答案</summary>

技能目录可先向模型展示名称和用途，只有选中时才取正文与文件，减少预读开销，也适配远端来源。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [懒加载内容](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/skill.ts#L75-L140) · `packages/core/src/skill.ts`
- [技能 URI](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/skill.ts#L117-L182) · `packages/core/src/skill.ts`
- [发现路径检查](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/skill/discovery.ts#L27-L92) · `packages/core/src/skill/discovery.ts`
- [提及技能的物化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/prompt.ts#L68-L133) · `packages/core/src/session/prompt.ts`
- [技能工具](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/skill.ts#L31-L73) · `packages/core/src/tool/plugin/skill.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Command · 内置命令 →](./command.md)
