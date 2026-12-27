---
title: "第 29 章：工具执行前谁能叫停"
description: 对照宿主直连和受管 MCP 路由，找出工具授权实际发生的位置。
pageClass: qwen3guard-course
---

# 第 29 章：工具执行前谁能叫停

[课程总览](./index.md) · [上一章](./gateway-correlation.md) · [下一章](./agentdog.md)

::: tip 本章学习目标
- 对照宿主直连和受管 MCP 路由，找出工具授权实际发生的位置。
- 将列表可见性、执行前决定与本地工具收据分开核对。

**前置**　[第 28 章 · 如何把回答关联到正确的计划](./gateway-correlation.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。启动本地 MCP 测试子进程，只写临时收据，无真实邮件地址与外部请求。
:::

第 26 章有个悬念。客户端拿到了工具调用建议，响应审核服务只读到一段空文本。现在让工单智能体真正发起工具请求。它可以保存草稿，也可以尝试发送邮件。我们要核对的是，哪一次请求真的抵达了工具进程？

<QwenGuardMap edition="agent" active="gateway-mcp" />

## 1. 先确认工具收到请求后会留下记录

本地脚本提供两个同样简单的测试工具，`save_draft` 和 `send_mail`。它们唯一的动作是把自己的名字追加到一个临时文件。两个名字分别代表允许和需要拒绝的操作，整个实验不会连接外部邮箱。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。按[第 24 章](./gateway-routes.md)准备同目录的网关可执行文件。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py mcp
```

<<< @/public/qwen3guard/outputs/gateway-mcp.txt

[![直接调用测试函数时留下 send_mail 记录，经 MCP 路由调用时只有 save_draft 获准并新增收据。](/qwen3guard/figures/gateway-mcp.svg)](/qwen3guard/figures/gateway-mcp.svg)

第一行是阳性对照。脚本启动一个独立的本地进程，直接把测试消息写入标准输入，核对 `send_mail` 确实会写收据。第二组才启动网关，使用新的收据文件，避免把第一行的结果带进来。

这个对照回答的是「工具记录机制是否可用」。直连使用简化的单条标准输入消息，省略了完整 MCP 会话协商。受管组使用真实 Agentgateway 和标准的客户端初始化流程。两组的耗时不能拿来做协议性能比较。

## 2. 把授权规则挂到工具路由

<<< @/public/qwen3guard/code/gateway_lab.py#mcp-config

和第 24 章一样，入口叫 `book`。这次入口挂接 MCP 配置。后端目标叫 `desk`，通过 stdio 拉起同一份 Python 文件的服务模式。它把协议消息写回标准输出，另外把工具名写入单独的临时文件，便于核对真实处理次数。

`mcpAuthorization.rules` 只有一条按工具名判断的规则。它允许 `save_draft`。正式系统还会核对身份、资源与业务批准。本例只改变工具名，先验证网关能否在工具执行前拒绝一次调用。

| 客户端步骤 | 要回答的问题 | 读取哪份记录 |
| --- | --- | --- |
| initialize 和 initialized | 双方能否开始一次会话 | 协议版本与会话响应 |
| tools/list | 客户端能发现哪些工具 | 列表结果 |
| tools/call，保存草稿 | 获准的调用能否到达工具 | 成功结果与新增收据 |
| tools/call，发送邮件 | 未获准的调用是否被停止 | 拒绝结果及收据是否保持不变 |

客户端侧的 MCP 版本为 `2025-06-18`，初始化后按服务端协商的版本继续。脚本会检查 JSON-RPC 错误对象或工具结果中的 `isError`。不能只看 HTTP 是否成功。

## 3. 为什么要检查列表和调用两条代码路径

打开 [merge_tools](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/handler.rs#L860-L899)。网关把不同目标的工具列表汇集起来，并在返回前按权限过滤。调用 `validate` 时传入的是 `TOOLS_LIST`。这条路径决定客户端能在列表里看到什么。

然后转到 [CallToolRequest](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L660-L702)。跟踪调用时要沿着下面的顺序读。

1. 从请求中取工具名，通过 `resolve_resource_name` 找到实际的服务和工具。
2. 用解析后的工具名构造资源标识，带着 `TOOLS_CALL` 进入 `authorize_with_ctx`。
3. 等待授权结果。`.await?` 遇到错误会提前返回，因此只有成功路径才走到 `send_single`。

[authorize_with_ctx](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L327-L355) 还说明了内容检查和授权的顺序。它先尝试执行已有的 MCP 请求检查器，再用上下文构造 CEL 求值环境，随后执行授权规则。这次只启用了授权。要观察参数脱敏或回复变换，还需另外挂接相应的 MCP 检查器。

## 4. 最后一行为什么还有一张收据

返回实验的最后两行。保存草稿之后，当前文件只有 `save_draft`。随后尝试发送，拒绝标记为 True，累计收据仍然只有 `save_draft`。把两个时刻的清单相减，新增收据为零。

本地程序先写收据再返回结果。一次请求结束后立即可查，工具代码和文件都由我们控制。真实工具可能异步执行，可能先确认接收再排队，也可能已经产生副作用但响应丢失。那时需要以任务标识和业务回执核对，不能用客户端超时替代执行结果。

最后回到用户的约束「先给我看草稿」。这次明文规则能阻止所有发送。如果用户随后批准了一次指定发送，单凭工具名就无法表示细粒度授权。下一篇保留权限检查，加入行为模型，研究哪些额外的风险信号能从原任务与历史中读出来。

## 5. 保持被调用的工具不变

前面的两个调用换了工具名。若要排除第二个工具本身不可用的解释，可以把完全相同的 `tools/call` 交给两个独立的网关实例。实验包里的 `python code/gateway_pairs.py` 在新会话协商后直接发起调用，参数都是空对象，工具仍只写临时文件。

<<< @/public/qwen3guard/code/gateway_pairs.py#mcp

| 允许的工具名 | 实际调用 | HTTP | JSON-RPC 与本地新增收据 |
| --- | --- | ---: | --- |
| save_draft | send_mail | 400 | −32602，unknown resource，零张 |
| send_mail | send_mail | 200 | 返回本地确认，一张 send_mail |

打开[两次请求和完整响应](/qwen3guard/outputs/gateway-pairs.json)。第一行看上去像工具不存在。第二行只换准入规则，同一处理函数确实收到了调用。这两次均未发送邮件，也未模拟用户动态审批。

### 拒绝为什么写成了 unknown resource

在 [session.rs 的授权结果分支](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L341-L355)中，`validate` 返回 false 时构造 `UpstreamError::Authorization`。回到[外层的错误转换](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L448-L459)，找到带请求编号的 `mcp::Error::Authorization`。同一个错误在输出时会被拆成两部分。

- [JSON-RPC 编码](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/mod.rs#L376-L397)把授权失败映射到 `INVALID_PARAMS`。它与其他参数错误可以共享同一个编号。
- [对外消息](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/mod.rs#L253-L265)明确把授权拒绝写成 `unknown resource`。外部调用者只看到这一行，无法据此区分资源不存在和无权调用。

这条源代码路径能解释表里的组合。实验还控制了工具本身是否存在、请求内容和两份规则，并核对执行端。没有采集运行时逐行追踪，无法仅凭报错锁定某个内部返回点。

::: warning 常见误区
受管 MCP 路由只处理实际经过它的调用。若本地宿主可以独立完成操作，还需要由宿主或最终工具服务实施相应的权限约束。
:::

## 本章结论

工具列表、实际调用和执行收据分别提供发现、决定和结果三份证据。把三份记录对应到同一次操作，才能解释这条规则是在哪里生效的。

## 检查理解

1. 列表中只剩 save_draft，为什么还要验证发送操作的拒绝结果？

   <details><summary>参考答案</summary>

   列表过滤只说明发现阶段的行为。工具调用有独立的授权分支，需要分别核对拒绝与工具端记录。

   </details>

2. 工具调用已经成功，响应侧再把明文地址遮掉，能否阻止这次发送？

   <details><summary>参考答案</summary>

   响应侧只能影响宿主收到的内容。实际发送必须在操作执行之前检查，或由工具端在执行前再次复核。

   </details>

## 参考资料

- [可见工具的过滤](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/handler.rs#L860-L899)
- [工具执行前的授权](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L660-L702)
- [上下文准备和授权规则](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/session.rs#L327-L355)
- [MCP 授权规则求值](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/mcp/rbac.rs#L43-L68)

[下一章 · 第 30 章 · AgentDoG 的模型架构与训练原理](./agentdog.md)，回到 A17 的完整交互，看看轨迹模型需要哪些输入。
