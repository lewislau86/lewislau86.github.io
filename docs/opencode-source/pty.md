---
title: "PTY：交互终端、输出游标与连接票据"
description: "理解普通 PTY 的进程生命周期、重连重放和持久终端的不同职责。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# PTY：交互终端、输出游标与连接票据

[全书总览](./index.md) · [上一篇](./ide.md) · [下一篇](./shell.md)

::: tip 本章学习目标
理解普通 PTY 的进程生命周期、重连重放和持久终端的不同职责。
:::

<OpenCodeMap active="pty" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## PTY 服务管理活着的终端进程

当前 `core/src/pty.ts` 提供 list、get、create、update、remove、write、attach。实现按运行时加载 `#pty` 对应后端；无法承载本地终端的环境会报 UnavailableError。

退出后的终端仍可保留状态、exit code 和部分输出，直到显式删除；保留缓冲与退出会话数量都有上限。这是观察性状态，不等于进程还在运行。

## 连接为什么需要先 replay 再 activate

attach 返回 replay、cursor、write、activate 与 detach。调用方先应用已保留输出和游标，再启用 live delivery，避免接入时把历史与实时输出交错。cursor 是绝对输出位置，不能当成数组索引。

HTTP 契约在 `protocol/groups/pty.ts`，连接路径为 `/api/pty/:ptyID/connect`，有单独连接票据语义。浏览器 WebSocket 的连接方式与普通 JSON 请求不同，不能任意复用旧 URL。

## 普通 PTY 与 Persistent PTY

`persistent-pty/`、相应协议 Group 与 server handler 处理需要更长生命周期及 handoff 的终端工作。它不是普通 PTY 缓冲区改个大小；进程托管、服务重启和会话关联都要沿它自己的实现阅读。

模型运行命令通常从 [Shell](./shell.md) 工具进入，最终可能使用终端相关基础设施。前端手动打开终端与模型工具执行的权限入口也不能混淆。

::: warning 常见误区
保留了退出输出不代表终端可继续输入；普通 PTY 服务的重连也不等于服务重启后进程必然存活。
:::

## 本章结论

理解普通 PTY 的进程生命周期、重连重放和持久终端的不同职责。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么不能一 attach 就立即向 UI 推送 live 输出？

<details><summary>参考答案</summary>

客户端必须先应用重放内容与游标，随后 activate 才能维持历史和实时输出的顺序。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [重放与激活契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/pty.ts#L64-L129) · `packages/core/src/pty.ts`
- [PTY 接口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/pty.ts#L88-L153) · `packages/core/src/pty.ts`
- [连接契约](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/groups/pty.ts#L12-L77) · `packages/protocol/src/groups/pty.ts`
- [持久终端入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/persistent-pty.ts#L1-L1) · `packages/core/src/persistent-pty.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Shell · 命令执行 →](./shell.md)
