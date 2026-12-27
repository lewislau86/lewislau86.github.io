---
title: "第 24 章：一条路由怎样生效"
description: 沿着一条模型路由，从本地配置追到 Rust 中选择后端的分支。
pageClass: qwen3guard-course
---

# 第 24 章：一条路由怎样生效

[课程总览](./index.md) · [上一章](./stream-delivery.md) · [下一章](./gateway-request.md)

::: tip 本章学习目标
- 沿着一条模型路由，从本地配置追到 Rust 中选择后端的分支。
- 通过审核回调和上游计数，区分模型名没有匹配与内容被拒绝。

**前置**　[第 23 章 · 发现风险时已经交付了多少](./stream-delivery.md)。

**实践方式**　Python 3.11+、Agentgateway 1.8.1。只用标准库和本机临时服务，固定上游与判级，无需模型账号。
:::

上篇研究了审核器什么时候能看到回答。现在有一条工单，审核器从头到尾都没有收到消息。客服发出的是正常的「整理」，程序却显示 404。

在打开模型日志之前，试着只改请求中的一个字段。地址仍是 `/v1/chat/completions`，消息仍是「整理」，把模型名从 `absent` 改回 `draft`。你预计哪些服务会第一次收到请求？

<QwenGuardMap edition="agent" active="gateway-routes" />

## 1. 同一条 HTTP 路径，两次不同的结果

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gateway_lab.py" download>gateway_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gateway_lab.py)）。先从 [v1.8.1 发布页](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.1) 取得对应平台的可执行文件，把它命名为 `agentgateway`，与脚本放在同一目录。以下命令按 macOS 或 Linux 编写。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
python3 gateway_lab.py routes
```

<<< @/public/qwen3guard/outputs/gateway-routes.txt

[![draft 命中模型路由并触发两个回调，absent 返回 404 且没有抵达上游。](/qwen3guard/figures/gateway-routes.svg)](/qwen3guard/figures/gateway-routes.svg)

第一行的两个回调分别带有 `messages` 和 `choices`。第二行既没有请求审核，也没有回答审核。上游计数取自接收模型请求的服务。脚本每发一次请求，就计算计数器相对于发送前的增量。这样，前一次成功不会混到下一次失败里。

第五篇固定使用 [Agentgateway v1.8.1](https://github.com/agentgateway/agentgateway/tree/v1.8.1)，本次二进制报告的提交为 `b22a72a024a29699b559ea8df2deb32c7bcb4ccf`。脚本用本机环回地址和动态端口建立真实代理。模型上游与审核服务共用测试服务器，通过不同路径区分。实验跑完就关闭进程、清理临时配置。

### 对照本篇的 Rust 源码

本篇引用固定提交 [b22a72a](https://github.com/agentgateway/agentgateway/tree/b22a72a024a29699b559ea8df2deb32c7bcb4ccf)。下载[源码定位表](/qwen3guard/outputs/gateway-source-map.json)，按章节主题名搜索。每个条目给出文件、起止行和所引代码的摘要。要与另一份源码逐段比对，先确认版本，再查行号范围。版本一致只能说明引用对应这份实现，具体请求走了哪条路径还要对照实测。

## 2. 先认清三个名字

翻到脚本中的 `llm_config`。这里构造的是配置的 LLM 部分。启动函数把它装进包含入口与管理地址的对象，以 JSON 形式写入临时 YAML 文件。选择这种形式是为了让标准库就能生成配置。

<<< @/public/qwen3guard/code/gateway_lab.py#routes

| 名字 | 出现在哪里 | 由谁使用 |
| --- | --- | --- |
| `book` | 入口名和 `llm.gateways` | 配置加载时，将这批路由挂到指定入口 |
| `draft` | `models[].name` 与客户端请求体 | 运行时，据此寻找模型路由 |
| `local` | 模型的 `provider.reference` 与提供方的 `name` | 配置加载时，找到后端格式和服务地址 |

把这三个名字写到纸上。假如改了 `local` 的定义却忘记改引用，配置转换就会报找不到提供方。假如只在客户端写了 `absent`，配置仍然有效，只有这次请求匹配不到模型。本章跑的是后一种。

## 3. Rust 怎样把引用变成可用路由

打开 [types/local.rs 的配置入口](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/types/local.rs#L79-L117)。`NormalizedLocalConfig::from` 先展开环境变量，然后由 `from_expanded` 把文本解析成 `LocalConfig`，再交给 `convert`。这里的 `?` 会把解析错误交回调用者。

接下来读 [convert_attached_llm](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/types/local.rs#L4219-L4245)。先解析入口引用，再生成路由、策略和后端。留意这三个集合各自流向哪里。路由按监听器分组，策略与后端分别追加到各自的集合。运行时就能根据这次命中的路由找对应的策略。

在 [convert_llm_config 的提供方解析段](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/types/local.rs#L4949-L4986)，Rust 先按名称建立映射。遇到 `Reference`，用名字取出提供方，应用默认值，再处理 `baseUrl`。这里可以找到刚才那个「引用写错」的具体错误分支。

## 4. 运行时怎样区分找不到和没权限

模型请求到来后，路由器先识别服务端点，再选择具体模型。[resolve_concrete_model](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/model_router.rs#L797-L845) 的返回结果值得单独读。它将「有匹配且获准」「有匹配但未获准」「没有匹配」分开。调用者可以返回不同的错误，也可以取出后端与模型策略。

本次没有配置基于身份的模型授权。我们实际看到了命中与未命中两条路径。权限不足对应的分支来自源码。下次再遇到 404，可以先核对端点、入口和模型名，再确认回调有没有发生。

## 5. 启动临时网关复查工单路由 {#ticket-start}

从 [Agentgateway v1.8.1 发布页](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.1) 取得适合系统和处理器的可执行文件。下面按 macOS 或 Linux 编写，假设已将解压后的文件命名为 `agentgateway`，与脚本放在同一目录。已有对应版本时可直接指定它的绝对路径。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_lab.py)）。运行前准备好可执行文件。只想跟读时，可展开[工单 Notebook](./notebooks/guard-lab.md) 中的服务定义。
:::

```sh
export AGENTGATEWAY="$PWD/agentgateway"
"$AGENTGATEWAY" --version
python3 guard_lab.py connect
```

脚本会核对版本，在 `127.0.0.1` 上启动两个临时 HTTP 服务。一个扮演上游，按本次实验设定返回固定摘要。另一个接收审核请求，先按样本返回固定判级。接着脚本写入临时配置、启动真实网关，等就绪端点返回成功，再向网关发一次 `POST /v1/chat/completions`。结束后回收进程和临时目录。

<<< @/public/qwen3guard/outputs/connect.txt

先数一数审核调用。客户端只问了一次，审核服务却收到两次 POST。第一个 `action` 允许请求继续转发，第二个允许回答交付。最后一行才是客户端从回答中取出的摘要。若程序在版本检查处停下，先对照环境变量指向的文件和 `--version` 输出，系统默认安装的版本可能不同。

### 对照配置，找出三种地址 {#lab-addresses}

以下 YAML 由脚本里的同一个 `config` 函数生成。为了方便阅读，示例把六个端口固定在 4100 至 4105。真正运行时脚本动态选择空闲端口，无需把这份示例写入已有网关。

<<< @/public/qwen3guard/outputs/example.yaml

可以先忽略管理、统计和就绪端口，只跟踪与工单有关的三种地址。

| 看哪个字段 | 谁调用谁 | 这次传递什么 |
| --- | --- | --- |
| `gateways.book` 的 4100 | 客户端调用网关 | 模型名 `book`、消息列表、`stream: false` |
| `providers` 的 4105 | 网关调用可控上游 | 获准转发的聊天请求 |
| 两个 `webhook.target` 的 4104 | 网关调用审核服务 | 输入阶段的消息或输出阶段的候选回答 |

`book` 是客户端选用的上游模型路由名。Qwen3Guard 由审核服务加载，客户端无需把聊天模型改成 Guard。保留固定上游还有一个好处。[第 52 章](./policy-integration.md#ticket-policy)要求网关面对完全相同的一份回答两次，我们可以保证连标点都不变化。

接着到[第 25 章](./gateway-request.md#ticket-paths)预测上游调用次数，到[第 26 章](./gateway-webhook.md#ticket-hook)检查回调。

::: warning 常见误区
就绪端点返回 200 说明网关可以接收请求。要确认双向审核真的执行，还要看到两次回调，并确认两次收到的文本与原始请求和候选回答分别一致。

只看就绪端点无法证明客户端给出的模型名有效。把每次实验的模型名、回调记录与上游计数放在同一行。
:::

## 本章结论

一次调用至少经过入口和模型两个层次的选择。没有命中这条模型路由时，本实验挂在该路径上的内容审核也没有收到消息。

## 检查理解

1. 同一个客户端先请求 draft，再请求 absent，上游累计收到几次？

   <details><summary>参考答案</summary>

   一次。第二次请求贡献的增量为零，累计值仍是第一轮留下的一次。

   </details>

2. 为什么要把提供方引用错误和客户端模型名错误分开排查？

   <details><summary>参考答案</summary>

   前者发生在加载阶段，后者发生在处理具体请求时。前者先查配置转换结果，后者查客户端请求和路由选择。

   </details>

## 参考资料

- [本地配置转换与入口挂载](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/types/local.rs#L4219-L4245)
- [模型端点识别](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/model_router.rs#L76-L103)
- [模型查找结果的处理](https://github.com/agentgateway/agentgateway/blob/b22a72a024a29699b559ea8df2deb32c7bcb4ccf/crates/agentgateway/src/llm/model_router.rs#L475-L506)

[下一章 · 第 25 章 · 请求何时离开网关](./gateway-request.md)，把模型名固定为 draft，再让同一条路由面对三种不同的审核决定。
