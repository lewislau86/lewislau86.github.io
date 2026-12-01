---
title: "第 37 章：Agent 间协议：A2A 与 ACP"
description: "用 ADK-Rust 3.0 让 Agent 跨进程协作：adk-server 用 A2A 发布一个 Agent，另一个进程用 RemoteA2aAgent 调用它；adk-acp 用 ACP 把 Agent 接进编辑器，权限请求交回客户端。看清名片公开了什么、上下文和预算怎样跨不过边界、远端的失败为什么变成了普通文字。"
pageClass: learn-agent-rust-course
prev:
  text: 第 36 章 · Computer Use：受控桌面操作
  link: /learn-agent-rust/computer-use
next:
  text: 第 38 章 · 常驻 Agent：Kernel、唤醒与引导
  link: /learn-agent-rust/resident-agents
---

# 第 37 章：Agent 间协议：A2A 与 ACP

[课程总览](./index.md) · [上一章](./computer-use.md) · [学习路径](./learning-path.md#x04) · [下一章](./resident-agents.md)

::: tip 本章学习目标
- 分清两种协议的位置：A2A 让一个 Agent 调用另一个服务里的 Agent，ACP 让编辑器这样的界面驱动一个 Agent。
- 看清本章的调用方式下什么能过边界、什么过不去：只有请求文字过去，历史、预算、身份都留在本进程；能过去的东西由调用方的模型决定。
- 认识框架的默认防线（服务端只认本机主机名、客户端要求名片的端点同源、ACP 客户端默认拒绝权限请求），以及它们管不到的地方：远端的失败在调用方眼里成了一段普通文字。

**前置：** [第 9 章：子 Agent](./subagents.md)（`AgentTool`）、[第 3 章：工具权限与审批](./permissions.md)、[第 32 章：MCP 外部工具](./mcp-tools.md)。

**实践方式：** 下载<a href="/learn-agent-rust/agent-protocols.zip" download>完整 agent-protocols.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥或网络，只用回环地址与子进程。
:::

::: info 第十一部分 · ADK-Rust 3.0 新增章节
本章没有旧版场景。A2A 部分用的 adk-server 是 Stable 层级；ACP 部分用的 adk-acp 是 **Beta**，跟随上游的 ACP 规范变化（D-6）。
:::

第 9 章的子 Agent 和父 Agent 在同一个进程里，共用一份运行配置。现在审查者由另一个团队维护，部署成一个独立的服务；它可能用别的语言写、跑在别的机器上。协调者要通过网络找到它、把请求交过去、拿回回答。另一头，开发者想在自己的编辑器里用我们的 Agent，让编辑器对 Agent 要做的事点头或拒绝。

跨进程以后，审查者能看到协调者的对话历史吗？协调者的预算还管得住它吗？谁都能来读它的名片、调用它吗？它失败了，协调者知道吗？编辑器拒绝了一次写入，Agent 会怎样？

本章两种协议都试一遍。

<LearnAgentRustMap active="agent-protocols" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#agent-protocols)下载；解压后进入 `chapters/agent-protocols/`，或在代码库根目录运行 `python3 run.py run X04`。

<!-- experiment-library:end -->

::: info 本章实验状态
adk-server 的 A2A 服务端（Agent Card 与 JSON-RPC，A2A 0.3）、`RemoteA2aAgent` 与 `A2aClient`、adk-acp 的 `AcpServer` 与 `AcpAgentTool`（官方 ACP SDK，协议 v1）都是真实实现；A2A 的服务端是本程序另起的一个真实进程，监听 127.0.0.1 的随机端口，ACP 的服务端是本程序在 stdio 上起的子进程。两边的模型都是按规则回复的替身。A2A v1（`a2a-v1` feature）、流式传输、认证桥、推送通知与 ACP 的会话加载 / 分叉都没有演示。
:::

## 1. 先运行：十一个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd agent-protocols
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。每个 A2A 场景另起一个服务进程，每个 ACP 场景另起一个 Agent 进程，全部跑完几秒钟。

<<< @/public/learn-agent-rust/outputs/x04-summary.txt

`stop` 是协调者这一轮怎样结束；`remote_model_calls` 是远端审查者的模型被调了几次（远端进程写在实验目录的日志里）。其他字段在各节解释。

## 2. A2A：把 Agent 发布成服务

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#a2a-server

`create_app_with_a2a` 在 adk-server 的 HTTP 应用上挂两样东西：公开的 Agent Card（`/.well-known/agent-card.json`）和 JSON-RPC 端点（`/a2a`，`message/send`、`tasks/get`、`tasks/cancel`）。每次请求，服务端用自己的 `Runner` 和会话服务跑一遍审查者。

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#start-server

主控另起本程序当服务器，读它报出的端口。

### 名片公开了什么

<<< @/public/learn-agent-rust/outputs/x04-card.txt

`card` 用 `A2aClient::resolve_agent_card` 读名片：名字、端点、是否支持流式，还有“技能”。adk-server 按 Agent 的配置自动生成技能：Agent 自己的描述**加上它的指令**（改写成第一人称，全局指令也在内），以及每个工具的名字和描述；有子 Agent 的话，子 Agent 的技能也列在里面。名片是公开的，不需要认证，任何能访问这个地址的人都能读到。系统指令和工具清单里有不想公开的东西，就不要直接发布这个 Agent，或者自己写名片。

### 调用远端的 Agent

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#remote

<<< @/public/learn-agent-rust/outputs/x04-delegate.txt

`RemoteA2aAgent` 是一个普通的 `Agent`：运行时先读名片、确认端点，再把消息发过去，把远端任务的结果转成事件。这里把它包成 `AgentTool`（第 9 章），协调者的模型像调用工具一样调用它。远端的模型被调了 3 次（查启动命令、查许可证、回答），协调者只看到最后的回答。

## 3. 什么能过边界

### 上下文

<<< @/public/learn-agent-rust/outputs/x04-context-private.txt

用户先告诉协调者一个部署密钥，再请它找人核对项目。远端回答说它只收到 1 条用户消息，没有见到密钥：本章用的 A2A 0.3 版 `RemoteA2aAgent` 只把本轮的用户内容（这里就是 `AgentTool` 的 `request` 参数）里的第一段文字发出去，消息里也不带上下文 ID，服务端每次新建一个会话，所以协调者的对话历史留在本进程。这是这一种调用方式的结果，不是跨进程的必然：`a2a-v1` 版的 `RemoteA2aV1Agent` 会把上次回复以来的会话历史一起发过去；`AgentTool` 改成复制父会话的快照，也会把历史带进请求。

<<< @/public/learn-agent-rust/outputs/x04-context-leak.txt

`context-leak` 只改一处：协调者的模型把密钥写进了请求。远端就看到了。能过边界的是请求文字，而请求文字由调用方的模型决定；框架隔开了历史，挡不住模型自己把东西写进去。发给外部 Agent 的内容，和发给任何外部服务一样，要按“会被对方看到和保存”来对待。

### 预算

<<< @/public/learn-agent-rust/outputs/x04-budget-boundary.txt

协调者这一轮的预算只有 2 次模型调用，它恰好用完；远端为这次请求调了 3 次模型，不算在协调者的预算里。第 33 章的审查者和父 Agent 共用一份 `RunBudget`，因为它们在同一个进程、同一份运行配置里；跨了进程，预算就是对方的事了。要限制对方花多少，只能靠对方自己的配置、双方的约定（比如按调用收费、对方的限流），或者在调用方这边限制调用次数和超时。

身份也一样：没有配认证桥时，A2A 路由用请求里的上下文 ID 当会话 ID，用户记成 `A2A_USER_<上下文 ID>`，调用方在本进程里的用户身份不会带过去。要让远端按调用者授权，得在服务端配 `RequestContextExtractor`，在客户端配 `credential_broker` 发令牌（本章没有演示）。

## 4. 失败变成了文字

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#failures

<<< @/public/learn-agent-rust/outputs/x04-remote-failure.txt

`remote-failure` 让远端的模型出错。服务端正确地把任务标成了失败（`Failed`），带上错误信息；可 0.3 版的 `RemoteA2aAgent` 不看任务状态，只要是最终状态带着消息，就把消息当成模型的回答文字交出去。于是协调者拿到的工具结果状态是 `ok`，内容是一段文字 `model.internal: reviewer's model is unavailable`。顺带一提，这段错误原文没有经过服务端的错误脱敏，内部错误信息就这样传给了调用方。

<<< @/public/learn-agent-rust/outputs/x04-server-down.txt

`server-down` 连一个没有服务的端口，结果更隐蔽：工具结果仍是 `ok`，内容是 `No response from agent`。直接把远端 Agent 当根 Agent 跑一次（`[direct]` 那一行），才看到真正的错误：读名片时连接失败。`RemoteA2aAgent` 把传输错误当成一个正常交出的事件（只有错误信息、没有内容），而不是返回错误，所以 `AgentTool` 自己的失败处理（返回错误对象或向上传播）根本不会触发；它只收集内容，找不到就回答“没有回答”。

这对调用方的影响是：远端挂了、远端拒绝了、远端回答了，在协调者的模型看来可能都是“工具调用成功，得到一段文字”。要区分，得在调用方自己检查：要么不经 `AgentTool`、直接处理远端 Agent 的错误事件，要么约定回答的格式，格式不对就当失败。

## 5. 协议层的默认防线

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#security

<<< @/public/learn-agent-rust/outputs/x04-host-refused.txt

adk-server 默认只回答 `Host` 是 `localhost`、`*.localhost` 或任意 IP 地址的请求（发布 A2A 时给的基础地址的主机名也自动算在内），别的主机名一律 `403`；除了名片可以被任何来源读取，也不允许跨源的浏览器请求。这是为了防 DNS 重绑定：恶意网页把自己的域名解析到 127.0.0.1，借用户的浏览器访问本机的服务，请求里的 `Host` 还是那个恶意域名。它不是访问控制：用 IP 地址直接连上来的人照样能调用。没有配认证时，`/a2a` 对任何连得到这个端口的人开放，知道某个上下文 ID 的人还能进到那个会话里；对外提供服务要配认证，并用 `with_allowed_hosts` 列出自己的域名。

<<< @/public/learn-agent-rust/outputs/x04-card-endpoint-refused.txt

`card-endpoint-refused` 的服务器在名片里把端点写成了另一个地址（`127.0.0.1:9`）。客户端拒绝把消息发到名片指向的别处：端点必须和名片的来源同源（`localhost`、`127.0.0.1`、`::1` 算同一台主机），除非显式用 `allow_endpoint_origin` 放行，而放行的非回环地址必须是 https。这项检查在 `RemoteA2aAgent` 和 `A2aClient::resolve_agent_card` 里；直接用 `A2aClient::new(card)` 构造的客户端不做。否则，谁能改名片，谁就能把请求（以及请求里的凭据）引到自己那里。远端的模型一次都没被调用。和上一节一样，这个拒绝在 `AgentTool` 的结果里也只剩 `No response from agent`。

## 6. ACP：让编辑器驱动 Agent

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#acp-server

ACP（Agent Client Protocol）是编辑器一类的界面和编码 Agent 之间的协议：界面管用户体验，提供文件、终端、权限；Agent 管推理和动手。消息走 stdio 上的 JSON-RPC。`AcpServer` 把一个 ADK-Rust Agent 发布成 ACP Agent；Agent 里要确认的工具调用（这里 `write_note` 用 `require_tool_confirmation` 声明），会被变成发给客户端的 `session/request_permission`，客户端的回答决定这次调用继续还是被拒。

<<< @/public/learn-agent-rust/code/agent-protocols/src/main.rs#acp

协调者这边用 `AcpAgentTool`：每次调用起一个 Agent 进程，协商协议版本，建会话，发一次提示，把 Agent 的文字当作工具结果返回。

<<< @/public/learn-agent-rust/outputs/x04-acp-allow.txt

- `acp-deny-default`：权限策略默认是 `DenyAll`，写笔记的请求被拒，文件没有改，Agent 回答“被确认策略拒绝”。
- `acp-allow`：自定义策略看到请求（标题 `Run tool 'write_note'`），只放行写笔记这一种，文件里多了一行。

这套机制靠 Agent 一方配合：`write_note` 是在 Agent 进程里直接写文件的，只有声明了要确认的工具才会发出权限请求，拒绝能生效也是因为 `AcpServer` 遵守了客户端的回答。请求的内容同样来自 Agent 一方：adk-acp 把标题固定拼成 `Run tool '<名字>'`，种类按工具名里的关键字猜，原始参数是模型给的；客户端按它们做决定，就是信任了对方的描述。“默认拒绝”是 `AcpAgentTool` 这个客户端库的默认值，ACP 协议本身没有规定。和第 32 章的 MCP 注解一样，对方自报的属性只能参考：客户端最好按自己知道的东西（比如只允许写工作区里的文件）来判断，而不是只看标题。

![左边是 A2A：服务进程在回环地址上发布 Agent Card 与 JSON-RPC 端点，名片公开了指令和工具清单；协调者用 RemoteA2aAgent 读名片、检查端点同源，再把请求文字发过去；能过边界的只有请求文字，历史、预算与身份留在本进程，远端的失败到了协调者那里变成状态为成功的一段文字。右边是 ACP：编辑器一方起 Agent 进程，Agent 要确认的工具调用变成发给客户端的权限请求，默认拒绝，自定义策略按请求的标题放行；请求的描述由 Agent 一方填写。](/learn-agent-rust/figures/x04-protocol-boundaries.svg)

左边是 A2A 的调用与边界，右边是 ACP 的权限往返；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- x04-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `card` | `card=reviewer endpoint=http://127.0.0.1:$PORT/a2a skills=3` |
| `delegate` | `stop=answered answered=true remote_model_calls=3` |
| `context-private` | `stop=answered remote_saw_secret=false remote_user_messages=1` |
| `context-leak` | `stop=answered remote_saw_secret=true remote_user_messages=1` |
| `budget-boundary` | `stop=answered caller_budget=2 caller_model_calls=2 remote_model_calls=3` |
| `remote-failure` | `stop=answered tool_status=ok tool_result=error_text` |
| `server-down` | `stop=answered direct_error=yes tool_result=no_response` |
| `host-refused` | `loopback=200 other_host=403` |
| `card-endpoint-refused` | `stop=answered remote_model_calls=0 refused=true tool_result=no_response` |
| `acp-deny-default` | `stop=answered tool_status=ok tool_result=text notes_lines=0` |
| `acp-allow` | `stop=answered tool_status=ok tool_result=text notes_lines=1` |

<!-- x04-results:end -->

### 本章验证了什么、没验证什么 {#scope}

| 验证了 | 没有验证 |
| --- | --- |
| A2A 0.3：名片的内容、`message/send` 往返、只有请求文字过边界、预算不跨进程。 | A2A v1（`a2a-v1`）、流式、任务查询与取消、推送通知。 |
| 远端模型出错、服务不在、名片端点不同源时，调用方各看到什么。 | 认证桥与凭据代理（`RequestContextExtractor`、`credential_broker`）。 |
| 默认只认本机主机名。 | 对外部署时的主机名白名单、CORS、限流。 |
| ACP v1：权限请求默认拒绝、自定义策略放行一种。 | ACP 的会话加载、分叉、模式切换、MCP over ACP；真实编辑器。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 11 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-frontier-adk.py --lesson X04
python3 scripts/generate-learn-agent-rust-figures.py --lesson X04
python3 scripts/verify-agent-frontier-adk.py --lesson X04 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| A2A 服务端：自动生成名片、JSON-RPC 端点、每次请求用自己的 Runner 运行。 | 名片里公开什么（指令与工具清单默认都在）；对外的主机名与认证。 |
| `RemoteA2aAgent`：读名片、检查端点同源、发消息、转换结果。 | 发出去的请求里写什么；远端失败的识别（经 `AgentTool` 时只剩文字）。 |
| 只认本机主机名、不允许跨源；名片的端点必须同源。 | 调用远端的次数、超时与花费；对方的预算由对方管。 |
| ACP：协议协商、会话、把工具确认变成权限请求；客户端默认拒绝。 | 按自己知道的事实判断权限请求，而不是只看对方填的标题。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的 A2A 与 ACP，在 ADK-Rust 里分布在这几处（adk-acp 为 Beta）：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 远端 Agent | [`adk-server/src/a2a/remote_agent.rs` · `RemoteA2aAgent`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/a2a/remote_agent.rs#L47-L49) | 读名片、核对端点、只发本轮用户内容的第一段文字；错误写成只有错误信息的事件 |
| 名片的端点检查 | [`adk-server/src/a2a/client.rs` · `check_card_endpoint`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/a2a/client.rs#L74-L121) | 端点必须和名片同源，除非显式放行 |
| 名片的技能 | [`adk-server/src/a2a/agent_card.rs` · `build_agent_skills`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/a2a/agent_card.rs#L18-L33) | LLM Agent 的描述加指令，以及每个工具的名字和描述 |
| 没有认证时的会话 | [`adk-server/src/a2a/metadata.rs` · `to_invocation_meta`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/a2a/metadata.rs#L28-L43) | 会话 ID 取请求的上下文 ID，用户记成 `A2A_USER_<上下文 ID>` |
| ACP 工具 | [`adk-acp/src/tool.rs` · `AcpAgentTool`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-acp/src/tool.rs#L59-L65) | 每次调用起一个 ACP Agent 进程，发一次提示，把回答当工具结果；权限策略默认 `DenyAll` |
| 权限策略 | [`adk-acp/src/permissions.rs` · `PermissionPolicy`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-acp/src/permissions.rs#L109-L121) | AutoApprove、DenyAll（默认）、自定义同步与异步策略 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为 Agent Card 只是个名字。** 它默认公开了指令和每个工具的名字与描述，任何人都能读。
- **以为远端看得到对话历史，或者一定看不到。** 过去的只有请求文字；调用方的模型写进去什么，对方就看到什么。
- **以为父 Agent 的预算管得住远端。** 预算不跨进程；远端为一次请求花了多少，调用方不知道。
- **以为工具调用成功就是远端成功了。** 远端出错、服务不在、名片被拒，经 `AgentTool` 都成了一段状态为成功的文字。
- **以为主机名检查能挡住外人。** 它只防 DNS 重绑定；用 IP 直接连上来的人照样能调用，要靠认证。
- **以为 ACP 的权限请求标题可信。** 标题由 Agent 一方写；客户端要按自己掌握的事实做决定。
:::

<!-- transfer-thinking:start -->

## 迁移思考：跨进程以后，边界上只剩消息

把一个子 Agent 拆成独立服务以后，原来靠共享运行配置得到的保证还剩哪些？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

几乎都不剩，除非写进协议。本章里预算不跨进程（远端 3 次模型调用不算在协调者的 2 次里），历史也没有过去（这一种调用方式下远端只看到请求文字），身份不会自动带过去；连失败都过不来，远端出错和服务不在到了调用方都成了一段普通文字。能依靠的只有消息本身和双方约定的东西：请求里放什么，回答是什么格式、失败怎样表示，名片和端点怎样核对，令牌发给谁。

把任何同进程的模块拆成服务时都一样：先列出原来隐含共享的东西（事务、预算、身份、错误类型），逐项决定是写进协议，还是在调用方重新检查。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

A2A 让一个 Agent 调用另一个服务里的 Agent：adk-server 发布名片与 JSON-RPC 端点，`RemoteA2aAgent` 读名片、核对端点、发出请求。跨进程以后，边界上只剩消息：在本章的调用方式下，历史、预算、身份都留在本进程，过去的只有调用方模型写进请求的文字；名片默认公开了指令和工具清单；远端的失败经 `AgentTool` 成了状态为成功的文字，调用方要自己识别。框架的默认防线是服务端只认本机主机名（防 DNS 重绑定，不是访问控制）、客户端要求端点同源。ACP 让编辑器驱动 Agent，Agent 的工具确认变成发给客户端的权限请求，`AcpAgentTool` 默认拒绝；客户端按请求放行时，要记得请求的描述是对方写的。

## 检查理解

1. `card` 里的技能描述为什么包含了审查者的指令？这有什么风险？

   <details><summary>参考答案</summary>

   adk-server 按 Agent 的配置自动生成名片的技能：LLM Agent 的描述加上它的指令，以及每个工具的名字和描述。名片是公开的，不需要认证，系统指令和工具清单就被任何能访问这个地址的人读到了。有不想公开的内容，就不要直接发布这个 Agent，或者自己写名片。

   </details>

2. `context-private` 和 `context-leak` 都有密钥在协调者的历史里，为什么一个远端没看到、一个看到了？

   <details><summary>参考答案</summary>

   `RemoteA2aAgent` 只发本轮用户内容（`AgentTool` 的请求参数）里的文字，不发历史。`context-private` 的请求里没有密钥；`context-leak` 的协调者模型把密钥写进了请求，于是过了边界。框架隔开了历史，挡不住模型自己写进去的东西。

   </details>

3. `budget-boundary` 里协调者的预算只有 2 次模型调用，远端用了 3 次，为什么没有被拦？

   <details><summary>参考答案</summary>

   预算计数器在协调者的运行配置里，只在本进程起作用。远端在自己的进程里用自己的 Runner 运行，它的模型调用协调者看不到，也不计数。要限制对方，只能靠对方的配置或双方的约定。

   </details>

4. `server-down` 的工具结果状态为什么是 `ok`？怎样才能知道真正发生了什么？

   <details><summary>参考答案</summary>

   `RemoteA2aAgent` 把连接失败当成一个正常交出的事件（只有错误信息、没有内容），而不是返回错误，`AgentTool` 的失败处理因此不会触发；它只收集内容，找不到就回答 `No response from agent`，调用本身算成功。直接处理远端 Agent 的事件（检查错误信息），或者约定回答格式、格式不对就当失败，才能分清。

   </details>

5. `acp-deny-default` 里协调者没有配置任何权限策略，为什么写笔记被拒了？

   <details><summary>参考答案</summary>

   `AcpAgentTool` 的权限策略默认是 `DenyAll`：Agent 发来的每个权限请求都被拒绝。要放行，得显式配置 `AutoApprove`（只适合可信的开发环境）或自定义策略。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-server 的 `a2a/` 目录（`remote_agent.rs`、`client.rs`、`agent_card.rs`）与安全配置；adk-acp 的 `tool.rs`、`permissions.rs` 与 `server/`。
- [A2A 协议](https://a2a-protocol.org/)：Agent Card、任务与 JSON-RPC 绑定。
- [Agent Client Protocol](https://agentclientprotocol.com/)：会话、提示、权限请求。
- [第 9 章：子 Agent](./subagents.md)：同进程的 `AgentTool` 与共用的运行配置。

下一章：[第 38 章：常驻 Agent：Kernel、唤醒与引导](./resident-agents.md)。
