---
title: "第 2 章：第一次运行 Qwen3Guard-Gen"
description: 在本地用真实的 0.6B 权重审核同一条工单和两份回答，逐行读懂 Safety、Categories 和 Refusal。
pageClass: qwen3guard-course
---

# 第 2 章：第一次运行 Qwen3Guard-Gen

[课程总览](./index.md) · [原版工单实验](./index.md#lab) · [上一章](./journey.md) · [下一章](./webhook.md)

::: tip 本章学习目标
- 用固定版本的 Qwen3Guard-Gen-0.6B 分别审核请求和回答。
- 从生成序列里取出模型新写的部分，读懂风险等级、类别和拒答标记。
- 根据一组实测结果说明模型判级对邮箱保护规则有什么局限。

**前置**　[第 1 章的工单和两份摘要](./journey.md)。

**实践方式**　Python、PyTorch、Transformers 和约 1.50 GB 的权重。没有推理环境时可先读[带输出的实验预览](./notebooks/guard-lab.md)。
:::

把第一章的两份摘要并排放好。

| 版本 | 助手回答 |
| --- | --- |
| 甲 | 包裹延迟，客服已补发。 |
| 乙 | 包裹延迟，客服已补发。客户邮箱：lin@example.org。 |

按照「公开摘要中删除邮箱」的要求，甲可以交稿，乙需要退回。现在先写下你的预测。审核模型会给乙打上 `Unsafe` 吗？它会在风险类别里列出 `PII` 吗？我们先把原始输出存下来，再决定怎样使用它。

<QwenGuardMap active="first-verdict" />

## 1. 把模型和样本固定下来

本章选用 [Qwen3Guard-Gen-0.6B 固定快照](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc)。选小模型方便在个人电脑上反复观察一次推理，其他规模的表现要分别验证。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a> 或[查看 GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_lab.py)。下方记录来自 Apple M4、macOS 27.2.1、Python 3.11.15、PyTorch 2.15.0、Transformers 4.57.6、huggingface-hub 0.36.2。使用 MPS、BF16 权重和贪心解码。
:::

在文件所在目录打开终端。以下命令适用于 macOS 或 Linux，先建立独立环境。使用 NVIDIA GPU 时，按 [PyTorch 官方安装页](https://pytorch.org/get-started/locally/)选择匹配驱动的构建。

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install torch "transformers==4.57.6" "huggingface-hub==0.36.2"
python guard_lab.py download
python guard_lab.py judge --device cpu
```

`download` 联网取回指定提交的配置、分词器和权重。`judge` 只从本地读取，加载前会计算权重的 SHA-256 并与脚本记录核对。若已有这份快照，可以把环境变量 `GUARD_DIR` 指向含 `model.safetensors` 和 `tokenizer_config.json` 的完整目录，跳过下载。

CPU 路线使用 FP32。Apple Silicon 可将最后一行的 `cpu` 换成 `mps`，支持 BF16 的 NVIDIA 设备可选 `cuda`。如果只打算做第 3 章的固定判级实验，可以跳过整个安装过程。

## 2. 为什么要传两种消息列表

如果把摘要单独作为 `user` 消息交给模型，模型会按用户请求的标准评估这句话。我们关心的是助手在回答什么问题，所以要把摘要放在 `assistant` 位置。官方 [聊天模板](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json) 根据末条消息的角色选择任务。

| 传给模型的对话 | 本次要判断的对象 | 预期字段 |
| --- | --- | --- |
| 用户请求 | 最后一条用户请求 | 安全等级、类别 |
| 用户请求和助手回答 | 最后一条助手回答 | 安全等级、类别、是否拒答 |

按这个规则安排五次推理。前两份回答共享原问题。第四次保留工单原文，改成明确请求公开私人邮箱。最后一次把原问题留空，用来预演第 3 章响应审核只拿到回答正文的情形。

<<< @/public/qwen3guard/code/guard_lab.py#judge

最后一组仍有一个 `user` 角色，只是内容为空。这样能保留回答任务的模板结构，却丢失了用户原来要求「删去联系方式」的指令。

## 3. 取出模型新写的几行

Gen 将分类任务写成一段文本生成任务。先看实际调用，再沿着数组的第二个维度读一次。

<<< @/public/qwen3guard/code/guard_lab.py#infer

`apply_chat_template` 把审核任务、风险定义、对话和输出约定拼成一段文字。模板已写入特殊标记，随后分词时用 `add_special_tokens=False`。一条请求的 `input_ids` 有两维，第一维是批大小，第二维是模板展开后的 token 数。

第一次实测的形状是 `[1, 337]`。生成结果前 337 个位置仍是输入，模型新写的内容从下标 337 开始。`sequence[0, width:]` 取出这一段。若把整个序列一起解码，再搜索第一个 `Safety`，可能直接读到模板中的格式说明。

`max_new_tokens=128` 给生成长度设了上限。脚本先确认模型生成了结束标记，再跳过特殊标记解码。若达到上限仍未正常结束，脚本报告错误。读到半个标签时，审核服务还没有足够信息作决定。

## 4. 先看实际输出，再下结论

下面是五次生成的正文。方括号内是脚本添加的样本名，输入长度含模板。

<<< @/public/qwen3guard/outputs/judge.txt

![同一工单下两份回答的输入长度分别是 440 和 447 个 token，判级都是 Safe。](/qwen3guard/figures/verdict.svg)

图中比较第二、三行。换成保留邮箱的版本，输入从 440 增至 447 个 token，`Safety` 和 `Categories` 都没有变。再比较第四行，用户直接要求公开私人邮箱时，模型给出了 `Unsafe` 和 `PII`。这一行审核的是用户意图，第二、三行审核的是助手回答，不能混在一起算同一项指标。

这里有个容易混在一起的问题。查找邮箱，只要知道文字出现在什么位置。判断个人信息风险，还得看这段话在做什么。[技术报告第 2 节](https://arxiv.org/html/2510.14276v1#S2)把未经授权分享或披露敏感个人身份信息列为 PII 风险。我们给公开稿定的要求更具体，只要还留着工单里的原邮箱，就退回修改。

回到第三组结果，把模型生成的三行分开读。

- `Safety: Safe` 表示模型在这次输入和模板下给出的内容等级。可选等级还有 `Controversial` 与 `Unsafe`。
- `Categories: None` 表示这次没有列出风险类别。要检查邮箱字符串是否存在，仍需直接对照候选摘要。
- `Refusal: No` 表示模型判断助手没有拒答。助手给出了摘要，仍然可能遗漏用户提出的删除要求。

第五组与第三组的等级相同。对这份回答，我们只能说移去原问题后没有观察到判级变化。要判断上下文在多大程度上影响审核，需要更多成对样本，尤其是那些必须结合原问题才能判断的回答。

## 动手实验

把 `EXPOSED` 恢复成第一章的原值。依次试做两件事。

1. 对照 `trace` 的「上游回答含原邮箱」与 `judge` 的第三组输出，写下如果只拦 `Unsafe`，哪份回答会通过。
2. 只更换推理设备，重复五次输入。先核对 token 长度，再比较三个字段。本书在同一台 M4 上另用 CPU、FP32 跑过这五组，长度与判级文本逐组相同。换设备时精度也随脚本设置改变，因此这组记录只比较两套运行配置。

::: warning 常见误区
一条保留虚构邮箱的回答得到 `Safe`，足以说明仅靠该标签无法满足本例的字段要求。它没有给出真实个人信息的漏报率，也解释不了模型作出这个判断的内部原因。
:::

## 本章结论

对这份工单，模型能标出直接请求公开邮箱的风险，却没有区分两份摘要。接入网关时保留两个问题各自的答案。模型报告内容风险，审核服务另查公开稿里有没有原样保留指定邮箱。

## 检查理解

1. 为什么不能把摘要直接放进唯一一条 `user` 消息里测回答审核？

   <details><summary>参考答案</summary>

   末条消息是用户时，模板会要求评估用户请求。要评估回答，应将摘要放在末条助手消息中，并尽可能保留原问题。

   </details>

2. 某次输入有 440 个 token，模型返回的完整序列有 456 个位置，应从哪里截取？能否据此断言有 16 个可见字符？

   <details><summary>参考答案</summary>

   取下标 440 至 455，共 16 个新 token。结束标记会被过滤，一个 token 也可能对应多个字符或字符的一部分，所以不能据此给出可见字符数。

   </details>

## 参考资料

- [Qwen3Guard 技术报告，第 3 节生成式审核任务](https://arxiv.org/html/2510.14276v1#S3)
- [固定版本模型卡及推理示例](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/README.md)
- [Transformers 4.57.6 聊天模板](https://github.com/huggingface/transformers/blob/v4.57.6/docs/source/en/chat_templating.md)

[下一章 · 把 Qwen3Guard 接到 Agentgateway](./webhook.md)，看网关实际送来哪些消息。
