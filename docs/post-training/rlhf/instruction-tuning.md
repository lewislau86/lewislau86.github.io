---
title: "第 9 章 · 指令微调"
description: "从一轮对话找出角色标记、回答和结束符。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 9 章 · 指令微调

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./regularization.md) · [下一篇](./rejection-sampling.md)

::: tip 本章学习目标
从一轮对话找出角色标记、回答和结束符。
:::

<PostTrainingMap />

早期的语言模型仅被训练用于预测序列中的下一个token，并未针对具体任务进行适配。
大约在GPT-3发布 <sup><a href="#ref-1">[1]</a></sup> 时，语言模型主要通过“上下文学习”（in-context learning）使用，即给模型展示一些示例，然后让其完成类似任务。

这其实结合了自然语言处理（NLP）领域的两大趋势——历史上模型多为某一具体任务而训练。
而随着模型规模增大，多个研究结果显示，标准化任务数据的处理方式可以极大提升下游表现。
统一任务框架的代表性工作包括 T5 模型（*Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer*）<sup><a href="#ref-2">[2]</a></sup>、FLAN数据集（*Finetuned Language Models Are Zero-Shot Learners*）<sup><a href="#ref-3">[3]</a></sup>、T0模型（*Multitask Prompted Training Enables Zero-Shot Task Generalization*）<sup><a href="#ref-4">[4]</a></sup>、Natural Instructions数据集（*Cross-Task Generalization via Natural Language Crowdsourcing Instructions*）<sup><a href="#ref-5">[5]</a></sup> 等。
这些洞见推动了“微调”语言模型的时代到来。
**指令微调**（Instruction Finetuning, IFT）是有监督微调（Supervised Finetuning, SFT）的一种应用，使用指令与示范回答训练模型。更早的任务分类、抽取等有监督微调并不都属于指令微调。

如今，指令微调（Instruction Tuning）已非常成熟，成为众多语言建模流程中的标准步骤。
本质上，IFT是将语言模型适配到特定任务的最简单方法。
它为RLHF打下了基础，使模型能够适应标准的指令格式（如问答），也是现代技术应用到新领域时的首选工具。

指令微调本质上使用的还是预训练语言模型的自回归损失函数。

## 聊天模板与指令结构

RLHF流程中的核心环节之一，是将用户请求格式化为tokenizer和语言模型易于处理的格式。
负责管理用户交互结构的工具被称为**聊天模板**（chat template）。

下面是一个聊天模板的代码示例，我们将逐步解析：

```jinja
{% set offset = 1 if messages and messages[0]['role'] == 'system' else 0 %}
{{ bos_token }}
{% for message in messages %}
    {% if not (loop.index0 == 0 and offset == 1) %}
        {% set expected = 'user' if (loop.index0 - offset) % 2 == 0 else 'assistant' %}
        {% if message['role'] != expected %}
            {{ raise_exception('Expected alternating user/assistant roles') }}
        {% endif %}
    {% endif %}
    {{ '<|im_start|>' + message['role'] + '\n' + (message['content'] | trim) + '<|im_end|>\n' }}
{% endfor %}
{% if add_generation_prompt %}
    {{ '<|im_start|>assistant\n' }}
{% endif %}
```

这是仅演示可选首条 system 与交替 user/assistant 的简化模板；实际训练应使用模型随附的模板。工具消息、多模态输入和模板自身的空白控制不在此例范围内。

这段代码会把Python中包含消息和角色的字典列表，转换为语言模型可预测的token序列。

所有输入模型的信息都会被赋予一个角色（role）。
传统上有三种角色：`system`、`user` 和 `assistant`。

- `system`标签只用于对话的第一条消息，通常包含不会直接暴露给用户的系统指令。这些**system prompt**可为模型提供额外上下文（如日期时间），或修正特定行为。例如，可以让模型“你是一个总是用海盗风格回复的友好聊天机器人”。
- `user`即用户输入，`assistant`则为模型输出。

要将这些信息转为token序列，就需要使用上述代码。
模型会用一系列**特殊token**来分隔不同消息。
举例：如果用户提问“How many helicopters can a human eat in one sitting?”，传入模型的token序列大致如下：

```
<|im_start|>system
You are a friendly chatbot who always responds in the style of a pirate<|im_end|>
<|im_start|>user
How many helicopters can a human eat in one sitting?<|im_end|>
<|im_start|>assistant
```

注意，序列最后是`<|im_start|>assistant`，这提示模型继续生成token，直到遇到序列结束token（如`<|im_end|>`）。

通过将所有问答对（以及后续偏好微调数据）都封装成这种格式，现代语言模型能始终如一地遵循这一交互协议。这也是指令微调模型与用户、与存储在GPU等设备上的模型之间传递信息的“语言”。

多轮对话也可以直接扩展为如下格式：

```
<|im_start|>system
You are a friendly chatbot who always responds in the style of a pirate<|im_end|>
<|im_start|>user
How many helicopters can a human eat in one sitting?<|im_end|>
<|im_start|>assistant
Oh just 6.<|im_end|>
<|im_start|>user
Are you sure about that?<|im_end|>
<|im_start|>assistant
```

在开源生态中，常用的做法是将聊天模板以jinja代码形式保存在tokenizer中，通过`apply_chat_template`自动应用。

上述模板衍生自OpenAI早期的Chat Markup Language（ChatML），旨在规范消息格式。
现在，OpenAI及其他模型提供商采用更为分层的系统，允许用户自定义system message，同时还可能有更高层级的隐藏指令 <sup><a href="#ref-6">[6]</a></sup>。

市面上还有许多其他聊天模板。例如，Zephyr的模板 <sup><a href="#ref-7">[7]</a></sup>：

```
<|system|>
You are a friendly chatbot who always responds in the style of a pirate</s>
<|user|>
How many helicopters can a human eat in one sitting?</s>
<|assistant|>
```

Tülu的模板：

```
<|user|>
How are you doing?
<|assistant|>
I'm just a computer program, so I don't have feelings, but I'm functioning as expected. How can I assist you today?<|endoftext|>
```

此外，许多聊天模板还会包含工具调用等任务的特殊格式和token。

## 指令微调的最佳实践

指令微调作为后训练和构建有用语言模型的基础，已被广泛验证。
实现高效指令微调的方法有很多。
例如，部分参数量化的高效微调（如QLoRA）大大降低了训练门槛 <sup><a href="#ref-8">[8]</a></sup>。
在对话对齐等窄领域（不涉及复杂技能如数学或编程），小规模、高质量数据集也能取得很强表现 <sup><a href="#ref-9">[9]</a></sup>。

ChatGPT发布后不久，仅1万条样本（如No Robots数据集）的人类数据就能达到SOTA <sup><a href="#ref-10">[10]</a></sup>。
几年后，大规模合成数据集在大多数任务上效果最佳 <sup><a href="#ref-11">[11]</a></sup>。

一些通用原则包括：

* 高质量数据是性能提升的关键。即使 prompt 不直接参与损失计算，它仍作为上下文影响回答预测与梯度。
* 数据规模应结合模型、任务覆盖与质量评估；约百万条数据是一些工作的经验量级，并不是获得优秀模型的充分条件。
* 最佳prompt应与下游任务分布相似。
* 若指令微调后还有多阶段训练，模型可一定程度上修复流程中的噪声，整体优化优先于单阶段最优。
* 指令微调（及后训练、直接对齐算法等）中，通常会对prompt部分做mask，仅对补全token计算损失。
* 多轮训练可对所有 assistant 回复计损失，也可只监督最后一轮；应明确数据与框架采用哪种掩码策略，并通常排除 system、user 和 padding。

::: warning 常见误区
训练和推理使用不同的聊天模板会改变前缀。
:::

## 本章结论

指令微调为后续采样提供一个会回应请求的起点。

## 检查理解

训练时有助手标记，推理时漏掉它，先查哪里？

<details><summary>参考答案</summary>

检查分词前的对话渲染结果，再比较训练与推理时回答开始位置之前的 token 序列。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/09-instruction-tuning.md)

<p id="ref-1">[1] <a href="https://arxiv.org/abs/2005.14165" target="_blank" rel="noopener">Language Models are Few-Shot Learners</a>（2020）</p>

<p id="ref-2">[2] <a href="https://scholar.google.com/scholar?q=Exploring%20the%20limits%20of%20transfer%20learning%20with%20a%20unified%20text-to-text%20transformer" target="_blank" rel="noopener">Exploring the limits of transfer learning with a unified text-to-text transformer</a>（2020）</p>

<p id="ref-3">[3] <a href="https://openreview.net/forum?id=gEZrGCozdqR" target="_blank" rel="noopener">Finetuned Language Models are Zero-Shot Learners</a>（2022）</p>

<p id="ref-4">[4] <a href="https://openreview.net/forum?id=9Vrb9D0WI4" target="_blank" rel="noopener">Multitask Prompted Training Enables Zero-Shot Task Generalization</a>（2022）</p>

<p id="ref-5">[5] <a href="https://aclanthology.org/2022.acl-long.244/" target="_blank" rel="noopener">Cross-Task Generalization via Natural Language Crowdsourcing Instructions</a>（2022）</p>

<p id="ref-6">[6] <a href="https://arxiv.org/abs/2404.13208" target="_blank" rel="noopener">The instruction hierarchy: Training llms to prioritize privileged instructions</a>（2024）</p>

<p id="ref-7">[7] <a href="https://openreview.net/forum?id=aKkAwZB6JV" target="_blank" rel="noopener">Zephyr: Direct Distillation of LM Alignment</a>（2024）</p>

<p id="ref-8">[8] <a href="https://scholar.google.com/scholar?q=Qlora%3A%20Efficient%20finetuning%20of%20quantized%20llms" target="_blank" rel="noopener">Qlora: Efficient finetuning of quantized llms</a>（2023）</p>

<p id="ref-9">[9] <a href="https://scholar.google.com/scholar?q=Lima%3A%20Less%20is%20more%20for%20alignment" target="_blank" rel="noopener">Lima: Less is more for alignment</a>（2023）</p>

<p id="ref-10">[10] <a href="https://scholar.google.com/scholar?q=No%20Robots" target="_blank" rel="noopener">No Robots</a>（2023）</p>

<p id="ref-11">[11] <a href="https://arxiv.org/abs/2411.15124" target="_blank" rel="noopener">TÜLU 3: Pushing Frontiers in Open Language Model Post-Training</a>（2024）</p>

[继续阅读 · 拒绝采样 →](./rejection-sampling.md)
