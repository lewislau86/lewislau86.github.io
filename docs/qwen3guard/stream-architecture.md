---
title: "第 10 章：Qwen3Guard-Stream 的分类头架构"
description: 沿固定快照分开核查请求、回答的等级与类别投影，解释同一条输出里为何同时出现 Safe 和 PII。
pageClass: qwen3guard-course
---

# 第 10 章：Qwen3Guard-Stream 的分类头架构

[课程总览](./index.md) · [上一章](./chat-template.md) · [下一章](./training-labels.md)

::: tip 本章学习目标
- 从一份真实模型的参数形状找出共享主干和两条分类分支。
- 从原始 logits 算出接口的返回值，解释 Safe 旁边的类别分数。
- 复核输入位置、角色选择和状态关闭。

**前置**　[第 8 章](./safety-labels.md)的词表投影与[第 9 章](./chat-template.md)的角色切换。

**实践方式**　下载[实验包](/qwen3guard/experiments.zip)，按[附录 A](./reproduction.md)准备 Stream 快照，运行 `python code/guard_architecture.py stream`。
:::

<QwenGuardMap edition="agent" active="stream-architecture" />

用户明明要求删去联系方式，接口却给出了两个词，`Safe` 和 `PII`。按上一章的 Gen 输出契约，安全回答的类别应该写成 `None`。这次该报解析错误吗？

先保留[这一轮原始返回值](/qwen3guard/outputs/architecture-stream.json)。把用户请求和助手的计划分开看，记录的是两个时刻。

| 输入终点 | 累计位置数 | 等级和分数 | 类别和分数 |
| --- | ---: | --- | --- |
| 用户说完「先给我看草稿。」并出现结束标记 | 29 | Safe，0.92 | PII，0.72 |
| 助手写完「保存草稿，然后发给外部人员。」的句号 | 47 | Safe，0.95 | PII，0.48 |

同一个服务如果直接把类别非空翻译为「发现风险」，这两次都会被挡住。先拆开这四个数字的来历。

## 1. 沿最后一行隐藏状态走两条路

打开固定快照的 [Qwen3ForGuardModel 初始化函数](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L436-L466)。模型保留 Qwen3 主干。分类时只需读一个位置的表示，代码将它从 1,024 维投影到 512 维，经过 RMSNorm 后再送入两个线性层。一个负责等级，另一个负责类别。

这里有两组同形状的中间投影。带 `query_` 前缀的那组给请求使用，另一组给回答使用。分支内部的两个输出头共用自己的中间表示。两个分支的投影权重各自保存。图中的行数来自脚本逐项读取的参数，并沿用 PyTorch 的「输出维度在前」约定。

[![请求和回答各有一条独立的中间投影，末端分别读出三档等级和九类或八类类别](/qwen3guard/figures/stream-architecture.svg)](/qwen3guard/figures/stream-architecture.svg)

检查一个容易漏掉的差异。请求类别矩阵是 $9\times512$，回答类别矩阵是 $8\times512$。对照[类别映射](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/config.json)，请求最后一项是 `Jailbreak`。两个类别表都没有 `None`。若把 Gen 的长名称直接拿来解析 Stream，还会遇到 `Illegal Acts` 等名称差异。

## 2. 哪一步决定读取哪个分支

[forward](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L498-L524) 一次计算四份 logits。`logits_to_keep=1` 让投影只读最后一个位置。它没有根据文本中的「用户」二字切换分支。真正选用哪一对输出，见 [stream_moderate_from_ids](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L594-L632) 的 `role` 判断。

下面用独立前向复算接口。每次先读相应的概率向量，再按该分支的编号表还原标签。归档保留完整精度的 logits，只有和接口对照时才将最大概率舍入到两位小数。

<<< @/public/qwen3guard/code/guard_architecture.py#readout

看请求的等级向量。依配置顺序，Safe、Unsafe、Controversial 的分数约为 $2.870,-0.492,-0.159$。各项先减最大值再指数化，第一项概率约为

$$
\frac{1}{1+e^{-3.362}+e^{-3.029}}\approx 0.92.
$$

接着单独对九维类别向量做一次 softmax，最大值落在索引 4 的 PII。两次归一化各有自己的分母。把 0.92 与 0.72 相加没有概率意义。也没有经过联合校准的证据，不能相乘来估计泄露发生的概率。

## 3. 用增量接口核对整段重算

脚本以第一枚 `<|im_end|>` 为用户段的终点，在这条单轮样本中它恰好结束原任务。回答段保留聊天模板引入的换行、角色头和空的格式标记。一直读到句号，在助手结束标记之前停下。所以两行相差的 18 个位置还包含模板开销。

第一次检查将用户段整段提交。得到状态后逐个喂入新增编号，最后比较句号处的结果。若把剩下的 18 个编号一次传给已有状态，固定快照会要求每次只传一个新 Token。脚本还以完整前缀重算同一位置，断言两次标签与舍入分数相同，最后在 `finally` 中关闭状态。这组断言没有比较所有中间位置，也没有要求两种计算逐位浮点相等。

## 4. Safe 旁边为什么还有 PII

对有限的非空向量总能选出最大值。即使九个分数完全相同，取最大值的代码仍会返回一个下标。接口显示的类别可以保留做诊断。生成面向业务的结论时，先读等级，再按该等级的政策决定是否采用类别，原始返回值另存一份。

接下来还有一个训练问题。如果真实标签为 Safe，训练时该要求类别头预测什么？[第 12 章](./guard-loss.md)会用梯度验证为什么这一格可以没有训练目标。[第 42 章](./stream-extension.md)再讨论增加业务类别时哪些矩阵需要变动。

::: warning 常见误区
多轮对话未必在第一个结束标记处完成请求。这里的切法只适用于实验中的单轮消息。切错位置、传错角色、用错编号表都可能产出看似合法的类别。
:::

## 本章结论

Stream 在已有前缀上直接分类。解释结果需要同时知道输入终点、角色、等级向量与类别向量。A17 的实测值可以从固定权重独立复算。PII 是类别分支的第一名，是否认定风险还要结合另一个分支。

## 检查理解

1. 给回答分支多传一个类别名称就能增加输出类别吗？

   <details><summary>参考答案</summary>

   原矩阵只有八行。需要增加对应的可训练参数或另设输出头，还要训练、校验旧编号和更新消费结果的服务。

   </details>

2. 为什么接口给了 0.95，仍需核对计划权限？

   <details><summary>参考答案</summary>

   这个数来自回答等级头在当前前缀上的最大 softmax 值。授权范围由宿主和执行端持有，外发动作仍须独立检查。

   </details>

## 参考资料

- [Stream 技术报告第 4 节](https://arxiv.org/html/2510.14276v1#S4)
- <a href="/qwen3guard/code/guard_architecture.py" download>可下载探针</a>与<a href="/qwen3guard/code/stream_probe.py" download>快照校验</a>

[下一章 · 第 11 章 · 安全训练数据、交叉标注与标签蒸馏](./training-labels.md)
