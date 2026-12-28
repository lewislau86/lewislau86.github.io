---
title: "Formatter：写后格式处理与运行环境限制"
description: "理解格式化器注册、匹配与执行，不把格式化当作代码正确性验证。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Formatter：写后格式处理与运行环境限制

[全书总览](./index.md) · [上一篇](./lsp.md) · [下一篇](./provider-sdk.md)

::: tip 本章学习目标
理解格式化器注册、匹配与执行，不把格式化当作代码正确性验证。
:::

<OpenCodeMap active="format" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 当前是可变换的 Formatter 服务

`core/src/formatter.ts` 管理 formatter 列表，Editor 提供 set 与 remove，file 接口接收 FileAccess.Target。内置定义位于 `formatter/builtins.ts`，用户配置由 `config/plugin/formatter.ts` 贡献。

执行时按文件扩展名找候选，检查 formatter 是否启用，再替换命令里的 $FILE 并运行。某个 formatter 不可用或退出失败时，可继续尝试其他匹配项；成功返回 true，否则返回 false。

## 一个明确的本地限制

实现开头检查 `target.environment.local`，非本地目标返回 false。原因是 formatter 作为服务端自己的子进程，作用于服务端磁盘。不能因为远程 Edit 成功就声称本机 formatter 已格式化远程文件。

工具写入、格式化、诊断和测试是不同层。格式化可能改变最终 diff，所以查看文件变化时要以实际写后结果为准；退出码为零也只能说明该格式命令成功。

需要添加 formatter 时，沿配置插件和 builtins 的契约注册，避免在文章里复制旧 Format.init 的接口。

::: warning 常见误区
格式化只调整工具定义的内容格式，不能证明逻辑、类型和测试正确；远程目标当前也不走本地 formatter。
:::

## 本章结论

理解格式化器注册、匹配与执行，不把格式化当作代码正确性验证。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为何一个远程文件被成功修改后，Formatter.file 仍可能返回 false？

<details><summary>参考答案</summary>

当前实现只格式化 environment.local 的目标；远程写入与本机格式化能力属于不同执行平面。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [匹配与本地限制](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/formatter.ts#L57-L108) · `packages/core/src/formatter.ts`
- [内置定义](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/formatter/builtins.ts#L46-L111) · `packages/core/src/formatter/builtins.ts`
- [配置贡献](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/formatter.ts#L17-L77) · `packages/core/src/config/plugin/formatter.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Client / SDK · 接入边界 →](./provider-sdk.md)
