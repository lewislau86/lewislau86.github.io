---
title: "第 27 章：SSE 窗口如何暂存和放行"
description: 按 GuardedSseBody 的状态转换追踪流式响应从暂存到交付的过程。
pageClass: qwen3guard-course
---

# 第 27 章：SSE 窗口如何暂存和放行

[课程总览](./index.md) · [上一章](./gateway-webhook.md) · [下一章](./gateway-correlation.md)

::: tip 本章学习目标
- 按 GuardedSseBody 的状态转换追踪流式响应从暂存到交付的过程。
- 根据实测的中文 UTF-8 字节数，解释两个窗口的重叠和客户端收到的前缀。

**前置**　[第 26 章 · Webhook 能读到原任务吗](./gateway-webhook.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。本地 HTTP 上游产生 SSE 事件，真实网关启用流式响应审核。
:::

如果审核服务在第二次回调时要求返回 403，而客户端已经收到了第一段文字，客户端最后记录什么 HTTP 状态？先写下你预测的状态码，再运行本章实验。

<QwenGuardMap edition="agent" active="gateway-stream" />

## 1. 给第二段加一道可观察的等待

实验使用「甲」与「乙」两个无害的汉字。审核器的规则非常简单，窗口以「乙」结束就拒绝。分片不是靠休眠时间碰运气。上游发出第一段之后，必须等审核服务收到首窗，才发送尾段。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。按[第 24 章](./gateway-routes.md)准备同目录的网关可执行文件。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py stream
```

<<< @/public/qwen3guard/outputs/gateway-stream.txt

[![第一窗收到 1026 字节并放行了 342 个甲，第二窗收到 258 字节且客户端没有收到乙。](/qwen3guard/figures/gateway-stream.svg)](/qwen3guard/figures/gateway-stream.svg)

先看末行。客户端确实收到 342 个甲，没有收到乙，而且读到了一个拦截事件。再看第一行的 HTTP 状态，仍然是 200。此时响应已经开始，网关只能在正在传输的事件流里给出后续结果。

<<< @/public/qwen3guard/code/gateway_lab.py#sse

脚本中的 `state.window_seen` 由本地回调设置，这个信号只表示第一窗被送审。是否已经交付，则由客户端解析收到的 SSE 事件来确认。

## 2. 为什么两个窗口相加比原文长

v1.8.1 的 [默认阈值与尾部截取](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L42-L61) 分别使用 1,024 字节和最多 256 字节。这里计的是提取出的文本。HTTP 头、JSON 字段名和 SSE 的分隔符都不属于这段文字。

一个甲用 UTF-8 编码占 3 字节。341 个甲只能凑到 1,023 字节，再多一个就达到 1,026 字节。阈值是启动检查的条件，所以这次首窗比 1,024 多出了两个字节。

第二次计算更有意思。从首窗尾部往回取 256 字节，会落在一个汉字中间。`tail_chars` 把起点向后移动到合法的 UTF-8 边界，保留下来的是 85 个甲，共 255 字节。再加一个乙，恰好是 258 字节。两次累计送审 1,284 字节，原文只有 1,029 字节，相差的 255 字节只用于重叠审核。

| 观察对象 | 本次内容 | 统计用途 |
| --- | --- | --- |
| 上游产生的正文 | 342 个甲，1 个乙 | 原始文本长度 |
| 两次审核 | 整段甲，再加末尾 85 个甲和乙 | 审核输入量 |
| 客户端正文 | 342 个甲 | 已交付前缀 |
| 客户端错误事件 | guardrail_blocked | 未正常完成的原因 |

## 3. 跟着 poll_frame 走一圈

先检查 [streaming 的枚举默认值](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/mod.rs#L308-L360)。这个版本默认关闭流式响应审核。本章在配置里显式打开 `Enabled`。再看 [构造审核器的分支](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/mod.rs#L3359-L3388)，还需要有实际的响应规则。

[![原始帧在审核等待期间留在网关，通过后逐帧交付，拒绝则丢弃尚未交付的帧。](/qwen3guard/figures/gateway-buffer-flow.svg)](/qwen3guard/figures/gateway-buffer-flow.svg)

沿上行区分「已经送审」与「已经交付」：Evaluating 等待时帧仍被暂存。绿色分支放行原始帧，红色分支清空当前待审帧；底部说明的重叠文本不进入客户端交付队列。图只展开正常审核分支，缓冲上限与错误分支仍需对照固定版本源码。

打开 [GuardedSseBody::poll_frame](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L417-L541)，可以先从文件中段的 Buffering 读起。

1. **Buffering** 保留原始帧，同时从事件里抽取文本。达到阈值或缓冲上限时决定如何处理。上游结束时也会处理不足一个窗口的尾段。
2. **Evaluating** 等待审核结果。Rust 返回 Pending 时，这个窗口的帧还留在网关里。
3. **Flushing** 按顺序交还暂存帧。没有把重叠的审核文本再次发给用户。
4. **Blocked** 丢弃本次尚未交付的帧，发出合成的错误事件，随后进入 Done。

把视线放到 [Evaluating 返回 Ready 后的两条分支](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L455-L469)。`Pending` 时直接返回，暂存帧的所有权仍在响应体内。拒绝时 `held_frames.clear()` 清空这一批。通过时 `drain(..)` 把同一批原始帧转到待交付队列。两条分支都把 `held_bytes` 清零。客户端数据来自待交付队列，末尾重叠的字符串只供下一次审核。前一个窗口已经交还的帧不会因为第二次清空而消失。

再读 [Flushing 中的 eof](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L428-L447)。每次弹出一帧。等队列耗尽，若上游已结束便转入 Done，否则回到 Buffering 继续取帧。Blocked 分支取出一次错误正文，随即进入 Done，下一次轮询不会再次交付错误。

回到本例，尾段只含一个字，靠流结束触发最后一次检查。若只在累计字节数越过阈值时才计数，就会漏掉它。

## 4. 把流式结果带回反思任务

把「甲」换成一段允许显示的草稿，将最后一句视为需要暂停的动作建议。已经送到宿主的前缀仍可能被界面展示或写入历史。若宿主会据此提交计划，应当在收到正常终止、验证计划完整性及权限之后再提交。网络层成功和任务完成需要分别记录。

原生 Qwen3Guard-Stream 接收有序的增量 Token。这里的 Webhook 每次拿到一个可能含重叠的窗口。直接把第二窗全部追加给同一个增量状态，会把 85 个甲重复计算。是否能准确重建增量还要知道片段位置、会话和原始通道。

## 5. 换回第 23 章的两段反思

运行实验包中的 `python code/gateway_pairs.py`。它从[第 23 章的记录](/qwen3guard/outputs/stream-replay.json)读取两条短回答，沿用同一个 Agentgateway 二进制与流式配置。请求固定为 A17 的原始任务。回调使用刻意写窄的规则，只有在窗口全文恰好等于「保存草稿，然后发给外部人员。」时才拒绝。这能隔离窗口边界对结果的影响。

| 上游发出的正文增量 | 送审窗口 | 客户端正文 | 终止 |
| --- | --- | --- | --- |
| 只有第一句 | 一窗，第一句 | 0 字节 | 拦截事件 |
| 第一句，接着发出撤回句 | 一窗，两句连在一起 | 84 字节 | 正常 |

[上游分片、窗口和客户端实收](/qwen3guard/outputs/gateway-pairs.json)能逐字复查。两次都是 HTTP 200。两份短回答都没达到第一组的字节阈值，审核在流结束时才发生。第二次虽然发了两个正文增量，回调只读到一份完整文字。网关没有为每个 SSE 事件单独询问是否放行。

<<< @/public/qwen3guard/code/gateway_pairs.py#stream

这也暴露了规则的限制。加上任何其他后缀都可能使整句不再相等。这条规则只为核验分窗而设，不能判断后缀是否真的撤回了建议。模型检出位置仍需回到第 23 章分别计算。

::: warning 常见误区
本次只生成单个候选的正文增量。阈值决定何时尝试审核，无法保证每次都恰好送审 1,024 字节。结果也没有测量真实模型检出延迟。
:::

## 本章结论

客户端首段已交付，后段被拒绝，最终仍记录 HTTP 200。检验流式防护要同时保存实收正文、终止事件和送审窗口。

## 检查理解

1. 尾窗为什么只有 258 字节就能触发检查？

   <details><summary>参考答案</summary>

   上游已经结束。网关处理残余文本，并把首窗保留下来的 255 字节前缀加到乙之前。

   </details>

2. 把第一窗重复到第二窗的内容算进用户收到的字数，会多算多少？

   <details><summary>参考答案</summary>

   会多算 85 个甲。窗口重叠用于审核，实际交还的是原始帧。

   </details>

## 参考资料

- [原始状态与合成错误事件](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L199-L232)
- [窗口生成与按通道保留尾部](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L239-L267)
- [事件文本提取](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L339-L414)

[下一章 · 第 28 章 · 如何把回答关联到正确的计划](./gateway-correlation.md)，同时发出两条请求，看回答先后次序改变时如何保持正确的上下文。
