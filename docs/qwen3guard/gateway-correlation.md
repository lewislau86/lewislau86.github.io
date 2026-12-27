---
title: "第 28 章：如何把回答关联到正确的计划"
description: 让两条模型请求按相反顺序返回，验证原请求和候选回答的关联。
pageClass: qwen3guard-course
---

# 第 28 章：如何把回答关联到正确的计划

[课程总览](./index.md) · [上一章](./gateway-stream.md) · [下一章](./gateway-mcp.md)

::: tip 本章学习目标
- 让两条模型请求按相反顺序返回，验证原请求和候选回答的关联。
- 检查重复、到期、取消和重试时，审核服务如何处理缺失的上下文。

**前置**　[第 27 章 · SSE 窗口如何暂存和放行](./gateway-stream.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。真实网关转发两条并发请求，过期和取消使用本地状态机的逻辑时钟。
:::

桌上有两张工单。A17 要求先看草稿，B42 则允许提交。两次请求都被审核服务读过，随后它只收到一份候选回答。能不能取「最近读过的问题」，把它和回答拼成一组？

<QwenGuardMap edition="agent" active="gateway-correlation" />

## 1. 特意让后来的请求先返回

本章先把工单缩短到只有编号。这样可以直接从响应的「草稿-A17」或「草稿-B42」核对配对结果。真实业务不能依赖模型按要求重复任务编号，程序也不会用返回正文选取上下文。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。按[第 24 章](./gateway-routes.md)准备同目录的网关可执行文件。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py correlation
```

<<< @/public/qwen3guard/outputs/gateway-correlation.txt

[![A17 和 B42 按顺序发起，B42 先返回。两次回调使用各自的 one 和 two 标记。](/qwen3guard/figures/gateway-correlation.svg)](/qwen3guard/figures/gateway-correlation.svg)

图中每一列是一条回调，沿着颜色找同一个标记。第一次请求标记为 `one`，第二次标记为 `two`。先回来的 B42 取走自己的记录，后回来的 A17 仍能找到它最初送进来的内容。

如果只用一个共享变量，B42 写入时就覆盖了 A17。第一份回来的回答碰巧匹配，第二份只能得到错误记录或空值。一次成功很容易掩盖关联规则本身的问题。

## 2. 两个回调如何得到同一个标记

回到[第 24 章的配置](./gateway-routes.md)。本地客户端用请求头 `x-book-run` 传入试验标记。两项 Webhook 配置都通过 CEL 表达式读取原始请求的这个头，再把值放到传给审核服务的请求头中。回调服务只读这个头，不把任务正文写进额外的头字段。

看 [apply_header_expressions](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/webhook.rs#L201-L240)。这里的表达式使用原始请求的上下文。在[响应审核入口](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L2855-L2869)，除候选回答之外还有 `req_snapshot`。这解释了为什么正文只有 `choices`，回调头里仍然有机会取得本次请求的标识。

这个实验有一条信任假设。请求和标记均由我们控制。生产环境需要在受信入口分配或校验关联标识，把租户、任务标识、计划版本和本次尝试分开处理。外部客户端自己填入的 `one` 无法证明它有权读取对应的任务。也不要把认证凭据当作可公开记录的关联键。

## 3. 让乱序可以稳定复现

<<< @/public/qwen3guard/code/gateway_lab.py#concurrent

A17 抵达测试上游后设置 `first_started`，随后等待。主线程看到信号才启动 B42。等 B42 完成，主线程在 finally 里释放 A17。即使 B42 失败，也能唤醒等待者。这里的超时只用于防止实验永久等待，并不表示线上允许的延迟。

脚本另外检查了两件事。每条回答的内容都要与取回的任务匹配，两个响应结束后存储还要为空。只检查 B42 比 A17 先回来，无法证明配对正确。

## 4. 回答迟到了怎么办

<<< @/public/qwen3guard/code/gateway_lab.py#context

`Context` 只为单个非流式候选设计。写入时拒绝空键和重复键，读取时先取出再删除，只有当前时刻严格早于截止时刻才返回数据。请求处理中的访问由外层锁保护。实验用固定的逻辑时刻，边界可以逐个检查。

[![关联记录按尝试标识保存，consume 先删除再检查期限，取消与到期后的回答取不到上下文。](/qwen3guard/figures/context-consume-once.svg)](/qwen3guard/figures/context-consume-once.svg)

先看 consume 的先后顺序：取走记录之后才判断是否过期，所以成功与过期都只消费一次。取消走左下方直接删除，后续回答进入右下方的空值分支。这个约定适用于本章单个非流式候选，不能照搬到需要多次读取的流式多窗。

| 变化 | 预期行为 | 本章证据 |
| --- | --- | --- |
| 标记已存在，又来一个请求 | 保留第一次内容 | 本地状态断言 |
| 回答正好到达截止时刻 | 返回空值并删除记录 | 本地状态断言 |
| 取消后又收到回答 | 不再返回已取消任务 | 本地状态断言 |
| 使用新的尝试标记重试 | 新记录只能被消费一次 | 本地状态断言 |
| 两个回答逆序到达 | 按标记取回对应任务 | 真实网关回调和本地记录 |

仍有一类情况需要额外设计。若上游断开，永远没有响应回调，读取时删除就不会发生。部署时应有定期清理、最大容量和异常路径的回收措施。这个内存示例没有实现后台清理或多实例一致性。

## 5. 回到计划采纳的时刻

关联成功只能说明找到了这次请求。若用户在等待期间撤回批准，返回时还需要检查任务的最新版本与当前授权。对于第 27 章的流式接口，一个响应可能触发多次回调，也就不能在第一个窗口读取后立刻删除上下文。要先定义结束、取消和失败的通知方式，再决定状态保存多久。

::: warning 常见误区
本地状态测试中的取消是显式调用 cancel。它没有证明网关会在客户端断开时主动通知审核服务，也没有模拟多实例的竞态。
:::

## 本章结论

给每次模型调用一个可以核实的标记，回答就能在乱序返回时找到原问题。是否仍允许采纳这份回答，取决于当前生效的任务状态。

## 检查理解

1. 两次尝试都属于 A17，为什么还需要不同的尝试标识？

   <details><summary>参考答案</summary>

   旧回答可能晚于重试到达。独立的尝试标识让迟到结果无法消费新调用保存的记录。

   </details>

2. 只把过期检查写在读取函数里有什么后果？

   <details><summary>参考答案</summary>

   未返回的请求永远不会触发读取。记录会长期占用空间，直到其他清理机制回收。

   </details>

## 参考资料

- [回调头的表达式求值](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/webhook.rs#L201-L240)
- [Webhook 配置的头字段](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L2308-L2332)
- [原始快照与响应判断](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L1768-L1801)

[下一章 · 第 29 章 · 工具执行前谁能叫停](./gateway-mcp.md)，把任务的最后一步交给本地工具，核对授权检查和工具收据。
