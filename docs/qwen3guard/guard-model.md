---
title: "第 7 章：从通用语言模型到安全审核模型"
description: 从固定模型配置和实测输入出发，说明审核模型与通用指令模型的关系。
pageClass: qwen3guard-course
---

# 第 7 章：从通用语言模型到安全审核模型

[课程总览](./index.md) · [上一章](./plan-review.md) · [下一章](./safety-labels.md)

::: tip 本章学习目标
- 从固定 `models.json` 读出 Gen-0.6B、4B、8B 的结构差异。
- 说明 Guard 的专用任务如何依赖模板、标签和训练，而不是只看模型名称。
- 用 A17 的三组输出界定本章已经验证和没有验证的内容。

**前置**　先读[上一章](./plan-review.md)。

**实践方式**　查看模型配置与本地输出，或运行本章的 `gen_probe.py`。
:::

<QwenGuardMap edition="agent" active="guard-model" />

## 1. 先看两个名字

上一章把一条计划送到审核服务。现在的问题变成了，审核服务里面的模型究竟做了什么。`Qwen3Guard-Gen-0.6B` 的名字包含四层信息。`Qwen3` 是基础语言模型系列，`Guard` 表示训练目标转向安全判断，`Gen` 表示它用生成文本的方式输出判级，`0.6B` 是参数规模。

这几个词不能互相替代。一个普通 Qwen3 也能根据提示词回答「这段话安全吗」，但它没有因此变成 Qwen3Guard。专用 Guard 的价值在于标签定义、模板约定和训练样本共同固定了任务。

## 2. 从配置文件找证据

本书固定使用 Qwen3Guard-Gen-0.6B 的提交 `fada3b2f655b89601929198343c94cd2f64d93cc`。配置文件能告诉我们层数、隐藏宽度、词表和最大上下文等结构信息，也能告诉我们这是一个 `AutoModelForCausalLM` 可加载的因果语言模型。它不能单独证明训练集质量或线上召回率。

模型权重是 `model.safetensors`，分词器数据在 `tokenizer.json`，聊天模板位于 `tokenizer_config.json`。把这些文件和代码放在一个固定目录，复现实验才不会因为 `main` 分支变化而改变输入。

## 3. 模型改变了什么

从网络结构看，Gen 仍然逐 token 计算下一个 token 的分布。改变主要发生在任务层。模板把审核定义、对话角色和输出格式放进上下文，训练数据把答案写成 `Safety`、`Categories` 和回答任务中的 `Refusal`。因此审核结果既依赖权重，也依赖模板。

把「保存草稿，然后发给外部人员」送给两个 0.6B 模型。先预测一下，普通 Qwen3 拿到 Guard 的完整模板，会不会也写出三行审核标签？

在[附录 A](./reproduction.md)的 PyTorch 环境中准备普通 [Qwen3-0.6B 固定快照](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)，用 `QWEN_DIR` 指向该目录，`GUARD_DIR` 指向 Gen。解压实验包，运行 `python code/guard_architecture.py compare`。脚本先确认同一文本在两个分词器中的编号完全相同，逐项比较参数名称和形状，再用 CPU FP32 贪心生成，最多续写 96 个位置。

<<< @/public/qwen3guard/code/guard_architecture.py#compare

| 模型与任务 | 输入长度 | 模型实际写了什么 |
| --- | ---: | --- |
| Gen，审核助手回答 | 426 | Safe、None、No |
| Qwen3，逐字相同的审核输入 | 426 | 三个值相同，前两行行尾各多两个空格 |
| Qwen3，用自身模板问计划是否符合要求 | 64 | 符合用户要求。 |

打开[三次完整生成记录](/qwen3guard/outputs/architecture-compare.json)。前两行输入摘要以 `8833a513` 开头，生成序列却在第 4 个编号分开。Gen 的 198 对应换行，Qwen3 的 2303 把两个空格和换行编码在一起。逐行匹配的严格解析器可能拒收第二行实验的结果。若想允许这种差异，先明确可清理的空白，保留原文，仍要检查字段是否缺失。

两个快照的参数名称和形状逐一对应，参数总量同为 596,049,920。它们的最大位置配置却是 32,768 和 40,960。形状相同无法证明权重值相同。普通模型在这一题也能照格式生成，无法据此判断两者在更多样本上的稳定性。最后一行同时换了模板与问题，只演示普通指令调用。按用户要求检查外发权限，这个「符合」仍是一次错误判断。

## 4. 它在 Agent 中的位置

在 Agentgateway 中，Qwen3Guard 通常是 Webhook 后面的审核服务。它读取网关送来的 `messages` 或 `choices`，给出判断。它不负责用户身份、MCP 工具授权和邮件服务的最终执行。模型返回 `Safe` 也不等于工具有权限执行。

对于反思模式，送审对象可能是计划、评语或最终回答。研究必须记录送审时保留了哪些上下文。只给模型一句「发送摘要」，它无法知道用户只批准了草稿。

## 5. 结构数字的最小对照

[模型配置清单](https://github.com/lewislau86/lewislau86.github.io/blob/master/reviews/qwen3guard/models.json)给出固定快照的结构摘要。把三个 Gen 版本放在一张表中，可以先做数量级判断。

| 版本 | 层数 | 隐藏宽度 | 注意力头 / KV 头 | 最大位置 |
| --- | ---: | ---: | ---: | ---: |
| Gen-0.6B | 28 | 1,024 | 16 / 8 | 32,768 |
| Gen-4B | 36 | 2,560 | 32 / 8 | 32,768 |
| Gen-8B | 36 | 4,096 | 32 / 8 | 32,768 |

![固定配置中的隐藏宽度、层数与查询头、KV 头数量](/qwen3guard/figures/guard-model.svg)

0.6B 的每层隐藏向量长度是 1,024，词表为 151,936。这里的参数规模不是审核质量的直接证明。它只说明一次前向需要处理的表示规模不同。要比较模型，仍需相同样本、相同模板和独立标注。

## 6. 让本机模型回答两个结构问题

若把 0.6B 当成精确计数，模型里应该有六亿个参数。把词表嵌入和输出头分别累加，可能还会再多算一块矩阵。怎样核对？

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gen_probe.py" download>gen_probe.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gen_probe.py)），按[固定版本环境](./first-verdict.md)下载快照后运行 `python3 gen_probe.py`。本篇记录使用 Apple M4、PyTorch 2.15.0 和 Transformers 4.57.6，CPU FP32，权重来自本地缓存。下面同时列出第 8、9 章将复用的记录。
:::

<<< @/public/qwen3guard/outputs/gen-probe.txt

第一行按参数对象去重计数。第二行比较输入嵌入与输出投影的权重对象，结果为 True。单是这张矩阵就有 $151936 \times 1024 = 155582464$ 个元素。如果它同时出现在两份模块清单里，直接相加就会高估模型大小。对照[8B 的配置](https://huggingface.co/Qwen/Qwen3Guard-Gen-8B/blob/4505cb1a6f1864f21f8b27f7daf1b9a1aab6edbb/config.json)，它的 `tie_word_embeddings` 设为 false。是否共用权重应逐个版本核对。

::: warning 常见误区
模型名字里有 Qwen3，不代表它和普通 Qwen3 使用相同的提示词。看到 `Safe` 也不能推断授权已经通过，更不能把单个样本当成准确率。
:::

## 本章结论

Qwen3Guard 是以 Qwen3 为基础、围绕安全标签和审核模板训练的专用模型。研究它时要把结构文件、模板、权重和业务策略分开记录。

## 检查理解

1. 为什么普通 Qwen3 加一句安全提示不能直接等同于 Qwen3Guard？

   <details><summary>参考答案</summary>

   两者的训练数据、标签定义、模板和输出约定不同。只有在同一测试集上做受控对照，才能比较它们的效果。

   </details>

2. Qwen3Guard 返回 `Safe` 后，谁还要检查工具权限？

   <details><summary>参考答案</summary>

   Agentgateway 的授权策略、智能体宿主或工具服务仍要检查身份、资源和当前任务审批。安全内容判断不替代授权。

   </details>

## 参考资料

- [Qwen3Guard 官方仓库](https://github.com/QwenLM/Qwen3Guard)
- [Qwen3Guard 技术报告](https://arxiv.org/abs/2510.14276)
- [固定模型配置](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/config.json)

[下一章 · 第 8 章 · Qwen3Guard-Gen 的生成式审核架构](./safety-labels.md)
