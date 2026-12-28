---
title: "Shell：目标环境、命令扫描与取消"
description: "沿实际 Shell 工具理解工作目录、资源授权和进程结算。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Shell：目标环境、命令扫描与取消

[全书总览](./index.md) · [上一篇](./pty.md) · [下一篇](./share.md)

::: tip 本章学习目标
沿实际 Shell 工具理解工作目录、资源授权和进程结算。
:::

<OpenCodeMap active="shell" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## Shell 不只在服务器本机运行

`tool/plugin/shell.ts` 是模型工具入口，`core/src/shell.ts` 管理运行能力，`shell/permissions.ts` 生成授权请求。目标目录与 Environment 决定命令在哪台机器、哪个工作区运行。

命令选择、扫描、捕获和结果整理分别在 `shell/select.ts`、`scan.ts`、`capture.ts`、`result.ts`。旧版用一个 Bun.spawn 片段概括全部执行，会丢掉这些边界。

## 扫描怎样进入授权

扫描成功时，执行路径会解析命令资源和目录参数，为工作目录及外部目录生成请求，再检查 shell 权限。目录解析遵循目标环境的路径规则，不一定等于服务端的 node:path。

扫描失败时，代码为未知目录范围和原命令生成更保守的申请，并保留失败原因；这类操作不会因“没识别出风险”自动允许，也不会把不可靠解析结果保存成宽泛授权模式。

## 运行、后台与停止

长命令可能进入 Job 或持久终端路径；工具返回后台标识不等于命令成功。取消要停止实际工作并结算工具状态，输出中断、退出非零和用户拒绝都有不同意义。

会话还可带 `SessionEnvironment` 的临时变量。环境变量可能影响子进程，但它与 provider 的凭证服务、服务端进程环境不是同一个配置对象。

::: warning 常见误区
命令文本匹配和应用权限不是内核沙箱。Shell 能做什么还受实际运行账户、目标机器和工作区约束。
:::

## 本章结论

沿实际 Shell 工具理解工作目录、资源授权和进程结算。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

扫描失败为什么仍需要目录权限请求？

<details><summary>参考答案</summary>

未知命令可能访问任意目录。无法分析不能当成没有目录副作用，必须走保守的授权分支。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [Shell 工具](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/shell.ts#L394-L459) · `packages/core/src/tool/plugin/shell.ts`
- [扫描到权限请求](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/shell/permissions.ts#L17-L63) · `packages/core/src/shell/permissions.ts`
- [Shell 运行服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/shell.ts#L177-L242) · `packages/core/src/shell.ts`
- [会话临时变量](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/environment.ts#L9-L33) · `packages/core/src/session/environment.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Share · 兼容字段与会话导出 →](./share.md)
