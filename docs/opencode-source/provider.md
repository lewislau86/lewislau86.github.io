---
title: "Provider：模型目录、连接与原生协议包"
description: "把模型元数据、集成凭证、provider 包与实际请求路由分开理解。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Provider：模型目录、连接与原生协议包

[全书总览](./index.md) · [上一篇](./codemode.md) · [下一篇](./ai-runtime.md)

::: tip 本章学习目标
把模型元数据、集成凭证、provider 包与实际请求路由分开理解。
:::

<OpenCodeMap active="provider" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Provider 不再等于一个 AI SDK 工厂

新版 `core/src/provider.ts` 管理提供者及模型定义，模型执行可以来自原生 `@opencode/ai/providers/*` 包，也可以通过 `aisdk:` 桥接兼容包。旧书中的 `@ai-sdk/*` 清单不能当作当前唯一架构。

| 对象 | 作用 | 位置 |
| --- | --- | --- |
| Provider | 名称、设置、模型定义和激活来源 | `provider.ts` |
| Model | 可用模型、能力、价格、变体和选择 | `model.ts`、`model-resolver.ts` |
| Integration / Credential | 接入方式、账户与认证值 | `integration.ts`、`credential.ts` |
| provider package | 根据 modelID 和 settings 返回执行模型 | `provider.ts` 的 Package 接口 |
| route / protocol | HTTP、WebSocket、请求编码与响应事件 | `packages/ai/src/route/`、`protocols/` |

模型目录、可用凭证和组织策略共同影响“可选模型”。定义存在，不意味着提供者已激活或该账户有权调用。

## 从配置到实际模型

当前规范配置字段是 `providers`，单项可设置 package、settings、headers、body 和 models。模型可覆盖 provider 的设置；凭证字段另行传递给 provider 包。旧单数 `provider` 的格式通过 normalize 与 v1 迁移处理。

`loadPackage` 优先查内置包，再解析已经安装的模块，必要时通过 Npm 服务安装外部包。不要把所有名字都改成某一个 SDK 的 import。`AISDKNative.packageName` 还处理旧 npm scope 与 `aisdk:` 标记。

`config/plugin/provider.ts` 将配置变换为 Provider 和 Model 域的贡献。模型别名、基础模型继承及 endpoint 覆盖都有专门处理，不是浅层合并一个 options 对象。

## 请求参数与超时

Provider 设置区分总超时、响应头等待与分块等待；默认值还会按模型 family 调整。不能把旧文中的“统一 60 秒”之类数值继续当规范。具体默认值见固定源码的 `timeouts`。

真正运行时，Session 选择模型后准备请求，交给 `@opencode/ai` 的协议与传输层。temperature、reasoning、tools 和多模态支持仍取决于实际模型与协议，不能只用一个 provider 名称判断。

## 兼容服务如何排查

先确认 baseURL、package 与模型 ID；再检查该协议支持的输入模态、工具调用和错误形状；最后看 Integration 是否取得凭证、ManagedPolicy 是否允许。一次 /models 查询成功只证明模型发现路径可用，不代表流式工具执行已经通过。

本次更新以静态源码为依据，没有用真实账户验证所有 provider，也没有给出跨提供者性能排名。

::: warning 常见误区
兼容 OpenAI 的 endpoint 不保证支持 Responses、Chat、图片、视频和工具的全部语义。选择的 provider package 与模型能力需要一起核对。
:::

## 本章结论

把模型元数据、集成凭证、provider 包与实际请求路由分开理解。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

providers 中出现了模型，为什么模型选择器仍可能看不到它？

<details><summary>参考答案</summary>

目录定义还要经过提供者激活、凭证、配置变换、模型过滤和组织策略，定义存在并非可调用的充分条件。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [模型执行包接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/provider.ts#L46-L111) · `packages/core/src/provider.ts`
- [包加载](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/provider.ts#L53-L118) · `packages/core/src/provider.ts`
- [请求超时口径](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/provider.ts#L126-L191) · `packages/core/src/provider.ts`
- [兼容桥接标记](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/aisdk-native.ts#L7-L72) · `packages/core/src/aisdk-native.ts`
- [配置贡献](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/provider.ts#L17-L82) · `packages/core/src/config/plugin/provider.ts`
- [规范 provider 配置](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/provider.ts#L22-L87) · `packages/schema/src/config/provider.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：AI · 协议与传输 →](./ai-runtime.md)
