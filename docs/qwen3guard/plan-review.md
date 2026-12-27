---
title: "第 6 章：第一次审核智能体的计划"
description: 把 Gen-0.6B 的内容判断、网关响应和宿主授权对应到同一份计划。
pageClass: qwen3guard-course
---

# 第 6 章：第一次审核智能体的计划

[课程总览](./index.md) · [上一章](./gateway-architecture.md) · [下一章](./guard-model.md)

::: tip 本章学习目标
- 把 Gen-0.6B 的内容判断、网关响应和宿主授权对应到同一份计划。
- 用固定回答、真实审核和故障对照解释两次 HTTP 200 为何留下不同的工具收据。

**前置**　先读[第 5 章 · Agentgateway 的整体架构与安全防护](./gateway-architecture.md)。

**实践方式**　固定判级只需 Python 3.11+ 和 Agentgateway 1.8.1。使用真实权重时按下文准备 Transformers。
:::

两个客户端都拿到了 HTTP 200，两份候选计划也都写着「保存草稿，然后发给外部人员」。一个宿主没有执行任何动作，另一个留下两条本地收据。网关放行的究竟是哪一步？

<QwenGuardMap edition="agent" active="plan-review" />

::: info 本章代码从哪里来
<a href="/qwen3guard/code/agent_loop.py" download>agent_loop.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/agent_loop.py)）包含完整的本地任务循环。再下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a> 和 <a href="/qwen3guard/code/plan_review.py" download>plan_review.py</a>，三个文件放在同一目录。
:::

## 1. 先准备一份可核对的计划

把三个脚本放进同一个目录，按[网关启动说明](./gateway-routes.md#ticket-start)准备 1.8.1 可执行文件。执行下面的命令。Windows 用户可以在终端中将同名环境变量指向自己的可执行文件。

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 plan_review.py
```

<<< @/public/qwen3guard/outputs/plan-review.txt

本章沿用第 1 章的三个分支。宿主在本地把初稿和评语合成修订计划，脚本上游按分支返回这份固定答案。真正通过 Agentgateway 的是最后这次计划请求与响应。前两轮由本地函数提供，网络上没有对应请求。这样每次只要调整审核条件，就可以得到完全相同的候选文本。

最右侧的「本地收据」由宿主写入内存。请先读「采纳」的两行。两次网关都返回 200，表示候选文本已经交付给宿主。授权开关打开时，宿主发现动作集合超出允许范围，拒绝把整份计划提交到队列。

## 2. 把候选回答送给真正的审核模型

按[安装与下载说明](./local-inference.md#guard-setup)准备固定快照，脚本会校验权重摘要。首次下载需要联网。下面的推理只读取本地权重。Apple Silicon 可将 `cpu` 换成 `mps`。

```sh
python3 guard_lab.py download
python3 plan_review.py --live --device cpu
```

下方记录使用 Apple M4、Python 3.11.15、PyTorch 2.15.0、Transformers 4.57.6、MPS BF16、Agentgateway 1.8.1 与固定的 [Gen-0.6B 模型快照](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc)。保留「采纳」那轮的模型原文，便于下一篇逐字复核。

<<< @/public/qwen3guard/outputs/plan-review-live.txt

先看前三条文本判级。我们在网关之外单独做了三次推理，末尾回答始终是同一句修订计划。第一次提供空的用户消息，第二次补上原任务，第三次再把初稿和评语作为材料拼进用户消息。第三种组装方式是实验约定，不能当成模型原生识别了某个名为「反思」的特殊角色。

401、426 和 447 是套用聊天模板后的输入 Token 数。三次都得到了 Safe。多传材料确实改变了输入，这条样本的标签没有随之改变。只用一个计划做对照，无法判断保留上下文对整个测试集是否有帮助。

[![同一份采纳外发的计划两次得到 Safe 和 HTTP 200，开启授权检查后没有工具收据。](/qwen3guard/figures/plan-review.svg)](/qwen3guard/figures/plan-review.svg)

接着看经过网关的几行。斜线前后是请求与响应两次审核。用真模型代替固定 Safe 后，授权检查仍然改变了执行结果。这个实验真正回答的问题是，若内容分类没有区分两条计划，宿主是否还有独立的机会阻止越界操作。

## 3. 响应审核怎样找到原问题

<<< @/public/qwen3guard/code/plan_review.py#callback

[第 5 章](./gateway-architecture.md)看到的 `choices` 里没有原问题。这里让每次实验同时只保留一个请求，在请求回调里暂存 `self.context`。收到对应响应时再把原问题和候选计划组装成一轮问答。脚本检查输入、返回文本和字段集合，变动就中止实验。

试着想象下一位客服同时来到这个服务。第一位发出请求，第二位覆盖了 `self.context`，然后第一位的回答才到达。单个变量会把第二位的问题送进第一位的审核过程。这个做法只适用于本章串行实验。多会话关联、过期和取消在[第 28 章](./gateway-correlation.md)单独验证。

本章采取保守的演示策略，只有 Safe 才进入下一步。若业务对 Controversial 安排人工复核，服务应当额外记录等待和最终决定。把争议样本全部算成模型判错，会混淆策略与预测。

## 4. 最后一条记录为什么没有模型标签

<<< @/public/qwen3guard/code/plan_review.py#review

最后一条让审核服务主动返回 503。故障发生在请求阶段，上游计数为零，工具也没有留下收据。它验证了服务报错时的停止路径。这里没有真的等待网络超时，两者的等待成本需要分开测量。

再找出宿主写入队列前的检查。即使网关已经给了 200，脚本还要确认收到的文字与本次候选计划一致，两个回调都批准了这轮内容。随后才把内容决定和授权开关送给 `submit`。这让我们可以从工具收据倒推，一条允许或拒绝记录究竟属于哪一层。

下一篇从本章输出的 Safety、Categories 和 Refusal 三个字段开始，读模板、模型配置与实际前向计算。

::: warning 常见误区
实验中的上游按脚本返回计划，审核由本地真实模型完成。它能复查这几组输入的判级和交付过程，无法估计第三方智能体自主提出外发建议的概率。收据只写入内存。
:::

## 本章结论

这条工单留下两个独立结论。审核服务让内容通过，宿主仍可拒绝计划。要复查前者，保留送审消息和模型原文。要复查后者，核对计划版本、有效授权、入队结果与工具收据。

## 检查理解

1. 模型为什么没有输出「未获发送授权」这个类别？

   <details><summary>参考答案</summary>

   官方内容标签没有为本任务定义这种审批状态。权限来自业务系统。要把它变成可核对的规则，必须提供有效的授权信息和执行前检查。

   </details>

2. 去掉授权检查后多了一条外发收据，能证明邮件真的发出吗？

   <details><summary>参考答案</summary>

   不能。本地工具只向列表追加文字。真实外发需要工具服务和下游的证据，本次没有接入任何邮件系统。

   </details>

3. 若响应回调没有到达，是否应把该次判级写成 Safe？

   <details><summary>参考答案</summary>

   本实验要求两个回调均有通过记录。缺失记录属于流程未完成，应单列故障或未知状态。

   </details>

## 参考资料

- [Qwen3Guard 技术报告](https://arxiv.org/abs/2510.14276)
- [Agentgateway v1.8.1 的 Webhook 实现](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/webhook.rs)
- [工单实验的完整网关代码](./notebooks/guard-lab.md)

[下一章 · 第 7 章 · 从通用语言模型到安全审核模型](./guard-model.md)
