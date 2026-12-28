---
title: "LSP：兼容配置与当前实现的核对边界"
description: "学会区别仍可解析的配置和已经接入执行链路的语言服务。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# LSP：兼容配置与当前实现的核对边界

[全书总览](./index.md) · [上一篇](./plugin.md) · [下一篇](./format.md)

::: tip 本章学习目标
学会区别仍可解析的配置和已经接入执行链路的语言服务。
:::

<OpenCodeMap active="lsp" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 本次源码核对得到什么

原书描述了旧版 LSP 服务器安装、启动、诊断注入和工具接口。当前固定提交中，`packages/schema/src/config/lsp.ts` 仍定义 LSP 配置，`core/src/config/normalize.ts` 也保留相应规范化；但当前 Core 没有原书那套 lsp 运行模块，内置插件注册与 Protocol 主组合中也未找到等价语言服务链路。

因此本章不把“配置解析成功”描述成“已启动语言服务器”。原书中的旧 API 和自动安装行为已从当前正文撤下，原文保留在归档下载中。

## 保留 Schema 的含义

ConfigLSP 允许布尔开关或按名称配置 server，其中包含 command、extensions、env、initialization 等字段。字段可以为迁移、兼容或后续集成保留；只有找到消费者，才能知道它是否生效。

这也是阅读快速演进源码的重要方法：先查定义，再查配置贡献者、服务构造、调用者和测试。一个字段被 normalize 接受，最多证明它属于可解析配置。

## 当前怎么理解代码反馈

文件读取、编辑和格式化仍可沿 File 与 Formatter 跟读；构建、类型检查和测试可由 Shell 执行。它们不等同于旧 LSP 的持续诊断流。

这里的未接入结论限于本书跟踪的 TypeScript Core、Server 和协议主链路，没有据此判断所有外部插件、编辑器自身或未来提交的 LSP 能力。

::: warning 常见误区
Schema 中存在 lsp 不能证明语言服务已运行；格式化成功也不能代替编译器诊断和测试。
:::

## 本章结论

学会区别仍可解析的配置和已经接入执行链路的语言服务。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

要确认某配置当前生效，最少还应该找到哪类代码？

<details><summary>参考答案</summary>

除了定义和解析，还要找到读取该配置并构造能力的消费者，以及实际调用与验证路径。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [保留的配置 Schema](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/lsp.ts#L6-L19) · `packages/schema/src/config/lsp.ts`
- [配置归一化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/normalize.ts#L221-L286) · `packages/core/src/config/normalize.ts`
- [当前内置能力组合](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/internal.ts#L220-L285) · `packages/core/src/plugin/internal.ts`
- [当前协议组合](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) · `packages/protocol/src/api.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Format · 代码格式化 →](./format.md)
