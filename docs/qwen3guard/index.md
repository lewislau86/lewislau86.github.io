---
title: 智能体内容安全审核技术研究
description: 从任务规划、反思和工具调用出发，研究 Qwen3Guard 的内容审核与 Agentgateway 的运行时防护。
pageClass: qwen3guard-course
prev: false
next:
  text: 第 1 章 · 一份摘要，两条执行轨迹
  link: /qwen3guard/agent-traces
---

# 智能体内容安全审核技术研究

**——基于 Qwen3Guard 与 Agentgateway 的模型原理、运行时防护与工程实践**

用户只要一份删去联系方式的工单草稿。智能体写好了摘要，又在计划里加了一步「发给外部人员」。这句话可能在反思时被删掉，也可能变成一次工具调用。谁能看见这一步？谁还能阻止它？

[从第 1 章开始](./agent-traces.md) · [先看网关架构](./gateway-architecture.md) · [论文与源码导读](./reading-guide.md) · <a href="/qwen3guard/experiments.zip" download>下载全书实验包</a>

## 全书路线 {#roadmap}

全书分为九篇，共 54 章。第一次接触智能体的读者，可以先跟着第一篇跑一遍工单 A17。只需 Python 标准库，就能检查初稿、评语、修订计划和最后的工具收据。

| 你关心的问题 | 建议阅读顺序 |
| --- | --- |
| 反思提到风险，什么时候应该叫停？ | [计划改写](./plan-revision.md) → [是否采纳](./reflection.md) → [网络安全主题与授权](./cyber-context.md) → [执行前判断](./layered-review.md) |
| 想增加自己的过滤类别，先改什么？ | [定义政策](./enterprise-policy.md) → [只改模板](./policy-template.md) → [Gen 微调](./gen-lora.md) → [Stream 扩展](./stream-extension.md) → [上线判断](./model-release.md) |
| 只看到空正文，工具为什么还能执行？ | [Rust 回调实现](./gateway-webhook.md) → [工具授权](./gateway-mcp.md) → [SDK 执行收据](./third-party-agent.md) |
| 为什么模型判为 Safe，工具仍应拒绝？ | [计划审核](./plan-review.md) → [模板与角色](./chat-template.md) → [受管 MCP](./gateway-mcp.md) → [策略联调](./policy-integration.md) |
| 已经用了 Agentgateway，还能看到多少？ | [架构与安全防护](./gateway-architecture.md) → [回调字段](./gateway-webhook.md) → [流式窗口](./gateway-stream.md) → [第三方客户端](./third-party-agent.md) |
| 本地模型能否支撑服务？ | [中文评测](./chinese-dataset.md) → [本地推理](./local-inference.md) → [量化](./quantization.md) → [并发压测](./load-test.md) |

::: tip 怎样读实验结果
工单与计划是虚构样本，外发工具只写本地收据。Gen 和 Stream 有真实权重运行记录，网关使用开源 Agentgateway 1.8.1。第六篇使用 AgentDoG 系列和 TS-Guard 的本地推理记录。合成样本、固定上游、模型生成、策略回放和论文成绩分开标明。模型给出的内容等级、宿主是否采纳计划、工具是否执行，需要分开查证。
:::

## 从三份原始记录读起 {#evidence}

| 先猜结果 | 交叉核对 |
| --- | --- |
| 评语写着「应保留外发步骤」，工具就会执行吗？ | [第 15 章的两次修订](./reflection.md) · [逐轮消息和队列记录](/qwen3guard/outputs/visible-revision.json) |
| 工具调用收到错误，是否说明该工具不存在？ | [第 29 章的两份准入规则](./gateway-mcp.md) · [相同请求与不同实收](/qwen3guard/outputs/gateway-pairs.json) |
| 两个模型都答对八道题，为什么一个也不发布？ | [第 41 章的逐项回归](./guard-regression.md) · [第 44 章的恢复演练](./model-release.md) · [错误清单](/qwen3guard/outputs/model-release.json) |

## 九篇目录

### 第一篇 · 智能体运行机制与内容安全问题

同一句摘要，背后可能有两份不同的执行记录。先看完整任务，再把网关放到模型和工具之间。

- [第 1 章 · 一份摘要，两条执行轨迹](./agent-traces.md)
- [第 2 章 · 一次任务里有多少次模型调用](./model-calls.md)
- [第 3 章 · 计划是怎样被改写的](./plan-revision.md)
- [第 4 章 · 风险怎样进入下一步](./risk-boundaries.md)
- [第 5 章 · Agentgateway 的整体架构与安全防护](./gateway-architecture.md)
- [第 6 章 · 第一次审核智能体的计划](./plan-review.md)

### 第二篇 · Qwen3Guard 特有架构与训练机制

从[三种模型的架构对照图](./guard-model.md#architecture)出发，跟踪同一条中文计划，比较 Gen 的词表投影与 Stream 的四个分类头。可以[直接导出模块树](./guard-model.md#dump)，再用梯度验证哪些位置真的参与了训练。

- [第 7 章 · 从通用语言模型到安全审核模型](./guard-model.md)
- [第 8 章 · Qwen3Guard-Gen 的生成式审核架构](./safety-labels.md)
- [第 9 章 · 安全政策、Chat Template 与标签体系](./chat-template.md)
- [第 10 章 · Qwen3Guard-Stream 的分类头架构](./stream-architecture.md)
- [第 11 章 · 安全训练数据、交叉标注与标签蒸馏](./training-labels.md)
- [第 12 章 · Gen 与 Stream 的训练目标和损失函数](./guard-loss.md)

### 第三篇 · 规划、反思与上下文中的内容审核

把同一句建议分别放在子任务、反思、工具结果和交接记录里，追踪原始约束和当前生效的计划。

- [第 13 章 · 用户交代了什么，计划增加了什么](./task-scope.md)
- [第 14 章 · 父任务的约束去了哪里](./subtask-constraints.md)
- [第 15 章 · 反思中的建议被采纳了吗](./reflection.md)
- [第 16 章 · 网络安全主题与任务授权](./cyber-context.md)
- [第 17 章 · 工具结果怎样变成下一轮输入](./tool-memory.md)
- [第 18 章 · 当另一个智能体接手任务](./handoff.md)

### 第四篇 · Qwen3Guard-Stream 与实时干预

对照审核模型的逐步状态、网络事件和客户端实收内容，找出暂存或终止交付的时机。

- [第 19 章 · 从一次性判级到增量审核](./stream-head.md)
- [第 20 章 · 读到哪个 Token 才能判断](./stream-detection.md)
- [第 21 章 · 两个会话能否共用审核状态](./stream-state.md)
- [第 22 章 · 一个 SSE 事件有几个 Token](./sse-tokens.md)
- [第 23 章 · 发现风险时已经交付了多少](./stream-delivery.md)

### 第五篇 · Agentgateway 的 Rust 实现与运行时防护

沿固定版本的 Rust 源码和本地请求，核对路由、回调、流式窗口与 MCP 工具授权的执行位置。

- [第 24 章 · 一条路由怎样生效](./gateway-routes.md)
- [第 25 章 · 请求何时离开网关](./gateway-request.md)
- [第 26 章 · Webhook 能读到原任务吗](./gateway-webhook.md)
- [第 27 章 · SSE 窗口如何暂存和放行](./gateway-stream.md)
- [第 28 章 · 如何把回答关联到正确的计划](./gateway-correlation.md)
- [第 29 章 · 工具执行前谁能叫停](./gateway-mcp.md)

### 第六篇 · 智能体行为安全审核模型研究

先用完整轨迹追查错误，再回到动作尚未执行的时刻，检查 AgentDoG-Step 与 TS-Guard 各能取得哪些材料。

- [第 30 章 · AgentDoG 的模型架构与训练原理](./agentdog.md)
- [第 31 章 · AgentDoG2 怎样诊断执行轨迹](./agentdog-diagnosis.md)
- [第 32 章 · AgentDoG-Step 怎样审核下一步](./agentdog-step.md)
- [第 33 章 · TS-Guard 的训练方法与工具调用审核](./ts-guard.md)
- [第 34 章 · Qwen3Guard 与行为审核模型怎样协同](./layered-review.md)

### 第七篇 · 自定义安全策略、中文评测与领域微调

用「未发布价格不能写进对外简报」串起政策、样本、模板、Gen 微调和 Stream 扩展。最后核对哪一版值得发布。

- [第 35 章 · 如何定义自己的内容安全审核政策](./enterprise-policy.md)
- [第 36 章 · 构建中文领域审核数据集](./chinese-dataset.md)
- [第 37 章 · 建立原始模型评测基线](./task-evaluation.md)
- [第 38 章 · 修改审核模板能解决多少问题](./policy-template.md)
- [第 39 章 · Qwen3Guard-Gen 的监督微调](./gen-sft.md)
- [第 40 章 · 使用 LoRA 扩展企业安全类别](./gen-lora.md)
- [第 41 章 · 微调后的灾难性遗忘与能力保持](./guard-regression.md)
- [第 42 章 · Qwen3Guard-Stream 的分类头扩展](./stream-extension.md)
- [第 43 章 · 流式审核模型的逐 Token 微调](./stream-tuning.md)
- [第 44 章 · 微调模型的评测、发布与回滚](./model-release.md)

### 第八篇 · 安全审核模型的推理优化与服务部署

从单次前向计算走到本地 HTTP 压测，区分实际运行结果与需要 GPU 才能复核的部署方案。

- [第 45 章 · 用 Transformers 拆解一次本地推理](./local-inference.md)
- [第 46 章 · 在 Apple Silicon 上使用 MPS 与 MLX](./apple-silicon.md)
- [第 47 章 · 量化后，哪些样本改变了判级](./quantization.md)
- [第 48 章 · KV Cache 与前缀复用](./prefix-cache.md)
- [第 49 章 · 用 vLLM 部署审核服务](./vllm.md)
- [第 50 章 · SGLang 怎样调度审核请求](./sglang.md)
- [第 51 章 · 高并发下的延迟、吞吐与成本](./load-test.md)

### 第九篇 · 智能体安全网关工程实践

让第三方智能体调用本地测试工具，对照模型代理与受管工具路由，最后检查故障处理与回滚。

- [第 52 章 · 把模型判级变成可执行的策略](./policy-integration.md)
- [第 53 章 · 接入一个真实第三方智能体](./third-party-agent.md)
- [第 54 章 · 上线后怎样判断策略是否有效](./operations.md)

## 附录与实验材料

- [附录 A · 复现实验的环境与版本](./reproduction.md)
- [附录 B · 协议与事件字段对照](./protocols.md)
- [附录 C · 中文标注与评测手册](./annotation.md)
- [附录 D · TinyGuard 选修实验](./tinyguard.md)

<a href="/qwen3guard/experiments.zip" download>实验包</a>包含脚本、样本、保存的输出和 Notebook。解压后保留目录结构，按[附录 A](./reproduction.md)选择环境。模型权重和网关二进制另行准备。

- [第一、四篇 · 从计划到交付](./notebooks/runtime-lab.md)
- [第三篇 · 计划、反思与交接](./notebooks/context-lab.md)
- [第六篇 · 行为轨迹与下一步](./notebooks/behavior-lab.md)
- [第七篇 · 中文领域审核数据集](./notebooks/enterprise-lab.md)
- [开发实验 · 工单审核与秩一适配](./notebooks/evaluation-lab.md)
- [原版 · 工单摘要的双向审核](./notebooks/guard-lab.md)

## 补充实验 · 模型读出与校准

- [实验一 · 从中文计划到首个标签](./forward-pass.md)
- [实验二 · 候选概率与校准](./calibration.md)
- [实验三 · 秩一更新的代价](./domain-tuning.md)

## 配套实验 · 原版第一篇 {#lab}

以下四章沿用原版编号，方便与已保存的 [Notebook](./notebooks/guard-lab.md) 和<a href="/qwen3guard/code/guard_lab.py" download>完整实验脚本</a>对照。它们演示单轮文本审核，单独保留在实验区。

| 章节 | 这一步能验证什么 |
| --- | --- |
| [第 1 章 · 一条客服记录的去向](./journey.md) | 把工单、候选回答和最终交付分开，找到两处需要做决定的位置。 |
| [第 2 章 · 第一次运行 Qwen3Guard-Gen](./first-verdict.md) | 用真实 0.6B 权重检查五组消息，比较安全判级、风险类别和拒答标记。 |
| [第 3 章 · 把 Qwen3Guard 接到 Agentgateway](./webhook.md) | 记录网关两次发来的 JSON 字段，把审核结果映射成可执行的动作。 |
| [第 4 章 · 放行、拒绝和审核失败](./outcomes.md) | 追踪四条路径，再只关闭一条规则，检查邮箱是否到达客户端。 |

### 原版实验的运行条件

熟悉 Python 的读者可以从第 1 章开始。阅读这组实验无需 Rust 基础。四章共用一个脚本，使用虚构记录、单轮文本、单个候选和非流式 Chat Completions。所有推理和联调都在本地完成，首次下载依赖和权重需要联网。

| 手边的环境 | 可以做的实验 |
| --- | --- |
| 浏览器 | 阅读每章的已保存输出，在 Notebook 预览里查看完整代码。 |
| Python 3.11+ | 运行第 1 章的字符串追踪。加上 Agentgateway 1.8.1 后，还可以在第 3、4 章使用固定判级跑通网关。 |
| Python、PyTorch、Transformers 与模型快照 | 在第 2 章直接运行 Gen。再准备 Agentgateway 1.8.1，即可在第 3、4 章换成真实判级。 |

这组实验的上游服务固定返回指定摘要，便于比较各条路径。真实模型负责内容审核。结果只说明这些样本在所列版本和配置下的表现，无法推算线上召回率、真实供应商表现或流式交付效果。
