---
title: "Permission：规则覆盖、保存授权与组织策略"
description: "读懂新版 allow / ask / deny 的组合语义，以及实际工具执行前的检查。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Permission：规则覆盖、保存授权与组织策略

[全书总览](./index.md) · [上一篇](./agent.md) · [下一篇](./question.md)

::: tip 本章学习目标
读懂新版 allow / ask / deny 的组合语义，以及实际工具执行前的检查。
:::

<OpenCodeMap active="permission" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 规则变成 action、resource、effect

当前权限核心是 `core/src/permission.ts`，匹配逻辑在 `permission/policy.ts`。规则由 action、resource 和 effect 构成；effect 为 allow、ask、deny。旧版把工具名直接写在配置中的形式仍可能走迁移，当前规范形状应以 Schema 与 normalize 为准。

![组织策略、常规规则、保存授权和交互共同决定一次工具操作，拒绝不会被保存授权覆盖。](/opencode-source/figures/permission-policy.svg)

## 两种合并，不能混为一谈

`PermissionPolicy.override` 是有顺序的覆盖层：后匹配的规则生效，适合默认、Agent、Session 等有意覆盖关系。`fallback` 则只解决基线仍为 ask 的情况，保留基线已确定的 deny 或 allow。

保存授权属于需要理解 fallback 的典型场景。“上次选过始终允许”不能理解成最高优先级覆盖。当前策略已经明确禁止的资源，不应被一条历史授权重新放开。多个资源一起申请时，`evaluateAll` 按 **deny > ask > allow** 汇总，只要其中一个资源被拒绝，整次申请就不能放行。

普通策略没有匹配规则时回到 ask。`isActionDenied` 判断的是所有可能资源是否都被拒绝，供工具整体筛选使用；一条窄范围 deny 不等于整个工具被隐藏。

## 组织策略是另一道边界

`ManagedPolicy` 处理 `tool.use`、`integration.use`、`provider.use` 等组织策略。`tool.use` 拒绝优先阻止调用；`experimental.tool.auto` 拒绝意味着必须询问，而非一律禁止；`experimental.permission.save` 可以限制保存或重用授权。

配置加载将受管设置与策略分别排序。组织策略的效果不能套用“项目配置总覆盖全局配置”的旧规则。详细顺序见 [Config](./config.md)。

## 四个 API 的语义

| API | 做什么 | 何时适合 |
| --- | --- | --- |
| `assert` | 检查并在需要时等待交互 | 执行工具前 |
| `assertNotDenied` | 只阻止 deny，不询问 | 不能弹交互的预检查 |
| `allows` | 只有当前已允许才返回真 | 判断是否可直接运行 |
| `ask` / `reply` | 建立请求并结算答复 | 交互与协议适配 |

无人值守任务有 `Permission.Unattended` 的规则上下文：原本需要 ask 的工作只能在指定规则允许时继续，否则拒绝；配置中的 deny 仍先起效。不能靠“没有用户可点”来自动放宽权限。

## 路径和 Shell 为何要额外处理

文件路径可能带本地、远程机器或 workspace 前缀，还可能受大小写和相对路径别名影响。`policy.ts` 在匹配时显式考虑这些情况。Shell 先扫描命令和目录资源；分析失败时不能把未知当成没有副作用。

权限是应用执行路径的控制逻辑，不等价于内核沙箱。直接运行在进程内的插件、外部工具自己的进程权限和工作区隔离方式仍需分别理解。

::: warning 常见误区
allow 是当前策略允许某个请求，不代表工具执行成功；ask 也不能被当作 allow。组织策略与保存授权的合并不等同于普通后匹配覆盖。
:::

## 本章结论

读懂新版 allow / ask / deny 的组合语义，以及实际工具执行前的检查。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

保存授权能否覆盖当前配置中的 deny？

<details><summary>参考答案</summary>

在 fallback 组合中不能。基线 deny 和 allow 保留，保存授权只为未决 ask 提供后备判断；组织策略还有独立控制。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [override 与 fallback](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission/policy.ts#L92-L157) · `packages/core/src/permission/policy.ts`
- [多资源汇总](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission/policy.ts#L166-L231) · `packages/core/src/permission/policy.ts`
- [权限服务 API](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission.ts#L178-L243) · `packages/core/src/permission.ts`
- [无人值守规则](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission.ts#L81-L146) · `packages/core/src/permission.ts`
- [组织工具策略](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/managed-policy.ts#L71-L136) · `packages/core/src/managed-policy.ts`
- [上游权限测试](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/test/permission.test.ts#L138-L203) · `packages/core/test/permission.test.ts`

- [实际检查顺序、保存授权与无人值守结算](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission.ts#L295-L360) · `packages/core/src/permission.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Question / Form · 用户交互 →](./question.md)
