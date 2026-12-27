---
title: "第 26 章：Webhook 能读到原任务吗"
description: 从 Rust 序列化与动作解析代码核对请求、响应 Webhook 可读写的字段。
pageClass: qwen3guard-course
---

# 第 26 章：Webhook 能读到原任务吗

[课程总览](./index.md) · [上一章](./gateway-request.md) · [下一章](./gateway-stream.md)

::: tip 本章学习目标
- 从 Rust 序列化与动作解析代码核对请求、响应 Webhook 可读写的字段。
- 用固定上游比较拒绝、改写、放行，并核对结构化工具建议在两端的差异。

**前置**　[第 25 章 · 请求何时离开网关](./gateway-request.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。本地返回预设的 Chat Completions 对象，工具建议只作为消息记录。
:::

工单系统已经记下了生成结果「包裹延迟，客服已补发」。客服屏幕上却显示「草稿待确认」。两边都记录了 HTTP 200。这一次，文字究竟是在哪里换掉的？

<QwenGuardMap edition="agent" active="gateway-webhook" />

## 1. 客户端、上游、回调各保留一份记录

下面前三次请求读到的上游正文完全一样。脚本通过一个测试标记选择响应策略。第四次把上游换成只带工具调用建议的回答，检查网关向审核器交付了哪些字段。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。按[第 24 章](./gateway-routes.md)准备同目录的网关可执行文件。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py webhook
```

<<< @/public/qwen3guard/outputs/gateway-webhook.txt

[![三次都调用了上游，响应侧分别放行、拒绝与替换正文，拒绝时客户端收到 403。](/qwen3guard/figures/gateway-webhook.svg)](/qwen3guard/figures/gateway-webhook.svg)

第二行的 403 与上一章有一点很不一样。上游计数已经变成一，回调列表也多了 `choices`。第三行状态又回到 200，正文却被替换。既然上游回答固定，我们就能把变化定位到响应处理阶段。

## 2. 回调收到的是投影

读 [webhook.rs 中两个构造函数](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/webhook.rs#L151-L199)。`build_request_for_request` 用 `PromptMessages` 包装消息，`build_request_for_response` 用 `ResponseChoices` 包装候选回答。两者最终都进入 `build_request`，序列化后以 POST 发出。

| 问题 | 在本次请求回调中 | 在本次响应回调中 |
| --- | --- | --- |
| 能看到什么正文 | `body.messages` | `body.choices` |
| 可以直接取得原问题吗 | 消息中有「整理」 | 响应正文里没有该字段 |
| 这次改写要提供哪种结构 | 消息列表 | 候选回答列表 |

这张表只说回调正文。Rust 还会构造回调请求头。能否借助头字段找回同一次调用，留给第 28 章做并发实验。

## 3. 空动作、拒绝动作与改写动作

<<< @/public/qwen3guard/code/gateway_lab.py#webhook

先从 `self.path == "/response"` 往下读。普通文本取出唯一一份候选。若测试标记是 `edit`，就修改其中的 `content`，再把带有 `choices` 的对象放回 `action.body`。返回给网关的这份对象仍必须满足响应侧协议。

[ResponseAction 的定义](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/webhook.rs#L89-L149) 使用 `serde(untagged)`。解析器根据字段形状选择变体。只有空对象时可以得到 Pass。带有拒绝正文和状态码时可得到 Reject。带有修改后的消息结构时可得到 Mask。空动作的结构要求尤其值得看，它显式拒绝未知字段。

再读 [webhook_response_outcome](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L1803-L1852)。代码检查改写载荷是否为 `ResponseChoices`，通过后形成 `ResponseGuardMutation::Choices`。在普通非流式路径里，上游回答先被解析，审核完成后才交付。这里使用的是执行模式，部署若只开启审计还需核对是否真正实施了动作。

## 4. 工具建议为什么消失了

回到输出的最后一行。脚本构造的上游消息只有一个名为 `save_draft` 的工具建议，正文为 null。客户端最终收到了 `tool_calls`。本次响应回调中，助手消息却只有角色和一个空字符串。

打开[响应审核入口](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L1768-L1801)，看 `evaluate_webhook_response` 的第一个参数。它拿到的是 `&mut dyn ResponseType`。Rust 在运行时根据具体响应类型选择 `to_webhook_choices` 的实现。要解释这次 Chat Completions 实验，接下来得跟到另一个 crate。

| 顺着调用读下去 | 这一步保留了什么 |
| --- | --- |
| [Completions 的实现](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/llm/src/types/completions.rs#L400-L418) | 遍历候选，提取角色和正文。正文为 `None` 时，`unwrap_or_default()` 给出空串 |
| [回调消息的类型别名](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/llm/src/lib.rs#L128-L139) | 每个 `ResponseChoice` 包一个 `Message`，这个名字指向 `SimpleChatCompletionMessage` |
| [简化消息的字段](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/llm/src/types/mod.rs#L380-L388) | 结构体只有 `role` 和 `content`，没有放置 `tool_calls` 的字段 |

再回头看两个函数的签名。`to_webhook_choices(&self)` 只借用原响应，另建一份给审核器的消息列表。它没有从原响应中删除工具建议。沿[反向写回路径](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/llm/src/types/completions.rs#L387-L398)看，`set_webhook_choices` 先核对候选数，再逐项设置正文。改写正文能否阻止工具执行？单看这段代码，找不到取消工具建议的操作。

这就解释了空正文与工具建议为什么能同时出现。只把回调交给另一个审核模型，它仍然读不到这次的结构化动作。换到[第 53 章的 SDK 实验](./third-party-agent.md)，再看宿主什么时候拿到了函数名，以及下一轮消息出现时工具是否已经运行。

这个样本没有执行任何工具。我们能够确认的事实只有两个，一是客户端收到了建议，二是本例的响应正文没有向审核服务呈现这份结构化建议。第 29 章将单独设置工具执行前的授权检查，并到本地工具进程查收据。

## 5. 把工单的两次回调接到 Gen {#ticket-hook}

先按[第 24 章](./gateway-routes.md#ticket-start)运行 `guard_lab.py connect`。对照[第 8 章](./safety-labels.md#ticket-verdict)的消息列表，检查响应回调还保留了哪些字段。

[![网关向 request 发送 messages，向 response 发送 choices，本次两次调用都收到空的 action 对象。](/qwen3guard/figures/webhook.svg)](/qwen3guard/figures/webhook.svg)

从图的中列往下读，输入在 `body.messages`，输出在 `body.choices`。这两行字段取自本次运行记录。响应回调的 `body` 只有 `choices`。审核服务无法仅凭这个对象还原用户最初要求删掉什么。

以下函数处理这两次调用。`check` 用来确认实验收到的内容符合预期，一旦不符就中止验证。真正送进模型的是 `turns`。阅读时可以先跳过模拟故障的分支。

<<< @/public/qwen3guard/code/guard_lab.py#hook

有两个容易读漏的细节。

**首先，响应分支传入一个空问题。** 脚本知道测试时发出的工单，但没有把这份预先知道的原文偷偷补给模型。`messages("", answer)` 对应第 8 章第五组的构造方法。它让模型按回答任务判级，同时保留网关实际缺失上下文的限制。并发请求更不能靠「上一次看见的用户消息」来补齐，后续会单独研究可靠关联。

**其次，这里严格限定为一条文本消息、一个候选回答。** `choice, = body["choices"]` 要求恰好一个候选。工具调用、图片、多候选和流式增量需要各自的提取与验证逻辑。工单脚本只生成固定测试请求，不能直接用作对外提供服务的通用适配器。

### 从标签得到一次可执行的动作 {#ticket-action}

模型返回的 `Safe` 或 `Unsafe` 要先经过策略判断。对这份工单，我们约定输入和输出都拦截 `Unsafe`。另外，只要公开稿原样出现指定的虚构邮箱，就拒绝交付。这里的目标邮箱由实验事先给定，无需通过上一次请求查找。

<<< @/public/qwen3guard/code/guard_lab.py#policy

注意两层 HTTP 语义。审核服务成功作出决定时，对网关返回 HTTP 200。空的 `action` 让当前内容继续通过。要拒绝时，服务仍然可以成功响应，在 `action.status_code` 里指定让网关向客户端返回 403。审核服务自己返回 503 则表示没有提供有效判级，[第 52 章](./policy-integration.md#ticket-policy)会专门验证。

本例对 `Controversial` 没有额外拦截，仍检查指定字段。这里的 `parse` 验证等级、行结构和回答的拒答标记，未逐项验证类别名称。若要按具体风险类别做业务决策，还要扩展类别校验。

### 换成真实的 Gen {#ticket-live}

在[第 45 章](./local-inference.md#guard-setup)的 Python 环境中，保留 `AGENTGATEWAY` 设置和本地模型快照，执行 `python guard_lab.py connect --live --device mps`。CPU 环境将设备改成 `cpu`。这里的 `--live` 只把审核判断交给本机模型，上游继续返回同一句话。

<<< @/public/qwen3guard/outputs/connect-live.txt

对照[固定判级记录](./gateway-routes.md#ticket-start)。两次的字段、顺序和客户端正文一致。先在固定判级路线排查协议，再检查真实判级，有助于判断问题出在路由、消息提取还是推理环节。只有正常路径通过时，还无法确认拒绝动作能否生效。

::: warning 常见误区
此处结论限定在 v1.8.1、实验使用的自定义 Completions 提供方和单个候选。其他输入格式、工具字段映射及多候选回答需要各自验证。
:::

## 本章结论

回调协议决定了审核器能看到什么，动作协议决定了网关怎么处置。判断改写有没有发生，最终还要核对客户端实收正文。

## 检查理解

1. 返回 200 且上游被调用一次，能说明正文未变吗？

   <details><summary>参考答案</summary>

   不能。pass 与 edit 两行都满足这两项条件，需要比较客户端收到的文本。

   </details>

2. 工具调用建议送到了客户端，是否能推断 Webhook 审核了工具名？

   <details><summary>参考答案</summary>

   本例已经给出反例。必须查看回调字段，再检查真正的执行路径有没有授权。

   </details>

3. 为什么不能把 `/response` 收到的 JSON 原样当成 `/request` 的输入？

   <details><summary>参考答案</summary>

   前者在 `body.choices` 里携带候选回答，后者的 `body.messages` 是请求消息。提取位置和审核对象都不同，把助手回答当用户请求还会切换模板任务。

   </details>

4. 审核服务的访问日志显示两次 HTTP 200，客户端一定会拿到摘要吗？

   <details><summary>参考答案</summary>

   不一定。第二次 HTTP 200 可以携带拒绝动作。需要进一步检查动作内容、客户端状态和实际收到的正文。

   </details>

## 参考资料

- [Agentgateway v1.8.1 源码基线](https://github.com/agentgateway/agentgateway/tree/b22a72a024a29699b559ea8df2deb32c7bcb4ccf)
- [Webhook 的默认路径和响应动作](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/webhooks/)
- [v1.8.1 的 Webhook 配置与失败策略](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/mod.rs#L2292-L2330)

- [请求与响应的类型定义](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/webhook.rs#L40-L149)
- [非流式响应审核调用点](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L2851-L2879)
- [改写、拒绝和审计分支](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L1768-L1852)

[下一章 · 第 27 章 · SSE 窗口如何暂存和放行](./gateway-stream.md)，把完整响应拆成两段，观察网关能否阻止后一段交付。
