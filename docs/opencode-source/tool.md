---
title: "Tool：注册、请求快照与副作用执行"
description: "区分注册表、本轮模型可见工具和实际执行器，理解 Code Mode 与可恢复工具的加入。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Tool：注册、请求快照与副作用执行

[全书总览](./index.md) · [上一篇](./session.md) · [下一篇](./codemode.md)

::: tip 本章学习目标
区分注册表、本轮模型可见工具和实际执行器，理解 Code Mode 与可恢复工具的加入。
:::

<OpenCodeMap active="tool" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 从固定 Registry 变成可变换的工具域

当前入口是 `core/src/tool.ts`，具体内置工具在 `tool/plugin/`。每个工具通过插件的 `ctx.tool.transform` 注册，工具信息、输入输出 Schema、执行回调与选项由共享 Schema 定义。原书“在 registry.ts 追加一个 import”不再是通用扩展方式。

| 层 | 重要对象 | 作用 |
| --- | --- | --- |
| 注册 | `Tool.Editor.add/update/remove` | 合并内置与扩展工具 |
| 本轮快照 | `Tool.snapshot(policy, options)` | 生成定义与执行映射 |
| 请求整理 | `SessionModelRequest` | 处理上下文钩子、工具改名与删除 |
| 执行 | `snapshot.execute`、`tool/runtime.ts` | 参数解码、钩子、执行及结果规范化 |
| 会话结算 | `SessionStep` | 发布工具事件，处理取消与继续 |

![工具结果通过事件回到历史，权限检查处于实际副作用之前。](/opencode-source/figures/tool-loop.svg)

## 隐藏一个工具与限制一个资源不同

权限策略可以让整个 action 不可达，工具快照据此过滤能力；具体工具还要检查实际路径、命令或资源。例如 Read、Edit、Shell 分别在自己的执行链路申请权限，不能只看模型是否能看到工具名。

这一区分对 MCP 与 Code Mode 尤其重要。工具定义来自外部服务，不代表每个调用都已经获得许可；Code Mode 将多个调用放入脚本，也仍要经过内部工具及其执行策略。

## 执行结果不只有一段 text

工具结果可以包含文本、文件内容、metadata 与结构化输出。`tool/runtime.ts` 负责参数解码、内容规范化和错误结算，`ToolOutput` 还管理较大的输出。不要假定 UI 显示的简短结果就是完整存储内容。

新版工具类型还包含 durable、idempotent 及恢复阶段。它们服务于进程中断和 Code Mode 挂起恢复；副作用是否可重复，必须由工具的具体契约决定，不能自动推导。

## 怎么跟读一个文件写入工具

从 `tool/plugin/write.ts` 找 transform 注册，再追 `FileAccess` 的目标解析与权限、`FileWrite` 的写入封装，最后回到 SessionStep 的工具事件。对照 [File](./file.md)、[Permission](./permission.md) 和 [Snapshot](./snapshot.md)，可同时看到目标路径、批准时点、写后处理和回退边界。

新增工具优先读 [Plugin](./plugin.md)；需要在一个模型回合组合多个工具时读 [Code Mode](./codemode.md)。

::: warning 常见误区
“模型不可见”是能力筛选，“执行时批准”是资源控制。自定义执行器也必须落实自己的副作用边界。
:::

## 本章结论

区分注册表、本轮模型可见工具和实际执行器，理解 Code Mode 与可恢复工具的加入。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么一个工具已经出现在 definitions 中，执行时仍可能被拒绝？

<details><summary>参考答案</summary>

definitions 描述可请求的能力；实际路径、命令及组织策略只有在具体参数形成后才能判定，还可能触发交互批准。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [注册编辑器](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool.ts#L72-L137) · `packages/core/src/tool.ts`
- [本轮工具执行接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool.ts#L101-L166) · `packages/core/src/tool.ts`
- [解码、执行与结果规范化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/runtime.ts#L16-L81) · `packages/core/src/tool/runtime.ts`
- [写入工具](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/write.ts#L33-L69) · `packages/core/src/tool/plugin/write.ts`
- [模型工具策略](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/model-policy.ts#L5-L38) · `packages/core/src/tool/model-policy.ts`
- [上游可恢复工具测试](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/test/durable-tool-restart.test.ts#L391-L456) · `packages/core/test/durable-tool-restart.test.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Code Mode · 工具编排 →](./codemode.md)
