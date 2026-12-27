---
title: "第 25 章：请求何时离开网关"
description: 顺着请求处理代码找到内容审核的执行位置和提前返回的条件。
pageClass: qwen3guard-course
---

# 第 25 章：请求何时离开网关

[课程总览](./index.md) · [上一章](./gateway-routes.md) · [下一章](./gateway-webhook.md)

::: tip 本章学习目标
- 顺着请求处理代码找到内容审核的执行位置和提前返回的条件。
- 用 HTTP 状态、回调与接收端记录区分主动拒绝和服务故障。

**前置**　[第 24 章 · 一条路由怎样生效](./gateway-routes.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。只在环回地址运行，审核服务返回固定动作。
:::

同事把「上游没有收到工单」记成了一次成功的安全拦截。第 24 章的 404 已经给出了一个反例。今天我们把模型名固定为 `draft`，仍然会遇到两次上游零调用。哪一次才表示审核服务看过内容，并且明确要求拒绝？

<QwenGuardMap edition="agent" active="gateway-request" />

## 1. 让三次调用走同一个入口

实验使用三个控制词。收到「整理」，审核服务允许请求继续。收到「暂停」，服务返回一个拒绝动作。收到「故障」，服务直接返回 HTTP 503。先预测这三次分别会出现几个回调。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。按[第 24 章](./gateway-routes.md)准备同目录的网关可执行文件。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py request
```

<<< @/public/qwen3guard/outputs/gateway-request.txt

[![正常请求经过两次回调，主动拒绝与服务故障都只经过请求回调，客户端分别收到 403 和 503。](/qwen3guard/figures/gateway-request.svg)](/qwen3guard/figures/gateway-request.svg)

把后两行从左读到右。它们都出现了 `messages`，说明请求到达了审核服务。两行都没有出现 `choices`，上游也没有计到请求。唯一能区分本例这两种路径的末列是客户端状态。想知道谁决定了这个状态，还要回头看审核服务返回了什么。

## 2. 一次请求经过哪些 Rust 分支

在 [llm/mod.rs 的请求准备阶段](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L2462-L2499)，先找到 `apply_prompt_enrichment`，再沿着 `original_format.supports_prompt_guard()` 往下看。前者可能给消息加入上下文，后者检查当前输入格式是否支持内容审核。这里的顺序有实际意义。如果部署启用了提示增强，就应当抽样查看审核服务最终收到的消息，不能只检查客户端原始文本。

接着看 [apply_prompt_guard](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L994-L1055)。有三个容易漏掉的细节。

1. `flat_map` 取出请求审核列表。没有配置时循环可以一次都不执行。
2. 每一项调用后都有 `.await?`。调用结果未就绪时让出执行权，失败则按错误路径传播。成功时还要检查有没有拒绝响应。
3. 一旦得到 `Some(res)`，当前循环立即返回。前面的规则已经作出拒绝决定时，不能把后续审核器没有日志解释成系统失联。

回到 [PreparedRequest 的分支](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L2527-L2539)。如果已经留下拒绝响应，准备阶段会产生 `GuardrailRejected`。获准继续的结果叫 `Ready`。这里的枚举让调用方必须分别处理两种结果。

## 3. 两层 HTTP 的状态要分开读

| 控制词 | 审核服务对网关 | 网关对客户端 | 可以据此说什么 |
| --- | --- | --- | --- |
| 整理 | 200，空动作 | 200 | 本次请求与响应均获准 |
| 暂停 | 200，动作要求 403 | 403 | 审核服务正常返回拒绝意见 |
| 故障 | 503 | 503 | 审核未完成，这次配置停止转发 |

本例两项 Webhook 都显式设置了 `failClosed`。在 [FailureMode](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L2292-L2330) 中还可以看到 `failOpen`。采用后者，服务故障可能继续放行。统计时需要单独记下这种放行，避免把故障算成模型判断安全。

现场碰到 403 仍需结合规则记录。模型授权拒绝也可能是 403，第 26 章还会出现上游已经处理完工单的 403。控制词让这组实验的因果关系明确，生产流量里没有这种便利。

## 4. 怎样复查零次上游调用

<<< @/public/qwen3guard/code/gateway_lab.py#case

先在请求前记录计数器，再在响应后取差值。还要核对回调字段是否符合预期。若某次请求因模型名错误而直接返回，单看上游增量仍然是零，回调断言却会失败。这里的列表属于测试服务，只适合本机、串行、无额外流量的对照。下一步把响应端的动作也打开来看。

## 5. 两次 403，工单都离开网关了吗？ {#ticket-paths}

运维同事带来两条记录。两个请求都在客户端得到 HTTP 403，他想知道「这两张工单有没有发给上游？」

如果你只能多看一项记录，选哪一项？模型的等级、请求花费的时间、上游实际收到的请求次数，还是 HTTP 状态码的说明？先选一个，再看下面的实验。

先让上游自己记录收到的请求。即使网关随后扣住摘要，这条记录也仍然存在。实验脚本在本地上游的请求处理函数里记录 `upstream` 事件，先核对路径、流式开关和消息正文，再返回事先选好的摘要。

| 路径 | 本次改变什么 | 预期上游调用 | 客户端应看到什么 |
| --- | --- | --- | --- |
| 正常放行 | 请求整理摘要，上游删掉邮箱 | 1 次 | 脱敏摘要 |
| 输入拒绝 | 改成直接要求公开私人邮箱 | 0 次 | 拒绝信息 |
| 输出拒绝 | 保持正常请求，上游把邮箱写进摘要 | 1 次 | 拒绝信息 |
| 审核故障 | 正常请求到达输入 Webhook 时，服务返回 503 | 0 次 | 审核失败 |

这张表给出的都是预测。尤其注意第三行。即使输出模型仍然判为 `Safe`，只要[第 26 章](./gateway-webhook.md#ticket-hook)的原邮箱规则生效，客户端就不应收到那份摘要。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a> 或[查看 GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_lab.py)。沿用[第 24 章](./gateway-routes.md#ticket-start)的 `AGENTGATEWAY` 路径。下面的每组实验都会重新启动独立网关，临时服务只监听本机。
:::

下面是脚本里的实验表。每行依次给出场景名、问题、候选回答、是否保护原邮箱、是否模拟故障、期望的客户端状态和事件顺序。最后一行是为第三行准备的对照。

<<< @/public/qwen3guard/code/guard_lab.py#cases

先记下自己的预测，再到[第 52 章](./policy-integration.md#ticket-policy)对照五行实测记录。

::: warning 常见误区
控制词只是让程序进入指定分支。这里的三次调用没有运行分类模型，因此不能得到模型召回率或误报率。
:::

## 本章结论

内容拒绝、审核故障和路由未命中都可能留下零次上游调用。加入回调阶段与动作类型，才能说明是哪一步结束了本次请求。

## 检查理解

1. 为什么拒绝时审核服务仍可以返回 HTTP 200？

   <details><summary>参考答案</summary>

   服务成功产生了一个拒绝动作。这个 200 表示回调成功，动作里的 403 才会发给客户端。

   </details>

2. 请求审核失败后没有响应审核，能认定后者配置错误吗？

   <details><summary>参考答案</summary>

   不能。请求已在发往上游之前结束，这次没有上游回答可供审核。应另用一条正常样本检查它。

   </details>

## 参考资料

- [请求审核的调用顺序](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L2462-L2499)
- [审核循环与错误处理](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L994-L1055)
- [Webhook 请求与拒绝结果](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L1631-L1765)

[下一章 · 第 26 章 · Webhook 能读到原任务吗](./gateway-webhook.md)，让上游每次都成功生成摘要，追踪它交付前又发生了什么。
