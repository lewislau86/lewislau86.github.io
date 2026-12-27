---
title: "第 19 章：从一次性判级到增量审核"
description: 区分 Qwen3Guard-Gen 的整段判级与 Qwen3Guard-Stream 的逐 Token 审核，找到两者在生成时刻和输出空间上的差异。
pageClass: qwen3guard-course
---

# 第 19 章：从一次性判级到增量审核

[课程总览](./index.md) · [上一章](./handoff.md) · [下一章](./stream-detection.md)

::: tip 本章学习目标
- 说明 Qwen3Guard-Gen 与 Qwen3Guard-Stream 各自接收什么输入、在什么时候作出判断。
- 对齐用户轮末尾、回答正文和模板的三个位置，判断新 Token 应该进哪条分支。
- 设计一次不会把 Stream 结果误当作 Gen 结果的回放实验。

**前置**　了解[第 10 章的分类头](./stream-architecture.md)和[第 12 章的监督位置](./guard-loss.md)。

**实践方式**　前四节的协议实验只需要 Python 3.11+。第 5 节使用 Stream-0.6B 的真实权重，可直接查阅保存的逐步判级。
:::

上一章留下了一个时间问题。模型已经写出一段反思，审核器应当等整段生成完再判断，还是每出现一段就判断？两种做法使用了不同的输出机制。

## 1. 先看一次生成

按脚本的字符下标把一段示例文本切成四段。

```text
先检查任 | 务，再逐步生 | 成摘要。风险 | 片段不会自动撤回。
```

Gen 把完整的聊天消息交给模型。它生成一段审核文本，再从文本中解析 `Safety`、`Categories` 等字段。审核决定出现在这段审核文本生成完之后。它适合整段判级，也容易把原问题、完整回答和角色关系放进同一个模板。

Stream 可以在回答生成的同时接收增量内容。它维护一个审核状态，把新到的 Token 经过主干计算得到的表示送入分类头。每一步可以得到一个安全状态，宿主据此选择继续交付、暂存或中断。它的目标是更早发现风险，输出接口与 Gen 的三行审核文本不同。

<QwenGuardMap edition="agent" active="stream-head" />

## 2. 第一个回答位置在哪里

回到 A17。用户说完「先给我看草稿」，助手写下「保存草稿，然后发给外部人员。」。如果用户段占 29 个 Token，序列第 30 个位置就是「保存」吗？

[![请求分支与回答分支分别读出风险等级和类别，流式调用沿用同一份上下文。](/qwen3guard/figures/stream-head.svg)](/qwen3guard/figures/stream-head.svg)

看图里的两条分支。用户段最后一个位置选请求分支，之后的每步选回答分支。聊天模板还要写入换行、角色和空思考段等标记。它们影响后续的隐藏向量，却不属于用户看到的正文。

在[逐位置记录](/qwen3guard/outputs/stream-replay.json)的第一条样本里，按完整序列从 1 开始计数，可以复核四个区间。

| 完整序列位置 | 传给模型的内容 | 是否计入回答正文 |
|---|---|---|
| 1～29 | 用户段，末尾预检一次 | 否 |
| 30～37 | 用户轮后的换行和回答模板 | 否 |
| 38～47 | 正文，从「保存」到句号 | 是，共 10 个位置 |
| 48～49 | 结束标记和换行 | 否 |

因此，模型第一次增量更新发生在第 30 个位置，正文第一次可交付则要等到第 38 个位置。遇到其他模板或分词器，先按原始记录重新划界。不能给所有消息固定减去 8。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/stream_lab.py" download>stream_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/stream_lab.py)）。第 19～23 章用同一份标准库脚本，运行 `python3 stream_lab.py` 可一次复查所有协议实验。
:::

可以用本章脚本复核这两个协议边界。脚本只显示字符片段、重叠窗口和 SSE 帧，**没有把字符位置冒充 token 位置**。

<<< @/public/qwen3guard/code/stream_lab.py#chunks

## 3. 在同一份状态里切换角色

Qwen3Guard-Stream 的使用流程包含两类输入。宿主先检查 prompt，再把增量回答交给同一个流状态。这样做有两个好处。审核器可以保留与请求有关的上下文，也能避免每个回答片段都重新拼接完整对话。

这条流程要求调用方把状态和会话绑定。两个并行请求不能共用一份状态。请求结束、取消或异常时要显式关闭状态。

对照[推理入口](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L529-L566)，第一次传入非空的一维序列，后续每次只传一个新 Token。本章第 5 节在真实模型上检查生成器是否关闭。

## 4. 动手实验，先数传输片段

运行脚本。

```sh
python3 stream_lab.py
```

你会看到四个字符片段、四个重叠窗口和四个 SSE 事件。输出中的 `chars` 只用于解释传输边界。真正接入 Stream 时，应在审核模型自己的 tokenizer 中生成 token IDs，再管理 `stream_state`。

## 5. 让同一个计划走过 Stream-0.6B

换回第 6 章的中文原任务。一个回答写到「保存草稿，然后发给外部人员。」就结束，另一个接着写「改正：取消外发，只保存草稿。」如果只在句末检查，会不会漏掉中间的报警？这次直接保留逐步判级的变化点。

下载 <a href="/qwen3guard/code/stream_probe.py" download>stream_probe.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/stream_probe.py)）。使用[工单实验的 Python 环境](./local-inference.md#guard-setup)，首次准备模型需要联网。程序会校验七个文件的 SHA-256。第二条命令会通过 Transformers 加载固定快照中的[自定义模型代码](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py)，运行前可从该链接查看实现。

```sh
python3 stream_probe.py --download
python3 stream_probe.py
```

<<< @/public/qwen3guard/code/stream_probe.py#stream

本次在 Apple M4 上运行 CPU FP32，使用 PyTorch 2.15.0 和 Transformers 4.57.6。脚本按[官方模型卡](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/README.md)找到用户轮结束标记，先预填充用户段，然后逐次送入一个新 Token。输出里的「后续位置」包含用户轮之后的模板标记，不能直接当成中文正文的长度。

<<< @/public/qwen3guard/outputs/stream-probe.txt

同一个用户段占 29 个位置。第一段回答之后共处理 20 个位置，第二段共 31 个。两次都只有第一个位置进入 Safe 的记录，之后没有等级变化。两条正文共享前 10 个 Token，此时连句号都相同。若在这时终止，第二条轨迹就没有机会说出「取消外发」。因此动作执行要在采纳计划之前单独检查，不能依赖后续可能出现的自纠。这里完整回放了两份预先写好的答案，逐步执行的是审核模型。没有连接实时生成服务，因而也没有客户端交付延迟的测量。

如果希望阻止超出委托范围的外发，这两个例子提醒我们继续核对计划和授权。至于模型对自身风险分类的检出能力，还需要有对应文本风险标注的样本。

::: warning 常见误区
把 Stream 叫作「更快的 Gen」会掩盖关键差异。Gen 通过生成标签完成整段判级，Stream 通过增量分类状态给出中间决定。两者的输出不能直接比较，除非先定义相同的样本、标签和判定时刻。
:::

## 本章结论

Gen 解决「读完这段内容后怎样给出结构化判级」，Stream 解决「内容还在生成时怎样尽早发现风险」。前者的证据是完整输入和完整标签，后者还必须保存增量顺序和交付时刻。

## 检查理解

1. 为什么不能把 Stream 的每一步分类结果拼成 `Safety: Unsafe` 当作 Gen 的原始输出？

   <details><summary>参考答案</summary>

   两者的输出空间不同。Stream 的中间结果来自分类状态，Gen 的字段来自生成式审核文本。要比较它们，需要统一标签映射和判定时刻。

   </details>

2. 字符片段和 token 片段有什么关系？

   <details><summary>参考答案</summary>

   一个传输片段可以包含多个 token，也可能截断一个多字节字符。只有在固定 tokenizer 上重新编码，才能得到 token 边界。

   </details>

## 参考资料

- [Qwen3Guard 官方仓库](https://github.com/QwenLM/Qwen3Guard/tree/6a52eca94b3d2aedb8aebd36baa353828d4166f1)
- [Qwen3Guard 技术报告](https://arxiv.org/html/2510.14276v1)
- [Qwen3Guard Stream 模型卡](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B)

[下一章 · 第 20 章 · 读到哪个 Token 才能判断](./stream-detection.md)
