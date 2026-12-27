---
title: "第 22 章：一个 SSE 事件有几个 Token"
description: 区分 SSE 事件、字节、字符和 tokenizer token，解释网关分窗与 Qwen3Guard-Stream 增量接口的适配边界。
pageClass: qwen3guard-course
---

# 第 22 章：一个 SSE 事件有几个 Token

[课程总览](./index.md) · [上一章](./stream-state.md) · [下一章](./stream-delivery.md)

::: tip 本章学习目标
- 解释 SSE 事件边界为什么不能直接当作 tokenizer token 边界。
- 用固定中文文本计算字符窗口的重叠位置，理解网关为何需要去重。
- 列出把 Agentgateway 分窗文本接到原生 Stream 所需的适配步骤。

**前置**　[第 20 章](./stream-detection.md)定义检测位置，[第 21 章](./stream-state.md)定义状态生命周期。

**实践方式**　下载 <a href="/qwen3guard/code/stream_lab.py" download>stream_lab.py</a>（[源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/stream_lab.py)），运行 `python3 stream_lab.py`。使用标准库运行窗口和 SSE 夹具。它不会调用 Qwen3Guard，也不修改网关源码。
:::

SSE 是传输格式。一个 `data:` 事件可以带一个 token，也可以带一段文本。上游还可能把事件拆在任意字节位置。中文字符经过 UTF-8 编码后占用多个字节，tokenizer 又会按自己的词表重新切分。

<QwenGuardMap edition="agent" active="sse-tokens" />

[![字节、SSE 事件、字符和 tokenizer token 是四个不同的边界。](/qwen3guard/figures/stream-boundaries.svg)](/qwen3guard/figures/stream-boundaries.svg)

## 1. 四个边界放在一起

| 边界 | 由谁决定 | 可以直接交给 Stream 吗 |
|---|---|---|
| TCP 字节 | 网络和 HTTP 库 | 不可以，可能截断 UTF-8 |
| SSE 事件 | 上游编码器 | 不可以，事件不是 token 合约 |
| Unicode 字符 | 文本解码器 | 仍不可以，tokenizer 可能合并字符 |
| tokenizer token | 审核模型 tokenizer | 可以作为 Stream 输入的候选 |

先运行脚本看字符窗口。

<<< @/public/qwen3guard/code/stream_lab.py#windows

同一段文本有四个字符窗口，窗口之间保留两个字符的重叠。重复区间用于跨窗口识别一个被切开的风险短语。它不是 Qwen3Guard-Stream 的原生状态。适配器仍然需要把连续文本重新编码成审核模型 token IDs，并维护上一次编码的边界。

### 把「保存」从中间切开

读[真实分词记录](/qwen3guard/outputs/stream-probe.txt)的最后一行。固定版本的 Stream 分词器把「保存」编码为 46485。若第一个片段到「保」为止，先得到 32463，下一段开头的「存」又被编码为 24360。后面的文字相同，拼接后却多了一个 Token。

因此，收到新字符后把整段重新编码，再从旧长度处无条件切一刀，仍然会出错。上例旧序列的第一项已经发生变化，无法靠追加修复。可以保留尚未确定的末尾，或在发现前缀不一致时从可复查的边界重建状态。具体实现要在目标分词器和分片集合上检验，任意固定的保留字符数都需要依据。

### 把四条回答的切点全部走一遍

一个切点能说明这种错误存在。要知道它在手头的回答里出现过多少次，固定审核分词器，把每段话的所有内部字符边界逐一切开。先把左右两段分别编码再拼接，和整段 ID 比较。随后重算累计文本，检查旧序列能否保留。如果旧序列已经失效，参考实现丢弃旧 ID，从头构造。这条慢路径作为正确性对照。

<<< @/public/qwen3guard/code/stream_replay.py#retokenize

[第 20 章同一轮回放](./stream-detection.md)的[原始记录](/qwen3guard/outputs/stream-replay.json)将出错切点保存在 `changed_splits`。四段依次有 4/13、7/27、17/29、7/18 个切点会让直接拼接的 ID 序列发生变化，共 35/87。采用重算和前缀核对，87 个切点都恢复了整段序列。另在 237 个内部字节边界切分，增量 UTF-8 解码后均恢复了原文和整段 ID。

这轮只检查两段拼接与解码。若失效 ID 已经送进模型，适配器还要关闭旧状态并重放正确的历史。这里只在内存里重建 ID，没有让真实 KV 缓存倒退，也没有测异构上游分词器。

## 2. Agentgateway 的窗口口径

本书固定参考 Agentgateway v1.8.1。其响应流式防护默认关闭，启用后按字节阈值暂存文本，并使用重叠窗口调用外部审核服务。固定版本的实现默认阈值为 1024 字节，重叠为 256 字节。这里的数字属于网关实现配置，不等于 Qwen3Guard-Stream 的 token 数。[第 27 章的网关实验](./gateway-stream.md)实收首窗为 1,026 字节。触发阈值与传给审核服务的实际字节数可以不同。

网关窗口审核的好处是接入简单。审核服务收到的是文本窗口，可以继续使用 Gen 或其他 HTTP 模型。代价是跨窗口状态、重复内容去重和已交付前缀要由适配器处理。它也无法自动复用原生 Stream 的 KV 或 `stream_state`。

## 3. SSE 事件的原始形状

```text
id: 3
data: 成摘要。风险

```

解析器应先完成 SSE 帧拼接，再取出 `data`。如果上游返回多个 `data:` 行，要按 SSE 规范拼接。只有完成 UTF-8 文本解码后，才可以送入窗口或 tokenizer。

<<< @/public/qwen3guard/code/stream_lab.py#sse

`id` 只能帮助记录事件顺序。它不能证明模型生成了一个 token，也不能作为跨重试请求的安全会话标识。

## 4. 适配原生 Stream 的四步

1. 读取上游增量，完成字节到 Unicode 的解码。
2. 以同一份审核 tokenizer 增量编码，并处理可能跨片段的边界。
3. 为每个请求保存 `stream_state`，把新增 token 按顺序送入模型。
4. 将 Stream 判定映射为网关动作，同时记录去重窗口和客户端交付量。

异构 tokenizer 是最容易被低估的部分。上游模型的 tokenizer 与 Qwen3Guard tokenizer 不同，逐字符追加后重新编码可能改变前缀 token。工程上要验证增量编码与整段编码在每个边界上得到的审核 token 序列一致，或者使用官方支持的增量接口。

::: warning 常见误区
看到一个 SSE 事件就递增一次 token 计数，会让检测延迟和窗口大小全部失真。把 1024 字节窗口写成 1024 token 也会导致错误的容量估算。
:::

## 本章结论

SSE 是承载增量文本的格式，网关窗口是交付策略，Stream state 是审核模型的会话状态。三者可以组合，但不能互换。适配时必须记录字节、字符、审核 token 和已交付字节四种位置。

## 检查理解

1. 为什么窗口需要重叠？

   <details><summary>参考答案</summary>

   风险短语可能跨越窗口边界。重叠让相邻窗口都能看到边界附近的上下文，再由适配器去重。

   </details>

2. `id: 3` 能否当作第三个 tokenizer token？

   <details><summary>参考答案</summary>

   不能。SSE ID 是事件标识，事件承载的文本还要经过 tokenizer 才能得到 token 序列。

   </details>

## 参考资料

- [Agentgateway v1.8.1 流式防护源码](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/streaming_guardrails.rs)
- [Qwen3Guard 官方 Stream 代码](https://github.com/QwenLM/Qwen3Guard/tree/6a52eca94b3d2aedb8aebd36baa353828d4166f1)
- [Server-Sent Events 规范](https://html.spec.whatwg.org/multipage/server-sent-events.html)

[下一章 · 第 23 章 · 发现风险时已经交付了多少](./stream-delivery.md)
