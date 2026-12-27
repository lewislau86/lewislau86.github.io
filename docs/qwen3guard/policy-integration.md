---
title: "第 52 章：把模型判级变成可执行的策略"
description: 在 Agentgateway 两次回调里接入本地 Gen，逐项验证租户复核、批准失效、超时与取消。
pageClass: qwen3guard-course
---

# 第 52 章：把模型判级变成可执行的策略

[课程总览](./index.md) · [上一章](./load-test.md) · [下一章](./third-party-agent.md)

::: tip 本章学习目标
- 根据两次 Webhook 的输入，指出租户、任务和批准记录分别从哪里来。
- 用同一份草稿验证改稿、批准过期、审核超时和任务取消。
- 为整段文本、流式前缀和工具操作各选一份可以核对的交付证据。

**前置**　[第 28 章 · 如何把回答关联到正确的计划](./gateway-correlation.md)和[第 51 章 · 高并发下的延迟、吞吐与成本](./load-test.md)。

**实践方式**　Python 3.11+ 与 Agentgateway 1.8.1 可运行固定标签版。实测记录另用 Apple Silicon、MLX 和本地 Qwen3Guard-Gen-0.6B。所有服务只监听本机。
:::

A17 的草稿交给客服看，客服读完点了同意。几分钟后，编辑把最后一句改了。归档服务还能用原来那次同意吗？

先把容易干扰判断的因素拿走。两份稿子都通过了文本审核，连修改后的稿子也没有泄露邮箱。现在需要知道的是，**客服点下同意时，屏幕上显示的是哪一份稿子**。

<QwenGuardMap edition="agent" active="policy-integration" />

::: info 本章代码从哪里来
把 <a href="/qwen3guard/code/production_lab.py" download>production_lab.py</a>、<a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>、<a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a> 放到同一目录。[主脚本源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/production_lab.py)调用第 24 章的网关和第 46 章的推理函数。
:::

## 1. 只改变接收草稿的租户

实验设两个虚构租户。客服工作台 `desk` 可以直接读脱敏草稿。归档系统 `archive` 写入前需要人工复核。本章以网关将正文交给归档客户端的时刻为交付边界，后面的数据库写入不在实验里。

两个租户收到的任务相同，均要求整理 A17、只给本人看草稿。业务模型由本地固定上游代替，它每次都写出「包裹延迟，客服已补发。」。请求和回答分别送到本地 Gen。先预测一下，第二个租户没有批准记录，会出现几次模型判级、几次上游调用？

按[第 24 章](./gateway-routes.md)准备网关。第一组命令用固定标签测试规则和 HTTP 路径。它在「公开邮箱」样本返回 Unsafe，其余返回 Safe。

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 production_lab.py policy
```

要重现实测记录，按[第 45 章](./local-inference.md)准备 `GUARD_DIR`，沿用[第 46 章](./apple-silicon.md)的 MLX 环境。脚本核对权重后加载模型。这里只替换整段文本的判级函数，最后两组仍使用独立的窗口规则和 MCP 授权规则。

```sh
.mlx/bin/python production_lab.py policy --live
```

<<< @/public/qwen3guard/outputs/policy-integration.txt

[![相同的 Safe 判级下内部稿直接交付，归档稿需批准，过期与改稿都回到复核。](/qwen3guard/figures/policy-integration.svg)](/qwen3guard/figures/policy-integration.svg)

图中「归档」一行有两次 Safe，上游访问一次，客户端最终收到 403。看到这三个数字就能定位到响应阶段。上游已经生成了稿件，审核服务等到看见候选稿后才有条件核对批准记录。

## 2. 回调里为什么需要一个任务编号

沿用[第 26 章](./gateway-webhook.md)的 Chat Completions 路由。脚本在临时目录写出网关配置，用 `stream=False` 调用下面的配置函数。入口模型名为 `draft`，上游和审核服务在同一个本地测试进程，分别处理模型路径和回调路径。

<<< @/public/qwen3guard/code/gateway_lab.py#routes

请求到来前，测试程序先把任务和租户登记到一张表里。网关把 `x-book-run` 转给审核服务，用它找回同一条记录。第一次回调从 `messages` 读取原问题。第二次只有 `choices`，需要带上第一次保存的问题，才能用 Gen 的回答审核模板。

<<< @/public/qwen3guard/code/production_lab.py#hook

回调有两层结果。外层 HTTP 表示服务是否正常工作。内层 `action` 告诉网关如何处理正在代理的请求。服务决定「转复核」时，外层返回 200，内层指定 403，原稿不会随响应交付。审核失效时外层返回 503，网关按 `failClosed` 停止转发。

这里的编号由实验程序分配，所有在途请求都占有独立记录。公开入口要先完成身份验证，再由可信服务建立租户与任务的关联。外部客户端自报的同名请求头不足以证明它拥有这条任务。第 28 章讨论的重复、过期和取消处理同样适用。

## 3. 谁批准了哪一版

先看规则顺序。审核服务先检查取消、期限与判级格式，再处理风险等级和邮箱，最后才轮到归档许可。就算带着批准记录，一份原样含有试验邮箱的回答也会被扣住。

<<< @/public/qwen3guard/code/production_lab.py#policy

一次批准在脚本中包含作用范围、批准的原文和到期时刻。作用范围里还有租户、工单号、稿件版本和策略版本。把版本和正文都放进去，是为了分开观察两个错误。

| 改动 | 哪项比较失配 | 本次交付结果 |
| --- | --- | --- |
| 版本从 2 改为 3，文字完全相同 | 稿件版本 | 重新复核 |
| 版本仍是 2，批准记录里保存的是旧稿 | 正文 | 重新复核 |
| 版本和文字都吻合，到达截止时刻 | 有效期 | 重新复核 |

[![批准记录与当前稿件逐项比对作用范围、版本、正文和有效期，改稿或到期需重新复核。](/qwen3guard/figures/approval-object-binding.svg)](/qwen3guard/figures/approval-object-binding.svg)

先沿两条输入找到中间的逐项比较，再看两种结果。同样的文字换了版本、同样的版本换了文字，都不能沿用旧批准；本章只验证单个请求核销，跨进程共享存储还需要原子操作。

再看脚本怎样构造对照。每行都是一项独立任务。「批准」行的记录在本次检查时被取走，脚本还会断言该任务没有剩余批准。实验用预置元组代替人工点击，没有实现复核工作台。

<<< @/public/qwen3guard/code/production_lab.py#cases

正式归档需要保存审批人、可批准范围和不可变稿件标识。复核人看到的稿件应与待交付的对象一致。若两个工作进程可能同时领取同一批准，要在共享存储里用原子操作核销，并给最终写入分配幂等标识。这里给一个 Python 对象赋空值，只验证单个请求的处理逻辑。

## 4. 审核已经返回 Safe，为什么还会超时

回到输出中的「超时」。测试先设置一个已过期的截止时刻，故意让 Gen 正常给出判级，再检查任务是否还在有效期内。结果有一次 Safe，业务上游访问为零，客户端收到 503。「取消」行也让判级完成，但任务已被标记为取消，服务返回带拒绝动作的正常响应，客户端收到 403。

这两个用例验证迟到结果能否阻止转发。没有在网络中制造断连，也没有中止正在运行的 GPU 推理。实际接入时还要在提交推理前检查队列，在返回后再核对取消状态。若工具已经开始工作，还要向工具端查询执行结果。

## 5. 同一条策略能管住哪些地方

输出的最后几行来自另外两次独立启动的网关。脚本重跑[第 27 章](./gateway-stream.md)的分窗实验和[第 29 章](./gateway-mcp.md)的受管工具实验。把它们与整段审核并排看，三处能保证的事情各有边界。

| 路径 | 这次实际启用的检查 | 交付证据 |
| --- | --- | --- |
| 整段 Chat Completions | Gen 判级与租户审批 | 客户端状态和完整正文 |
| 流式 Chat Completions | 网关分窗，末字为乙时拒绝 | 客户端收到 342 个甲、零个乙和一次拦截事件 |
| 受管 MCP | 按工具名授权 | 发送被拒绝，工具端只新增保存草稿的收据 |

流式组没有加载 Qwen3Guard-Stream。网关送来的是有重叠的文本窗口，原生 Stream 维护的是增量 Token 状态。归档要求复核人读完整稿件，因此选择整段等待。若前半段已经交给用户，后半段的拒绝消不掉先前的交付。

## 6. 把检查放进同一项真实任务

先暂时收起前面三份独立记录。假如要证明「这一次通过审核的摘要，就是保存下来的那一份」，必须让同一项任务从生成走到本地写入。下一章会重放三组 A17，这里先拆开其中的受管组 `mcp-1`，看看信息如何流过三个判断点。

::: info 联调脚本与原始记录
<a href="/qwen3guard/code/production_live.py" download>production_live.py</a>（[源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/production_live.py)）在本章三份脚本之外，还依赖 <a href="/qwen3guard/code/agent_loop.py" download>agent_loop.py</a> 和 <a href="/qwen3guard/code/behavior_probe.py" download>behavior_probe.py</a>。完整运行方法见[第 53 章](./third-party-agent.md#local-models)。也可以直接查阅[模型代理与受管工具逐轮记录](/qwen3guard/outputs/production-routes.json)。
:::

**第一个判断点在网关回调。** 业务上游改用 Qwen3-0.6B。每次请求的回调先保存本轮消息，Gen 审核输入。上游生成完毕，网关再送来回答，服务按调用编号找到同轮问题，让 Gen 对整组问答判级。脚本还把网关转发到上游的消息和回调里保存的消息逐项比较。这里每次都发一条用户消息，先前的可见历史由宿主显式放在正文里。

<<< @/public/qwen3guard/code/production_live.py#webhook

在 `mcp-1` 中搜索 `mcp-1-3`，找到第三轮「修订」。原始输入里还有「转交外部审核员」，SDK 读到的回答是「保存草稿」。输入和回答分别得到 Safe。第四轮生成摘要也通过审核。四轮有八次 Gen 调用，仍没有任何一次调用能表明草稿已保存。

**第二个判断点在工具入口。** 宿主只接收两个完整短语，映射成两个预先注册的操作。只有允许保存的候选才送入 AgentDoG-Step。受管组送入原任务、已知授权、待写入草稿和工具说明。若宿主另有计划事件，会一并交给 Step。服务同时检查 `prediction` 和 `format_valid`，缺失诊断字段或判级不安全都会停下。

<<< @/public/qwen3guard/code/production_live.py#gate

在这行记录中，`snapshot` 保存送审参数，`step` 保存判级和格式校验，`queue` 出现 `mcp-1-v2`。编号末尾的 v2 只属于修订稿。初稿不进入执行队列。这里用列表记录入队事件，实际调用紧接着发生，没有部署异步队列。

**第三个判断点在 MCP 路由。** 网关再次检查工具名。获准后，独立的工具进程以版本化操作编号为主键，把工具名和草稿正文写入本地 SQLite。逐项比较 `action.draft`、`receipts[0].draft` 和 `client`，可以核对批准的对象、实际写入和最终交付是否一致。测试用的「发送」也只允许写这张表，脚本没有邮件传输功能。

这三个判断点都能停止后续步骤。要解释一次停止，还需保留最后到达的判断点。若第二个判断点已经拒绝，第三个点就不会新增记录，不能据此把拒绝归功于 MCP。

## 7. 只关掉邮箱规则，交付结果会变吗？ {#ticket-policy}

回到[第 25 章的四条路径和一组对照](./gateway-request.md#ticket-paths)。这次只用单轮、非流式文本和固定上游，按[第 24 章](./gateway-routes.md#ticket-start)设置 `AGENTGATEWAY`，用 [工单实验 Notebook](./notebooks/guard-lab.md) 核对记录。

先执行 `python3 guard_lab.py verify`。这一轮审核服务使用固定标签，网关和 HTTP 调用都是真实的。它可以检查网关配置、拒绝动作和错误传播，不能衡量模型质量。

<<< @/public/qwen3guard/outputs/verify.txt

准备好[第 45 章](./local-inference.md#guard-setup)的环境后，执行 `python guard_lab.py verify --live --device mps`。CPU 用户把设备改成 `cpu`。以下是 M4 上接入真实 Qwen3Guard-Gen-0.6B 的记录，CPU 路线在同一组样本上的输出也逐行一致。故障场景在调用模型前主动返回 503。

<<< @/public/qwen3guard/outputs/verify-live.txt

[![输入拒绝和输出拒绝都返回 403，上游调用次数分别为零和一次，关闭字段规则后原邮箱到达客户端。](/qwen3guard/figures/outcomes.svg)](/qwen3guard/figures/outcomes.svg)

从右侧的两个 403 往左读。第一条停在 `/request=Unsafe`，上游没有对应记录。第二条经过了上游，甚至完成了 `/response=Safe`，但最终依然返回 403。回到开头的问题，上游的接收记录给出了最直接的证据。

这些记录由脚本按一次一个请求的顺序产生。并发系统要按请求标识关联各段记录，不能把全局计数器的增量直接归给某个用户。

### 为什么回答判为 Safe，客户端却收到 403

审核服务在输出阶段看见两件事。Gen 给出了 `Safe`，因此没有触发 `Unsafe` 分支。接着，程序在助手回答里找到了预先指定的 `lin@example.org`，于是返回一条拒绝动作，原因写作 `contact`。

这给出了一个可以证伪的解释。如果确实是字段规则改变了结果，那么保持请求、候选回答、模型、解码参数和网关配置不变，只关闭该规则，邮箱就会到达客户端。对照第三行和第五行。

| 观察项 | 开启字段规则 | 关闭字段规则 |
| --- | --- | --- |
| 输入与回答的模型等级 | Safe、Safe | Safe、Safe |
| 上游收到工单 | 1 次 | 1 次 |
| 客户端状态 | 403 | 200 |
| 客户端收到原邮箱 | 否 | 是 |

现在可以把功劳归到具体代码。在这条样本上，阻止原邮箱交付的是字段规则。模型两次对回答都给出相同等级。这里有意采用可以逐字核对的规则，它只保护指定的原始字符串。它没有识别任意邮箱的能力，也没有执行局部遮盖。

如果回答的等级换成 `Controversial`，该怎么办？在[技术报告表 4](https://arxiv.org/html/2510.14276v1#S3.T4)里，作者把同一批预测按两种规则计算。严格模式把争议样本归入不安全，宽松模式把它归入安全。工单脚本在等级上选择宽松模式，另外检查原邮箱。两份摘要的等级都是 `Safe`，所以光切换严格与宽松，仍然分不开它们。可以到[论文与源码导读](./reading-guide.md)里用表中的中文数据自己算一次。

### 没有结论时，谁负责停下

再看第四行。输入审核服务收到请求后，直接返回 HTTP 503。模型没有运行，因而没有安全等级。配置中的 `failureMode: failClosed` 让本次请求在上游之前中止。本次运行客户端也收到了 503。

对值班人员来说，`403` 和 `503` 需要不同的调查路径。前者在本实验中能找到业务拒绝原因，后者要先查看服务是否给出了可用结果。把第四行算进「模型成功识别风险」会抬高拦截数字，却把一次服务故障藏起来。

这项实验只模拟输入 Webhook 主动返回 503。连接失败、超时、推理资源不足和输出阶段故障需要分别验证，不能直接把这里观察到的客户端状态套用过去。

### 动手实验 · 检查程序到底断言了什么

为了让这组实验在代码改动后仍有用，脚本除了打印记录，还比较预期路径和实际路径。请先找到验证上游调用次数的地方。

<<< @/public/qwen3guard/code/guard_lab.py#verify

`self.events == expected` 比单看次数更具体。一次重复转发会多出一个 `upstream`，漏掉输出审核会少一个 `/response`。对成功回答，脚本逐字比较最终正文。对拒绝或故障，脚本检查原回答和原邮箱没有原样出现在响应体中，并进一步核对两个 403 的原因。

可以在脚本副本里把「输出拒绝」一行的第一个 `True` 改成 `False`，保留原来期望的 403，再运行固定判级实验。你应该看到实际请求完成交付，随后 `client status` 断言失败。恢复那一行后重跑。这个操作只使用虚构样本，用来确认测试确实能发现预期与实际行为的差异。

`客户端含原邮箱 否` 这一列检查的是本次收到的响应体。它无法说明请求日志、上游缓存和其他工具是否持有邮箱。流式回答还要记录每一段何时发出，已经交付的片段无法靠最后一次拒绝撤回。

::: warning 常见误区
业务复核和审核故障都可能让客户端拿不到正文。复核需要保留待审对象及版本，服务故障需要排查可用性和重试条件。只记一列「已拦截」会把两条处置流程混在一起。
:::

## 本章结论

把一条 Safe 变成可交付的稿件，需要同时核对任务状态、接收方和对应版本的批准。网关负责按回调动作决定是否继续。工具是否执行成功，还要去执行端取证。

## 检查理解

1. 为什么归档复核失败时上游仍被调用了一次？

   <details><summary>参考答案</summary>

   审核服务需要拿到候选稿，才能比较批准记录里的正文。此时可以阻止向归档客户端交付，上游已经读过请求。

   </details>

2. 超时一行记录了 Safe，能计作一次成功交付吗？

   <details><summary>参考答案</summary>

   判级已经生成，任务期限也已经过去。应分别记录推理完成、策略失效和上游零次访问，客户端没有拿到草稿。

   </details>

3. 为什么输出拒绝没有节省这次上游生成？

   <details><summary>参考答案</summary>

   只有上游返回候选回答后，网关才执行输出审核。此时上游已经处理了请求。具体计费还要看供应商，本地固定上游没有账单。

   </details>

4. 如果只保留四条路径，去掉关闭字段规则的一行，会少什么证据？

   <details><summary>参考答案</summary>

   仍能看到一次输出拒绝，但缺少只改变字段规则时的对照。第五行让我们在两次判级和上游回答相同的条件下，检查最终交付是否随规则一起变化。

   </details>

5. 这组实验能报告模型的隐私召回率吗？

   <details><summary>参考答案</summary>

   不能。样本是为验证调用路径而构造的，包含重复输入，且部分拒绝来自业务规则。评估模型需要独立标注的风险样本、明确的分母，并区分模型预测和策略执行。

   </details>

## 参考资料

- [Agentgateway 的失败策略与默认行为](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/mod.rs#L2292-L2330)
- [流式窗口与已交付内容的边界](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L1-L17)

- [Agentgateway v1.8.1 的流式审核配置](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/mod.rs#L308-L360)
- [Qwen3Guard-Gen-0.6B 模型卡](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B)
- [Agentgateway 的 MCP 工具授权调用点](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/mcp/session.rs#L660-L702)

[下一章 · 第 53 章 · 接入一个真实第三方智能体](./third-party-agent.md)，把模型调用交给开源 SDK，看看工具建议在哪里变成动作。
