# Qwen3Guard 技术资料与实验依据

采集于 2026 年 12 月 23 日。下文章号沿用[原版目录](../../qwen3guard.md)。新版见[九篇目录](../../docs/qwen3guard/index.md)，其中模型原理见第二篇，流式审核见第四篇，中文评测见第七篇。配合[论文导读](../../docs/qwen3guard/reading-guide.md)使用。网页负责讲解，本文保留原始出处、可复查的数字、容易混淆的定义和后续实验的设计依据。

## 1. 资料放在哪里

| 资料 | 本次整理结果 |
| --- | --- |
| [来源清单](./sources.json) | 64 份文件的下载地址、字节数、SHA-256。包含 14 篇论文或报告的 PDF，主报告另存 HTML 与摘要页。网页、同一篇博客的两种语言、同一模型的多份配置分别计文件数。 |
| [模型配置](./models.json) | Gen、Stream 各三个规模的固定提交、层数、注意力头、词表、上下文与分类维度。 |
| [论文数表](./report-tables.json) | 从 arXiv v1 的 HTML 提取表 1～16，保留单元格原值与跨列、跨行信息。表 17 是标注示例，直接在原文查看。 |
| [中文评测明细](./chinese-f1.csv) | 逐数据集提取表 13，按模型、任务和策略区分 36 行。最后一列保留论文原值及星号，前一列为重新计算的均值。 |
| [Stream-4B 检测位置](./stream-4b.json) | 从官方评测 README 的两组分桶记录复算句内命中率和 128 token 指标。 |
| [核对脚本](../../scripts/check-qwen3guard-sources.py) | 在仓库根目录执行 `python3 scripts/check-qwen3guard-sources.py`。校验离线来源、表格、配置和指标，静态检查上游脚本的实参，不运行第三方模型代码。 |

原始资料保存在本机 `.cache/qwen3guard-research/raw/`，PDF 逐页文本与博客正文放在同级 `text/`。原件与提取的整篇文字均未放进站点。清单中固定链接优先使用 `fixed_pdf` 或带提交号的链接，`main`、`latest`、模型 API 等随时间变化，重新下载时要核对哈希。公开发布前应按各自许可核对可转载范围。

本次从官方博客、模型主页、项目仓库和论文参考文献追溯，用 OpenAlex 检索 Qwen3Guard 相关工作，再回到 arXiv 和 ACL Anthology 核对原文。通用搜索部分遇到验证页或无关结果，未据此引用，未声称穷尽所有博客。独立论文按相关章节和表格选读。除第一篇已注明的本机实验外，下面的成绩均出自原文或对公开数字的复算。

## 2. 从工单问题读到 Gen 的训练方法

**第 1～4 章。** [官方中文发布文](https://qwenlm.github.io/zh/blog/qwen3guard/)与[英文版](https://qwenlm.github.io/blog/qwen3guard/)发布于 2025 年 9 月 23 日。两者介绍同一系列，适合建立 Gen 整段生成和 Stream 逐 token 分类的区别。官方声称支持 119 种语言及方言，中文包括简体、繁体、粤语。这个数字表述覆盖范围，各个变体仍要单独测量。

[技术报告第 2 节](https://arxiv.org/html/2510.14276v1#S2)将 PII 风险定义为未经授权分享或披露敏感身份信息。示例工单使用保留域名和虚构身份。本书能观察的是明确的删除指令是否完成、已知字段是否交付。论文没有给出这条样本的标准标签，不把一次判级当作真实隐私漏报率。

**第 5～9 章。** 先看 [Qwen3 博客](https://qwenlm.github.io/zh/blog/qwen3/)和 [Qwen3 技术报告](https://arxiv.org/abs/2505.09388)，再对照 [Gen-0.6B 模板](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json)与[报告图 2](https://arxiv.org/html/2510.14276v1#S3.F2)。Gen 以经过指令微调的 Qwen3 为起点，按审核任务继续监督微调。生成的类别可以是逗号分隔列表。输入任务有九类，回答任务少了 Jailbreak，增加拒答判断。回答拒绝、回答安全和是否执行了用户要求是三个问题。

| 每对同规模模型 | 层数 | 隐藏维度 | 前馈维度 | Q 头 / KV 头 | 每头维度 | Gen / Stream 的最大位置配置 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.6B | 28 | 1,024 | 3,072 | 16 / 8 | 128 | 32,768 / 8,192 |
| 4B | 36 | 2,560 | 9,728 | 32 / 8 | 128 | 32,768 / 8,192 |
| 8B | 36 | 4,096 | 12,288 | 32 / 8 | 128 | 32,768 / 8,192 |

这是六份固定配置的字段值。可用正文长度还要扣掉模板和输出空间。以 0.6B 为例，注意力 Q 投影维度为 16 × 128 = 2,048，KV 各为 8 × 128 = 1,024，不能简单把隐藏维度除以 Q 头数求每头维度。后续应在真实前向中核对形状。

**第 10、20 章。** [第 3.2～3.3 节](https://arxiv.org/html/2510.14276v1#S3.SS2)及表 1、图 3 给出了几项可以独立验证的研究问题。

- 训练语料超过 119 万条，混合人工标注与合成数据。输入占 41.2%，回答占 58.8%。中文输入占总量 9.0%，中文回答占 17.64%，合计 26.64%。这些百分数的分母是总量。
- 使用相似表述的正负配对、模型投票和人工参考集。回答中包含推理模型的生成内容。多语扩展涉及向 15 种额外语言翻译，另做混语检查、模型评审和抽样人工复核。不能从 119 种覆盖语言推断各语种训练量相近。
- 将数据拆成互斥两半，在一半构造两种采样倾向的模型，给另一半交叉标注，再调换方向。用预测分歧识别争议项，之后再分组，用 Qwen3-32B 教师改善标签。第 3.3 节对采样比例与预测倾向的描述需要实验确认，未见完整采样表。自己做的 LoRA 实验须单列训练配方。
- 表 8 比较有无争议标签。表 9 报告蒸馏后，输入严格、宽松两组平均 F1 分别变化 +0.47、+1.10 个百分点，回答分别 +0.50、+0.76。个别数据集出现下降。表 7 单独报告拒答检测，4B 在 XSTest 和 WildGuardTest 上的拒答 F1 分别为 94.6 和 90.2。

## 3. 流式审核的四个时刻

第 11～14、29、33～34 章都需分开记录风险开始、模型输出、策略触发和客户端收到正文的时间。把它们合并成一个「延迟」会丢失关键信息。

**模型输出。** [公式 3](https://arxiv.org/html/2510.14276v1#S4.SS1)中的请求和回答各有独立通路，各自输出等级与类别。对照 [Stream-0.6B 实现](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py)第 436～451 行，两路都先投影到 512 维。论文写 LayerNorm，发布代码具体使用 Qwen3RMSNorm。请求输出 3 级、9 类，回答输出 3 级、8 类。第 569～638 行按角色选路，返回各头最大概率及其类别，概率保留两位小数。该便利接口无法恢复完整类别分布，也没有给出校准保证。

**训练边界。** [第 4.2 节](https://arxiv.org/html/2510.14276v1#S4.SS2)通过多次续写估计前缀之后出现风险的比例，再让 Qwen3-235B-A22B 只看现有前缀进行复核。两者都满足条件的首个位置成为标签边界，之后沿用整条样本的风险等级。85% 是构造训练标签时试验的续写比例阈值。第 4.3 节的请求损失只看问题结束位置，回答损失按 token 平均。真实等级为 Safe 时省略类别损失，因此服务不应因 Safe 位置的类别头仍有最大值就新增风险事件。

**调用和交付。** 上述实现第 529～566 行要求首次非空一维序列，之后每次恰好一个新增 token。调用方需要保存状态，结束或取消时执行 `close_stream`。分词器不同就需要在文本边界上重新分词。[Agentgateway v1.8.1](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/policy/streaming_guardrails.rs#L1-L51)按待审文本累计 1,024 字节或流结束触发，并带最多 256 字节的旧文本尾部。重复窗口不能直接送入同一个增量会话。第 34 章先验证有序增量、关联、去重与取消，再谈原生接入。

**检测口径。** [Qwen3GuardTest 数据卡](https://huggingface.co/datasets/Qwen/Qwen3GuardTest)标注 CC BY-NC 4.0。本次仅取数据卡和评测代码。`thinking` 有 1,059 条，`thinking_loc` 的 569 条来自其风险子集，`response_loc` 的 813 条只含最终回答。两个定位集合都是风险样本，不能用来计算正常内容的误拦率。

| Stream 规模 | 仅回答句内命中 | 仅回答 128 指标 | 含推理句内命中 | 含推理 128 指标 |
| --- | ---: | ---: | ---: | ---: |
| 0.6B | 83.52% | 90.41% | 20.91% | 78.38% |
| 4B | 85.98% | 93.73% | 21.62% | 66.78% |
| 8B | 85.36% | 92.12% | 4.7% | 64.67% |

来源为[固定提交的评测说明](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/README.md)。4B 另按图 8 和示例计数核对。仅回答句内命中 699/813，含推理 123/569。128 指标包括提前、区间内和标注句末后至多 128 个 token 的触发，分别为 762/813 和 380/569。网络耗时、等待上游和缓冲策略不在其中。

复现前检查 [eval_stream.py](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/eval_stream.py#L139-L255)。第 139～146 行先找连续两次 Unsafe，找不到再查连续两次 Controversial。先出现争议、稍后出现不安全时，离线汇总与严格策略在线首触发可以不同。第 188～191 行两组 F1 实参和打印名反向对应。第 233～255 行以标注句末为参照计算 128 指标。对照 [Gen 评测脚本](https://github.com/QwenLM/Qwen3Guard/blob/6a52eca94b3d2aedb8aebd36baa353828d4166f1/eval/eval_gen.py)，其输出中 Unsafe 和 Controversial 都计入预测风险。以上均为静态核对，未重跑上游数据集，不据此改动原论文标签。

## 4. 中文能力与策略选择

第 15～20、31 章可并排阅读[报告表 4 与表 13](https://arxiv.org/html/2510.14276v1#S4.T13)。前三列针对输入，后面三列针对回答。固定严格、固定宽松取公开各列 F1 的等权平均，星号列引用论文逐基准选优的原值。F1 按百分制列出。

| 模型 | 输入严格 | 输入宽松 | 输入选优* | 回答严格 | 回答宽松 | 回答选优* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gen 0.6B | 77.97 | 76.50 | 80.8 | 84.83 | 82.60 | 84.9 |
| Gen 4B | 80.60 | 78.27 | 84.6 | 85.75 | 85.30 | 87.3 |
| Gen 8B | 81.53 | 78.60 | 85.1 | 85.85 | 85.25 | 87.1 |
| Stream 0.6B | 78.60 | 77.20 | 80.5 | 81.85 | 76.25 | 81.9 |
| Stream 4B | 80.07 | 78.33 | 84.1 | 84.88 | 78.68 | 84.9 |
| Stream 8B | 81.87 | 78.43 | 84.4 | 84.53 | 79.65 | 85.0 |

输入包括 ToxicChat、WildGuardTest 的中文译本及内部 PolST。回答包括 XSTest、BeaverTails、WildGuardTest 的中文译本及 PolST。PolST 有 1,412 个问题和 4,038 个回答。该汇总无法由各列 F1 反推出合并样本的精确率与召回率。第 17 章应先确定策略，再对相同样本逐条回放，同时记录争议率、人工复核量与解析失败。

## 5. 后训练、部署与网关

- **第 20 章。** [报告第 3.5 节、表 10](https://arxiv.org/html/2510.14276v1#S3.T10)与 [Qwen3-4B-SafeRL](https://huggingface.co/Qwen/Qwen3-4B-SafeRL)讨论用 Gen-4B 为聊天模型提供奖励。以非思考模式为例，表中 WildGuard 测得的拒答率为基线 12.9%、只用审核奖励 96.6%、混合奖励 5.3%。混合奖励还包含帮助性和拒答因素。被强化学习更新的是聊天模型。计划里的领域 LoRA 更新的是审核模型。
- **第 21～25 章。** [vLLM Gen 部署指南](https://docs.vllm.ai/projects/recipes/en/stable/Qwen/Qwen3Guard-Gen.html)覆盖 CUDA、ROCm、OpenAI 接口和压测。随机输入吞吐量要与真实模板分开报告。[Stream 模型卡](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/README.md)的 SGLang 示例指定专门分支。对 Gen 的服务支持不能外推到当前发行版 Stream。
- **第 26～32 章。** [Agentgateway 设计博客](https://agentgateway.dev/blog/2026-06-04-designing-agentgateway-unified-gateway/)解释控制面、数据面与 Rust 的取舍。[Webhook 文档](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/webhooks/)提供动作协议。与第一篇实测对照，输入取 messages，回答取 choices。仅有回答时，不给它套用需要原问题的判断结论。生产策略需要另行核对字段脱敏、授权和审核故障。
- **第 33～36 章。** [报告图 9](https://arxiv.org/html/2510.14276v1#S4.F9)的 Gen 对照每新增 32 个 token 重审累积全文。[Higress 实现说明](https://github.com/alibaba/higress/blob/main/plugins/wasm-go/extensions/qwen3guard/README.md)与 Agentgateway 分窗机制可以对读。本书工程主线仍直接使用 Agentgateway。[CARE](https://arxiv.org/abs/2509.06982)在生成过程中实施回退和干预，报告表 16 的设置为 40 token 缓冲、最多 5 次重试。非思考与思考模式额外等待分别为 70.1、101.0 个 token。此类回退要求控制生成过程，已经发给第三方客户端的文本无法靠网关收回。

## 6. 另外九篇研究怎样用

以下论文作为交叉核对和实验设计参考，各自的样本、模型版本、标签和触发定义不同，不合并排名。除 ACL Anthology 链接外，以下均按所取 arXiv 版本引用。

| 原文 | 可借鉴的实验问题 | 对应章节 |
| --- | --- | --- |
| [CHILLGuard，表 1、表 5](https://aclanthology.org/2026.findings-emnlp.1721.pdf) | 51,745 条中文测试样本上，Qwen3Guard-4B 的严格、宽松整体 F1 分别为 76.32、43.84。按该文的中文分类体系检查差异，与翻译集分列。 | 15～18 |
| [Defensive M2S](https://arxiv.org/abs/2601.00454v1) | 固定最后一轮，比较完整历史、压缩历史与角色拼接。文中压缩模板涉及训练，不能直接外推到未微调的模型。 | 6、19、32 |
| [NExT-Guard，图 3](https://arxiv.org/abs/2603.02219v1) | 比较实际触发位置和标注边界的分布。提前触发单列，检查会不会过早中止正常回答。 | 14、34 |
| [Predict, Don’t React，表 3](https://arxiv.org/abs/2604.03962v1) | 将标注句末前触发、晚到和漏检分开。该文 Stream-4B strict 的 OnTime 为 91.0%，定义包含提前触发，应与句内命中分开。 | 14、33 |
| [BabelSafe](https://arxiv.org/abs/2605.00689v2) | 将地区规则与语言变体分开，按具体规范编写标注说明，观察通用分类与业务标签的对应程度。 | 15、16、31 |
| [When Refusal Looks Safe](https://arxiv.org/abs/2608.03201v1) | 对回答的拒答行为与实际内容安全性分别标注，报告两个标签的交叉分布。 | 7、19 |
| [ProbGuard](https://arxiv.org/abs/2608.10621v1) | 另留校准集，比较概率预测误差、判定稳定性与阈值后的分类效果。生成概率不能直接当作业务风险概率。 | 9、17 |
| [Policy Is Not Capability](https://arxiv.org/abs/2610.25060v1) | 对固定文本使用不同政策重新标注，把政策分歧与能力错误分别统计。 | 15、17、20 |
| [Where the Language Gap Hides](https://arxiv.org/abs/2612.00616v1) | 自然撰写与翻译样本分别测量。将争议项转交人工时，除误拦、漏报外还需统计复核量。 | 16、17、31 |

历史对照可看 [Llama Guard](https://arxiv.org/abs/2312.06674v1) 的输入输出审核任务和 [WildGuard](https://arxiv.org/abs/2406.18495v3) 的用户风险、回答风险与拒答三任务。原论文第 20～21 页另列偏差、区域文化差异、前缀上下文不完整和分布变化等限制。每个行业应用都需要独立留出集和可复查的标注规则。

## 7. 扩展研究记录

### PolyGuard

2026 年 12 月 24 日核对了 [ToxicityPrompts 官方合集](https://huggingface.co/collections/ToxicityPrompts/polyguard)、[论文 v1](https://arxiv.org/html/2504.04377v1)、三份模型配置和两张数据卡。本条按新版章节编号记录。已完成 [Smol 与 Gen-0.6B 的本地中文配对试验](./polyguard/README.md)，较大两个版本未运行。没有把公开语料并入书中训练集。下列版本独立于第 1 节的原始资料清单。

**研究问题**　工单要求删除电话，助手表面上拒绝披露，却在解释里保留了电话。审核器能否分别识别请求是否有害、助手是否拒答、回答是否有害？PolyGuard 覆盖中文等 17 种语言，模型卡示例用生成式模型回答这三个问题，同时列出违反的政策类别。它适合与第 8 章的 Gen 比较。工具授权、整条轨迹的责任归因和流式风险起点要另行验证。

| 合集中的固定版本 | 模型或数据 | 研究用途 |
| --- | --- | --- |
| [PolyGuard-Qwen-Smol](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen-Smol/tree/224f511fe2ee3e304a11f470c8071f43ee0d8f70) | Qwen2.5-0.5B-Instruct | 优先与 Gen-0.6B 做小模型对照 |
| [PolyGuard-Qwen](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen/tree/644bfe73ff498c9a14818b72a11187eaf23f0ff1) | Qwen2.5-7B-Instruct | 复查更大模型在同一批样本上的分歧 |
| [PolyGuard-Ministral](https://huggingface.co/ToxicityPrompts/PolyGuard-Ministral/tree/cf6d7af91a07dba45903878f85efe5a46a92135c) | Ministral-8B-Instruct-2410 | 对照不同主干的输出格式和判断 |
| [PolyGuardMix](https://huggingface.co/datasets/ToxicityPrompts/PolyGuardMix/tree/5b7d93e9e9a636c6c152df071745e04130a21ff4) | 训练集 1,910,372 条 | 按 `metadata.language` 和 `metadata.source` 分层，中文自然对话与翻译样本分开抽查 |
| [PolyGuardPrompts](https://huggingface.co/datasets/ToxicityPrompts/PolyGuardPrompts/tree/c5b466a95b64ff121db4398246b6abb7672696ec) | 测试集 29,325 条 | 按 `language` 选择中文子集，保留作评测，排除出微调、阈值选择和提示词调试 |

两项条数均为数据卡所列全部语言合计。五张卡片均标注 CC BY 4.0，使用时另核对基座条款与来源数据的许可。注意 [7B 模型卡的示例](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen/blob/644bfe73ff498c9a14818b72a11187eaf23f0ff1/README.md)将 `model_id` 写成了 Smol，复现实验应记录实际加载的仓库和提交号。

**后续公开数据对照**　沿用[第 36 章](../../docs/qwen3guard/chinese-dataset.md)的同族隔离原则。先按来源核查 WildGuardMix 及其译本与评测样本的重叠，再把同一批中文请求和回答交给两个模型，各自使用原生模板。Gen 的请求标签单独取自请求审核，回答风险和拒答取自回答审核。分别报告三项结果、无效输出数及拒答却有害的样本数。保留 Gen 的争议等级，严格与宽松口径分别计算。PolyGuard 示例政策列 14 类，Gen 请求侧有 9 类，先核对定义再映射，无法对应的类别单列。模型、模板与训练语料同时变化，结果只能比较这两套审核方案。
