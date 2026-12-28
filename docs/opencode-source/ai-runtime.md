---
title: "AI 运行时：原生协议、传输与 Rust 工程"
description: "把模型 API 适配、流事件、工具运行与上层会话策略分开。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# AI 运行时：原生协议、传输与 Rust 工程

[全书总览](./index.md) · [上一篇](./provider.md) · [下一篇](./agent.md)

::: tip 本章学习目标
把模型 API 适配、流事件、工具运行与上层会话策略分开。
:::

<OpenCodeMap active="ai-runtime" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 从旧 streamText 追到 @opencode/ai

TypeScript 会话步骤依赖 `@opencode/ai/effect` 的 AI.Service。AI 接口提供 text 的 stream/generate/compact，以及图片、视频、语音等分组能力；具体 provider 包给出模型，route 层安排请求，protocols 负责协议编解码。

| 层 | 职责 | 入口 |
| --- | --- | --- |
| Core Session | 上下文、步骤、权限、工具与恢复策略 | `session/runner/step.ts` |
| AI Service | 统一模型操作与事件接口 | `ai/src/ai-service.ts`、`ai.ts` |
| Provider package | 模型、endpoint 与默认协议 | `ai/src/providers/` |
| Route / transport | 请求执行、HTTP、WebSocket | `ai/src/route/` |
| Protocol | 请求体与响应事件转换 | `ai/src/protocols/` |

协议不仅是换 baseURL。工具调用、reasoning、缓存、continuation、媒体与错误状态都可能有不同语义。兼容服务测试应明确所用协议和模型，而非只说“兼容 OpenAI”。

## 流怎样进入会话

AI 层把 provider 输出转换成统一事件；SessionStep 消费它们，发布会话事件并执行 Tool 快照中的实际调用。恢复策略则由 Runner 决定，包括上下文过长、媒体限制、输出上限和可重试错误等。

普通请求、标题、压缩和独立生成可能使用不同上下文钩子与参数，调试时先确认是哪一类请求。

## Rust ai-rs 的定位

同一提交还包含 `packages/ai-rs`，Rust 库位于 `crates/opencode-ai`，有 provider、protocol、transport 与媒体等实现。锁定提交的改动正发生在这部分，但 TypeScript Core 的引用仍明确指向 TypeScript `@opencode/ai`。

本书把 Rust 工程作为并行源码入口，不声称它已替换所有 TypeScript 调用链，也不在没有实测的情况下比较二者性能。

## 本次验证到哪里

本章已静态核对接口、调用者和对应源码文件；记忆专题另有局部离线测试，未运行全套 TypeScript/Rust 测试或真实模型。模型连接、跨平台二进制与吞吐不属于本章已验证范围。

::: warning 常见误区
AI 层有相似接口不代表不同协议功能完全一致；仓库同时有 Rust 实现也不等于当前 Core 自动选择 Rust。
:::

## 本章结论

把模型 API 适配、流事件、工具运行与上层会话策略分开。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

判断 TypeScript Core 使用哪种 AI 实现，最直接的证据是什么？

<details><summary>参考答案</summary>

检查实际 import、包 exports 和服务 Layer 的组装，而不是只看最近一次提交修改的目录。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [Core 使用的 AI 服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/step.ts#L83-L148) · `packages/core/src/session/runner/step.ts`
- [AI 操作接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/ai/src/ai-service.ts#L12-L21) · `packages/ai/src/ai-service.ts`
- [AI 服务组装](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/ai/src/ai.ts#L24-L89) · `packages/ai/src/ai.ts`
- [请求执行](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/ai/src/route/executor.ts#L243-L308) · `packages/ai/src/route/executor.ts`
- [Rust 工作区](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/ai-rs/Cargo.toml#L1-L60) · `packages/ai-rs/Cargo.toml`
- [Rust 库入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/ai-rs/crates/opencode-ai/src/lib.rs#L1-L66) · `packages/ai-rs/crates/opencode-ai/src/lib.rs`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Agent · 行为配置 →](./agent.md)
