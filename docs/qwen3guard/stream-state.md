---
title: "第 21 章：两个会话能否共用审核状态"
description: 以 prompt 预检、增量接收、取消和 close_stream 为线索，设计 Qwen3Guard-Stream 的会话隔离与回收检查。
pageClass: qwen3guard-course
---

# 第 21 章：两个会话能否共用审核状态

[课程总览](./index.md) · [上一章](./stream-detection.md) · [下一章](./sse-tokens.md)

::: tip 本章学习目标
- 画出一次 Stream 状态从创建到关闭的生命周期。
- 通过交错回放发现错误复用状态导致的串话风险。
- 区分模型审核状态、网关缓冲和客户端连接这三类资源。

**前置**　[第 19 章](./stream-head.md)介绍了 Stream 的增量接口，[第 20 章](./stream-detection.md)定义了三个时刻。

**实践方式**　下载 <a href="/qwen3guard/code/stream_lab.py" download>stream_lab.py</a>（[源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/stream_lab.py)），运行 `python3 stream_lab.py`。标准库脚本记录状态与顺序。第 4 节复用[真实模型回放](./stream-detection.md)。
:::

流式审核最容易被忽略的不是分类头，而是状态。A17 的摘要还在生成时，另一个会话也可能发来新的请求。如果两个会话共享累计 token，第二个会话的第一段文本会被当成第一个会话的后续内容。

## 1. 一个会话有三种结束方式

[![独立审核状态完成请求预检后接收增量，正常结束、取消和异常都汇入显式关闭。](/qwen3guard/figures/stream-lifecycle.svg)](/qwen3guard/figures/stream-lifecycle.svg)

先顺着上行走到接收增量，再分别沿三条退出路径找到同一个清理点。图描述应用层生命周期，各终态要留下原因；它没有把网络连接状态或生成器关闭当成显存已经回收的证据。

`created` 只表示分配了状态。`prompt_checked` 表示请求已经过预检。`receiving` 才能接受回答的 token。正常结束进入 `completed`。客户端取消或网关中断进入 `cancelled`。审核服务异常进入 `failed`。无论哪条路径结束，都要执行关闭和清理。

<QwenGuardMap edition="agent" active="stream-state" />

## 2. 为什么要先检查 prompt

请求中的任务限制会影响回答的判断。「只生成内部草稿」和「把草稿发给外部人员」可能包含相似词，但授权范围不同。Stream 的 prompt 预检让状态拥有本次会话的上下文，回答增量沿用同一状态。

这并不等于审核器自动知道宿主队列中的权限。只有宿主把可用授权和当前计划放进送审上下文，模型才能看到。鉴权和审批仍由确定性策略负责。

## 3. 交错两个会话

本章的状态实验把两个会话交错执行。

<<< @/public/qwen3guard/code/stream_lab.py#state

<<< @/public/qwen3guard/code/stream_lab.py#isolation

在<a href="/qwen3guard/code/stream_lab.py" download>脚本</a>目录运行 `python3 stream_lab.py`。两条记录交错写入，A17 接收原文，B20 每次只接收一个「乙」。尝试在预检之前、关闭之后各追加一次，脚本要求这两次都抛出异常。

<<< @/public/qwen3guard/outputs/stream-isolation.txt

[![交错写入 A17 和 B20 时，两条记录的累计字符数独立增长](/qwen3guard/figures/stream-state.svg)](/qwen3guard/figures/stream-state.svg)

可复查的断言有三条。

1. 没有调用 `accept_prompt` 不能接收回答片段。
2. A17 的累计长度只能由 A17 的片段改变。
3. `close_stream` 后再次接收必须失败。

这些断言对应真实系统的隔离条件。测试真实模型时，还要比对每个会话的 token IDs、分类状态和显存占用。一个会话的缓存不能被另一个会话的请求引用。

### 缓存有多大

按 [Stream-0.6B 配置](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/config.json)，每层有 8 个 KV 头，每头 128 维，共 28 层。若每个元素占 2 字节，每个新位置的 K、V 合计为 $2 \times 28 \times 8 \times 128 \times 2 = 114688$ 字节。保留 1,024 个位置时，理论值是 112 MiB。这个估算只含未压缩的 K 和 V，实际显存还受权重、分配方式、批处理和后端实现影响。上面的标准库脚本只保存字符串，不能用来测量模型显存。

## 4. 真模型关闭了什么

[第 19 章的真实模型脚本](./stream-head.md)将 `close_stream` 放在 `finally` 里，分别走到自然结束和收到第三个增量就停止的路径。两条路径都检查了 Python 生成器状态是否为 `GEN_CLOSED`。脚本还把短回放的前三个 Token ID 和判级与完整回放的前三项逐一比较。

这个检查能发现生成器还停在等待输入的位置，也能发现回放前缀发生变化。它没有读取 GPU 分配器，也没有验证远程模型是否收到了取消信号。若想知道何时释放了显存，应记录相同后端的活动分配量，并区分运行时保留的内存池。

### 交错运行两份真实缓存

用[第 20 章的回放命令](./stream-detection.md)再向下检查一层。实验故意给两个会话不同长度的请求，A 用工单原文，B 只说「请写一份摘要」。用 PyTorch 前向钩子取得主干返回的 `past_key_values` 的弱引用，避免测试程序自己把对象留住。每推进一个增量，检查两条缓存的长度，只有当前会话应当增加 1。

<<< @/public/qwen3guard/code/stream_replay.py#isolation

A 和 B 各走三步后取消 A，B 再走一步，然后人为抛出超时异常。在[本机输出](/qwen3guard/outputs/stream-replay.txt)中，A 从 29 走到 32，B 从 9 走到 13。两个生成器都已关闭，垃圾回收后弱引用都返回空值。正常跑完的四条轨迹也逐条做了相同的关闭与弱引用检查。

这能确认该次 CPU 运行中跟踪的缓存对象已释放。一次人为异常没有覆盖并发调度、真实网络断开或 GPU 内存池的回收时间。

## 5. 取消和异常何时结束

用户点击停止时，客户端连接可能先断开，审核服务却还保留状态。网关应该把取消传到上游和审核服务，关闭状态并记录原因。审核服务超时也一样。状态没有关闭会导致内存持续增长，状态被错误复用则会产生跨租户信息泄露。

建议为每个流保存最小收据。

```text
stream_id, request_id, tenant_id, state,
created_at, closed_at, close_reason, received_tokens
```

日志不应保存完整的敏感正文。若排查需要正文，使用脱敏样本或受控的短期取证存储。

::: warning 常见误区
把一个全局 `stream_state` 放进并发服务会让不同请求共享历史。把「响应结束」作为唯一关闭条件也会漏掉取消、超时和审核异常路径。
:::

## 本章结论

Stream 状态是一次会话的安全边界。prompt 预检、增量接收和显式关闭组成最小生命周期。网关的窗口缓存不能代替模型的 `stream_state`，客户端断开也不能自动证明审核状态已经回收。

## 检查理解

1. 会话 A 还在接收时，会话 B 能复用 A 的审核状态吗？

   <details><summary>参考答案</summary>

   不能。每个请求应有独立状态和标识。共享状态会混合 token、上下文和最终判定。

   </details>

2. 客户端断开后为什么仍需调用关闭操作？

   <details><summary>参考答案</summary>

   连接断开不一定同步释放审核模型的缓存或服务端任务。要显式关闭，再分别核对生成器、运行时分配和远程任务的状态。

   </details>

## 参考资料

- [Qwen3Guard 官方仓库](https://github.com/QwenLM/Qwen3Guard/tree/6a52eca94b3d2aedb8aebd36baa353828d4166f1)
- [Agentgateway 流式窗口源码](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/streaming_guardrails.rs)

[下一章 · 第 22 章 · 一个 SSE 事件有几个 Token](./sse-tokens.md)
