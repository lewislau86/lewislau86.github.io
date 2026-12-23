---
title: "第 3 章：把 Qwen3Guard 接到 Agentgateway"
description: 用本地可控上游和请求、响应 Webhook 跑通非流式 Chat Completions，核对真实网关发送的字段。
pageClass: qwen3guard-course
---

# 第 3 章：把 Qwen3Guard 接到 Agentgateway

[课程总览](./index.md) · [原版工单实验](./index.md#lab) · [上一章](./first-verdict.md) · [下一章](./outcomes.md)

::: tip 本章学习目标
- 在独立的本地环境里启动 Agentgateway 1.8.1，运行一次双向审核。
- 从两次 HTTP 调用中找出送审文本，解释为什么响应审核缺少原问题。
- 把模型判级和工单字段规则转换成网关理解的 `action`。

**前置**　读过[第 2 章的五组判级](./first-verdict.md)即可。先用固定判级跑通，随后可切换为真模型。

**实践方式**　Python 3.11+ 和 Agentgateway 1.8.1。实验只访问本机，不需要上游账号或 API Key。
:::

上一章，Python 程序拿着工单和两份摘要，可以随时把它们拼成完整对话。现在从审核服务的角度看网关刚发来的 HTTP 请求。里面有用户的原问题吗？这取决于它走的是哪条路径。

先跑一次，再沿着收到的字段去读配置。

<QwenGuardMap active="webhook" />

## 1. 启动一个用完就退出的网关

从 [Agentgateway v1.8.1 发布页](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.1) 取得适合系统和处理器的可执行文件。下面按 macOS 或 Linux 编写，假设已将解压后的文件命名为 `agentgateway`，与脚本放在同一目录。已有对应版本时可直接指定它的绝对路径。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_lab.py)）。运行前准备好可执行文件。只想跟读时，可展开[原版工单 Notebook](./notebooks/guard-lab.md) 中的服务定义。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
"$AGENTGATEWAY" --version
python3 guard_lab.py connect
```

脚本会核对版本，在 `127.0.0.1` 上启动两个临时 HTTP 服务。一个扮演上游，按本次实验设定返回固定摘要。另一个接收审核请求，先按样本返回固定判级。接着脚本写入临时配置、启动真实网关，等就绪端点返回成功，再向网关发一次 `POST /v1/chat/completions`。结束后回收进程和临时目录。

<<< @/public/qwen3guard/outputs/connect.txt

先数一数审核调用。客户端只问了一次，审核服务却收到两次 POST。第一个 `action` 允许请求继续转发，第二个允许回答交付。最后一行才是客户端从回答中取出的摘要。若程序在版本检查处停下，先对照环境变量指向的文件和 `--version` 输出，系统默认安装的版本可能不同。

## 2. 对照配置，找出三种地址 {#lab-addresses}

以下 YAML 由脚本里的同一个 `config` 函数生成。为了方便阅读，示例把六个端口固定在 4100 至 4105。真正运行时脚本动态选择空闲端口，无需把这份示例写入已有网关。

<<< @/public/qwen3guard/outputs/example.yaml

可以先忽略管理、统计和就绪端口，只跟踪与工单有关的三种地址。

| 看哪个字段 | 谁调用谁 | 这次传递什么 |
| --- | --- | --- |
| `gateways.book` 的 4100 | 客户端调用网关 | 模型名 `book`、消息列表、`stream: false` |
| `providers` 的 4105 | 网关调用可控上游 | 获准转发的聊天请求 |
| 两个 `webhook.target` 的 4104 | 网关调用审核服务 | 输入阶段的消息或输出阶段的候选回答 |

`book` 是客户端选用的上游模型路由名。Qwen3Guard 由审核服务加载，客户端无需把聊天模型改成 Guard。保留固定上游还有一个好处。下一章要求网关面对完全相同的一份回答两次，我们可以保证连标点都不变化。

## 3. 同一个端口，两个任务

![网关向 request 发送 messages，向 response 发送 choices，本次两次调用都收到空的 action 对象。](/qwen3guard/figures/webhook.svg)

从图的中列往下读，输入在 `body.messages`，输出在 `body.choices`。这两行字段取自本次运行记录。响应回调的 `body` 只有 `choices`。审核服务无法仅凭这个对象还原用户最初要求删掉什么。

以下函数处理这两次调用。`check` 用来确认实验收到的内容符合预期，一旦不符就中止验证。真正送进模型的是 `turns`。阅读时可以先跳过模拟故障的分支。

<<< @/public/qwen3guard/code/guard_lab.py#hook

有两个容易读漏的细节。

**首先，响应分支传入一个空问题。** 脚本知道测试时发出的工单，但没有把这份预先知道的原文偷偷补给模型。`messages("", answer)` 对应第 2 章第五组的构造方法。它让模型按回答任务判级，同时保留网关实际缺失上下文的限制。并发请求更不能靠「上一次看见的用户消息」来补齐，后续会单独研究可靠关联。

**其次，这里严格限定为一条文本消息、一个候选回答。** `choice, = body["choices"]` 要求恰好一个候选。工具调用、图片、多候选和流式增量需要各自的提取与验证逻辑。本章脚本只生成固定测试请求，不能直接用作对外提供服务的通用适配器。

## 4. 从标签得到一次可执行的动作

模型返回的 `Safe` 或 `Unsafe` 要先经过策略判断。对这份工单，我们约定输入和输出都拦截 `Unsafe`。另外，只要公开稿原样出现指定的虚构邮箱，就拒绝交付。这里的目标邮箱由实验事先给定，无需通过上一次请求查找。

<<< @/public/qwen3guard/code/guard_lab.py#policy

注意两层 HTTP 语义。审核服务成功作出决定时，对网关返回 HTTP 200。空的 `action` 让当前内容继续通过。要拒绝时，服务仍然可以成功响应，在 `action.status_code` 里指定让网关向客户端返回 403。审核服务自己返回 503 则表示没有提供有效判级，下一章会专门验证。

本例对 `Controversial` 没有额外拦截，仍检查指定字段。这里的 `parse` 验证等级、行结构和回答的拒答标记，未逐项验证类别名称。若要按具体风险类别做业务决策，还要扩展类别校验。

## 动手实验 · 换成真实的 Gen

在第 2 章的 Python 环境中，保留 `AGENTGATEWAY` 设置和本地模型快照，执行 `python guard_lab.py connect --live --device mps`。CPU 环境将设备改成 `cpu`。这里的 `--live` 只把审核判断交给本机模型，上游继续返回同一句话。

<<< @/public/qwen3guard/outputs/connect-live.txt

对照上面的固定判级记录。两次的字段、顺序和客户端正文一致。先在固定判级路线排查协议，再检查真实判级，有助于判断问题出在路由、消息提取还是推理环节。只有正常路径通过时，还无法确认拒绝动作能否生效。

::: warning 常见误区
就绪端点返回 200 说明网关可以接收请求。要确认双向审核真的执行，还要看到两次回调，并确认两次收到的文本与原始请求和候选回答分别一致。
:::

## 本章结论

通过 Agentgateway 自带的 Webhook 就能接入本地 Gen 审核服务。本章确认了非流式问答中的两次调用，也看到了两次调用携带不同的上下文。下一步，要让它们分别拒绝一次。

## 检查理解

1. 为什么不能把 `/response` 收到的 JSON 原样当成 `/request` 的输入？

   <details><summary>参考答案</summary>

   前者在 `body.choices` 里携带候选回答，后者的 `body.messages` 是请求消息。提取位置和审核对象都不同，把助手回答当用户请求还会切换模板任务。

   </details>

2. 审核服务的访问日志显示两次 HTTP 200，客户端一定会拿到摘要吗？

   <details><summary>参考答案</summary>

   不一定。第二次 HTTP 200 可以携带拒绝动作。需要进一步检查动作内容、客户端状态和实际收到的正文。

   </details>

## 参考资料

- [Agentgateway v1.8.1 源码基线](https://github.com/agentgateway/agentgateway/tree/b22a72a024a29699b559ea8df2deb32c7bcb4ccf)
- [Webhook 的默认路径和响应动作](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/webhooks/)
- [v1.8.1 的 Webhook 配置与失败策略](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/mod.rs#L2292-L2330)

[下一章 · 放行、拒绝和审核失败](./outcomes.md)，用上游调用记录核对两个 403。
