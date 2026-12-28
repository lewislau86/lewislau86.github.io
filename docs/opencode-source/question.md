---
title: "Question 与 Form：等待答复也是执行状态"
description: "区分用户需求澄清、权限批准和通用表单的职责。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Question 与 Form：等待答复也是执行状态

[全书总览](./index.md) · [上一篇](./permission.md) · [下一篇](./skill.md)

::: tip 本章学习目标
区分用户需求澄清、权限批准和通用表单的职责。
:::

<OpenCodeMap active="question" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 旧 Question 模块拆成工具和表单服务

当前提问能力在 `tool/plugin/question.ts`，通用交互状态由 `form.ts` 管理。QuestionTool 把一组问题转换成 Form，等待终态，再将答案转成模型可理解的工具结果。

调用前仍先检查 `question` 权限；用户关闭问题会形成 `QuestionTool.CancelledError`，并非自动选择第一个答案。题目支持的选项、多选和自由输入由 Question Schema 与表单字段共同决定。

## Form 管理什么

| 操作 | 职责 |
| --- | --- |
| create / ask | 创建交互；ask 还等待完成 |
| get / list / state | 查询待答复和已结算状态 |
| reply | 校验答案，结算交互 |
| cancel / close | 取消或在关闭时结束等待 |

实现用 Deferred 连接“工具正在等”与“客户端提交了答案”。重复答复、无效答案和不存在的表单都有独立错误。UI 不能只把问题当作一段普通聊天文本。

权限批准与 Question 都会等待用户，但前者决定是否可执行某操作，后者采集需求或选择。协议层分别有 PermissionGroup 与 FormGroup；接客户端时不应把二者合并为同一种 reply。

阅读取消行为时继续追 `session/interaction-settlement.ts` 和 SessionStep。交互结束后，运行中的工具与会话也需要一致结算。

::: warning 常见误区
推荐选项只是展示顺序和提示，不是用户已经批准。取消提问也不是空答案的正常完成。
:::

## 本章结论

区分用户需求澄清、权限批准和通用表单的职责。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

Question 和 Permission 为什么需要不同的回复通道？

<details><summary>参考答案</summary>

Question 采集任务信息；Permission 决定操作授权。两者的数据、错误与执行含义不同。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [提问工具与权限检查](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/question.ts#L49-L114) · `packages/core/src/tool/plugin/question.ts`
- [表单接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/form.ts#L87-L152) · `packages/core/src/form.ts`
- [表单协议](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/groups/form.ts#L7-L26) · `packages/protocol/src/groups/form.ts`
- [交互结算](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/interaction-settlement.ts#L13-L32) · `packages/core/src/session/interaction-settlement.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Skill · 技能 →](./skill.md)
