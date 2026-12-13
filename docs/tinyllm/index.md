---
title: "TinyLLM 教程"
description: "从零实现一个能训练、能生成文本、能接受基本评估的小型语言模型。"
pageClass: tinyllm-course
---

# TinyLLM 教程

从零实现一个能训练、生成文本并接受基本评估的 TinyLLM。课程既讲模型结构，也讲让模型**可训练、稳定训练和正确评估**所需的数据、初始化、优化、精度与工程方法。每章配一份可以逐格运行的 PyTorch notebook。

动手之前，先按[实验环境：安装与代码下载](./setup.md)装好 Python 和 PyTorch，并下载全部章节的代码和 notebook（整包 zip、单章下载或 git 都可以）。只需要 CPU，大约十分钟。

下面这张图就是全书的地图：一段文本从上往下穿过各个零件，变成“下一个字”的分数；训练时再从右侧绕回去更新参数。**每个方框都可以点击**，跳到负责讲它的那一章。之后每章开头都会出现这张图，并高亮本章负责的零件。

<TinyLLMMap />

::: tip 只有半小时？
先按[实验环境](./setup.md)装好 PyTorch，再读[30 分钟快速体验](./quickstart.md)：一个独立脚本，八步量出词表、嵌入、注意力、位置、损失、梯度、训练和生成的具体数字，配一张损失曲线图。不想深入的读者走完它就够了；想深入某一块，那一页按兴趣列了从哪章读起。不需要先读任何一章。
:::

## 从哪里开始

如果你刚学完大学基础数学与 Python，按顺序读即可：

1. **先读[第 1 章](./first-run.md)，把整条流水线跑起来。** 半分钟训练一个会背唐诗的小模型，看到损失怎样下降、输出怎样从乱码变成诗句。这一章不讲原理，只建立整体印象。
2. **再读第 2、3 章，补两样背景。** [第 2 章](./tensors-and-autograd.md)备好工具：张量、形状和自动求导，后面每一章都要用；[第 3 章](./architecture-evolution.md)讲架构的来历：从翻译用的 Transformer，到只有解码器的 GPT，再到今天的稀疏混合架构，TinyLLM 的每个零件都能在这里找到出处。
3. **然后顺着总图从上往下搭模型（第 4～9 章）。** 文字变编号、编号变向量、注意力让向量互相看见、前馈层各自加工，最后装进 Block。
4. **把 Block 叠深，它会训不动；第 10～12 章修好它。** 残差、初始化、归一化三件工具让深层网络稳定，再组装出完整的 TinyLLM；第 13 章把同一份代码搬到 GPU 上放大训练。
5. **之后是预训练（第 14～26 章）、推理（第 27～34 章）、中训练（第 35～37 章）、后训练（第 38～43 章）和应用（第 44 章），第 45 章是推理的补充专题。** 一个模型从零到能对话，要依次经过预训练、中训练、后训练三段；[30 分钟快速体验](./quickstart.md#base-and-chat)用 Hugging Face 上 Qwen 的一组模型说明了每一段产出的是什么。
6. **想知道真实大模型会踩哪些 TinyLLM 踩不到的坑，读附录。** [附录 A](./incidents.md) 按事故讲经过与修法，附录 B～D 在小模型上复现能复现的部分。

不要求现在就认识每个名词。遇到 MoE、μP 等，先知道它们是后续专题即可。

## 已成文的章节

| 章节 | 内容 | notebook |
| --- | --- | --- |
| [第 1 章 · 先跑通一个最小 TinyLLM](./first-run.md) | 39 首唐诗、不到 100 行代码，训练一个能“写诗”的小模型，看损失曲线与过拟合 | [查看](/tinyllm/notebooks/first-run) |
| [第 2 章 · 张量与自动求导](./tensors-and-autograd.md) | 张量形状、广播、矩阵乘法、计算图与一次手算梯度 | [查看](/tinyllm/notebooks/tensors-and-autograd) |
| [第 3 章 · 架构演进：从 Transformer 到 GPT 再到今天](./architecture-evolution.md) | 三代架构怎样服务同一个目标：编码器-解码器、只有解码器、稀疏专家加混合注意力（Kimi K3）；每一代解决了什么、留下了什么 | [查看](/tinyllm/notebooks/architecture-evolution) |
| [第 4 章 · 文本与词元化](./tokenization.md) | Unicode 与字节、BPE 训练与编码、特殊 token、词表实验 | [查看](/tinyllm/notebooks/tokenization) |
| [第 5 章 · 词嵌入与输出层](./embeddings-and-output.md) | 查表、logits、交叉熵梯度、权重共享、Q/K/V 预览 | [查看](/tinyllm/notebooks/embeddings-and-output) |
| [第 6 章 · 自注意力](./self-attention.md) | Q/K/V、缩放点积、因果掩码、多头注意力；去掉注意力的对照实验与长度平方的代价 | [查看](/tinyllm/notebooks/self-attention) |
| [第 7 章 · 位置表示](./position-encoding.md) | 注意力为什么分不出先后；可学习绝对位置、正弦编码、RoPE；背诗与数位置两个对照实验，超过训练长度时的表现 | [查看](/tinyllm/notebooks/position-encoding) |
| [第 8 章 · 激活函数与门控前馈层](./activations-and-ffn.md) | ReLU/GELU/SiLU、SwiGLU 门控前馈层与参数量 | [查看](/tinyllm/notebooks/activations-and-ffn) |
| [第 9 章 · Transformer Block](./transformer-block.md) | 直接堆叠为什么越深越训不动；Pre-Norm 残差 Block、约 12d² 的参数量；逐层读出残差流里的预测 | [查看](/tinyllm/notebooks/transformer-block) |
| [第 10 章 · 初始化与残差路径](./initialization-and-residuals.md) | Xavier/He 初始化、残差直通路径、深度诊断 | [查看](/tinyllm/notebooks/initialization-and-residuals) |
| [第 11 章 · 归一化](./normalization.md) | LayerNorm、RMSNorm、ScaleNorm；Pre-Norm 与 Post-Norm | [查看](/tinyllm/notebooks/normalization) |
| [第 12 章 · 完整 TinyLLM](./tinyllm-model.md) | 把 BPE、RoPE、SwiGLU、Pre-RMSNorm、初始化与权重共享装成一个模型；先估后数参数量、三项体检；固定数据划分、batch 计划与验证口径，训练出后半本书的基线 | [查看](/tinyllm/notebooks/tinyllm-model) |
| [第 13 章 · TinyLLM 在 GPU 上完整实现](./gpu-training.md) | 模型代码不变，换配置和训练循环：显存估算、BF16、梯度累积、学习率调度、检查点；点出 GPU 上的七个优化点 | [查看](/tinyllm/notebooks/gpu-training) |
| [第 14 章 · 语料与数据管线](./data-pipeline.md) | 跟着一首诗从原始记录走到 batch：清洗漏斗、先繁转简再去重、字二元组重合度找近重复、按哈希划分；在统一语料上查出 36 首漏网的近亲并做泄漏实验；补齐、分桶与拼接成流，batch 计划的覆盖率，喂数据的速度 | [查看](/tinyllm/notebooks/data-pipeline) |
| [第 15 章 · 语言模型目标函数](./language-model-loss.md) | 拆开第 12 章的验证损失 5.579：错位出题、整首诗的概率与下溢、log-sum-exp、nats/比特/困惑度的换算；padding 与梯度累积的分母、`<eos>` 的监督；按题型拆损失、可靠性图，label smoothing 与 z-loss | [查看](/tinyllm/notebooks/language-model-loss) |
| [第 16 章 · 优化器](./optimizers.md) | SGD、Momentum、Adam、AdamW、Adafactor；参数组与优化器状态 | [查看](/tinyllm/notebooks/optimizers) |
| [第 17 章 · 学习率策略](./learning-rate.md) | 学习率调度写成按优化器步调用的函数；代理模型上 17 次对照（3 个种子）：固定学习率扫描、加余弦反而变差、衰减要配更高峰值、WSD 与余弦、去掉 warmup；损失曲线的“下台阶”，与 batch 和宽度的关系 | [查看](/tinyllm/notebooks/learning-rate) |
| [第 18 章 · 正则化与泛化](./regularization.md) | 只给 300 首诗让模型过拟合，29 次对照（3 个种子）：更多数据、提前停止、weight decay 的时间尺度 1/(lr·wd)、dropout 的三个位置与 train/eval 模式、label smoothing；用验证集挑、用测试集报；回到全部数据，同样的手段反而变差 | [查看](/tinyllm/notebooks/regularization) |
| [第 19 章 · 数值精度与混合精度](./precision.md) | FP32/FP16/BF16、舍入与溢出、autocast；归一化与精度的关系 | [查看](/tinyllm/notebooks/precision) |
| [第 20 章 · 梯度稳定与累积](./gradient-stability.md) | 全局梯度范数与两种裁剪；代理模型 3 个种子：AdamW 下裁剪阈值改一百倍几乎无影响，一次 1000 倍的梯度尖峰不裁剪就毁掉训练；梯度累积的一步对拍，FP16 的下溢、`GradScaler` 的动态调整与先 `unscale_` 后裁剪；训练时该盯的监测量 | [查看](/tinyllm/notebooks/gradient-stability) |
| [第 21 章 · 训练循环与检查点](./training-loop.md) | `Dataset`、`Sampler`、`DataLoader` 与按 epoch 组织的训练循环；检查点存模型、优化器、调度器、训练进度、随机数状态和配置，断电后接着训和一口气训完逐位相同；找出 DataLoader 偷用全局随机数的坑，逐项去掉一样看偏差；原子保存、只留最新几个、`weights_only` | [查看](/tinyllm/notebooks/training-loop) |
| [第 22 章 · 训练诊断与评估](./training-evaluation.md) | 故意埋 6 个常见 bug（漏因果掩码、标签没错位、双重 softmax、忘了清梯度、每步同一个 batch、初始化放大），用初始损失、单 batch 过拟合、因果性、训练/验证曲线、生成样例、梯度范数 6 项检查去抓；验证损失的 bootstrap 误差与配对比较；损失与生成质量的关系 | [查看](/tinyllm/notebooks/training-evaluation) |
| [第 23 章 · 超参数与自动化调参](./hyperparameter-tuning.md) | 5 个种子量噪声底线（σ = 0.018）；每次只改一个超参数排敏感度（学习率、batch 最敏感，β2、衰减比例在噪声以内）；batch 与学习率的耦合；同样约 9 次训练的预算比较网格、随机、逐轮淘汰（借 WSD 分叉衰减评估）；按中间结果挑的陷阱、赢家换种子复核；TPE、PBT 与从小到大的迁移 | [查看](/tinyllm/notebooks/hyperparameter-tuning) |
| [第 24 章 · 缩放定律与算力预算](./scaling-laws.md) | 6ND 从哪来、N 为什么要算输出层（FlopCounterMode 实测只差 0.3%）；WSD 主干分叉出 3 档预算，7 个宽度画 IsoFLOP 曲线、找最优参数量；只用前两档外推第三档；不算嵌入时指数怎样朝 Kaplan 偏；把推理成本算进来，小模型为什么要多训 | [查看](/tinyllm/notebooks/scaling-laws) |
| [第 25 章 · 大规模训练稳定性](./large-model-stability.md) | 在小模型上用大学习率复现注意力分数失控（从 36 涨到 22 万），QK Norm 压住它、拓宽可用学习率，z-loss 在这里不起作用；DeepNorm；μP 让最佳学习率不随宽度漂移；ZeRO/FSDP 显存账、激活重计算、数据并行与张量并行的模拟；放大以后的稳定性清单 | [查看](/tinyllm/notebooks/large-model-stability) |
| [第 26 章 · 稀疏专家（MoE）](./mixture-of-experts.md) | 路由器、top-k 与总参数/激活参数；与三种稠密模型的 3 种子对照；负载均衡（辅助损失与无辅助损失的偏置）；路由器自己学出“标点各用一个专家”；稀疏升级把稠密模型无损改成 MoE；专题：能否后期改成 MoE、使用体验的差别、厂商为何选 MoE（以小米 MiMo 为例） | [查看](/tinyllm/notebooks/mixture-of-experts) |
| [第 27 章 · 自回归生成](./generation.md) | 温度、top-k 与 top-p、重复惩罚、随机种子与停止条件；把格式写进掩码的约束解码，同一批请求格式合法率从 0/12 到 12/12 | [查看](/tinyllm/notebooks/generation) |
| [第 28 章 · 推理效率](./inference-efficiency.md) | prefill 与 decode 两段的耗时分开量；KV cache 省下的投影行数与缓存字节数；TTFT、TPOT、ITL、E2EL 与 goodput；chunked prefill 与一次算完逐元素一致 | [查看](/tinyllm/notebooks/inference-efficiency) |
| [第 29 章 · 注意力内核与算子融合](./attention-kernels.md) | 用挂在算子分发上的记账员量出朴素注意力的峰值与读写；手写 online softmax 与分块注意力，和 SDPA 对齐；块大小与 K、V 重读；反向只存每行一个 lse；torch.compile 把一层 37 个算子融合成 6 个内核 | [查看](/tinyllm/notebooks/attention-kernels) |
| [第 30 章 · 量化](./quantization.md) | 对称与非对称量化；按张量、按通道、分组的误差与位数；INT8/INT4 在 3 个种子上的损失、KL 与一致率；嵌入表最敏感；激活离群通道与 SmoothQuant；KV cache 量化；真实模型的体积与带宽上限 | [查看](/tinyllm/notebooks/quantization) |
| [第 31 章 · 投机解码](./speculative-decoding.md) | 可以回滚的 KV cache；起草 → 一次前向验证 → 接受到第一处不同，输出与普通贪心逐 token 相同（assert 检查）；按目标蒸馏的草稿把接受率从 0.37 提到 0.45；γ 与 τ 的公式；拒绝采样保持分布（20 万样本与玩具模型的精确分布核对）；加速比 τ/(1+γc)，CPU 上草稿太贵反而变慢；各种草稿来源的对照 | [查看](/tinyllm/notebooks/speculative-decoding) |
| [第 32 章 · 批处理与调度](./batching.md) | 左补齐的掩码与位置（RoPE 下列号也对、不遮 pad 就错）；按槽位组织、首尾相接的最小连续批处理引擎，所有调度下输出与单独跑逐 token 相同；同一份请求流上静态、动态、连续三种批法的 TTFT、TPOT、吞吐与白算比例；分块 prefill 消除卡顿；按 goodput 选批大小 | [查看](/tinyllm/notebooks/batching) |
| [第 33 章 · KV 显存管理：分页与前缀缓存](./kv-memory.md) | 块池与块表，分页后与连续存储逐 token 相同；同一份请求流上量出按上限预留只有三分之一位置存着 K、V；省下的显存加并发反而让 goodput 归零，限住并发才翻倍；按块哈希的前缀缓存（系统提示词、多轮对话）、fork 与写时复制、抢占与重算；四种淘汰策略的命中率；offloading 与重算的估算 | [查看](/tinyllm/notebooks/kv-memory) |
| [第 34 章 · 推理优化：逐项对照与推理服务](./inference-optimization.md) | 第 30～33 章的优化装进同一个可开关的引擎，任何组合下输出与对应模型的贪心输出逐 token 相同；一次只打开一项与全部打开再去掉一项两组对照，收益不能相加（前缀缓存、投机的排序翻转）；4 个实例上四种路由，前缀优先须加负载上限；标准库写的 OpenAI 兼容服务：SSE 流式、`DecodeStream`、/metrics、优雅退出 | [查看](/tinyllm/notebooks/inference-optimization) |
| [第 35 章 · 退火与数据配比](./annealing.md) | WSD 稳定段只训一次、从检查点分叉退火（分叉时要复制优化器状态）；衰减段混入 0%～100% 的高质量诗，3 个种子：10%～20% 时高质量验证好 0.03～0.04、普通验证几乎不掉；高质量数据重复越多收益越小、十几遍以上变差；早期检查点上挑出的最佳配比和最终一致；三次退火的汤不如一次更长的衰减 | [查看](/tinyllm/notebooks/annealing) |
| [第 36 章 · 长上下文扩展](./long-context.md) | 用“每一维在训练长度内转几圈”解释外推为什么失败；从 64 扩到 256，直接外推、位置插值、调大 base、YaRN 各在不训练和训 150 步时的按位置损失与检索准确率；不训练时 YaRN 的检索优势几乎全来自温度；扩展数据里只有近处依赖时损失一模一样、直接外推的远距离检索却掉了 | [查看](/tinyllm/notebooks/long-context) |
| [第 37 章 · 继续预训练与灾难性遗忘](./continued-pretraining.md) | 只在五言上训过的模型改喂七言：十步之内遗忘过半；回放 0%～50% 画出学会与遗忘的权衡曲线；遗忘的 63%～81% 来自标点和 `<eos>`（格式）；学习率峰值与从头一起训的对照 | [查看](/tinyllm/notebooks/continued-pretraining) |
| [第 38 章 · 指令微调](./instruction-finetuning.md) | 对话模板与特殊 token；只在回答上算损失的掩码；程序判分的指令集（体裁、首字、按时停下）；3 个种子从基座的 0 到全部照做 0.52～0.58；全 token 损失、去掉 `<eos>`、推理少了 `<assistant>` 三个对照 | [查看](/tinyllm/notebooks/instruction-finetuning) |
| [第 39 章 · 参数高效微调（LoRA）](./lora-finetuning.md) | 手写 LoRA 线性层（B 为 0 起步、α/r 缩放）；全参数与 r=4、r=32 的效果与遗忘；新特殊 token 为什么要放开嵌入行；合并误差 7.6e-6；梯度与优化器状态的显存账，7B 模型约 100 GiB 对 13 GiB | [查看](/tinyllm/notebooks/lora-finetuning) |
| [第 40 章 · 蒸馏与合成数据](./distillation.md) | 同样的数据和步数下软标签、硬标签、老师写的诗三种学法（3 个种子）；训得更久时软标签不过拟合；温度与只留前 k 个概率的代价 | [查看](/tinyllm/notebooks/distillation) |
| [第 41 章 · RLHF：奖励模型与 PPO](./rlhf.md) | 程序评审造偏好数据；Bradley–Terry 奖励模型（留出 65%）；策略、参考、奖励、价值四个模型的 PPO；奖励模型的分涨到 10、评审的分只在有 KL 时提高，没有 KL 时变成同一个字的堆砌 | [查看](/tinyllm/notebooks/rlhf) |
| [第 42 章 · DPO：直接偏好优化](./preference-alignment.md) | 从 RLHF 目标推出 DPO 损失；同一份偏好数据上和 PPO 对照；β 太小时评审分一路掉到 0、选中回答的概率一起下降；加 NLL 保住首字；隐含奖励的准确率 | [查看](/tinyllm/notebooks/preference-alignment) |
| [第 43 章 · GRPO 与可验证奖励](./grpo.md) | 用拼音判定押韵当奖励；组内平均当基线的 GRPO；3 个种子的合格率都是先平台、后突变，从 0.16 到 0.75～0.92，却全靠同字押韵；补严规则后平台更长，学会的是“只押 eng 一个韵”；强化学习放大已有倾向，首字和原有能力一起丢掉 | [查看](/tinyllm/notebooks/grpo) |
| [第 44 章 · LLM 和 Agent 的交互](./llm-agent-interaction.md) | 把从零训练的 TinyLLM 接到 learn-agent-rust 专题 3 的 Agent 上：对话模板加 `<system>`/`<tool>`/`<call>`，服务端把 `<call>` 后的 JSON 解析成 `tool_calls`，照 Rust 代码写的 Agent 校验协议、参数和预算；经真 HTTP 跑通两次往返；工具结果换键顺序、系统策略多一句时小模型会坏在哪里；上下文预算与外部记忆 | [查看](/tinyllm/notebooks/llm-agent-interaction) |
| [第 45 章 · KV 缓存压缩：量化、淘汰与跨层共享](./kv-compression.md) | K 的大通道与 V 不同；KIVI 式“K 按通道、V 按 token、攒满一组才量化”，INT2 时损失增量从 0.080 降到 0.009（残差窗口和按通道分组各有贡献）；用掩码模拟只留最近、StreamingLLM、H2O 三种淘汰，预算紧时最近的 token 最要紧；从头训练跨层共享（CLA）与 GQA，缓存减半只多约 0.01，不训练直接借用多 0.705 | [查看](/tinyllm/notebooks/kv-compression) |
| [附录 A · 真实大模型事故簿](./incidents.md) | TinyLLM 为什么踩不到大模型的坑（六个“放大器”）；PaLM 的损失尖峰、OPT 的训练日志、Llama 3 的 419 次中断、Kimi K2 的 QK-Clip、DeepSeek-V3 的 FP8 累加、梯度累积的分母、BF16 下的 RoPE、温度为 0 也不可复现、MiniMax-M1 的训推不一致、MoE 路由与熵坍缩，各自的经过、原因、修法和对应章节 | — |
| [附录 B · 小模型复现：数值与表示](./incidents-numerics.md) | BF16 下 RoPE 的位置失真；残差流里的“标点维度”（中位数的 17～28 倍）与落在标点上的注意力；189 个从没见过的 token 的嵌入挤在一起；单独算和拼批算差最后几位，多近的平局会被翻过来 | [查看](/tinyllm/notebooks/incidents-numerics) |
| [附录 C · 小模型复现：训练过程](./incidents-training.md) | Adam 的 ε 要和梯度的典型大小比；嵌入做不做 weight decay 在小模型上看不出差别；在权重、梯度、激活上翻转一位会留下什么痕迹，“跳过非有限步”能救哪一种 | [查看](/tinyllm/notebooks/incidents-training) |
| [附录 D · 小模型复现：强化学习](./incidents-rl.md) | GRPO 里熵几十步塌到接近 0、模型学会“年年年年”；采样端用 BF16 输出层、INT8、INT4 时两边概率差多少，回答变长后怎样连乘放大；不一致的采样端加不加 TIS | [查看](/tinyllm/notebooks/incidents-rl) |

## 课程路线 {#roadmap}

### 第一部分 · 先跑起来

用最短的代码看到完整流水线。

- [第 1 章 · 先跑通一个最小 TinyLLM](./first-run.md)

### 第二部分 · 背景知识

动手搭模型之前的两样准备：张量与自动求导这门“工具”，以及大模型架构从 Transformer 到今天的来龙去脉。

- [第 2 章 · 张量与自动求导](./tensors-and-autograd.md)
- [第 3 章 · 架构演进：从 Transformer 到 GPT 再到今天](./architecture-evolution.md)

### 第三部分 · 沿数据流搭模型

顺着总图从上往下：文字变编号、编号变向量、注意力让向量互相看见、前馈层各自加工，最后装进 Block。

- [第 4 章 · 文本与词元化](./tokenization.md)
- [第 5 章 · 词嵌入与输出层](./embeddings-and-output.md)
- [第 6 章 · 自注意力](./self-attention.md)
- [第 7 章 · 位置表示](./position-encoding.md)
- [第 8 章 · 激活函数与门控前馈层](./activations-and-ffn.md)
- [第 9 章 · Transformer Block](./transformer-block.md)

### 第四部分 · 让深层网络训得动

Block 一叠深就训不动。残差、初始化、归一化三件工具解决这个问题，再组装出完整的 TinyLLM。

- [第 10 章 · 初始化与残差路径](./initialization-and-residuals.md)
- [第 11 章 · 归一化](./normalization.md)
- [第 12 章 · 完整 TinyLLM](./tinyllm-model.md)
- [第 13 章 · TinyLLM 在 GPU 上完整实现](./gpu-training.md)：同一份代码放大配置，在 GPU 上完整训练，并点出后面要做的 GPU 优化

### 第五部分 · 预训练：数据与训练

在海量文本上做下一个 token 预测，这就是预训练。数据、目标函数、优化器、学习率、正则化、精度与训练诊断，再把这些超参数放在一起系统地调；然后决定模型做多大（缩放定律），最后把模型做大：大规模训练的稳定性与稀疏专家（MoE）。

- [第 14 章 · 语料与数据管线](./data-pipeline.md)
- [第 15 章 · 语言模型目标函数](./language-model-loss.md)
- [第 16 章 · 优化器](./optimizers.md)
- [第 17 章 · 学习率策略](./learning-rate.md)
- [第 18 章 · 正则化与泛化](./regularization.md)
- [第 19 章 · 数值精度与混合精度](./precision.md)
- [第 20 章 · 梯度稳定与累积](./gradient-stability.md)
- [第 21 章 · 训练循环与检查点](./training-loop.md)
- [第 22 章 · 训练诊断与评估](./training-evaluation.md)
- [第 23 章 · 超参数与自动化调参](./hyperparameter-tuning.md)
- [第 24 章 · 缩放定律与算力预算](./scaling-laws.md)
- [第 25 章 · 大规模训练稳定性](./large-model-stability.md)
- [第 26 章 · 稀疏专家（MoE）](./mixture-of-experts.md)

### 第六部分 · 推理

模型训好以后怎样用、怎样用得省。前五章只看一个请求：每一步怎样选字，怎样不重算前文，注意力内核为什么快，怎样少搬字节，怎样少走几步。后三章处理很多请求同时来的情况：怎样排进同一批，显存里的 KV 怎样分配和复用，最后把各项优化逐一对照，并接上服务。

- [第 27 章 · 自回归生成](./generation.md)
- [第 28 章 · 推理效率：prefill、decode 与 KV cache](./inference-efficiency.md)
- [第 29 章 · 注意力内核与算子融合](./attention-kernels.md)
- [第 30 章 · 量化](./quantization.md)
- [第 31 章 · 投机解码](./speculative-decoding.md)
- [第 32 章 · 批处理与调度](./batching.md)
- [第 33 章 · KV 显存管理：分页与前缀缓存](./kv-memory.md)
- [第 34 章 · 推理优化：逐项对照与推理服务](./inference-optimization.md)

### 第七部分 · 中训练

预训练产出的基础模型，往往还要再训一段才交给后训练：在学习率衰减段换上更高质量的数据，把上下文拉长，补上新领域。训练目标仍然是下一个 token 的交叉熵，数据量比预训练少得多、比后训练多得多。很多技术报告把这一段写成“预训练的后几个阶段”，发布出来的 base 模型通常已经包含它。

- [第 35 章 · 退火与数据配比](./annealing.md)
- [第 36 章 · 长上下文扩展](./long-context.md)
- [第 37 章 · 继续预训练与灾难性遗忘](./continued-pretraining.md)

### 第八部分 · 后训练

在基础模型上换数据、换目标继续训练，让它会按对话格式回答、符合人的偏好、学会推理：指令微调、参数高效微调、从大模型蒸馏，再用 RLHF、DPO、GRPO 对齐。

- [第 38 章 · 指令微调](./instruction-finetuning.md)
- [第 39 章 · 参数高效微调（LoRA）](./lora-finetuning.md)
- [第 40 章 · 蒸馏与合成数据](./distillation.md)
- [第 41 章 · RLHF：奖励模型与 PPO](./rlhf.md)
- [第 42 章 · DPO：直接偏好优化](./preference-alignment.md)
- [第 43 章 · GRPO 与可验证奖励](./grpo.md)

### 第九部分 · 应用

模型参数不动，靠往上下文里放信息让它更有用。

- [第 44 章 · LLM 和 Agent 的交互](./llm-agent-interaction.md)

### 第十部分 · 推理专题

在推理部分之外，补上让每个 token 的缓存本身变小的几类做法。

- [第 45 章 · KV 缓存压缩：量化、淘汰与跨层共享](./kv-compression.md)

### 附录 · 真实大模型的坑

TinyLLM 太小，真实大模型训练和部署里的很多坑它踩不到。附录 A 按事故讲经过与修法，B～D 在小模型上把能复现的部分量出来。

- [附录 A · 真实大模型事故簿](./incidents.md)
- [附录 B · 小模型复现：数值与表示](./incidents-numerics.md)
- [附录 C · 小模型复现：训练过程](./incidents-training.md)
- [附录 D · 小模型复现：强化学习](./incidents-rl.md)

## 贯穿全书的主线选择 {#mainline-choices}

每章结尾都有一节“本章结论：TinyLLM 的选择”，回答三个问题：**主线具体选什么、为什么、什么情况下换方案**。下表把它们汇总在一起。这是从零训练一个小型、稠密、Decoder-only 语言模型的教学基线，不是“所有现代大模型的唯一最优配方”；规划章节的选择还要用相同数据、参数预算和训练条件验证。

<details>
<summary>展开全书主线选择汇总表（45 行）</summary>

| 章节 | 主线选择 | 主要理由与调整条件 |
| --- | --- | --- |
| [1 先跑通](./first-run.md) | 一个文件跑通字符级小模型：字符编号、可学习位置向量、3 层 Pre-RMSNorm Block、AdamW | 先看到完整流水线和损失曲线，再逐章替换成正式方案；它只用于建立整体印象，不是后续章节的基线配置。 |
| [2 自动求导](./tensors-and-autograd.md) | 用 PyTorch autograd 训练，手算小例子核验 | 保留正确的计算图；手写反传用于理解和梯度检查。 |
| [3 架构演进](./architecture-evolution.md) | 采用第二代的现代稠密解码器：只有解码器，因果注意力配 RoPE，Pre-Norm RMSNorm，SwiGLU | 每个零件都能在小模型上单独验证，也是第三代模型的骨架；MoE、混合注意力等放到后面的专题里对照。 |
| [4 词元化](./tokenization.md) | 训练可逆的字节级 BPE，固定特殊 token 协议 | 未见字符可退回字节；词表大小需按语种、语料和序列长度权衡。 |
| [5 嵌入与输出](./embeddings-and-output.md) | 可学习 token embedding；教学小模型先共享输入嵌入与输出权重 | 减少词表相关参数；若预算充足或共享约束影响效果，再试独立输出层。 |
| [6 自注意力](./self-attention.md) | 因果掩码的缩放点积注意力；先实现 MHA，再按推理预算切换 GQA | MHA 便于核对形状，GQA 可减少 KV cache；两者的头数与质量需一起验证。 |
| [7 位置表示](./position-encoding.md) | 对 Q/K 使用 RoPE | 把位置信息放进注意力计算；超过训练上下文不能只靠 RoPE 自动保证质量，须专门验证或扩展训练。 |
| [8 激活与 FFN](./activations-and-ffn.md) | 无偏置 SwiGLU：SiLU 门控，门控宽度先取约 `8d/3` | 相近参数预算下比较门控与普通 `4d` FFN；若追求最少算子或复现旧架构，可选 GELU/ReLU 普通 FFN。 |
| [9 Transformer Block](./transformer-block.md) | 注意力和 SwiGLU 各有一次 Pre-RMSNorm 与残差加法 | 保留直接的残差梯度路径；复杂的额外归一化只在诊断有需求时加入。 |
| [10 初始化与残差](./initialization-and-residuals.md) | 线性层先用 Xavier normal，嵌入用标准差 `1/√d` 的零均值正态；注意力输出和 FFN 输出投影再乘 `1/√(2L)`；采用 Pre-Norm 与两次残差相加 | 随机权重打破对称，较小的初始残差更新抑制深度累积。代理模型 8 层、3 个种子：缩放让初始残差流不随深度增长（24 层 27.8 倍降到 3.5 倍），验证损失低约 0.33；仍需结合激活 RMS 与梯度诊断。 |
| [11 归一化](./normalization.md) | 每个注意力/前馈子层前用 RMSNorm，末尾再用一次 RMSNorm | 控制每个 token 的尺度，计算较简洁；若注意力分数失控，再评估 QK Norm；极深 Post-Norm 结构另研究 DeepNorm。 |
| [12 完整模型](./tinyllm-model.md) | 稠密 Decoder-only Transformer，最后 RMSNorm 接词表 logits | 先形成可训练、可生成的闭环；MoE 作为对照变体放在[第 26 章](./mixture-of-experts.md)。 |
| [13 GPU 完整实现](./gpu-training.md) | 同一份模型代码只改配置，在 GPU 上用 BF16 autocast、SDPA 注意力和 AdamW 完整训练 | 先保证结果与 CPU 基线口径一致，再逐项打开 GPU 优化；每一项都要单独测吞吐和显存，不叠加后再归功于某一项。 |
| [14 数据](./data-pipeline.md) | 逐条规则清洗，先归一化（繁转简）再去重，用字二元组重合度去近重复；按正文哈希固定划分，划分后再做泄漏检查；整个训练集预先分词、拼成用 `<eos>` 隔开的 token 流 | 哈希划分不随语料增减而变；不补齐、不浪费计算。长文档或多轮训练时再评估文档掩码与按轮打乱；混合比例取决于任务与语料质量。 |
| [15 损失](./language-model-loss.md) | 下一个 token 的交叉熵，`F.cross_entropy` 直接吃原始 logits，按有效 token 数平均；`<eos>` 计入，`<pad>` 用 -100 屏蔽；梯度累积先求和、最后除以总有效 token 数；不用 label smoothing | 与自回归生成目标一致，分母不随 batch 切法变化；指令微调只算回答部分，模型放大、换低精度后再考虑 z-loss。 |
| [16 优化器](./optimizers.md) | AdamW，学习率先在 1e-3～1e-2 之间扫；矩阵权重 `weight_decay=0.1`，归一化权重及偏置不衰减 | 代理模型 3 个种子：调好学习率后 AdamW 4.806、Adam 4.810，SGD+Momentum 5.104；同样写 0.1，Adam+L2 坏到 6.268，系数不能互换；分组与否差别在噪声内。状态内存不足再比较 Adafactor 等。 |
| [17 学习率](./learning-rate.md) | 按优化器步调度：线性 warmup 后默认 WSD（最后约 20% 线性降到 0）；总步数确定、只训练一次时也可用 warmup + 余弦降到峰值的 10%；加衰减后重新调峰值 | 代理模型 3 个种子：衰减要配更高峰值才有好处，WSD 最好，去掉 warmup 变差；WSD 便于从检查点继续训练。换 batch 或宽度要重扫峰值。 |
| [18 正则化](./regularization.md) | 主线预训练不加 dropout、不用 label smoothing；AdamW 对矩阵权重保留 `weight_decay=0.1`；按验证损失保留最好的检查点，测试集只报告一次 | 代理模型 3 个种子：300 首诗过 20 遍时，weight decay 3 与 dropout 0.3 明显改善，但不如把数据翻两番；全部数据只过一遍时，同样的手段都变差。数据有限、多遍训练或微调时，先加数据，再按 1/(lr·wd) 调 weight decay、试 dropout。 |
| [19 精度](./precision.md) | 支持时用 BF16 autocast，主权重和优化器状态留在 FP32，关键归约保持稳定实现；否则用 FP32 | 代理模型 3 个种子：BF16 autocast 与 FP32 损失范围重叠；参数本身存成 BF16 时每步 16%～19% 的更新被舍入吞掉，衰减段末尾 54%。缺 BF16 且需 FP16 时再配合 GradScaler。 |
| [20 梯度](./gradient-stability.md) | 每个优化器步按全局范数裁到 1.0 并记录裁剪前范数；梯度累积时只在累积完以后裁剪、更新、推进调度器各一次；优先 BF16，FP16 才用 `GradScaler` 且先 `unscale_` 再裁剪 | 代理模型 3 个种子：AdamW 下阈值几乎不影响结果，但裁剪能完全挡住一次 1000 倍的梯度尖峰；累积写错时最终损失看不出来，要用一步对拍检查。用 SGD 时阈值直接决定步长，要和学习率一起调。 |
| [21 训练循环](./training-loop.md) | 每步 `zero_grad → 前向 → backward → 裁剪 → optimizer.step → scheduler.step`，用 progress（step、epoch、epoch 内 batch 数）记进度；数据顺序只由 (种子, epoch) 决定，DataLoader 用自己的 generator；检查点存模型、优化器、调度器、进度、随机数状态与配置，先写临时文件再替换 | 代理模型单种子：完整恢复与一口气训完逐位相同；缺任何一样都会偏离，缺调度器还会让 WSD 衰减段消失。GPU 上另存每张卡的随机数状态，需要逐位复现时打开确定性算法。 |
| [22 评估](./training-evaluation.md) | 训练前先跑初始损失 ≈ ln V、因果性测试、单 batch 过拟合（用同一份训练代码）；训练中记训练/验证损失、梯度范数与学习率；训练后看固定提示词的生成样例和简单结构指标；比较模型时在同一验证集上配对 bootstrap，并结合多个种子 | 代理模型单种子：6 个 bug 没有一项检查能全部抓住，训练前三项几秒内抓住其中 4 个；有 bug 的验证损失可以比正确代码低几十倍；配对后差的区间约为单独区间的八分之一。阈值随模型和训练时长重定。 |
| [23 调参](./hyperparameter-tuning.md) | 先用 3～5 个种子量噪声底线，小于约 2σ 不算改进；预算先给学习率（连同 batch 与步数），再确认 warmup、weight decay，β2 与衰减比例用默认值；自动搜索用随机搜索，配置多时用逐轮淘汰并在 WSD 峰值阶段分叉衰减后比较；赢家换新种子复核，测试集只报告一次 | 代理模型：学习率偏离 26.5σ、batch 16.3σ，β2 与衰减比例在 1.2σ 以内；同预算下随机搜索与逐轮淘汰好于网格，但复核后都没有可靠地超过第 17 章的主线。大模型上数值要重扫或改用 μP（第 25 章）。 |
| [24 缩放定律](./scaling-laws.md) | 训练算力按 6ND 估，N 算上输出层（共享权重时就是全部参数）；在 3 档以上的小算力上各训一串宽度，每个预算都衰减完、学习率随宽度调，用 IsoFLOP 抛物线找最低点并按幂律外推；要大量部署时选比算力最优小一些、训得更久的模型 | 代理模型单种子：6ND 与实测差 0.3%，不算嵌入少算一半多；最优参数量 ∝ C^0.29，每个参数 10～17 个 token；趋势外推误差 5%，最低点附近参数差 1.5 倍损失只差约 0.02；不算嵌入的记账把指数推到 0.38。换数据、架构要重测，长序列另算注意力，MoE 按激活参数算。 |
| [25 大规模稳定性](./large-model-stability.md) | 主线保持 Pre-RMSNorm 与残差输出缩放，记录注意力分数与输出 logits 的尺度；放大时先加 QK Norm，跨宽度迁移学习率时整套采用 μP，输出 logits 漂移或低精度时再加 z-loss；显存不够按激活重计算 → ZeRO-1/2 → FSDP → 张量并行的顺序考虑 | 代理模型单种子：大学习率下 QK Norm 让 5 个学习率上的平均验证损失从 5.304 降到 5.034，主线学习率上无差别；SP 最佳学习率随宽度从 3e-2 移到 3e-3，μP 都是 1e-2；重计算省九成激活、梯度逐位相同。 |
| [26 MoE](./mixture-of-experts.md) | 主线保持稠密；MoE 作为对照变体，前馈层换成路由器加 SwiGLU 专家、选 top-k、按归一化分数加权，负载均衡用无辅助损失的偏置；已有稠密模型时先用稀疏升级 | 代理模型 3 个种子：MoE 与激活参数相同的稠密模型打平，优势要在数据多、模型大时才显现；偏置均衡把最忙专家从 44% 压到 14%；稀疏升级输出与稠密只差 3.3e-6。显存看总参数、速度看激活参数：端侧选稠密，云端高并发选 MoE。 |
| [27 生成](./generation.md) | 可复现评估用贪心解码；开放式生成提供温度与 top-p，并固定种子 | 评估稳定，交互时可调多样性；采样参数需随任务调节。 |
| [28 推理效率](./inference-efficiency.md) | 自回归 decode 用 KV cache，分别测 prefill 与 decode；注意力用 PyTorch 的缩放点积注意力接口 | 避免每步重算前缀；长上下文和并发会增加显存，必要时配合 GQA。报告以“前向次数、投影行数、缓存字节”这类与硬件无关的量为主，墙钟时间标注环境。 |
| [29 注意力内核](./attention-kernels.md) | 注意力调用 `F.scaled_dot_product_attention`，让 PyTorch 选 FlashAttention 一类的分块内核；逐元素小算子交给 `torch.compile` 融合；手写的朴素与分块版本只用于理解和核对 | 长度 4096 时朴素写法峰值 536 MiB、读写 2120 MiB，SDPA 峰值 2.06 MiB；分块读写约 $T^2 d/B$，块大小受片上存储限制。需要 SDPA 不支持的掩码时换可编程内核或数学实现，先核对结果再在 GPU 上测速度与显存。 |
| [30 量化](./quantization.md) | 训练和评估不量化；部署受限时先做 INT8 按通道的权重量化，再到 INT4 分组 32（输出层和嵌入表保留高精度）；KV cache 先 INT8 | 3 个种子：INT8 损失变化在 ±0.0002 以内；INT4 按张量涨 0.032，分组 32 只涨 0.008；KV INT4 涨 0.004。要压到 4 位以下或要求更高时换 GPTQ、AWQ 等带校准的方法；速度要在有整数内核的硬件上测。 |
| [31 投机解码](./speculative-decoding.md) | 默认不开；保留可回滚的 KV cache、“起草 → 一次前向验证”的循环和“输出与普通贪心逐 token 相同”的断言；零成本的“在已有文本里查”可以打开 | 3 个草稿种子：蒸馏草稿贪心 α≈0.45、采样 α≈0.77（与 Σmin(p, q) 一致）；CPU 上草稿成本 c≈0.5，模型草稿实测变慢，文本里查约快 1.1 倍（单种子）。GPU 上单请求、c 在 0.1 以下时才值得用，批量大时要重算。 |
| [32 批处理](./batching.md) | 连续批 + 分块 prefill：每个请求一个槽位，新 token 首尾相接、注意力按请求分开；每次前向先给 decode、剩余额度按到达顺序给提示词，额度明显大于最大并发数；批大小按 SLO 下的 goodput 选 | 成本模型、3 份请求流：重负载下连续批 TTFT 中位约为静态批的五分之一、吞吐高约一半，静态批约三分之一位置陪跑；分块把最长卡顿从约 4 降到 1；过载时 goodput 在 B=8～16 最高。时间不是 GPU 实测，KV 按最大长度预留，显存问题留给第 33 章。 |
| [33 KV 显存管理](./kv-memory.md) | 块池 + 块表（块大小 16），按需追加；前缀缓存只登记写满的块、键为链式哈希，引用计数到 0 的块留着、按 LRU 从尾部淘汰；fork 共享写满的块、写时复制最后一块；并发上限按 goodput 单独设，显存不够时抢占并重算 | 分页与连续存储逐 token 相同；3 份请求流上按上限预留只有 33% 的位置存着 K、V，块大小 8 时 86%；一半显存 goodput 不变，不限并发 goodput 掉到 0.17，并发限 12 时翻倍；系统提示词命中 79%，多轮对话 37%，中等显存时 LRU 比 FIFO 高 5～7 个百分点。时间用成本模型，offloading 只做估算。 |
| [34 推理优化](./inference-optimization.md) | 连续批（最多 12 个）+ 分块 prefill（额度 32）+ 分页（块大小 8）+ 前缀缓存 + INT8 权重，批处理时不开投机；多实例用“前缀优先 + 负载上限”路由；服务由一个线程独占模型，提供 OpenAI 兼容接口、SSE 流式、指标和优雅退出 | 成本模型、两份过载请求流各 3 个种子：单独打开只有连续批有数量级提升；全部打开再去掉一项时，去掉前缀缓存让系统提示词流 goodput 从 9.75 掉到 1.66，去掉投机反而变好；本章的选择是基线的一百倍以上。选择没有留出验证，INT8 只按字节数折算，服务未压测。 |
| [35 退火与数据配比](./annealing.md) | WSD 的衰减段（总步数的 20%）每个 batch 约 10% 来自高质量数据，重复遍数控制在 5 遍以内；先在稳定段中途的检查点上分叉比较退火数据，再在最终检查点抽查；分叉时复制优化器状态；多余算力先拉长衰减段，不做汤 | 代理模型 3 个种子：衰减本身降 0.13，p=10% 再让高质量验证降 0.030～0.035、普通验证只升 0.003～0.008；p≥30% 开始背题；三个分叉点上 10% 都优于 0%。高质量与普通都是唐诗，三个种子共用一个数据顺序，阈值和规模有关。 |
| [36 长上下文](./long-context.md) | YaRN（带温度，α、β 按训练长度调）扩到目标长度，再用含真正远距离依赖的长序列训一小段；同时看按位置的损失和不同距离的检索准确率 | 代理模型 3 个种子、64→256：不训练时 YaRN 在 240 距离检索 0.93（去掉温度 0.53），直接外推 0.23；训 150 步后都全对，直接外推损失略低；扩展数据只有近处依赖时损失不变、直接外推远距离检索掉到 0.81～0.95，YaRN 不受影响。检索任务是合成的，规模远小于真实扩展。 |
| [37 继续预训练](./continued-pretraining.md) | 学习率重新升到原峰值的约三分之一再线性降到 0，回放 10%～30% 旧数据；新数据少时控制重复遍数；评估同时看新旧领域，并把旧领域损失拆成格式和内容 | 代理模型 3 个种子、五言→七言：不回放时五言升 1.18、七言降 1.35；回放 5%～50% 把遗忘压到 0.69～0.10；遗忘的 63%～81% 是格式；从头一起训几乎不忘但新领域学得少。新数据只有旧数据的 8.5%。 |
| [38 指令微调](./instruction-finetuning.md) | 对话模板 `<user>指令<assistant>回答<eos>`，两个角色标记是特殊 token；只在回答和 `<eos>` 上算损失；学习率峰值 3e-3、1500 步；推理用同一模板，评估用程序判分的指令集并同时看预训练验证损失 | 代理模型 3 个种子：基座一条不合格，SFT 后全部照做 0.52～0.58、首字对 0.34～0.45；全 token 损失首字对 0.24、验证损失 4.928（只算回答 0.39、4.640）；去掉 `<eos>` 98% 停不下；推理少了 `<assistant>` 首字对 0。指令只有体裁和首字两类。 |
| [39 LoRA](./lora-finetuning.md) | 小模型先全参数微调；显存受限或要维护多套微调时用 LoRA：全部线性层、B 为 0 起步、α=2r、学习率更大，新特殊 token 放开嵌入行，训完合并 | 一个种子：全参数首字对 0.39，LoRA r=4/r=32 为 0/0.05，放开新 token 后 0.21；LoRA 忘得少（验证损失升 0.20～0.28 对 0.335）；合并误差 7.6e-6；7B 估算约 100 GiB 对 13 GiB。小模型上 LoRA 的容量不够。 |
| [40 蒸馏](./distillation.md) | 有同词表的大模型时用软标签蒸馏（前向 KL、温度 1、完整分布、老师现算）；只有 API 时退回序列级蒸馏，先确认老师的数据比真实数据好 | 3 个种子、同样数据和步数：软标签 4.471、硬标签 4.675、老师写的诗 4.761；1800 步时 4.371 对 4.613；温度 2 变差；只留前 8 个概率训坏（6.327，真实字只有 43% 落在前 8）。老师只比学生大一档。 |
| [41 RLHF](./rlhf.md) | 完整实现一遍：奖励模型从 SFT 初始化、Bradley–Terry 损失、留出报告准确率；PPO 四个模型、每 token 奖励带 −β·KL；评估要有奖励模型之外的独立评审；实际对齐用第 42、43 章 | 奖励模型留出 65%；β=0.05 时评审分 1.67→2.53，但 64% 的回答堆砌、首字对 0.42→0.13；β=0 时评审分掉到 0。评审是程序，偏好数据由它生成，一个种子。 |
| [42 DPO](./preference-alignment.md) | 偏好对齐用 DPO：参考模型是冻住的 SFT 模型，β=1（学习率 1e-3），损失加选中回答的 NLL，用独立评审定期检查并早停 | 同一份偏好数据：DPO 评审分 2.64、KL 17.4，PPO 2.53、29.4，DPO 不要奖励模型和采样；β=0.1 时评审分掉到 0、选中回答对数概率降 48.8；加 NLL 后只降 8.0、评审 1.94、首字对 0.24；隐含奖励留出 68%。一个种子。 |
| [43 GRPO](./grpo.md) | 有程序能判对错的任务时用 GRPO：每个提示采样 8 个，组内平均当基线、标准差归一化，保留 KL；规则堵住能想到的捷径，并监控规则之外的指标（多样性、原有能力）；按多个种子看平台期 | 3 个种子：押韵奖励 100 步合格 0.16→0.75～0.92，全是同字押韵；补严后 200 步不取巧的押韵 0.53～0.86，但全在 eng 一个韵组；首字对 0.45→0 附近，验证损失 4.64→5.3～7.1。押韵按普通话近似，3 个种子共用一个 SFT 模型。 |
| [44 LLM 与 Agent](./llm-agent-interaction.md) | 模型和 Agent 只通过 Chat Completions 的 JSON 交互：服务端用训练时的模板渲染，`<call>` 开头的输出解析成 `tool_calls`、id 由服务端生成，格式坏了原样返回；Agent 负责 Schema、id 配对、参数与权限校验、预算与停止，出错就停不重试；跨会话事实带来源存在模型外，检索后放回上下文 | 3 个种子：公开用例 4 条过 3 条，新组合的 README 0.84～0.88，没见过的词 0.28～0.29；工具结果换键顺序平均降到 0.58，系统策略多一句两个种子变成 0（其一是参数名写错，被 Agent 的校验拦下）。模型只学了一个任务、一个工具；Rust 程序未在沙箱里运行。 |
| [45 KV 缓存压缩](./kv-compression.md) | 缓存默认不压缩；要省时先用 INT8（GPU 上用 FP8）；4 位以下时 K 按通道、V 按 token，最近一段保留全精度；不把按重要性淘汰作为默认；新训练的模型要省更多缓存时，训练时就定下 GQA 或跨层共享 | 2 个种子：INT8 无损，INT4 两种分组都在 0.001 以内，INT2 按 token +0.080、加残差窗口 +0.019、KIVI +0.009；最多看 8 个 key 时 H2O +0.350、只留最近 +0.040；CLA、GQA 缓存减半各 +0.01（1 个种子），不训练直接借用 +0.705。上下文只有 64，假量化不测速度。 |

归一化、激活和位置编码的主线选择参考 [LLaMA](https://arxiv.org/abs/2302.13971) 与 [Llama 3](https://arxiv.org/abs/2407.21783) 的公开架构；门控前馈层见 [GLU 变体研究](https://arxiv.org/abs/2002.05202)，Pre-Norm 的初始化梯度分析见 [Xiong 等](https://arxiv.org/abs/2002.04745)。线性层的 Xavier 初始化见 [PyTorch 文档](https://docs.pytorch.org/docs/stable/nn.init.html)；残差投影按层数缩小借鉴 [nanoGPT 的具体实现](https://github.com/karpathy/nanoGPT/blob/master/model.py)，但这里从 Xavier 尺度出发，并非逐行复现 nanoGPT，更不是所有 LLM 共用的规则。GQA 的缓存权衡见 [GQA 论文](https://arxiv.org/abs/2305.13245)。

</details>

<details>
<summary>几组容易混淆的概念</summary>

* <strong>Pre-LN/Post-LN 是归一化放置方式</strong>，Residual Connection 是结构，RMSNorm 是具体归一化算法；三者可以组合，不应作为互斥选项。
* <strong>Weight Decay 与 L2 惩罚不总等价</strong>。特别是在 AdamW 中，权重衰减与梯度中的 L2 项是不同做法，课程会用参数更新算例对照。[PyTorch AdamW 文档](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW.html) 提供了算法定义。
* <strong>Label Smoothing、Early Stopping、Dropout 并非每个 LLM 预训练都必须采用</strong>；要结合目标函数、训练预算与验证策略判断。
* <strong>Gradient Scaling 是泛称，Loss Scaling 是其中用于缩放 loss/梯度的具体做法</strong>，在 FP16 混合精度训练中特别常见。梯度裁剪限制梯度范数，梯度累积合并多个 micro-batch；这三类操作的目的与调用顺序需要分别解释。
* <strong>BatchNorm/GroupNorm 值得对照学习</strong>，但本项目的 Decoder-only 主线优先理解逐 token 的 LayerNorm/RMSNorm；[PyTorch 归一化 API](https://docs.pytorch.org/docs/stable/nn.html#normalization-layers) 可用于检查各层统计维度。

数据去重和混合不只是加载技巧，也会影响语言模型质量与评估可信度，可参见 [Deduplicating Training Data Makes Language Models Better](https://arxiv.org/abs/2107.06499) 和 [DataComp-LM](https://arxiv.org/abs/2406.11794)。训练循环的基础调用顺序可参考 [PyTorch 官方优化教程](https://docs.pytorch.org/tutorials/beginner/basics/optimization_tutorial)。

</details>

## 写作与图表约定

正文配图是静态 SVG，由 `scripts/generate-tinyllm-figures.py` 生成；notebook 中的交互图表统一使用 **Plotly**。完整的写作规范见[课程写作规范](/guide/course-conventions)。
