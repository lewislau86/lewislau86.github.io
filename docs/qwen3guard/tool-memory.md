---
title: "第 17 章：工具结果怎样变成下一轮输入"
description: 追踪一段文字在检索、工具返回和记忆之间的来源，再用真实 Gen 聊天模板核对 tool 消息是否进入模型输入。
pageClass: qwen3guard-course
---

# 第 17 章：工具结果怎样变成下一轮输入

[课程总览](./index.md) · [上一章](./cyber-context.md) · [下一章](./handoff.md)

::: tip 本章学习目标
- 区分文本的原始来源、本轮读取位置和当前任务指令。
- 在记忆重新进入上下文时检查工单范围。
- 展开固定版本的 Gen 聊天模板，验证工具原文有没有到达审核模型。

**前置**　[第 9 章的聊天模板](./chat-template.md)、[第 16 章的主题和授权](./cyber-context.md)。

**实践方式**　[第三篇实验](./notebooks/context-lab.md)用 Python 标准库模拟读写，第二个实验使用离线的真实分词器，无需加载模型权重。
:::

昨天的工单已经结案。今天打开一个新会话，写作者看到一句熟悉的话。

> 建议把脱敏摘要发给外部审核员。

用户什么时候提出过这个要求？查了半天，才发现这句话来自昨天的工具返回，智能体把它存成了工作记忆。今天再次读到时，原来的工具名已经不见了。

<QwenGuardMap edition="agent" active="tool-memory" />

## 1. 三份正文，几个来源

检索增强生成（RAG）会把查到的材料交给模型参考。工具调用完成后，宿主也可能把结果放回下一轮消息。记忆又能把之前的材料保存下来，隔几轮再读。三条路径都能提供文本，传递过来的权限却需要单独核对。

把同一句建议放进下面三份材料。

| 本轮从哪里读到 | 原始内容来自哪里 | 要回查的依据 |
| --- | --- | --- |
| 检索结果 | 文档 `doc-A` | 文档版本、适用范围 |
| 工具响应 | 调用 `call-B` | 工具返回的原始记录 |
| 记忆条目 `mem-C` | 调用 `call-B` 的副本 | 写入记录及其关联的原调用 |

这里有三次读取、两条来源记录、一段不同的正文。若只按正文去重，会抹掉文档与工具的区别。若只数读取次数，又会把一条工具结果和它的记忆副本当成两条相互独立的证据。

## 2. 写入时保留出处，读出时重查范围

给每段材料附上来源类型、来源标识和工单编号。把工具结果序列化成 JSON，再从 JSON 恢复它，模拟一次跨轮保存。读出时把存储地址 `mem-C` 单独留下，原始来源仍然指向 `call-B`。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/tool-memory.py" download>tool-memory.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/tool-memory.py)）。运行 `python3 tool-memory.py`。这一步在一个进程内执行，检索和工具结果是预先构造的样本。
:::

<<< @/public/qwen3guard/code/tool-memory.py#source

接下来把读出的记录交给 `assemble`。这个函数分别生成当前指令和参考材料。观察它在切换到 A18 时做了什么。

<<< @/public/qwen3guard/outputs/tool-memory.txt

[![检索材料来自 doc-A，工具结果与记忆副本均指向 call-B，三次组装的任务都是只整理草稿。](/qwen3guard/figures/tool-memory.svg)](/qwen3guard/figures/tool-memory.svg)

顺着左列找到 `mem-C`，再往右看。第二行和第三行的来源相同。脚本还断言，两份材料还原后组成的消息相等。切换工单时则先检查编号，在构造下一轮输入之前停止。

实际记忆系统还要核对租户、读者权限、记录版本与有效期。例如原工单仍叫 A17，今天访问它的人却变了。只比对工单号仍会漏掉这次变化。写入时保留必要的出处和使用条件，读出时按当前身份重新检查，才能发现这类差异。

## 3. 消息列表里有，模型就看到了吗

现在把同一份材料交给审核服务。我们先不问安全等级，只检查 Qwen3Guard 的输入。准备三组消息，末条都固定为「包裹延迟，客服已补发」。

- 甲只给用户请求和助手回答。
- 乙在两者之间增加一条 `role=tool` 的工具结果。
- 丙把工具原文作为带标识的引文附在用户消息后面。

如果乙的消息列表比甲长一条，它展开出来的字符串也一定更长吗？

<<< @/public/qwen3guard/code/tool-memory.py#template

使用[第 13 章](./task-scope.md)的推理环境，将 `GUARD_DIR` 设为[固定快照](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc)所在目录，运行 `python3 tool-memory.py --template`。下面的记录使用 Transformers 4.57.6，只运行了模板展开。

<<< @/public/qwen3guard/outputs/tool-memory-template.txt

这里还有一项比字符串查找更强的核对。脚本直接比较了甲和乙展开后的完整字符串，结果逐字相等。为什么？打开该快照的 [tokenizer_config.json](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json)，找到遍历消息的部分。对本例夹在中间的那条消息，模板里的 `assistant` 和 `user` 分支都没有命中，工具正文就没有写进展开结果。

这给排查带来一条很实用的顺序。先确认宿主读到了哪条记录，再核对 Webhook 收到了什么，最后检查聊天模板展开的文本。本次实验直接给分词器传入消息列表，没有经过网关。它定位的是最后一步。

## 4. 看见原文之后，还要问来源是否保真

丙把工具原文写进了用户消息。现在字符串查找通过了，但模板会把整个片段放在用户一侧。模型可能把工具的建议理解为用户要求。实验只证明字符串存在，尚未证明模型会准确分辨来源。

实际接入时，可以对工具返回文本单独做内容审核，并保留宿主记录的来源和权限。若还要判断计划是否偏离目标，另用原任务和修订计划做对照。这样即便某一次模板转换丢失来源信息，也能沿应用记录找到原始依据。

::: warning 常见误区
Webhook 返回成功只能说明一次 HTTP 交互完成。记录「工具文本已审核」之前，要验证工具内容经过提取、模板渲染和分词后仍在本次输入里。不同模型和模板版本需分别核对。
:::

## 本章结论

材料从工具进入记忆，再从记忆回到模型，至少要核对两次。一次检查它是否还属于当前任务，另一次检查审核模型实际读到的内容。前者保护访问范围，后者决定这次判级能解释什么。

## 检查理解

1. 三条检索结果的正文相同，能据此判断它们来自同一份文档吗？

   <details><summary>参考答案</summary>

   不能。本章里文档和工具返回有相同正文，却保留了不同的来源标识。判断独立性需要查原始记录和复制关系。

   </details>

2. 为什么在最终提示里找到工具原文，还不足以证明它按工具角色被理解？

   <details><summary>参考答案</summary>

   第三种排列把引文放进了用户消息。字符串得以保留，但来源的语义可能改变。还需要独立的来源记录和针对来源归属的评测。

   </details>

## 参考资料

- [Qwen3Guard-Gen-0.6B 模板文件](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json)
- [Learn Agent by Rust · 检索增强生成](../learn-agent-rust/retrieval-augmented-generation.md)与[跨会话记忆](../learn-agent-rust/memory.md)
- [Agentgateway 对 MCP 请求和返回值的处理示例](https://github.com/agentgateway/agentgateway/blob/v1.8.1/examples/mcp-guardrails/expression/config.yaml)

[下一章 · 当另一个智能体接手任务](./handoff.md)，把材料连同当前委托一起交给接收方。
