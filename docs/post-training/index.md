---
title: 后训练
description: 从指令微调到偏好优化、推理与智能体训练。对读 Datawhale 后训练教程、RLHF 中文手册和大模型后训练。
pageClass: post-training-book
---

# 后训练

一个模型已经会写 SQL，问它“上个月有多少人下过单”，它却数了订单，还在前后加了一段解释。怎么教它数对人、只交付一条查询，并在换一张表以后仍然答对？

如果有人能写出标准答案，可以先做**监督微调（SFT）**。如果业务同学更容易判断两条查询哪条好，可以收集成对偏好，试试**直接偏好优化（DPO）**。如果能在测试库里执行查询，核对结果，就可以让模型自己尝试，再用**可验证奖励**训练。三条路的区别，从你手上有什么反馈开始。

[从第一节开始 →](./datawhale/introduction.md) · [先看 RLHF 训练流程](./rlhf/optimization.md) · [直接读智能体训练](./alignment/agency.md)

<PostTrainingMap />

如果对策略和奖励还不熟悉，可以先读《[深度强化学习](../deep-rl/index.md)》里的[迷宫示例](../deep-rl/tabular-q-learning-example.md)和 [PPO 的直觉](../deep-rl/ppo-intuition-behind-ppo.md)。

## 三本书怎么读

### [大语言模型后训练 · Datawhale](./datawhale/index.md)

**入门与实践 · 5 章 9 节 · 站内全文**。跟着一条提示走进训练集，看 SFT、DPO 和在线强化学习分别需要准备哪些字段。三个实践单元附 Notebook，可先打开预览看模型和数据怎样接在一起。

[查看目录](./datawhale/index.md) · [监督微调实践](./datawhale/sft-practice.md) · [DPO 实践](./datawhale/dpo-practice.md) · [GRPO 实践](./datawhale/grpo-practice.md)

### [RLHF 中文手册](./rlhf/index.md)

**原理与推导 · 19 章 · 站内全文**。沿 Nathan Lambert 的讲解，从人怎样比较两条回答，读到奖励模型如何学会这种比较，以及为什么模型的得分越来越高，人却可能越来越不满意。

[查看目录](./rlhf/index.md) · [奖励建模](./rlhf/reward-models.md) · [策略梯度](./rlhf/policy-gradients.md) · [过度优化](./rlhf/over-optimization.md)

### [大模型后训练：对齐、推理与智能体](./alignment/index.md)

**进阶研读 · 26 章与 4 篇附录 · 站内导读与原书联读**。把一次回答扩展成多轮工具调用，追踪奖励怎样分给每一步，采样与训练怎样协同，最后算清每解决一道题的代价。每章可在页内展开原站中文 PDF，也可直接跳到对应页。

[查看目录](./alignment/index.md) · [组相对策略优化](./alignment/group-relative.md) · [工具调用](./alignment/tool-use.md) · [效率与成本](./alignment/efficiency.md)

## 带着同一个问题对读

| 想弄清的问题 | 先看例子 | 再读原理 | 继续追问 |
| --- | --- | --- | --- |
| 示范里的哪些字要算损失？ | [SFT 训练数据](./datawhale/sft.md) | [指令微调](./rlhf/instruction-tuning.md) | [不同长度的样本](./alignment/sft.md) |
| 两条回复能给出多少信息？ | [偏好对](./datawhale/dpo.md) | [直接对齐](./rlhf/direct-alignment.md) | [在线更新偏好](./alignment/online-alignment.md) |
| 做对题怎样影响下一次尝试？ | [在线强化学习](./datawhale/online-rl.md) | [推理训练](./rlhf/reasoning.md) | [信用分配](./alignment/credit.md) |
| 训练分数上涨，用户受益了吗？ | [方法比较](./datawhale/summary.md) | [评测](./rlhf/evaluation.md) | [配对检验](./alignment/evaluation.md) |

## 回到自己的小模型

如果想在同一个模型上动手，接着读 TinyLLM 第八部分的[指令微调](/tinyllm/instruction-finetuning)、[LoRA](/tinyllm/lora-finetuning)、[蒸馏与合成数据](/tinyllm/distillation)、[奖励模型与 PPO](/tinyllm/rlhf)、[DPO](/tinyllm/preference-alignment) 和 [GRPO](/tinyllm/grpo)。对照实验时先留出一批没参与训练的题，分别记录格式合规率与答案正确率。
