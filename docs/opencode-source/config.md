---
title: "Config：多来源加载、迁移与组织策略"
description: "读懂规范化文档、加载顺序及设置与策略的不同优先级。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Config：多来源加载、迁移与组织策略

[全书总览](./index.md) · [上一篇](./provider-sdk.md) · [下一篇](./bus.md)

::: tip 本章学习目标
读懂规范化文档、加载顺序及设置与策略的不同优先级。
:::

<OpenCodeMap active="config" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 配置先变成文档，再贡献领域能力

当前实现分成 discovery、variable、normalize、watch 与 config/plugin。配置文件被解析为规范化 Document，随后各域插件贡献 Agent、Provider、MCP、Skill 等状态；不是读一次 JSON 后把全局对象永久缓存。

`normalize.ts` 会处理历史格式、非法字段和迁移诊断。新版常用 agents、providers、permissions、settings 等规范形状；旧单数与旧 options 可能经迁移继续接受，但不该在新版正文继续作为唯一标准。

## 加载顺序与覆盖

`Config.load` 的主要顺序如下。普通设置通常由较后来源覆盖，但具体字段由相应域的折叠逻辑决定，不能假定所有数组都拼接。

| 由低到高的设置来源 | 说明 |
| --- | --- |
| Integration / Well-known 文档 | 接入或组织提供的配置 |
| 全局配置目录 | 用户级文件和补充内容 |
| 显式文件、目录发现的文件 | 调用选项与项目祖先发现 |
| 项目 .opencode 目录 | 项目补充能力 |
| 可选个人项目 overlay | 仅在 project_overlay 开启时加入 |
| 内联 content | 作为虚拟配置文档 |
| managed settings | 系统受管配置，最后生效 |

代码会把 managed policies 提前拆出排序。组织策略按另一套优先关系评估，让用户或项目文件不能简单取消上层限制。配置被限制为不供应能力时，其策略也可能继续保留，防止禁用 Integration 反而移除组织约束。

## 系统受管配置

系统路径按平台区分；macOS 还检查 Managed Preferences，Windows 还检查 Group Policy。项目文件、用户环境变量与管理员部署的策略不是同一信任层。

此处解释源码支持的机制，没有代替具体单位制定策略，也没有把配置存在当作部署验收通过。

## 变量与重载

`ConfigVariable` 支持 `{env:NAME}` 与 `{file:path}`，引用文件按配置来源位置解析，并登记 watch 引用。缺失或不可读文件可能被替换为空并记录诊断，所以配置被接受不保证认证值非空。

watch、重载锁和域 reload 让文件变化重新进入注册状态。排查时先看来源与 normalization diagnostic，再看对应域实际注册结果。不要只用“项目优先于全局”解释所有不生效现象。

::: warning 常见误区
设置覆盖顺序与组织策略优先级不同；旧字段可迁移不代表新旧格式在所有组合下完全等价。
:::

## 本章结论

读懂规范化文档、加载顺序及设置与策略的不同优先级。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么组织策略不能简单跟随普通设置一起“后加载覆盖”？

<details><summary>参考答案</summary>

项目或用户设置需要可覆盖的偏好，而组织策略必须维持更高层约束。源码将其分开排序和评估。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [配置加载与顺序](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config.ts#L344-L409) · `packages/core/src/config.ts`
- [系统受管来源](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/discovery.ts#L31-L96) · `packages/core/src/config/discovery.ts`
- [规范化与迁移](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/normalize.ts#L31-L96) · `packages/core/src/config/normalize.ts`
- [变量与文件引用](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/variable.ts#L44-L109) · `packages/core/src/config/variable.ts`
- [策略排序](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/managed-policy.ts#L11-L76) · `packages/core/src/managed-policy.ts`
- [配置到领域贡献](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/provider.ts#L17-L82) · `packages/core/src/config/plugin/provider.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Bus · 事件总线 →](./bus.md)
