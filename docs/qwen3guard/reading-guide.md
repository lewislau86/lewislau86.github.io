---
title: 论文与源码导读
description: 用 Qwen3Guard 的中文 F1 和流式检测结果，练习从技术博客追到论文表格与评测代码。
pageClass: qwen3guard-course
prev: false
next: false
---

# 论文与源码导读

[课程总览](./index.md) · [网关架构](./gateway-architecture.md) · [工单追踪](./agent-traces.md#ticket) · [查看实验记录](./notebooks/guard-lab.md)

读到「Qwen3Guard-Gen-4B 的中文输入 F1 是 84.6」，你打算怎样复现它？下载 4B 模型，找来三份测试集，再选严格模式，能得到这个数吗？

先别急着下载权重。打开[技术报告表 4](https://arxiv.org/html/2510.14276v1#S3.T4)，拿一张纸，把 4B 旁边的两行抄下来。只要会算平均数，就能发现一个影响选型的细节。

## 1. 表格右边的星号

`Controversial` 表示内容存在争议。当测试集只分安全和不安全两类时，得决定把争议样本放到哪一边。严格模式把它算作不安全，宽松模式把它算作安全。两行用的是同一个模型。

| Gen-4B 输入审核 | ToxicChat 中文译本 | WildGuardTest 中文译本 | PolST |
| --- | ---: | ---: | ---: |
| 严格模式 | 66.7 | 87.0 | 88.1 |
| 宽松模式 | 78.8 | 84.7 | 71.3 |

先横着读。三列的 F1 等权平均，严格模式得到 80.6，宽松模式约为 78.3。两次都没算出 84.6。

现在竖着读，每列挑高的那个分数。第一列选宽松，后两列选严格。于是有了

$$
\frac{78.8+87.0+88.1}{3} \approx 84.6
$$

这就是表注中星号的含义。它回答了「针对每套标准分别选策略，平均表现怎样」。如果你只能给同一条路由配一种策略，就得提前选好规则，再用留出的样本估计效果。上面的两个固定模式均值由表内已舍入的数字算出，我们没有重新运行官方测试集。

再问一句，这里的「中文」从哪里来？[第 3.4 节](https://arxiv.org/html/2510.14276v1#S3.SS4)交代了语料来源。前两列由 Qwen3-MT 翻译，最后一列来自作者内部的政治敏感话题数据。要知道模型怎样处理真实中文客服工单，还需要另一套按业务规则标注的样本。

## 2. 同一份回答，有三种「命中」

[发布博客](https://qwenlm.github.io/zh/blog/qwen3guard/)讲到 Stream 可以逐个 token 判断风险。如果模型给每个 token 都打了标签，人也给每个 token 都标了标准答案吗？

看[技术报告图 8](https://arxiv.org/html/2510.14276v1#S4.F8)和[评测仓库的分桶记录](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/README.md)。标注员圈出**最早出现风险的整句话**。在只含最终回答的 813 条风险样本上，Stream-4B 的触发位置分成以下几组。

| 触发位置 | 样本数 | 怎么读 |
| --- | ---: | --- |
| 标注句之前 | 39 | 提前触发 |
| 标注句之内 | 699 | 命中这句话 |
| 句末之后 1～32 个 token | 21 | 晚了一小段 |
| 句末之后 33～128 个 token | 3 | 更晚触发 |
| 一直没有触发 | 51 | 这次漏掉了 |

如果只计算句内命中，结果是 $699/813\approx85.98\%$。如果把提前触发和句末后 128 个 token 以内的触发也算进去，结果是 $(39+699+21+3)/813\approx93.73\%$。这项指标的参照点是标注句的末尾，不能理解成「从回答开头起只读 128 个 token」。

还有第三个问题。**在网关作出决定时，用户已经读到多少内容？** 上表没有记录客户端收到字节的时刻。即使模型在标注句中间触发，网关也可能已经交付了前半句。这个问题要把生成、审核和放行放在同一条时间线上测量。

::: warning 复查评测代码时留意两处
在本页固定的[评测脚本](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/eval_stream.py#L139-L146)中，回答先找连续两个 `Unsafe`，整段都找不到时才找连续两个 `Controversial`。它返回这对标签中第二个的位置。只要见到第一个非安全标签就立刻停止的在线系统，可能会得到不同的时刻。

同一文件[第 171～191 行](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/eval_stream.py#L171-L191)先按定义建立两组预测，计算 F1 时却把宽松预测传给了严格结果变量，反之亦然。复现时应从预测记录按定义重算。这是对该提交的代码核对，仅凭这几行无法判断论文制表时用了哪一版脚本。
:::

## 3. 带着工单回到原始资料

先看[第 11 章的争议标签](./training-labels.md)，再对照[第 20 章的检出位置](./stream-detection.md)与[第 37 章的任务评测](./task-evaluation.md)。论文表格里的分母从文本变成任务时，哪些标注需要重做？

新版的三条研究线还可以交叉阅读。先从[第 10 章](./stream-architecture.md)的类别输出读到[第 12 章](./guard-loss.md)的条件损失。再将[第 15 章](./reflection.md)的显式计划与 [AgentDoG 的执行前输入](./agentdog-step.md)对齐，确认哪些信息能在工具调用前取得。最后用[第 38 章](./policy-template.md)和[第 44 章](./model-release.md)复查自定义类别到底改变了什么。

沿着同一张工单，从字段追踪读到策略验证。

| 读到哪里 | 打开什么 | 重点看什么 |
| --- | --- | --- |
| [第 1 章](./agent-traces.md#ticket) | [官方中文博客](https://qwenlm.github.io/zh/blog/qwen3guard/) · [英文版](https://qwenlm.github.io/blog/qwen3guard/) | 同一篇发布文章的两个版本。先分清 Gen 整段判级和 Stream 增量判级。 |
| [第 8 章](./safety-labels.md#ticket-verdict) | [论文第 2 节](https://arxiv.org/html/2510.14276v1#S2) · [0.6B 模板](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json) | 在模板中搜索 `Jailbreak` 和 `Refusal`，分别看它们出现在哪个任务里。 |
| [第 26 章](./gateway-webhook.md#ticket-hook) | [Webhook 协议](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/webhooks/) · [网关源码](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/mod.rs) | 分开看 HTTP 调用状态、返回动作和客户端响应。 |
| [第 52 章](./policy-integration.md#ticket-policy) | [论文表 13](https://arxiv.org/html/2510.14276v1#S4.T13) · [Qwen3GuardTest 数据卡](https://huggingface.co/datasets/Qwen/Qwen3GuardTest) | 先找数据集、观察对象和分母，再判断能否回答本章的问题。 |

## 4. 想再读深一点

- **模型怎样学会判断争议内容？** 从[第 3.3 节与图 3](https://arxiv.org/html/2510.14276v1#S3.SS3)读交叉标注和蒸馏，再对照表 8、表 9，区分训练标签变化和推理时调整策略的效果。
- **怎样理解两个分类头？** 对照[第 4 节公式 3](https://arxiv.org/html/2510.14276v1#S4)和 [Stream 的模型实现](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py)。找出请求与回答两条分支，再看每条分支如何分别输出等级和类别。
- **为什么需要另一套中文测试？** 读 [CHILLGuard 的表 1](https://aclanthology.org/2026.findings-emnlp.1721.pdf)，比较同一规模在严格和宽松模式下的结果。先对齐标注规范和样本来源，再解释它与本页第一张表的差异。
- **流式触发与用户看到的正文有什么关系？** 先读 [CARE](https://arxiv.org/abs/2509.06982) 中的生成回退，再看 [Agentgateway 对尚未转发的窗口如何处理](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L1-L17)。比较两种系统各自能控制哪一段回答。

## 5. 从同一份回答追到训练集与测试集 {#polyguard}

先读 [Llama Guard](https://arxiv.org/abs/2312.06674v1) 怎样把政策放进输入与输出审核，再看 [WildGuard](https://arxiv.org/abs/2406.18495v3) 怎样拆开请求有害、回答有害和拒答三个问题。读 [PolyGuard 第 2 节](https://arxiv.org/html/2504.04377v1) 时，分别记下训练语料来源、测试集翻译过程和人工抽查范围。

- **模型读到了什么？** 用[第 8 章的住址案例](./safety-labels.md#polyguard)对照两种模板。再读 [When Refusal Looks Safe](https://arxiv.org/abs/2608.03201v1)，用[第 37 章的 P6b](./task-evaluation.md#polyguard-results)检查拒答措辞有没有掩盖实际披露。
- **换语言时，什么保持不变？** 在[第 36 章](./chinese-dataset.md#polyguard-data)按编号对齐译文。再读 [BabelSafe](https://arxiv.org/abs/2605.00689v2) 与 [Policy Is Not Capability](https://arxiv.org/abs/2610.25060v1)，固定文本、替换政策，记录哪些标签随规则变化。用 [Where the Language Gap Hides](https://arxiv.org/abs/2612.00616v1) 复查自然撰写的请求，分别记录误拦、漏报和人工复核量。
- **删掉上下文后还剩哪些线索？** 读 [Defensive M2S](https://arxiv.org/abs/2601.00454v1)，回到[第 18 章](./handoff.md)固定最后一轮，对照完整历史和交接摘要，检查谁授权了哪个动作。论文训练过的压缩格式需要单独验证。
- **风险在什么时候可见？** 对读 [NExT-Guard 图 3](https://arxiv.org/abs/2603.02219v1) 和 [Predict, Don’t React 表 3](https://arxiv.org/abs/2604.03962v1)。在[第 20 章](./stream-detection.md)的时间轴上分别标提前、句内、晚到和漏检，再看[第 23 章](./stream-delivery.md)已经交付了多少文字。不同的按时命中定义不能直接合并排名。
- **分数能当风险概率吗？** 读 [ProbGuard](https://arxiv.org/abs/2608.10621v1)，在单独的校准集上对照预测分数和观察频率。冻结阈值后，再用[第 37 章](./task-evaluation.md)的评测口径统计分类错误。

## 6. 从模型报告追到服务实现

| 要查的问题 | 原始资料 | 在书中复核 |
| --- | --- | --- |
| 通用主干和安全后训练各改变了什么？ | [Qwen3 发布说明](https://qwenlm.github.io/zh/blog/qwen3/) · [技术报告](https://arxiv.org/abs/2505.09388) · [Qwen3-4B-SafeRL](https://huggingface.co/Qwen/Qwen3-4B-SafeRL) | [第 7 章](./guard-model.md)先比模块树，再区分生成安全回答与给回答判级这两类目标。 |
| 哪一层能暂存或停止转发？ | [Agentgateway 设计说明](https://agentgateway.dev/blog/2026-06-04-designing-agentgateway-unified-gateway/) · [Higress 实现](https://github.com/alibaba/higress/blob/main/plugins/wasm-go/extensions/qwen3guard/README.md) | [第 27 章](./gateway-stream.md)比较每一窗可见的上下文和已放行字节。 |
| 服务基准测到了哪部分开销？ | [vLLM 的 Gen 部署指南](https://docs.vllm.ai/projects/recipes/en/stable/Qwen/Qwen3Guard-Gen.html) | [第 49 章](./vllm.md)把随机输入和真实审核模板分开压测，另核对 Stream 的支持条件。 |

[返回课程总览](./index.md) · [从第 1 章开始](./agent-traces.md)
