---
title: "Prompt：历史、指令、工具与请求钩子"
description: "追踪新版最终模型请求的形成位置，并区分存储消息与发给模型的消息。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Prompt：历史、指令、工具与请求钩子

[全书总览](./index.md) · [上一篇](./architecture.md) · [下一篇](./effect-runtime.md)

::: tip 本章学习目标
追踪新版最终模型请求的形成位置，并区分存储消息与发给模型的消息。
:::

<OpenCodeMap active="prompt-assembly" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 不再是一条固定字符串拼接公式

旧书按 `SystemPrompt.provider`、`MessageV2.toModelMessages` 与 `streamText` 展开。新版主要看 `session/context.ts`、`session/model-request.ts` 和 `runner/to-llm-message.ts`。请求由结构化 SystemPart、Messages、Tools 与生成参数共同组成。

![上下文选择、历史重放、系统指令、工具快照和插件钩子汇合为模型请求。](/opencode-source/figures/prompt-assembly.svg)

## 第一段：输入物化与历史选择

用户提交的文本、文件、Agent 提及和 Skill 提及先由 `SessionPrompt.prepare/materialize` 整理。附件可能进入 Blob 存储，Skill 内容通过技能服务解析；它们并非都按原始文件路径直接发给模型。

执行步骤从 `SessionContext.select/load` 得到当前会话、Agent、模型、工具快照、初始指令与选中的历史。压缩、撤销和后续注入都会改变可用历史，因此数据库中的全部消息不等于本轮上下文。

`SessionModelRequest.replay` 调用 `toLLMMessages` 转换选中的历史。附件路径、模型引用及 provider metadata key 都参与转换。阅读多模态请求时还要检查 provider 实际 API 支持，模型目录声称支持视频，不保证所有兼容协议都能携带视频。

## 第二段：基础 system 与项目指令

`baseTranscript` 首先采用非空的 `agent.system`，否则调用 `SessionSystemPrompt.make`，按本轮工具名称补充操作指导。随后把 `Instructions.join(initial)` 加入另一段 SystemPart。空文本段会被过滤。

这个“基础请求”还不是网络最终内容。内置插件可按模型调整 system；项目指令、环境信息、Skill 与读取文件后发现的局部规则，分布在 Instructions、SessionHistory 和相应插件路径中。不能用一条旧版顺序公式概括全部情况。

`SessionInstructions` 支持沿目录发现指令，并对单文件大小做有界读取。`InstructionState` 将初始指令准备与历史状态关联；某些初始化失败会让已接纳输入继续待处理，而非在缺指令时直接运行。

## 第三段：工具快照与上下文钩子

工具注册表生成本轮快照，包含模型可见 definitions 和实际执行入口。`prepare` 为上下文钩子深拷贝工具定义，避免某会话的 schema 改写污染共享定义。

钩子返回后会建立“展示名称 → 原工具定义”的映射。工具改名后的执行仍需找到实际注册项；凭空增加一个名字不会自动创造执行器。存储消息中的 metadata 可供钩子阅读，发给 provider 前会剥离不该外传的存储 metadata。

普通对话使用 `session.context`，标题、压缩、独立生成等有各自钩子。调试某条 system 时先确认请求种类，否则可能抓到标题请求。

## 第四段：路由与 HTTP

`model.request` 可以改变模型请求的路由配置，`http.request`、`http.response` 处理传输阶段。WebSocket 与回退 HTTP 路径都要考虑这些钩子，不能只在旧 `llm.ts` 中找唯一 fetch。

调试应分别记录“选择的历史”“上下文钩子后的结构”“实际传输请求”，并在本地处理凭证与私人文件内容。本章没有提供旧书那种假定固定参数形状的全量日志补丁。

## 记忆怎样成为本轮材料

Home Memory 先通过 Reference 公告路径与用途，正文仍需按需读取。Prompt 使用的是选定的活动历史、指令和读取结果，数据库中有记录并不等于模型已看到。[记忆全景](./memory-overview.md)区分材料来源，[上下文压缩](./context-compaction.md)解释活动历史的替换。

::: warning 常见误区
项目指令进入模型上下文不代表获得操作系统权限。工具权限必须在执行路径继续检查；system 指令也会被后续钩子改变。
:::

## 本章结论

追踪新版最终模型请求的形成位置，并区分存储消息与发给模型的消息。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

修改上下文钩子里的工具名字，为什么还要保留到原定义的映射？

<details><summary>参考答案</summary>

模型调用的是钩子后展示的名字，执行器仍来自注册表。映射保证两者对应，也防止只造出一个新名字就执行未注册能力。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [基础 system 与历史](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/model-request.ts#L144-L209) · `packages/core/src/session/model-request.ts`
- [工具定义拷贝与映射](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/model-request.ts#L500-L565) · `packages/core/src/session/model-request.ts`
- [模型请求与 HTTP 钩子](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/model-request.ts#L648-L713) · `packages/core/src/session/model-request.ts`
- [上下文服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/context.ts#L52-L117) · `packages/core/src/session/context.ts`
- [目录指令读取边界](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/instructions.ts#L23-L88) · `packages/core/src/session/instructions.ts`
- [存储消息到模型消息](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/to-llm-message.ts#L89-L154) · `packages/core/src/session/runner/to-llm-message.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Effect · 服务与生命周期 →](./effect-runtime.md)
