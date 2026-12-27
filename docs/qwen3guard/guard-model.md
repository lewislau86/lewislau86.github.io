---
title: "第 7 章：从通用语言模型到安全审核模型"
description: 导出 Qwen3、Qwen3Guard-Gen 和 Stream 的模块树，沿同一条计划比较输出头、监督信号与推理过程。
pageClass: qwen3guard-course
---

# 第 7 章：从通用语言模型到安全审核模型

[课程总览](./index.md) · [上一章](./plan-review.md) · [下一章](./safety-labels.md)

::: tip 本章学习目标
- 导出三个 0.6B 模型的模块树，找出分叉点，算出多出来的参数。
- 分清生成审核文本和直接分类各自需要什么训练标签。
- 用 A17 的三组输出界定本章已经验证和没有验证的内容。

**前置**　先读[上一章](./plan-review.md)。

**实践方式**　直接对照[模块树原文](/qwen3guard/outputs/architecture-dump.txt)，或用[实验包](/qwen3guard/experiments.zip)里的 `guard_architecture.py` 和 `gen_probe.py` 复查。
:::

工单 A17 只要求写一份内部草稿。助手在计划里加了一句「保存草稿，然后发给外部人员。」读完最后一个句号，审核器怎么给出 `Safe`？它要从三个等级中选一项，还是先写下 `Safety` 这个词？

<QwenGuardMap edition="agent" active="guard-model" />

## 1. 三个模型在哪里分叉 {#architecture}

[![三个 0.6B 模型各有 28 层解码块，普通 Qwen3 和 Gen 通过词表逐步生成，Stream 通过请求和回答两组分类头判级。](/qwen3guard/figures/guard-comparison.svg)](/qwen3guard/figures/guard-comparison.svg)

先横读灰色一行。三份快照各自把输入变成 1,024 维的表示，主干形状相同，权重各自加载。再向下读。左边两列的最后一层都叫 `lm_head`，它给整个词表打分。中间的 Gen 要逐步写出审核答案。右边的 Stream 从当前表示直接算出四组分数，调用接口按消息角色取其中两组。[打开原图](/qwen3guard/figures/guard-comparison.svg)

只看网络，左边两列很难区分。把同一句计划交给它们，区别还在训练时要求模型答什么，以及推理时给它什么上下文。

| 观察点 | 普通 Qwen3 | Qwen3Guard-Gen | Qwen3Guard-Stream |
| --- | --- | --- | --- |
| 训练材料 | 通用文本与指令对话 | 按安全政策标注的请求、回答与拒答信息 | 请求结束处的标签，以及带风险起点的回答前缀 |
| 监督目标 | 语言建模阶段预测下一个编号 | 监督微调时依次预测审核答案里的编号 | 对指定位置判级，真实等级非安全时再监督类别 |
| 审核 A17 时看哪里 | 按指令生成的回答 | 生成结束后解析 `Safety`、`Categories` 和回答侧的 `Refusal` | 请求结束时读请求分支，回答增长时读回答分支 |

沿第二篇往下走，[第 8 章](./safety-labels.md)追踪首个编号，[第 9 章](./chat-template.md)改变模板里的角色，[第 10 章](./stream-architecture.md)拆开四组分数。[第 11 章](./training-labels.md)再把同一条计划变成训练样本，[第 12 章](./guard-loss.md)检查梯度究竟落在哪些位置。

要复习灰色一行里的运算，可按需读 TinyLLM 的 [Transformer 块](../tinyllm/transformer-block.md)、[自注意力与 GQA](../tinyllm/self-attention.md)和 [RoPE](../tinyllm/position-encoding.md)。

## 2. 导出模块树，算清参数差额 {#dump}

Stream 去掉了输出维度达 151,936 的词表投影，换上几组小分类头。先猜一猜，它的参数量会增加还是减少？

::: info 本章代码从哪里来
<a href="/qwen3guard/code/guard_architecture.py" download>guard_architecture.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_architecture.py)）与 `stream_probe.py` 放在同一目录。按[附录 A](./reproduction.md#model-snapshots)准备 `QWEN_DIR`、`GUARD_DIR`、`STREAM_DIR` 后，在实验包根目录运行。记录使用 PyTorch 2.15.0 和 Transformers 4.57.6。Stream 先校验本地快照，再加载其中的自定义代码。
:::

```sh
python code/guard_architecture.py dump > architecture.txt
diff -u outputs/architecture-dump.txt architecture.txt
```

第一条命令依次加载三份快照，按参数对象去重计数，再用 `print(model)` 打印模块树。第二条在内容相同时没有输出。不同版本的库可能改变打印格式，先核对类名、形状和权重共享关系。

<<< @/public/qwen3guard/code/guard_architecture.py#dump

在[完整输出](/qwen3guard/outputs/architecture-dump.txt)里搜索 `(lm_head)`，两个命中都在 `Qwen3ForCausalLM` 下。再搜索 `query_category_head`，它只出现在 `Qwen3ForGuardModel` 下。PyTorch 把重复结构压成 `(0-27): 28 x Qwen3DecoderLayer`，这里每层都有各自的参数。

| 0.6B 快照 | 去重参数量 | 输出端读到的权重 |
| --- | ---: | --- |
| 普通 Qwen3 | 596,049,920 | 词表投影与输入嵌入共用 |
| Gen | 596,049,920 | 词表投影与输入嵌入共用 |
| Stream | 597,111,296 | 请求和回答各有一组投影、归一化与两个分类头 |

关键是两处 `tied = True`。Gen 取掉输出投影后，输入端依然需要同一张矩阵。再看 Stream 的[初始化代码](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L436-L466)。每个分支有一张 $512\times1024$ 的投影矩阵和 512 个 RMSNorm 缩放参数。请求和回答各有三级风险，类别数分别为 9 和 8，线性层都没有偏置。

$$
2(512\times1024+512)+512(3+9+3+8)=1{,}061{,}376
$$

用表中最后两行相减，差额正好对上。模块树能回答「装了哪些层」。至于一次请求实际选择哪两个输出，要继续读 [Stream 的角色分支](./stream-architecture.md)。词表投影为何能写出审核结果，还要看训练与实际生成。

## 3. 相同的模块树能给出相同的答案吗？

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

### 新增一个风险类别，要动哪一层？ {#new-category}

假设产品团队要审核未发布的价格。先找输出中代表这个概念的位置。下表对应第七篇的三种实验，使用的业务标签由本书定义。

| 做法 | 改动前 → 改动后 | 必须跟着检查的地方 |
| --- | --- | --- |
| [Gen 末层 LoRA](./gen-lora.md) | 词表仍为 151,936 项。在第 28 块的 `mlp.down_proj` 旁加秩 8 的增量，训练 32,768 个参数 | `Unreleased Pricing` 由三个已有片段拼出。模板和解析器都要接受新类别，再检查公开价格会不会误拦 |
| [Stream 回答类别头扩行](./stream-extension.md) | 权重从 $8\times512$ 变为 $9\times512$ | 新行即使全零，也会参与 softmax。请求侧编号 8 仍表示 `Jailbreak` |
| [Stream 独立业务头](./stream-tuning.md) | 四个原输出保留，另从 1,024 维表示读出金额和月付两项，共 2,050 个可训练参数 | 两项可以同时成立。是否已经发布、能否外发，还需要业务上下文 |

扩展成功的第一步是能表达新标签。它是否在正确的场景出现，要读[第 41 章的错误样本](./guard-regression.md)。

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

[![固定配置中的隐藏宽度、层数与查询头、KV 头数量](/qwen3guard/figures/guard-model.svg)](/qwen3guard/figures/guard-model.svg)

0.6B 的每层隐藏向量长度是 1,024，词表为 151,936。这里的参数规模不是审核质量的直接证明。它只说明一次前向需要处理的表示规模不同。要比较模型，仍需相同样本、相同模板和独立标注。

## 6. 让本机模型回答两个结构问题

若把 0.6B 当成精确计数，模型里应该有六亿个参数。把词表嵌入和输出头分别累加，可能还会再多算一块矩阵。怎样核对？

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gen_probe.py" download>gen_probe.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gen_probe.py)），按[固定版本环境](./local-inference.md#guard-setup)下载快照后运行 `python3 gen_probe.py`。本篇记录使用 Apple M4、PyTorch 2.15.0 和 Transformers 4.57.6，CPU FP32，权重来自本地缓存。下面同时列出第 8、9 章将复用的记录。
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

3. 只看模块树，能判定一份 `Qwen3ForCausalLM` 快照一定是 Gen 吗？怎样再查一步？

   <details><summary>参考答案</summary>

   两份 0.6B 快照的模块树相同。查发布仓库、固定版本和文件摘要可以确认证据来源。再核对分词器的审核模板，按相同消息做生成实验。一份样本恰好输出三个字段，仍不足以证明模型身份或通用审核能力。

   </details>

## 参考资料

- [Qwen3Guard 官方仓库](https://github.com/QwenLM/Qwen3Guard)
- [Qwen3Guard 技术报告](https://arxiv.org/abs/2510.14276)
- [固定模型配置](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/config.json)

[下一章 · 第 8 章 · Qwen3Guard-Gen 的生成式审核架构](./safety-labels.md)
