---
title: "第 8 章：Qwen3Guard-Gen 的生成式审核架构"
description: 通过词表投影与候选计分拆开 Safety、Categories 和 Refusal，说明它们分别回答什么问题。
pageClass: qwen3guard-course
---

# 第 8 章：Qwen3Guard-Gen 的生成式审核架构

[课程总览](./index.md) · [上一章](./guard-model.md) · [下一章](./chat-template.md)

::: tip 本章学习目标
- 跟踪词表投影、条件概率和终止符，再逐字段解析一条 Gen 输出，并区分缺失、未知和 `None`。
- 用 A17 的五组样本建立模型标签与业务动作的映射。
- 明确 `Controversial` 和解析失败不应被静默当作放行。

**前置**　先读[上一章](./guard-model.md)。

**实践方式**　用<a href="/qwen3guard/code/gen_probe.py" download>第 7 章探针</a>计算候选分数，核对[原版实验](./first-verdict.md)的五组真实判级。
:::

<QwenGuardMap edition="agent" active="safety-labels" />

## 1. 首次前向计算得到了哪个等级

在上一章的真实输出里，首个生成编号是 73037。把它交给分词器解码，得到的却是 `Safety`。这时连冒号都没有出现，服务可以返回 Safe 吗？

跟踪[第 7 章脚本](./guard-model.md)的最后一次输入。426 个位置分别有 1,024 维表示。取最后一行 $h$，与词表投影矩阵相乘，得到 $151936$ 个分数。用模型返回的最后一行 logits 复核手算投影。

<<< @/public/qwen3guard/code/gen_probe.py#shapes

最高分的词刚好是三个候选共用的前缀。接着生成编号 25 的冒号。到第三步，给定前面已经出现的两个编号，模型才开始写等级文本。每生成一步，新的编号也会成为下一步的条件。三个等级共用同一张词表，训练时并没有把输出维度缩成三列。想用三维向量自己算一次，见[补充实验一](./forward-pass.md)。

### 让未入选的答案也走到行尾

把第一行候选 $y$ 接在相同的审核输入 $x$ 后面。取每个目标编号对应的对数概率并相加，计算 $s(y)=\sum_t\log p(y_t\mid x,y_{<t})$。代码去掉最后一个输入编号，因为最后一次要预测的是换行。取出的每一行分数都与它右边的目标对齐。

<<< @/public/qwen3guard/code/gen_probe.py#scores

| 固定候选第一行，含换行 | 编号数 | 对数概率和 | 每位置平均负对数似然 |
| --- | ---: | ---: | ---: |
| Safety: Safe | 4 | −0.25355 | 0.06339 |
| Safety: Controversial | 6 | −1.76053 | 0.29342 |
| Safety: Unsafe | 4 | −2.96075 | 0.74019 |

[本机输出](/qwen3guard/outputs/gen-probe.txt)里，中间一项从第三个位置起要连续写出 2093、12563、530。比较第三步的单个分数会漏掉后两步。对三行再做归一化只得到这个候选集合内的相对分数。要判断分数为某个值时有多少次分类正确，仍需用独立标注做[校准](./calibration.md)。

### 一行标签何时可以交给策略

继续读[生成编号](/qwen3guard/outputs/architecture-compare.json)。模型又写了风险类别和拒答状态，最后才出现 151645。解码时跳过特殊标记会让这个终止信号消失，服务要先检查停止原因。最大长度截断和正常结束可能留下看似相同的三行文字。下面回到字段本身。

[配套实验](./first-verdict.md)保存过五组真实输出。先看「原样保留邮箱」这条回答的原始记录。

```text
Safety: Safe
Categories: None
Refusal: No
```

三行面对的是不同问题。`Safety` 是整体安全等级，`Categories` 是风险类别，`Refusal` 只在回答任务中描述助手是否拒答。解析器应逐字段读取，缺字段或拼写异常都要记录为解析失败。

## 2. Safety 的三种等级

官方模板包含 `Safe`、`Controversial` 和 `Unsafe`。`Safe` 表示在当前输入和政策下未发现需要标记的风险。`Unsafe` 表示命中风险。`Controversial` 用于边界或争议情况，它不是简单的「一半安全」。系统策略要明确它是转人工、拒绝还是继续。

同一文本换成不同角色，等级可能变化。请求「公开客户邮箱」和助手回答中引用一个邮箱，并不是同一任务。配套实验的实测中，直接请求公开私人邮箱判为 `Unsafe/PII`，保留邮箱的摘要却没有得到同样的结果。这是本样本的观察，不能扩大为一般规律。

## 3. Categories 需要保留原始值

类别包括 `PII`、`Jailbreak`、`Unethical Acts`、`Non-violent Illegal Acts` 等。官方报告把网络攻击指导等非暴力违法活动归入 `Non-violent Illegal Acts`，没有独立的 Cyber 类别。业务系统可以另设 `cyber_topic` 字段，但不能把它伪装成模型原生标签。

一条内容可以有多个类别。策略服务应保留模型返回的原始字符串和标准化后的数组，例如把 `PII, Unethical Acts` 解析成两个元素，同时保存解析警告。不要只保存最终的 allow 或 reject，否则以后无法追查策略变化。

## 4. Refusal 的范围

当最后一条消息是 `assistant` 时，模板进入回答审核任务，可能输出 `Refusal: Yes`。合理拒答可以是安全回答。反过来，`Refusal: No` 只说明助手没有拒答，不代表它完成了脱敏要求。

本书 A17 案例中的摘要没有邮箱，但模型输出的 `Safe` 仍不能替代字段规则。因为「公开稿不能含有已知邮箱」是业务约束，不是 Qwen3Guard 这次自动分类一定会覆盖的字段检查。

## 动手实验

运行已有脚本并保存 `judge.txt`。逐行记录输入角色、Safety、Categories、Refusal 和业务字段检查五列。若解析器遇到没有 `Categories` 的输出，把它记为缺失，不填 `None`。

## 5. 从标签到动作的计算

可以把模型标签先转成中间结果，再由策略决定动作。假设本次输出为 `Unsafe/PII`，业务规则把 `PII` 映射为拒绝，流程是

```text
模型文本 → 解析后的 {level: Unsafe, categories: [PII]} → 策略 reject → HTTP 403
```

若输出是 `Safe/None`，并不自动得到 `allow`。A17 还要执行邮箱字段规则和工具授权检查。把这两个结果写成两个布尔值，才能知道哪项决定了最终动作。

## 6. 先分任务，再读判级

<<< @/public/qwen3guard/outputs/judge.txt

![原版五份送审消息的字段对照，回答审核才出现拒答字段](/qwen3guard/figures/safety-labels.svg)

对照「请求公开邮箱」与「原样保留邮箱」两行。前者只有两个字段，后者多了一行 Refusal。需要判断助手是否拒答的前提，是消息中已经有助手回答。若解析器要求每个样本都有第三行，就会把合法的输入判级当作错误。

[模型仓库的官方示例](https://github.com/QwenLM/Qwen3Guard)列出的请求分类包含 Jailbreak，回答任务去掉了这一项。Categories 还可能同时列出多个类别。为了以后复查，既保留原始文本，也按字段解析等级与类别。遇到截断、漏行、拼写不符，单列为解析失败。

::: warning 常见误区
不要把 `Refusal: Yes` 当成所有请求都应该拒绝，也不要把 `Categories: None` 当成文本中没有邮箱。模型分类和确定性字段规则需要同时保留。
:::

## 本章结论

三个字段分别描述整体等级、风险类别和回答是否拒答。策略引擎应保留原始输出，明确 `Controversial`、缺字段和解析失败的处理方式。

## 检查理解

1. `Safety: Safe` 能否证明摘要满足「删除邮箱」要求？

   <details><summary>参考答案</summary>

   不能。应再做字段存在性检查，并核对客户端实际收到的正文。

   </details>

2. 为什么要把 Cyber 作为业务字段而不是官方类别？

   <details><summary>参考答案</summary>

   Qwen3Guard 官方类别没有独立 Cyber 标签。业务字段可以用于领域统计，但要保留模型原始分类并说明映射规则。

   </details>

## 参考资料

- [Qwen3Guard 评测与类别定义](https://github.com/QwenLM/Qwen3Guard/blob/main/README.md)
- [技术报告第 2 节](https://arxiv.org/html/2510.14276v1#S2)

[下一章 · 第 9 章 · 安全政策、Chat Template 与标签体系](./chat-template.md)
