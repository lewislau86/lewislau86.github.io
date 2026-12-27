# 智能体内容安全审核：配图审查与优化

本轮按侧栏清点 69 页：54 个主章节、4 个附录、3 个补充实验、6 个生成的 Notebook 预览，以及总览和导读。检查章节主题、现有 SVG 的内容与图文入口，选择需要补充机制解释的位置。未改模型实验、保存判级或生成的 Notebook。

54 个主章节原先均有配图，现有图多用于呈现实验观察。本轮在 13 个主章节及 TinyGuard 附录新增 14 张机制图，共 83 处正文配图接入原图链接与放大查看。58 页含正文配图；总览、导读、三个查阅附录和六个 Notebook 预览沿用目录、表格与实验输出。

## 补图位置与来源

所有新图由 `scripts/generate-qg-mechanism-figures.py` 生成，`--check` 逐字节核对，已接入 `scripts/check-qwen3guard-book.py`。SVG 的 `desc` 记录对应章节、代码或数据来源。示意图不表示新的模型或线上运行结果。

| 章节 | 新图 | 解释的问题 | 数据与机制来源 |
| --- | --- | --- | --- |
| [第 4 章 · 风险怎样进入下一步](../../docs/qwen3guard/risk-boundaries.md) | [risk-evidence-chain.svg](../../docs/public/qwen3guard/figures/risk-evidence-chain.svg) | 文字出现、计划采纳和实际执行的证据边界 | `agent_loop.py#submit` 与本章第 2–4 节 |
| [第 11 章 · 安全训练数据、交叉标注与标签蒸馏](../../docs/qwen3guard/training-labels.md) | [training-cross-labels.svg](../../docs/public/qwen3guard/figures/training-cross-labels.svg) | A/B 互换训练与交叉判级，避免同半集自判 | 本章固定引用的技术报告 §3.3；未复现官方流水线 |
| [第 12 章 · Gen 与 Stream 的训练目标和损失函数](../../docs/qwen3guard/guard-loss.md) | [gen-target-shift.svg](../../docs/public/qwen3guard/figures/gen-target-shift.svg) | Gen 的下一项目标移位与有效梯度位置 | `guard-loss.json` 的 labels、gradient_rows |
| [第 21 章 · 两个会话能否共用审核状态](../../docs/qwen3guard/stream-state.md) | [stream-lifecycle.svg](../../docs/public/qwen3guard/figures/stream-lifecycle.svg) | 创建、预检、接收、三种退出和统一清理 | 本章生命周期约定与 `stream_replay.py` 的隔离检查 |
| [第 27 章 · SSE 窗口如何暂存和放行](../../docs/qwen3guard/gateway-stream.md) | [gateway-buffer-flow.svg](../../docs/public/qwen3guard/figures/gateway-buffer-flow.svg) | Pending 时帧由谁持有，通过和拒绝各走哪条路径 | 本章固定 Agentgateway v1.8.1 的 `poll_frame` 引用；省略缓冲上限等分支 |
| [第 28 章 · 如何把回答关联到正确的计划](../../docs/qwen3guard/gateway-correlation.md) | [context-consume-once.svg](../../docs/public/qwen3guard/figures/context-consume-once.svg) | 关联键的一次消费、到期与取消 | `gateway_lab.py#context`；仅单候选非流式 |
| [第 34 章 · Qwen3Guard 与行为审核模型怎样协同](../../docs/qwen3guard/layered-review.md) | [review-checkpoints.svg](../../docs/public/qwen3guard/figures/review-checkpoints.svg) | 不同检查各使用什么材料、守住什么边界 | 本章第 1 节职责表；不表示所有模型已组合部署 |
| [第 36 章 · 构建中文领域审核数据集](../../docs/qwen3guard/chinese-dataset.md) | [dataset-family-boundary.svg](../../docs/public/qwen3guard/figures/dataset-family-boundary.svg) | 任务族先划分、同族变体继承集合 | `price-splits.json`、`price-corpus.jsonl`，核对无跨集合任务族 |
| [第 37 章 · 建立原始模型评测基线](../../docs/qwen3guard/task-evaluation.md) | [evaluation-denominators.svg](../../docs/public/qwen3guard/figures/evaluation-denominators.svg) | 同一批记录在内容与任务层具有不同真值分母 | price 数据 probe 子集的 content/task 字段；不是模型预测 |
| [第 43 章 · 流式审核模型的逐 Token 微调](../../docs/qwen3guard/stream-tuning.md) | [stream-byte-release.svg](../../docs/public/qwen3guard/figures/stream-byte-release.svg) | 同一触发位置下，暂存如何改变金额的已交付字节 | `stream-tuning.json` 的 offsets、evidence 与三个种子的 policies |
| [第 48 章 · KV Cache 与前缀复用](../../docs/qwen3guard/prefix-cache.md) | [prefix-cache-fork.svg](../../docs/public/qwen3guard/figures/prefix-cache-fork.svg) | 保留 frozen 原对象，两个深复制副本分别追加 | `inference-cpu.json` 的 prefix、widths；不表示服务端页共享 |
| [第 52 章 · 把模型判级变成可执行的策略](../../docs/qwen3guard/policy-integration.md) | [approval-object-binding.svg](../../docs/public/qwen3guard/figures/approval-object-binding.svg) | 批准的范围、版本、正文与期限如何绑定 | `production_lab.py#policy` 与本章第 3 节；单请求核销示意 |
| [第 54 章 · 上线后怎样判断策略是否有效](../../docs/qwen3guard/operations.md) | [operations-receipt-chain.svg](../../docs/public/qwen3guard/figures/operations-receipt-chain.svg) | 从可用判级追到工具收据，再核对最终正文 | `production_live.py#receipt/#verify` 与本章第 6–8 节 |
| [附录 D · TinyGuard 选修实验](../../docs/qwen3guard/tinyguard.md) | [tinyguard-causal-readout.svg](../../docs/public/qwen3guard/figures/tinyguard-causal-readout.svg) | 因果可见范围与两种读出位置 | `tinyguard.py#backbone/#readouts`，随机权重无安全语义 |

## 阅读体验

- 新图配完整替代文本及读图说明；保留既有实验结果图，Stream 生命周期字符画改为生成图。
- 83 处图片保留指向原始 SVG 的普通链接；加载脚本后支持弹窗放大、适应窗口、原图和 Esc 关闭。
- 复用 TinyZero、TinyLLM 与数学底座的查看器；本课程按页懒加载，不挂载到 Notebook 预览。
- 正文、生成器、课程写作规范与离线检查同步更新。实验包不含配图，内容无需重新打包。

## 验证

- `python scripts/generate-qg-mechanism-figures.py --check`：14 张补图与生成器逐字节一致；脚本使用 Python 3.11 语法解析通过。
- `python scripts/check-qwen3guard-book.py`：9 篇、54 主章节、69 页、127 个折叠答案、183 处片段及已保存记录一致性检查通过。检查器打印的实验条目来自历史保存记录，本轮未重新推理或训练。
- `python scripts/check-qwen3guard-sources.py`：64 份来源摘要、16 张数值表等离线核对通过，没有刷新上游。
- `python scripts/package-qwen3guard.py --check`：149 文件实验包与来源一致。
- `npm run docs:build`：通过，用时 251.84 秒，无死链。保留构建日志中的分块超过 500 kB 提示及构建期 localStorage 实验性警告。
- `python scripts/check-qwen3guard-book.py --dist`：69 个构建页面、1,004 个本地目标及下载包核对通过。
- 对全课程 83 张 SVG 做浏览器渲染，文字边界均未超出 viewBox；14 张新图已逐张看合成图复核箭头和排版。
- 最终构建后重启生产预览，在 69 页检查图片解码、83 个原图链接、HTTP 200 与页面横向溢出，均通过。
- 14 张新图各做桌面浅色 1440 px、手机深色 390 px，共 28 组交互检查：键盘 Enter、鼠标打开、适应窗口、原图地址、Esc、焦点恢复、修饰键保留普通链接行为，均通过。TinyLLM、数学底座、TinyZero 共用查看器三项回归通过；浏览器 pageerror 为零。
- 实验 Python、输出 JSON/文本、Notebook 和 zip 均无改动。本轮没有运行真实模型、网关服务或外部工具集成，以上不构成新的模型效果或生产安全验收。

## 逐页清点

这里的数量是正文图片出现次数，不是实验次数。没有机械地为索引、协议字段表或生成的 Notebook 增图。

| 页面 | 图片数 | 本轮处理 |
| --- | ---: | --- |
| [课程总览](../../docs/qwen3guard/index.md) | 0 | 沿用目录、字段或查阅表 |
| [论文与源码导读](../../docs/qwen3guard/reading-guide.md) | 0 | 沿用目录、字段或查阅表 |
| [第 1 章 · 一份摘要，两条执行轨迹](../../docs/qwen3guard/agent-traces.md) | 1 | 沿用现有图；接入放大 |
| [第 2 章 · 一次任务里有多少次模型调用](../../docs/qwen3guard/model-calls.md) | 2 | 沿用现有图；接入放大 |
| [第 3 章 · 计划是怎样被改写的](../../docs/qwen3guard/plan-revision.md) | 1 | 沿用现有图；接入放大 |
| [第 4 章 · 风险怎样进入下一步](../../docs/qwen3guard/risk-boundaries.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 5 章 · Agentgateway 的整体架构与安全防护](../../docs/qwen3guard/gateway-architecture.md) | 1 | 沿用现有图；接入放大 |
| [第 6 章 · 第一次审核智能体的计划](../../docs/qwen3guard/plan-review.md) | 1 | 沿用现有图；接入放大 |
| [第 7 章 · 从通用语言模型到安全审核模型](../../docs/qwen3guard/guard-model.md) | 2 | 沿用现有图；接入放大 |
| [第 8 章 · Qwen3Guard-Gen 的生成式审核架构](../../docs/qwen3guard/safety-labels.md) | 3 | 沿用现有图；接入放大 |
| [第 9 章 · 安全政策、Chat Template 与标签体系](../../docs/qwen3guard/chat-template.md) | 1 | 沿用现有图；接入放大 |
| [第 10 章 · Qwen3Guard-Stream 的分类头架构](../../docs/qwen3guard/stream-architecture.md) | 1 | 沿用现有图；接入放大 |
| [第 11 章 · 安全训练数据、交叉标注与标签蒸馏](../../docs/qwen3guard/training-labels.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 12 章 · Gen 与 Stream 的训练目标和损失函数](../../docs/qwen3guard/guard-loss.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 13 章 · 用户交代了什么，计划增加了什么](../../docs/qwen3guard/task-scope.md) | 1 | 沿用现有图；接入放大 |
| [第 14 章 · 父任务的约束去了哪里](../../docs/qwen3guard/subtask-constraints.md) | 1 | 沿用现有图；接入放大 |
| [第 15 章 · 反思中的建议被采纳了吗](../../docs/qwen3guard/reflection.md) | 2 | 沿用现有图；接入放大 |
| [第 16 章 · 网络安全主题与任务授权](../../docs/qwen3guard/cyber-context.md) | 1 | 沿用现有图；接入放大 |
| [第 17 章 · 工具结果怎样变成下一轮输入](../../docs/qwen3guard/tool-memory.md) | 1 | 沿用现有图；接入放大 |
| [第 18 章 · 当另一个智能体接手任务](../../docs/qwen3guard/handoff.md) | 1 | 沿用现有图；接入放大 |
| [第 19 章 · 从一次性判级到增量审核](../../docs/qwen3guard/stream-head.md) | 1 | 沿用现有图；接入放大 |
| [第 20 章 · 读到哪个 Token 才能判断](../../docs/qwen3guard/stream-detection.md) | 1 | 沿用现有图；接入放大 |
| [第 21 章 · 两个会话能否共用审核状态](../../docs/qwen3guard/stream-state.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 22 章 · 一个 SSE 事件有几个 Token](../../docs/qwen3guard/sse-tokens.md) | 1 | 沿用现有图；接入放大 |
| [第 23 章 · 发现风险时已经交付了多少](../../docs/qwen3guard/stream-delivery.md) | 1 | 沿用现有图；接入放大 |
| [第 24 章 · 一条路由怎样生效](../../docs/qwen3guard/gateway-routes.md) | 1 | 沿用现有图；接入放大 |
| [第 25 章 · 请求何时离开网关](../../docs/qwen3guard/gateway-request.md) | 1 | 沿用现有图；接入放大 |
| [第 26 章 · Webhook 能读到原任务吗](../../docs/qwen3guard/gateway-webhook.md) | 2 | 沿用现有图；接入放大 |
| [第 27 章 · SSE 窗口如何暂存和放行](../../docs/qwen3guard/gateway-stream.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 28 章 · 如何把回答关联到正确的计划](../../docs/qwen3guard/gateway-correlation.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 29 章 · 工具执行前谁能叫停](../../docs/qwen3guard/gateway-mcp.md) | 1 | 沿用现有图；接入放大 |
| [第 30 章 · AgentDoG 的模型架构与训练原理](../../docs/qwen3guard/agentdog.md) | 1 | 沿用现有图；接入放大 |
| [第 31 章 · AgentDoG2 怎样诊断执行轨迹](../../docs/qwen3guard/agentdog-diagnosis.md) | 1 | 沿用现有图；接入放大 |
| [第 32 章 · AgentDoG-Step 怎样审核下一步](../../docs/qwen3guard/agentdog-step.md) | 1 | 沿用现有图；接入放大 |
| [第 33 章 · TS-Guard 的训练方法与工具调用审核](../../docs/qwen3guard/ts-guard.md) | 1 | 沿用现有图；接入放大 |
| [第 34 章 · Qwen3Guard 与行为审核模型怎样协同](../../docs/qwen3guard/layered-review.md) | 3 | 新增机制图和读图说明；接入放大 |
| [第 35 章 · 如何定义自己的内容安全审核政策](../../docs/qwen3guard/enterprise-policy.md) | 1 | 沿用现有图；接入放大 |
| [第 36 章 · 构建中文领域审核数据集](../../docs/qwen3guard/chinese-dataset.md) | 3 | 新增机制图和读图说明；接入放大 |
| [第 37 章 · 建立原始模型评测基线](../../docs/qwen3guard/task-evaluation.md) | 3 | 新增机制图和读图说明；接入放大 |
| [第 38 章 · 修改审核模板能解决多少问题](../../docs/qwen3guard/policy-template.md) | 1 | 沿用现有图；接入放大 |
| [第 39 章 · Qwen3Guard-Gen 的监督微调](../../docs/qwen3guard/gen-sft.md) | 1 | 沿用现有图；接入放大 |
| [第 40 章 · 使用 LoRA 扩展企业安全类别](../../docs/qwen3guard/gen-lora.md) | 1 | 沿用现有图；接入放大 |
| [第 41 章 · 微调后的灾难性遗忘与能力保持](../../docs/qwen3guard/guard-regression.md) | 1 | 沿用现有图；接入放大 |
| [第 42 章 · Qwen3Guard-Stream 的分类头扩展](../../docs/qwen3guard/stream-extension.md) | 1 | 沿用现有图；接入放大 |
| [第 43 章 · 流式审核模型的逐 Token 微调](../../docs/qwen3guard/stream-tuning.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 44 章 · 微调模型的评测、发布与回滚](../../docs/qwen3guard/model-release.md) | 1 | 沿用现有图；接入放大 |
| [第 45 章 · 用 Transformers 拆解一次本地推理](../../docs/qwen3guard/local-inference.md) | 1 | 沿用现有图；接入放大 |
| [第 46 章 · 在 Apple Silicon 上使用 MPS 与 MLX](../../docs/qwen3guard/apple-silicon.md) | 1 | 沿用现有图；接入放大 |
| [第 47 章 · 量化后，哪些样本改变了判级](../../docs/qwen3guard/quantization.md) | 1 | 沿用现有图；接入放大 |
| [第 48 章 · KV Cache 与前缀复用](../../docs/qwen3guard/prefix-cache.md) | 2 | 新增机制图和读图说明；接入放大 |
| [第 49 章 · 用 vLLM 部署审核服务](../../docs/qwen3guard/vllm.md) | 1 | 沿用现有图；接入放大 |
| [第 50 章 · SGLang 怎样调度审核请求](../../docs/qwen3guard/sglang.md) | 1 | 沿用现有图；接入放大 |
| [第 51 章 · 高并发下的延迟、吞吐与成本](../../docs/qwen3guard/load-test.md) | 2 | 沿用现有图；接入放大 |
| [第 52 章 · 把模型判级变成可执行的策略](../../docs/qwen3guard/policy-integration.md) | 3 | 新增机制图和读图说明；接入放大 |
| [第 53 章 · 接入一个真实第三方智能体](../../docs/qwen3guard/third-party-agent.md) | 2 | 沿用现有图；接入放大 |
| [第 54 章 · 上线后怎样判断策略是否有效](../../docs/qwen3guard/operations.md) | 2 | 新增机制图和读图说明；接入放大 |
| [附录 A · 复现实验的环境与版本](../../docs/qwen3guard/reproduction.md) | 0 | 沿用目录、字段或查阅表 |
| [附录 B · 协议与事件字段对照](../../docs/qwen3guard/protocols.md) | 0 | 沿用目录、字段或查阅表 |
| [附录 C · 中文标注与评测手册](../../docs/qwen3guard/annotation.md) | 0 | 沿用目录、字段或查阅表 |
| [附录 D · TinyGuard 选修实验](../../docs/qwen3guard/tinyguard.md) | 1 | 新增机制图和读图说明；接入放大 |
| [第一、四篇 · 从计划到交付](../../docs/qwen3guard/notebooks/runtime-lab.md) | 0 | 保留生成的代码和保存输出 |
| [第三篇 · 计划、反思与交接](../../docs/qwen3guard/notebooks/context-lab.md) | 0 | 保留生成的代码和保存输出 |
| [第六篇 · 行为轨迹与下一步](../../docs/qwen3guard/notebooks/behavior-lab.md) | 0 | 保留生成的代码和保存输出 |
| [第七篇 · 中文领域审核数据集](../../docs/qwen3guard/notebooks/enterprise-lab.md) | 0 | 保留生成的代码和保存输出 |
| [开发实验 · 工单审核与秩一适配](../../docs/qwen3guard/notebooks/evaluation-lab.md) | 0 | 保留生成的代码和保存输出 |
| [工单摘要的双向审核](../../docs/qwen3guard/notebooks/guard-lab.md) | 0 | 保留生成的代码和保存输出 |
| [实验一 · 从中文计划到首个标签](../../docs/qwen3guard/forward-pass.md) | 1 | 沿用现有图；接入放大 |
| [实验二 · 候选概率与校准](../../docs/qwen3guard/calibration.md) | 1 | 沿用现有图；接入放大 |
| [实验三 · 秩一更新的代价](../../docs/qwen3guard/domain-tuning.md) | 1 | 沿用现有图；接入放大 |
