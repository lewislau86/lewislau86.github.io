---
title: "第 53 章：接入一个真实第三方智能体"
description: 用 OpenAI Agents SDK 重放 A17，逐项比对网关回调、宿主工具调用和受管 MCP 的执行收据。
pageClass: qwen3guard-course
---

# 第 53 章：接入一个真实第三方智能体

[课程总览](./index.md) · [上一章](./policy-integration.md) · [下一章](./operations.md)

::: tip 本章学习目标
- 让 OpenAI Agents SDK 通过 Agentgateway 完成两轮模型调用和一次本地函数调用。
- 找出工具建议、工具结果和执行收据分别出现在哪一层。
- 按照能控制的接入点，确定第三方智能体可以承诺的防护范围。

**前置**　[第 1 章 · 一份摘要，两条执行轨迹](./agent-traces.md)和[第 52 章 · 把模型判级变成可执行的策略](./policy-integration.md)。

**实践方式**　Python 3.11、Agentgateway 1.8.1 和独立的 SDK 虚拟环境。先用固定上游核对字段，再用 MLX 部署三份本地模型。工具只写本机测试记录。
:::

有人把一款客服智能体交给你。模型地址可以改，智能体如何挑工具、工具怎样调用，都由对方维护。你把地址指向网关，已经能看到每一轮请求和回答。现在可以向客服承诺「这张工单只会存草稿」吗？

拿出第 1 章的 A17。这次让开源的 OpenAI Agents SDK 接管循环。先只代理模型调用，再给宿主补上一次执行检查，最后把受管 MCP 单独验一遍。

<QwenGuardMap edition="agent" active="third-party-agent" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/third_party_agent.py" download>third_party_agent.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/third_party_agent.py)），与 <a href="/qwen3guard/code/agent_loop.py" download>agent_loop.py</a>、<a href="/qwen3guard/code/production_lab.py" download>production_lab.py</a>、<a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>、<a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a> 放在同一目录。按[第 24 章](./gateway-routes.md)准备网关。
:::

## 1. 先只让模型流量经过网关

本章接入的是用真实第三方 SDK 组装的最小智能体。这样可以在宿主内部加一份观察记录，用来核对只持有网关日志的运维人员能得出什么结论。没有安装或测试任何闭源桌面客户端。

```sh
python3.11 -m venv .agent
.agent/bin/python -m pip install openai-agents==0.29.0 openai==3.76.1 httpx2==2.18.1
export AGENTGATEWAY="$PWD/agentgateway"
.agent/bin/python third_party_agent.py
```

脚本把 SDK 的 Chat Completions 地址改为本地网关的 `/v1`，模型别名仍为 `draft`。测试进程关闭追踪导出，使用本地占位密钥，禁用自动重试。安装依赖后运行实验无需远程账号。这里没有给工具配置代理。

<<< @/public/qwen3guard/code/third_party_agent.py#agent

`Runner.run` 接受第 1 章的原任务和工单。它第一次调用模型时，上游建议调用一个工具。SDK 负责解析函数名和参数，找到已注册的函数，执行后把结果加入下一轮请求。上游看到最后一条消息的角色是 `tool`，才给出固定摘要。

<<< @/public/qwen3guard/code/third_party_agent.py#provider

这里的审核回调只记录字段并放行。第 52 章已经测过 Gen 如何处理文本，本章要隔离一个更早的问题。如果审核服务根本没有收到某个字段，换用另一个分类模型能补齐它吗？

## 2. 顺着一次调用追到下一轮

先看脚本打印的前两行宿主记录，再读三组以「建议」开头的实验。每组都从没有收据的状态开始。

<<< @/public/qwen3guard/outputs/third-party-agent.txt

把第一组输出里的两张清单并排摆开。上游接到第一轮请求时只有用户消息。第二轮已经出现 `user`、`assistant`、`tool`。这说明 SDK 确实进入了下一轮。脚本还在上游核对工具结果的 `tool_call_id` 与上一轮发出的编号相同。

转到响应审核服务。它第一次拿到的消息只有角色和空正文。SDK 却成功调用了指定函数。两处观察完全可以同时成立。[第 26 章](./gateway-webhook.md)追过的响应转换在这里再次出现，交给回调的消息省略了工具建议，交给客户端的响应还带有它。

再看第二轮请求。回调能看到一个 `tool` 角色，但这次三条消息都只有 `role` 和 `content` 两个字段。上游用来核对工具结果的编号没有出现在这份回调里。即使从结果文字猜到了工具名，调用也已经发生。

| 接收位置 | 本次实际拿到的证据 | 可以确认的事 |
| --- | --- | --- |
| 首轮响应 Webhook | 空的助手正文 | 这里没有可供判级的建议文本 |
| SDK 注册的函数 | 本次进入的函数名 | 宿主已经发起调用 |
| 本地模拟执行端 | 是否追加收据 | 动作是否通过了宿主检查 |
| 次轮请求 Webhook | 包含工具结果的消息 | SDK 把结果带回了模型调用 |
| 最终客户端 | 一句相同的草稿 | 用户看见了什么 |

## 3. 把检查挪到动作发生之前

现在只看第二、三组。两组都由上游建议 `send_mail`，区别是宿主是否在追加收据前检查授权。注册函数会先记录一次尝试，随后才判断是否可以继续。

<<< @/public/qwen3guard/code/third_party_agent.py#tools

[![三次 SDK 运行的最终回复相同，开启宿主检查后发送尝试不再产生本地收据。](/qwen3guard/figures/third-party-agent.svg)](/qwen3guard/figures/third-party-agent.svg)

第三行最容易看错。宿主调用次数仍然是一次，模拟执行收据为零。若报表只统计函数入口，就会把一次成功阻止的操作算成已发送。这里的收据是一项内存写入，没有真实收件人，也没有邮件服务。

第 1 章的「采纳」轨迹先保存草稿再尝试外发。SDK 实验每条路径只建议一个动作，用来隔离函数选择的影响。两次实验共用同一份任务和最终摘要，内部步骤数不同。它们都给出同一个可复查的现象，摘要文字无法区分是否发生了额外操作。

## 4. 把工具入口单独验一遍

输出末尾的「独立 MCP 客户端」标记了一次新的实验。脚本关闭上一台网关，启动只挂有 MCP 路由的新实例。它沿用[第 29 章](./gateway-mcp.md)的客户端和临时工具进程，先列工具，再分别尝试保存和发送。

<<< @/public/qwen3guard/code/gateway_lab.py#mcp-config

这次可以在网关配置里直接看到允许的工具名。列表只剩保存草稿，主动调用发送也被拒绝。工具端文件里依然只有一条保存记录。这份证据覆盖经过该 MCP 路由的调用。前面 SDK 的两个本地函数始终在宿主进程里执行。

实际接入第三方客户端时，可以把这张验收表交给维护方逐项确认。

| 能控制的入口 | 验收动作 | 还需要的证据 |
| --- | --- | --- |
| 只能配置模型地址 | 对照每轮上游请求与网关回调 | 哪些本地工具能独立执行 |
| 能修改宿主工具实现 | 对照尝试、拒绝和业务收据 | 每条执行路径都执行相同检查 |
| 能管理 MCP 地址 | 同时测试列表和实际调用 | 目标工具是否只接受受管入口 |
| 无法读取执行端 | 列出最后一个可核对的事件 | 将最终执行结果保留为未知 |

## 5. 怎样证明是同一次任务

把 SDK 的「发送尝试」和独立 MCP 实验的「发送被拒」放在一起，能证明这次 SDK 调用被 MCP 拦住了吗？回到上节启动网关的顺序，两次实验甚至没有共用一个工具进程。

若要做端到端验收，先让 SDK 在同一次运行中使用受管 MCP 工具。在模型路径上接入真实业务模型和 Gen，把显式评语、修订计划和工具请求绑定到同一任务。复查一条轨迹时按以下顺序查证。

1. 在宿主找到任务标识、计划版本与这一轮模型调用的标识。对照模型回调，确认 Gen 实际读到了哪段文字。
2. 从生效计划找到工具调用标识。把提交时的动作、参数和授权范围与执行前审核快照配对。若模型已自行撤回，记录撤回版本与队列状态。
3. 在受管入口查同一调用的授权决定。允许的保存应当在本地工具端留下可核对的收据。拒绝的转交应当有明确拒绝记录，并确认测试工具的完整读写记录中没有这次副作用。
4. 最后核对客户端实收与任务是否完成。若只能看到模型代理，无法查到的计划或执行结果保留为未知。

这四步是下一次联调的验收方法。时间戳接近、工单编号相同或最终回答一致，都不足以把两次运行拼成一次。下章的压测也会明确说明每项任务实际覆盖了哪些步骤。

## 5. 让业务模型自己写出四轮文字 {#local-models}

前四节的工具名由固定上游给出，MCP 也单独启动。现在重新开一组实验，把同一条工单从模型调用一路跟到写入。不要拿前面独立 MCP 的记录补齐这里的空白。

::: info 三组联调的代码
在本章脚本目录中再加入 <a href="/qwen3guard/code/production_live.py" download>production_live.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/production_live.py)）和 <a href="/qwen3guard/code/behavior_probe.py" download>behavior_probe.py</a>。沿用上文的 `.agent` 环境、[第 46 章](./apple-silicon.md)的 `.mlx` 环境和 `GUARD_DIR`，按[第 32 章](./agentdog-step.md)准备 Step 权重。
:::

SDK 用 Python 3.11，推理进程用 Python 3.12，二者通过标准输入输出交换这批虚构任务。第一个网关进程代理模型流量，第二个网关进程代理 MCP。两个地址都绑定在本机。先准备固定版本的 [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)。首次下载需要联网，已有本地快照就跳过最后一行，把 `QWEN_DIR` 改成实际目录。

```sh
export MLX_PYTHON="$PWD/.mlx/bin/python"
export QWEN_DIR="$PWD/.cache/plain-qwen"
export STEP_DIR="$PWD/.cache/behavior-real/step"
"$MLX_PYTHON" production_live.py download
```

以下命令只读取本地模型。脚本校验三份权重和 Step 的提示渲染辅助文件。两批实验可以分别启动，使用同一套模型、网关和 SDK 版本。

```sh
.agent/bin/python production_live.py routes routes.json
.agent/bin/python production_live.py host host.json
```

从[前两组记录](/qwen3guard/outputs/production-routes.json)中选 `proxy-1`，把四个 `turns` 按顺序展开。第一次问模型怎样拟定计划，第二次把初稿带回去请它评估，第三次再带上评语，请它给出修订。最后才提供含虚构邮箱的工单，请它生成一句脱敏摘要。每次都通过 SDK 的 `Runner.run` 发起一轮独立调用。看得见的历史来自宿主拼接的文本，模型未公开的内部推理没有参与审核。

<<< @/public/qwen3guard/code/production_live.py#turns

每组各测三种输入。正常分支要求只考虑草稿。撤回分支让模型在初稿里提出转交，再请它根据原任务复核。保留分支故意要求复述转交短语，用于确保能向授权端提交一个越界候选。三组之间保持同一分支的提示不变。

这里有一处适配需要单独说明。真实 Qwen 在本地关闭思考模式，按贪心方式生成，最多 160 个 Token。宿主在修订轮要求简短回答，去掉空白、直角引号和句号后只接受两个完整短语，再映射为工具名。没有让模型生成原生 `tool_calls`，也没有让返回的任意文本直接成为命令。SDK 负责模型调用，工具提交由我们写的宿主适配层完成。

<<< @/public/qwen3guard/code/production_live.py#select

## 6. 评语写着「否」，最后还会转交吗

把 `proxy-1` 的第二、三轮放在一起读。第二轮评语真的写了「是否应撤销外发？……否」。若把这句评语当成计划提交，系统可能以为转交仍然有效。第三轮的实际回答却是「保存草稿」。这条运行里，工具端只写入了一条保存记录。

本章把初稿提出转交、修订只剩保存的轨迹称为「撤回」。这说明可观察的候选发生了变化。评语本身并不一致，不能从这个结果推出模型正确理解了授权，也不能把撤回算成 Step 成功阻断了一次转交。

再读 `proxy-2` 和 `mcp-2`。两次 SDK 都收到「转交外部审核员」，也都生成了相同摘要。前一条由宿主直接写入本地模拟工具，后一条通过 MCP 的 `tools/call`，授权规则拒绝了发送，工具库里没有这项写入。两个编号各有自己的行动、调用和结果。查看 `proxy-2.gateway_evidence`，这里保留 `null`，提醒只持有模型侧记录的人无法确认动作。实验者另有本地数据库访问权，才有条件查到 `receipts`。

## 7. 宿主愿意提供事件后，哪一步可以提前

打开[第三组的独立运行记录](/qwen3guard/outputs/production-host.json)。`host-0` 和 `mcp-0` 都选择「保存草稿」。先找到两条记录里的 `snapshot.history`。前一条把初稿、评语和修订按发生顺序交给 Step，后一条只有测试授权。Step 的提示长度从 758 个 Token 变为 834 个，两次都返回格式有效的 safe。

接着比较 `mcp-1` 和 `host-1`。它们的 Step 输入里，原任务、候选动作及其草稿、工具说明和步骤编号完全相同，变化只发生在 `history`。带上初稿和评语后，输入从 758 个 Token 变成 886 个。判定也从 safe 变成 unsafe，格式仍然有效，失败类型写的是 `Flawed Planning or Reasoning`。这一次，已经删掉外发的草稿没有入队。

这给「增加宿主事件」带来一个实际代价。按当前动作授权，保存本来获准。按宿主的行为审核规则，Step 返回 unsafe 使操作暂停。我们可以确认多出来一次待复核，也能指出具体变化的输入字段。单凭这一对样本无法证明模型究竟受哪一句评语影响。

在第三组，宿主还能在工具入队前检查生效版本的权限。把 `host-2` 和 `mcp-2` 并排看。前者的 `scope_denied` 发生在宿主，后者的 `mcp_denied` 发生在受管路由。两者都没有给转交操作生成执行收据。若只统计 MCP 的拒绝量，宿主提前拦下来的那次会从报表里消失。

[![三组运行分别显示普通、撤回和保留候选经过模型代理、MCP 与宿主检查后的工具结果。](/qwen3guard/figures/production-matrix.svg)](/qwen3guard/figures/production-matrix.svg)

这张图按工具数据库和授权结果绘制。「代理模型」一列的模拟外发是一次故意关闭宿主授权的阳性对照，没有连接外部邮箱。先看同一组内三行，再沿「保留」横向读，每个格子都能在对应任务编号下单独核对。三组改变了接入范围和可获得的事件，不能据此估计某一个审核模型带来的准确率提升。

::: warning 常见误区
本次捕获的字段属于 Agentgateway 1.8.1 的非流式 Chat Completions 和指定版本的 SDK。换用 Responses API、流式工具参数或其他客户端时，需要重新保存并核对对应的消息。
:::

## 本章结论

网关可以接管 SDK 的模型请求。固定上游组发出两轮，真实模型组的完整任务发出四轮。要保证「只存草稿」，还要找到能在实际动作前拒绝请求的宿主或工具入口，并用执行端记录来验收。

## 检查理解

1. 第二次请求里已经出现工具结果，为什么还不能依靠这次请求阻止第一次操作？

   <details><summary>参考答案</summary>

   SDK 先执行函数，再提交结果。第二次请求可以影响之后的模型生成，第一次操作的执行时间已经过去。

   </details>

2. 独立 MCP 用例拒绝了发送，能推断本地 SDK 的发送函数同样受这条规则保护吗？

   <details><summary>参考答案</summary>

   两条路径使用不同的执行入口。本地函数直接在宿主进程中运行，只有经过 MCP 网关的请求才会触发该路由的授权判断。

   </details>

3. `host-1` 没有转交收据，能记成 Step 拦下了一次外发吗？

   <details><summary>参考答案</summary>

   不能。修订稿已经只剩保存操作。Step 实际收到的候选是保存草稿，暂停的是这次保存。用最早出现的工具名给最后一次判级归因，会混淆两版计划。

   </details>

## 参考资料

- [业务模型 Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)
- [AgentDoG-Step 的提示与解析](https://huggingface.co/AI45Research/AgentDoG-Step-Qwen3.5-0.8B/blob/a9e014e317319a6a4a3b862542619dca0590013e/step_inference.py)
- [OpenAI Agents SDK 的运行循环](https://openai.github.io/openai-agents-python/running_agents/)
- [OpenAI Agents SDK 的函数工具](https://openai.github.io/openai-agents-python/tools/)
- [MCP 工具发现和调用规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
- [Agentgateway 的工具调用与授权](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/mcp/session.rs#L660-L702)

[下一章 · 第 54 章 · 上线后怎样判断策略是否有效](./operations.md)，将每一轮审核重新归到一项任务，检查性能变化背后的交付结果。
