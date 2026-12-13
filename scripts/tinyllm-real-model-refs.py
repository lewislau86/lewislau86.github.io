"""Generate the “在真实模型里” section of each TinyLLM chapter.

每章末尾有一小节，把本章写的零件对应到 Hugging Face transformers 里 Llama / Qwen 的真实实现，
并给出精确到行的链接。行号由本脚本从固定版本的源码里算出来（按类名、函数名定位），
正文里 `<!-- real-model:start -->` 与 `<!-- real-model:end -->` 之间的内容由它整段重写，不要手改。

用法（三步，目录可以换成别的）：

    python scripts/tinyllm-real-model-refs.py --fetch /tmp/tf   # 取源码：只下载 SPEC 里用到的文件
    python scripts/tinyllm-real-model-refs.py --check /tmp/tf   # 只检查每个名字找不找得到，不写文件
    python scripts/tinyllm-real-model-refs.py /tmp/tf           # 生成

--fetch 用 git 浅克隆固定版本 TAG，并把 sparse-checkout 设成 SPEC 里出现的文件（不用手写路径清单）；
后训练几章引用的 TRL、PEFT 也一并浅克隆到 <源码目录>/_repos/ 下（版本见 OTHER）；
目录已经是一个克隆时，只更新 sparse-checkout。新增 SPEC 条目或升级 TAG 后重新 --fetch 一次即可。

源码目录里缺文件时，脚本列出缺的文件并直接退出，不逐条报错。
其余找不到的名字不会中断脚本：其他条目照常生成，结束时列出全部问题并以状态码 1 退出。
已经有“在真实模型里”一节的章节，如果这次有条目找不到，保留原来的一节，不用残缺的版本覆盖。
"""

from pathlib import Path
import ast
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/tinyllm"
TAG = "v5.21"
BLOB = f"https://github.com/huggingface/transformers/blob/{TAG}/src/transformers/"
START, END = "<!-- real-model:start -->", "<!-- real-model:end -->"
REPO = os.environ.get("TINYLLM_TF_REPO", "https://github.com/huggingface/transformers.git")
# 后训练几章还引用 TRL、PEFT：SPEC 里写成 "trl:路径" / "peft:路径"，本地放在 <源码目录>/_repos/<名字>/ 下
OTHER = {
    "trl": ("v1.18.2", "https://github.com/huggingface/trl.git", "https://github.com/huggingface/trl/blob/v1.18.2/"),
    "peft": ("v0.22.0", "https://github.com/huggingface/peft.git", "https://github.com/huggingface/peft/blob/v0.22.0/"),
}


def split_file(file: str):
    """"trl:trl/x.py" → ("trl", "trl/x.py")；没有前缀的是 transformers 的 src/transformers/ 下的文件。"""
    if ":" in file and file.split(":", 1)[0] in OTHER:
        return tuple(file.split(":", 1))
    return "transformers", file


def local_path(base: Path, file: str) -> Path:
    repo, rel = split_file(file)
    return base / "src/transformers" / rel if repo == "transformers" else base / "_repos" / repo / rel


def blob_url(file: str) -> str:
    repo, rel = split_file(file)
    return BLOB + rel if repo == "transformers" else OTHER[repo][2] + rel

LLAMA = "models/llama/modeling_llama.py"
QWEN3 = "models/qwen3/modeling_qwen3.py"
QWEN35 = "models/qwen3_5/modeling_qwen3_5.py"

# 每章：导语，以及若干行 (本章的零件, 文件, 名字或 ("grep", 正则), 对照要点)
SPEC = {
    "first-run": ("第 1 章那个不到 100 行的模型，在真实代码里分散在几个类中，但流水线完全一样：", [
        ("整个模型：嵌入 → N 个 Block → 归一化 → 输出层", LLAMA, "LlamaForCausalLM", "`self.model` 就是 `LlamaModel`，后面接 `lm_head`；传入 `labels` 时顺便算损失"),
        ("主干的前向计算", LLAMA, "LlamaModel.forward", "查表、逐层调用 Block、最后一次 RMSNorm；多出来的是缓存和注意力掩码的准备"),
        ("逐个生成 token", "generation/utils.py", "GenerationMixin._sample", "每一步取最后一个位置的 logits、按概率抽一个、接到末尾，和第 1 章的 `generate` 一样，只是多了停止条件和缓存"),
        ("一步训练", "trainer.py", "Trainer.training_step", "前向算损失、反向求梯度；优化器的 `step()` 在外层训练循环里"),
    ]),
    "tensors-and-autograd": ("真实模型的代码里只写前向计算，反向传播全部交给 PyTorch 的自动求导：", [
        ("反向传播的入口", "trainer.py", ("grep", r"self\.accelerator\.backward\(loss"), "相当于本章的 `loss.backward()`；`modeling_llama.py` 整个文件里没有一行手写的求导"),
        ("一步训练", "trainer.py", "Trainer.training_step", "前向 → 损失 → backward，和本章的单参数例子是同一个骨架，只是参数有几十亿个"),
        ("梯度裁剪", "trainer.py", "Trainer._clip_grad_norm", "按全局梯度范数裁剪，第 20 章细讲"),
    ]),
    "architecture-evolution": ("第二代和第三代的区别，在 transformers 里就是两个 Block 类的区别：", [
        ("第二代：现代稠密解码器的 Block", LLAMA, "LlamaDecoderLayer", "每层都是完整注意力加 SwiGLU，TinyLLM 的主线就是它"),
        ("第三代：混合注意力的 Block", QWEN35, "Qwen3_5DecoderLayer", "`config.layer_types` 决定这一层用线性注意力（`linear_attn`）还是完整注意力（`self_attn`），对应本章的 3:1 混合"),
        ("线性注意力层", QWEN35, "Qwen3_5GatedDeltaNet", "Gated DeltaNet：在本章朴素线性注意力的基础上加了遗忘门和 delta 更新规则"),
        ("逐 token 更新状态", QWEN35, "torch_recurrent_gated_delta_rule", "一个 token 一个 token 地更新固定大小的状态，和本章 linear-attention 那段代码的写法二是同一个思路"),
    ]),
    "tokenization": ("真实模型的分词器由 Hugging Face tokenizers 库实现，和本章训练用的是同一个库：", [
        ("Qwen2 / Qwen3 的分词器", "models/qwen2/tokenization_qwen2.py", "Qwen2Tokenizer", "字节级 BPE，后端就是本章用的 `tokenizers`；特殊 token 和对话模板也在这里定义"),
        ("Qwen3.5 的分词器", "models/qwen3_5/tokenization_qwen3_5.py", "Qwen3_5Tokenizer", "同样基于 `tokenizers` 后端"),
    ]),
    "embeddings-and-output": ("本章的查表、输出层和权重共享，在真实代码里各有对应：", [
        ("词嵌入表", LLAMA, ("grep", r"self\.embed_tokens = nn\.Embedding"), "`nn.Embedding(vocab_size, hidden_size)`，和本章完全一样"),
        ("输出层与权重共享", LLAMA, "LlamaForCausalLM", "`lm_head` 是一个不带偏置的线性层；类属性 `_tied_weights_keys` 声明它可以和 `embed_tokens` 共享权重，是否共享由配置 `tie_word_embeddings` 决定"),
        ("语言模型损失", "loss/loss_utils.py", "ForCausalLMLoss", "把标签错开一位再算交叉熵，`ignore_index=-100` 的位置不计入，和本章的标签构造一致"),
    ]),
    "self-attention": ("本章的注意力在真实代码里分成两部分：投影与拆头在注意力类里，打分与加权求和在一个独立函数里：", [
        ("Q、K、V 与输出投影", LLAMA, "LlamaAttention", "`q_proj`、`k_proj`、`v_proj`、`o_proj` 四个线性层，拆成多头后交给下面的函数"),
        ("缩放点积注意力", LLAMA, "eager_attention_forward", "分数乘 `scaling`（就是 1/√d）、加上掩码、softmax、再乘 V；实际运行时通常换成 PyTorch 的 SDPA 或 FlashAttention"),
        ("GQA：几个头共用一组 K、V", LLAMA, "repeat_kv", "把较少的 K、V 头复制成和 Q 一样多"),
        ("QK Norm", QWEN3, ("grep", r"self\.q_norm = Qwen3RMSNorm"), "Qwen3 在算分数之前，对每个头的 q、k 各做一次 RMSNorm，即本章延伸一节的 QK Norm"),
    ]),
    "position-encoding": ("RoPE 在真实代码里分成“算角度”和“转 q、k”两步：", [
        ("预先算好每个位置的 cos、sin", LLAMA, "LlamaRotaryEmbedding", "`inv_freq` 就是本章的 θ_i = base^(-2i/d)；base 由配置 `rope_theta` 给出"),
        ("把维度分成两半", LLAMA, "rotate_half", "把前一半和后一半配成一对，本章是相邻两维配一对；两种都对，但加载权重时必须一致（见本章常见误区）"),
        ("旋转 q 和 k", LLAMA, "apply_rotary_pos_emb", "只转 q、k，不转 v，和本章一样"),
        ("扩展上下文：YaRN", "modeling_rope_utils.py", "_compute_yarn_parameters", "本章第 6 节提到的调整旋转频率的方法之一"),
    ]),
    "activations-and-ffn": ("本章的 SwiGLU 在 Llama 里叫 MLP，三个线性层一一对应：", [
        ("门控前馈层", LLAMA, "LlamaMLP", "`gate_proj` 对应本章的 `gate`、`up_proj` 对应 `value`、`down_proj` 对应 `down`；`act_fn` 由配置 `hidden_act` 决定，Llama 用 `silu`"),
    ]),
    "transformer-block": ("本章的 Pre-Norm 残差 Block 在 Llama 里几乎逐行对应：", [
        ("一个 Block", LLAMA, "LlamaDecoderLayer", "`residual = hidden_states` → `input_layernorm` → 注意力 → 加回；再 `post_attention_layernorm` → MLP → 加回，就是本章的两行"),
        ("叠起来", LLAMA, "LlamaModel.forward", "逐层调用 `decoder_layer`，最后再做一次 `self.norm`，和本章的 `TinyLLM.forward` 一样"),
    ]),
    "initialization-and-residuals": ("真实模型的默认初始化比本章的配方简单：", [
        ("默认初始化", "modeling_utils.py", "PreTrainedModel._init_weights", "线性层和嵌入一律用均值 0、标准差 `initializer_range` 的正态分布，不按宽度调整，也不对残差输出投影额外缩小"),
        ("标准差从哪里来", "models/llama/configuration_llama.py", ("grep", r"initializer_range: float"), "Llama 默认 0.02；本章第 1 节的实验说明了固定 0.02 会随宽度变化"),
        ("残差加法", LLAMA, "LlamaDecoderLayer.forward", "`hidden_states = residual + hidden_states` 出现两次，就是本章的两条残差"),
    ]),
    "normalization": ("RMSNorm 在真实代码里只有十几行：", [
        ("RMSNorm", LLAMA, "LlamaRMSNorm", "先转成 FP32 求均方根、归一化，再转回原来的精度乘 `weight`；没有减均值，也没有偏置"),
        ("放在哪里", LLAMA, "LlamaDecoderLayer", "`input_layernorm`、`post_attention_layernorm` 两处都在子层之前（Pre-Norm），`LlamaModel` 末尾还有一次 `norm`"),
        ("QK Norm", QWEN3, ("grep", r"self\.q_norm = Qwen3RMSNorm"), "Qwen3 额外对每个头的 q、k 做 RMSNorm"),
    ]),
    "tinyllm-model": ("本章拼出来的整机，在 transformers 里就是 Llama 的这几个类，结构一一对应：", [
        ("整机：主干 + 输出层", LLAMA, "LlamaForCausalLM", "`self.model` 是主干，后面接 `lm_head`；`_tied_weights_keys` 声明 `lm_head.weight` 可以指向 `embed_tokens.weight`，和本章的权重共享是同一件事"),
        ("主干的前向", LLAMA, "LlamaModel.forward", "查表 → 逐层调用 Block → 最后一次 `norm`；多出来的是位置编号、缓存和掩码的准备"),
        ("一个 Block", LLAMA, "LlamaDecoderLayer.forward", "`input_layernorm` → 注意力 → 残差相加，`post_attention_layernorm` → MLP → 残差相加，和本章 `Block.forward` 两行一样"),
        ("RoPE 的 cos/sin 表", LLAMA, "LlamaRotaryEmbedding", "按位置预先算 cos、sin，再交给每一层的注意力，对应本章的 `rope_tables`"),
        ("默认初始化", "modeling_utils.py", "PreTrainedModel._init_weights", "线性层和嵌入都用标准差 `initializer_range`（默认 0.02）的正态分布；本章按第 10 章改用 Xavier 和 `1/√d`，两者是不同的配方"),
    ]),
    "gpu-training": ("用 transformers 的 Trainer 在 GPU 上训练时，本章训练循环里的几件事分别在这些地方：", [
        ("梯度累积：什么时候才更新", "trainer.py", ("grep", r"do_sync_step = \(step \+ 1\) % self\.args\.gradient_accumulation_steps"), "每累积 `gradient_accumulation_steps` 个 micro-batch 才裁剪、更新一次，和本章的 `accum` 循环一样"),
        ("一个 micro-batch 的前向与反向", "trainer.py", "Trainer.training_step", "在 autocast 里算损失、按累积步数缩放后 backward"),
        ("混合精度的上下文", "trainer.py", "Trainer.compute_loss_context_manager", "把 autocast 套在前向外面，对应本章的 `autocast()`"),
        ("梯度裁剪", "trainer.py", "Trainer._clip_grad_norm", "按全局范数裁剪，和本章 `clip_grad_norm_(…, 1.0)` 相同"),
        ("保存检查点", "trainer.py", "Trainer._save_checkpoint", "模型、优化器、调度器、随机数状态和步数一起存，比本章多存了调度器和随机数状态（第 21 章）"),
    ]),
    "data-pipeline": ("transformers 不管清洗和去重（那是 datasets 等数据工具的事），但从样本到 batch 的几步都在这里：", [
        ("补齐与损失掩码", "data/data_collator.py", "DataCollatorForLanguageModeling", "`mlm=False` 时就是因果语言模型：一批样本补齐到同样长度，`<pad>` 位置的标签设成 -100，不计入损失"),
        ("不补齐、直接拼接", "data/data_collator.py", "DataCollatorWithFlattening", "把一批序列拼成一条，不加 `<pad>`；每条序列的 `position_ids` 从 0 重新数，再配合注意力内核的边界参数，效果就是本章的文档掩码"),
        ("按长度分桶", "trainer_pt_utils.py", "get_length_grouped_indices", "先随机打乱，再在几十个 batch 组成的“大批”里按长度排序：长度相近的落进同一个 batch，又保留了随机性"),
        ("多进程预取与锁页内存", "trainer.py", "Trainer._get_dataloader", "`num_workers`、`pin_memory`、`prefetch_factor` 原样交给 PyTorch 的 `DataLoader`，对应本章第 9 节的 GPU 做法"),
    ]),
    "language-model-loss": ("transformers 里因果语言模型的损失只有几十行，本章讲的错位、忽略位置和分母都在里面：", [
        ("错位与忽略位置", "loss/loss_utils.py", "ForCausalLMLoss", "先 `logits.float()` 转成 FP32；把 `labels` 末尾补一个 -100 再整体左移一位，就是本章第 1 节的错位；-100 的位置不算损失"),
        ("分母放在哪", "loss/loss_utils.py", "fixed_cross_entropy", "传入 `num_items_in_batch` 时先按 `sum` 求和，再除以整个累积批次的有效题数，正是本章第 5 节“各自求和、最后除以总题数”的做法"),
        ("统计有效题数", "trainer.py", "Trainer._get_num_items_in_batch", "把梯度累积要用的全部 micro-batch 的标签（错位后）里不是 -100 的位置加起来，作为 `num_items_in_batch`；多卡时还会把各卡的数加总"),
        ("label smoothing", "trainer_pt_utils.py", "LabelSmoother", "`label_smoothing_factor` 不为 0 时启用：普通负对数似然和“对所有候选取平均”的那一项按 ε 混合"),
    ]),
    "learning-rate": ("transformers 的学习率调度都是“给步数、返回倍数”的函数，再包进 PyTorch 的 `LambdaLR`，和本章的写法一样：", [
        ("warmup + 余弦", "optimization.py", "get_cosine_schedule_with_warmup", "先线性升到峰值，再按余弦降；默认一直降到 0，本章（和第 13 章的 `lr_at`）停在峰值的 10%"),
        ("WSD", "optimization.py", "_get_wsd_scheduler_lambda", "warmup、保持、衰减三段；衰减段可选线性、余弦或 1-sqrt，并可设最低学习率比例 `min_lr_ratio`"),
        ("按名字选调度器", "optimization.py", "get_scheduler", "`lr_scheduler_type` 是 `\"cosine\"`、`\"linear\"`、`\"warmup_stable_decay\"` 等字符串，在这里映射到具体函数"),
        ("Trainer 何时创建", "trainer.py", "Trainer.create_scheduler", "知道总步数以后才创建调度器；`warmup_steps` 不小于 1 时是步数，小于 1 时按总步数的比例换算"),
    ]),
    "quantization": ("transformers 不自己实现量化算法，而是用配置类描述格式，交给 bitsandbytes、GPTQ、AWQ 等后端；KV cache 的量化在缓存类里：", [
        ("8 位 / 4 位加载", "utils/quantization_config.py", "BitsAndBytesConfig", "`load_in_8bit` 走 LLM.int8()：超过 `llm_int8_threshold`（默认 6.0）的离群值单独用 FP16 算；`load_in_4bit` 可选 NF4 或 FP4"),
        ("GPTQ", "utils/quantization_config.py", "GPTQConfig", "`bits` 和 `group_size`（默认 128）就是本章的位数和分组大小；量化时用校准数据逐列补偿误差"),
        ("AWQ", "utils/quantization_config.py", "AwqConfig", "默认 4 位、分组 128、带零点（非对称）；`modules_to_not_convert` 用来让某些层保持原精度"),
        ("KV cache 量化", "cache_utils.py", "QuantizedLayer", "最近 `residual_length`（默认 128）个 token 保持原精度，更早的按 `q_group_size`（默认 64）分组量化成 `nbits`（默认 4）位"),
    ]),
    "attention-kernels": ("transformers 里的注意力层不自己写 softmax，而是按配置把 Q、K、V 交给某个注意力实现；默认就是本章用的 SDPA：", [
        ("选择注意力实现", LLAMA, ("grep", r"attention_interface: Callable = ALL_ATTENTION_FUNCTIONS\.get_interface\("), "按 `config._attn_implementation`（`eager`、`sdpa`、`flash_attention_2` 等）挑一个函数，找不到时退回朴素写法；注意力层本身不关心用的是哪种内核"),
        ("朴素写法", LLAMA, "eager_attention_forward", "先算出完整的分数矩阵、加掩码、softmax、再乘 V，和本章 `naive_attention` 一样，会写出整张 T×T 的表"),
        ("SDPA", "integrations/sdpa_attention.py", "sdpa_attention_forward", "整理形状和掩码后调用 `torch.nn.functional.scaled_dot_product_attention`，由 PyTorch 选分块内核"),
        ("FlashAttention", "integrations/flash_attention.py", "flash_attention_forward", "调用 flash-attn 库的 GPU 内核；需要单独安装，只支持部分 GPU 和数据类型"),
    ]),
    "mixture-of-experts": ("transformers 里的 MoE 层和本章的写法几乎一样：路由器打分、取 top-k、按分数加权求和；Qwen2-MoE 还多了一个共享专家：", [
        ("路由与专家", "models/mixtral/modeling_mixtral.py", "MixtralSparseMoeBlock", "Mixtral 的 MoE 层：8 个专家选 2 个，softmax 后取 top-2 并重新归一化，和本章 `MoE` 的做法相同"),
        ("负载均衡损失", "models/mixtral/modeling_mixtral.py", "load_balancing_loss_func", "Switch Transformer 的辅助损失：每个专家分到的比例乘以平均路由概率，再求和，即本章 `self.aux`"),
        ("共享专家", "models/qwen2_moe/modeling_qwen2_moe.py", "Qwen2MoeSparseMoeBlock", "路由专家之外，还有一个每个 token 都经过的共享专家，用一个门控决定它的输出占多少"),
    ]),
    "scaling-laws": ("transformers 的 Trainer 也用 6ND 记录训练花了多少算力，但它数参数的方式和本章不同：", [
        ("每一步的算力", "trainer.py", "Trainer.floating_point_ops", "返回 6 × token 数 × `num_parameters(exclude_embeddings=True)`，也就是不算嵌入表；输入、输出共享权重的模型（比如 TinyLLM）会因此漏掉输出层那一份乘法，正是本章第 1 节说的少算"),
        ("数参数", "modeling_utils.py", "ModuleUtilsMixin.num_parameters", "`exclude_embeddings=True` 时跳过所有 `nn.Embedding` 的权重；共享的那张表在 `named_parameters()` 里只出现一次、挂在嵌入层名下，所以一起被跳过"),
        ("累计并上报", "trainer.py", ("grep", r'metrics\["total_flos"\]'), "训练结束时把累计的算力写进指标 `total_flos`，可以用来核对一次训练一共花了多少算力"),
    ]),
    "large-model-stability": ("本章的几个手段，在 transformers 里分别对应下面这几处：", [
        ("QK Norm", QWEN3, ("grep", r"self\.q_norm = "), "Qwen3 给每个头的 q、k 各配一个 RMSNorm，和本章 `qk_norm=True` 的写法相同"),
        ("激活重计算的开关", "modeling_utils.py", "PreTrainedModel.gradient_checkpointing_enable", "给模型里的每一层打开重计算，底层就是本章用的 `torch.utils.checkpoint`"),
        ("Trainer 何时打开它", "trainer.py", ("grep", r"gradient_checkpointing_enable\("), "`TrainingArguments(gradient_checkpointing=True)` 时，训练开始前调用上面那个方法"),
    ]),
    "hyperparameter-tuning": ("transformers 的 Trainer 自带一个超参数搜索的入口，具体的搜索算法交给 Optuna、Ray Tune 等后端：", [
        ("搜索入口", "trainer.py", "Trainer.hyperparameter_search", "每个 trial 用 `model_init` 重新造一个模型，按 `direction` 取验证指标的最小或最大；算法（TPE、随机、ASHA 等）由所选的后端决定"),
        ("默认的搜索空间", "trainer_utils.py", "default_hp_space_optuna", "看一下默认都搜哪些量、范围多大；如果随机种子也在里面，挑出来的可能只是一次好运气（本章第 7 节）"),
    ]),
    "training-evaluation": ("本章埋的几个 bug，在 transformers 里分别由下面这几处代码防住；评估也有固定的入口：", [
        ("标签错位", "loss/loss_utils.py", "ForCausalLMLoss", "把 `labels` 整体左移一位再算交叉熵；调用者只要传 `labels=input_ids`，错位由这里完成，避免了“标签没错位”"),
        ("因果掩码", LLAMA, ("grep", r"create_causal_mask\("), "Llama 在主干的前向里构造因果掩码，再交给每一层注意力；本章“漏了因果掩码”就是少了这一步"),
        ("评估入口", "trainer.py", "Trainer.evaluate", "在验证集上跑一遍，返回 `eval_loss` 等指标；`Trainer` 不替你算困惑度，常见的做法是自己取 `exp(eval_loss)`"),
        ("评估循环", "trainer.py", "Trainer.evaluation_loop", "切到评估模式、关掉梯度，逐个 batch 收集损失和预测，再汇总成一个平均数"),
    ]),
    "training-loop": ("transformers 的 Trainer 存检查点、续训的做法和本章是同一套思路，只是拆成了几个文件：", [
        ("保存检查点", "trainer.py", "Trainer._save_checkpoint", "模型、优化器、调度器、随机数状态和训练进度分别存成几个文件，放在同一个 `checkpoint-<步数>` 目录里"),
        ("训练进度", "trainer_callback.py", "TrainerState", "`global_step`、`epoch`、日志历史等，存成 `trainer_state.json`，对应本章的 `progress`"),
        ("保存随机数状态", "trainer.py", "Trainer._save_rng_state", "Python、NumPy、torch 以及每张 GPU 的随机数状态都存下来，比本章多几种"),
        ("恢复随机数状态", "trainer.py", "Trainer._load_rng_state", "续训时装回去；找不到这个文件时会给出警告，提示结果可能无法逐位复现"),
        ("跳过已经用过的 batch", "trainer.py", ("grep", r"skip_first_batches"), "续训时跳过这个 epoch 已经训练过的 batch，作用和本章 `EpochShuffle` 的 `start` 相同"),
        ("只保留最近几个检查点", "trainer_utils.py", "rotate_checkpoints", "按 `save_total_limit` 删掉最旧的检查点，但始终保留最新的一个（续训要用）和验证最好的那个"),
    ]),
    "gradient-stability": ("transformers 的 Trainer 把本章的几件事都放在训练循环里：累积几步、裁剪一次、再更新：", [
        ("一个 micro-batch 的前向与反向", "trainer.py", "Trainer.training_step", "算损失、按累积步数缩放后 backward；梯度在 `.grad` 里累加，这里不裁剪、不更新"),
        ("什么时候才更新", "trainer.py", ("grep", r"do_sync_step = \(step \+ 1\) % self\.args\.gradient_accumulation_steps"), "每累积 `gradient_accumulation_steps` 个 micro-batch 才裁剪、更新一次，和本章 `train(accum=4)` 的顺序一样"),
        ("裁剪阈值", "trainer.py", ("grep", r"max_grad_norm"), "来自 `TrainingArguments.max_grad_norm`，默认 1.0；设成 0 或 `None` 就不裁剪"),
        ("按全局范数裁剪", "trainer.py", "Trainer._clip_grad_norm", "调用 PyTorch 的 `clip_grad_norm_`（多卡时由 accelerate 包一层），返回裁剪前的范数，Trainer 把它记成日志里的 `grad_norm`"),
    ]),
    "regularization": ("transformers 里和本章有关的开关都不大：weight decay 在创建优化器时分组，dropout 写在注意力里，提前停止是一个回调：", [
        ("哪些参数做 weight decay", "trainer.py", "Trainer.get_decay_parameter_names", "名字里带 `bias`、`norm` 的参数不衰减，其余（包括词嵌入）按 `weight_decay` 衰减，和本章 `p.dim() >= 2` 的分法结果相同"),
        ("weight decay 的默认值", "training_args.py", ("grep", r"weight_decay: float = field"), "`TrainingArguments` 默认 `weight_decay=0.0`，要自己设；本章的实验说明合适的值和数据量、学习率、训练步数都有关"),
        ("注意力 dropout 只在训练时打开", LLAMA, ("grep", r"dropout=0\.0 if not self\.training else self\.attention_dropout"), "评估模式下传 0，和本章 `dropout_p=... if self.training else 0.0` 一样；比例来自配置里的 `attention_dropout`"),
        ("在注意力权重上丢弃", LLAMA, "eager_attention_forward", "softmax 之后对注意力权重做 `nn.functional.dropout`，即本章的位置 ①；`LlamaDecoderLayer` 里没有本章的 ② ③ 两处"),
        ("提前停止", "trainer_callback.py", "EarlyStoppingCallback", "`early_stopping_patience` 次评估没有改进就停止训练；配合 `load_best_model_at_end=True` 才会在结束时换回最好的检查点"),
        ("label smoothing", "trainer_pt_utils.py", "LabelSmoother", "`label_smoothing_factor` 不为 0 时启用；评估指标仍应看普通交叉熵（第 15 章）"),
    ]),
    "optimizers": ("用 transformers 的 Trainer 训练时，优化器在这里创建：", [
        ("创建优化器", "trainer.py", "Trainer.create_optimizer", "默认 AdamW；参数分成“衰减”和“不衰减”两组"),
        ("哪些参数不做权重衰减", "trainer.py", "Trainer.get_decay_parameter_names", "名字里带 `bias`、`norm` 的参数不衰减，和本章 AdamW 一节的参数分组一致"),
    ]),
    "precision": ("真实代码里有好几处故意转成 FP32 计算，正对应本章讲的数值风险：", [
        ("RMSNorm 在 FP32 里算", LLAMA, "LlamaRMSNorm.forward", "`hidden_states.to(torch.float32)` 后再求均方根，算完转回原精度"),
        ("softmax 在 FP32 里算", LLAMA, "eager_attention_forward", "`softmax(..., dtype=torch.float32)` 再转回 `query.dtype`"),
        ("损失在 FP32 里算", "loss/loss_utils.py", "ForCausalLMLoss", "第一行就是 `logits = logits.float()`"),
        ("混合精度的上下文", "trainer.py", "Trainer.autocast_smart_context_manager", "按训练参数打开 `autocast`"),
    ]),
    "generation": ("本章的采样步骤在 transformers 里由 `generate()` 调度，真正的取样发生在 `_sample` 里：", [
        ("生成入口", "generation/utils.py", "GenerationMixin.generate", "准备输入、准备缓存、进入循环；本章的 `generate` 就是这个循环的最小版本"),
        ("一步一步生成", "generation/utils.py", "GenerationMixin._sample", "每步前向、取最后一个位置的 logits、调处理器改打分、抽样、拼接，和本章的四步一样"),
        ("温度", "generation/logits_process.py", "TemperatureLogitsWarper", "`scores / self.temperature` 之后再 softmax，就是本章第 1 节除一下"),
        ("重复惩罚", "generation/logits_process.py", "RepetitionPenaltyLogitsProcessor", "正负 logits 分开处理：正的除以 penalty、负的乘 penalty，和本章第 8 节逐行对应"),
        ("top-k", "generation/logits_process.py", "TopKLogitsWarper", "取 topk 后把其余位置填成 `-inf`，即本章的 `masked_fill`"),
        ("top-p", "generation/logits_process.py", "TopPLogitsWarper", "排序、累加，把累计概率超过 p 的部分填成 `-inf`，和本章 `truncate` 同一个算法"),
        ("约束解码", "generation/logits_process.py", "PrefixConstrainedLogitsProcessor", "按已生成的前缀查允许列表并填 `-inf`，正是本章第 9 节的做法"),
        ("固定随机数流", "trainer_utils.py", "set_seed", "同时设置 Python、NumPy 与 torch 的随机种子；本章把 `torch.Generator` 直接传给 `multinomial`，作用相同"),
    ]),
    "inference-efficiency": ("KV cache 在真实代码里由缓存类管理，注意力每一层把新的 K、V 交给它：", [
        ("创建缓存", LLAMA, ("grep", r"past_key_values = DynamicCache\(config=self\.config\)"), "`use_cache=True` 且没有传入缓存时新建一个"),
        ("每层写入缓存", LLAMA, ("grep", r"key_states, value_states = past_key_values\.update"), "拿到这一层新 token 的 K、V 后交给缓存，换回包含全部历史的 K、V"),
        ("追加到末尾", "cache_utils.py", "DynamicLayer.update", "`torch.cat([self.keys, key_states], dim=-2)`：沿序列维拼接，和本章逐步缓存的写法一样"),
    ]),
    "batching": ("transformers 里有两条批处理的路：普通的 `generate` 用左补齐的矩形批；`generate_batch` 走连续批，调度器每次前向重新决定放谁、各送几个 token：", [
        ("左补齐时的位置", "generation/utils.py", "GenerationMixin._prepare_position_ids_for_generation", "有 `attention_mask` 时位置是 `attention_mask.long().cumsum(-1) - 1`，pad 处填 0，和本章第 2 节的写法相同"),
        ("连续批的入口", "generation/continuous_batching/continuous_api.py", "ContinuousMixin.generate_batch", "一次交进一批提示词，后台循环按 token 步调度；`ContinuousBatchingConfig` 的 `max_batch_tokens` 是每次前向的 token 额度，`max_requests_per_batch` 相当于本章的槽位数"),
        ("FIFO 调度", "generation/continuous_batching/scheduler.py", "FIFOScheduler.schedule_batch", "先排正在 decode 的请求，再排没送完的提示词，最后是等待队列，和本章“连续批 + 分块 prefill”的顺序相同"),
        ("提示词分块", "generation/continuous_batching/scheduler.py", "Scheduler._schedule_request", "额度够就整段送；不够就先送 `token_budget` 个，剩下的记在 `remaining_prefill_tokens`，下一次接着送"),
        ("首尾相接的一批", "generation/continuous_batching/input_outputs.py", "ContinuousBatchingIOs.prepare_batch_tensors", "所有请求的新 token 接成一行，位置是 `range(past_length, past_length + query_length)`，`cumulative_seqlens_q` 记每段的边界，`logits_indices` 只取每段最后一个位置，和本章 `Engine.step` 一一对应"),
    ]),
    "inference-optimization": ("transformers 自带一个 OpenAI 兼容的服务：`transformers serve`，用 FastAPI + uvicorn 写成，加 `--continuous-batching` 才走第 32、33 章的连续批和分页缓存；它的结构和本章的小服务一一对应：", [
        ("命令行入口", "cli/serve.py", "Serve", "`continuous_batching` 默认 False（一次一个请求地 `generate`），打开后 `--cb-block-size`、`--cb-num-blocks`、`--cb-max-batch-tokens`、`--cb-max-memory-percent` 等拼成 `ContinuousBatchingConfig`，就是本章 Replica 的那几个开关"),
        ("路由与健康检查", "cli/serving/server.py", "build_server", "`/v1/chat/completions`、`/v1/completions`、`/v1/models`、`/health` 等；连续批的后台线程死掉时 `/health` 返回 503，和本章退出时让健康检查变 503 是同一个用意"),
        ("独占模型的线程", "cli/serving/utils.py", "InferenceThread", "所有推理都放在同一个线程里跑，注释写的原因是 `torch.compile` 的 CUDA graph 状态存在线程本地；本章的引擎线程也是一个线程独占模型"),
        ("连续批的流式请求", "cli/serving/utils.py", "CBGenerateManager.generate_streaming", "`add_request(..., streaming=True)` 交给连续批的后台循环，再给这个请求注册一个回调，把每一步的输出放进它自己的 `asyncio.Queue`，对应本章每个请求的 `queue.Queue`"),
        ("边出 token 边解码", "cli/serving/utils.py", "CBStreamer", "连续批的结果交给它，用 tokenizers 的 `DecodeStream` 逐个 token 解码，半个字先攒着、凑成完整的 UTF-8 再吐出来，和本章流式返回的写法相同"),
        ("SSE 格式", "cli/serving/utils.py", "BaseHandler.chunk_to_sse", "每一段写成 `data: {json}` 再空一行，客户端按行读"),
        ("退出", "cli/serve.py", "Serve.kill_server", "先停生成管理器和模型，再让 uvicorn `should_exit`；生产里还要先把实例从负载均衡里摘掉，等手上的请求跑完（本章第 8 节的做法）"),
    ]),
    "kv-memory": ("transformers 的连续批（`generate_batch`）用的就是分页缓存，前缀共享、抢占和 offloading 都在 `continuous_batching` 目录里：", [
        ("块大小与开关", "generation/configuration_utils.py", "ContinuousBatchingConfig", "`page_size` 默认 256（每块放多少个 token）；`allow_block_sharing` 默认打开前缀共享；`cpu_offload_space` 默认 0，即不往内存搬、被抢占的请求直接重算"),
        ("块池", "generation/continuous_batching/cache.py", "PagedAttentionCache", "整块缓存是一个预先分配好的大张量，再切成块分给各个请求；`can_store_request_tokens` 相当于本章的 `grow`：块不够就返回 False，什么也不改"),
        ("按需追加块", "generation/continuous_batching/cache_allocators/full_attention.py", "FullAttentionCacheAllocator.allocate_cache_to_request", "算出“已有长度 + 新 token”要几块，不够的从空闲池里拿，接到这个请求的块表末尾"),
        ("位置 → 物理下标", "generation/continuous_batching/cache_allocators/full_attention.py", "FullAttentionCacheAllocator.get_write_indices", "第 p 个位置写到 `block_table[p // page_size]` 那一块的第 `p % page_size` 格，和本章 `paged_step` 的写法相同"),
        ("块的哈希", "generation/continuous_batching/cache_allocators/cache_allocator.py", "compute_block_hash", "前一块的哈希加这一块的 token 一起算，所以同一个哈希代表同一段完整前缀；用 blake2b 而不是 Python 的 `hash`，因为多卡之间要一致"),
        ("命中前缀", "generation/continuous_batching/cache_allocators/cache_allocator.py", "CacheAllocator.match_prefix_blocks", "循环上限是 `(len(prompt_ids) - 1) // tokens_per_page`：和本章一样，至少留最后一个 token 去算 logits"),
        ("引用计数与留着的块", "generation/continuous_batching/cache_allocators/cache_allocator.py", "BlockLedger.release", "引用降到 0 时，有哈希的块进 `cached_blocks` 留着等人命中，没哈希的直接回空闲池，对应本章的 `idle`"),
        ("淘汰", "generation/continuous_batching/cache.py", "PagedAttentionCache.evict_cached_blocks", "空闲不够安全线时把留着的块一次全部清空，相当于本章第 7 节的“缺块时一次清空”；注释写的是“缓存的块只是额外的好处，不值得让正在跑的请求挨饿”"),
        ("fork", "generation/continuous_batching/cache_allocators/cache_allocator.py", "CacheAllocator.fork_blocks", "写满的块共享、引用计数加 1；没写满的块在 fork 时就复制一份，而不是像本章那样等到写的时候再复制"),
        ("抢占：搬走或重算", "generation/continuous_batching/offloading_manager.py", "OffloadingManager.offload_requests", "先清掉留着的块；还不够，就从分不到块的请求里挑几个抢占（至少留一个在跑）。CPU 上放得下就把它的块拷过去，放不下就“软重置”：扔掉缓存，把已生成的 token 接到提示词后面重新排队，下次从头 prefill，和本章第 3 节的重算一样"),
    ]),
    "kv-compression": ("transformers 里的 KV 缓存压缩是几种可替换的缓存层：`QuantizedCache` 按 KIVI 的思路量化，滑动窗口层只留最近的 token，Gemma 3n 在模型结构里让上面的层直接用下面某一层的 K、V：", [
        ("量化缓存的入口", "cache_utils.py", "QuantizedCache", "`backend` 选 `quanto`、`hqq` 或 `fp8`；`nbits`、`axis_key`、`axis_value`、`q_group_size`、`residual_length` 五个参数对应本章的位数、按哪一维分组、每组多大和“最近一段先不量化”"),
        ("全精度的残差窗口", "cache_utils.py", "QuantizedLayer.update", "新来的 K、V 先接在全精度的 `self.keys` 后面，攒到 `residual_length`（默认 128）个，再和旧的量化部分一起重新量化；和本章 KIVI“攒满一组再量化”的写法同一个思路。注意文档写明 K、V 默认都按同一个轴分组，“与论文不同”，要复现 KIVI 得自己设 `axis_key`、`axis_value`"),
        ("FP8 缓存", "cache_utils.py", "Fp8QuantizedLayer", "整个张量一个缩放因子，量成 `float8_e4m3fn`；不需要残差窗口，所以直接继承 `BaseQuantizedLayer`，生产系统的 KV 量化主流就是 FP8（《思考与行动之间》第 1.10 章）"),
        ("只留最近的 token", "cache_utils.py", "DynamicSlidingWindowLayer", "缓存的长度到 `sliding_window` 就不再增长，旧的 token 被丢掉，相当于本章淘汰实验里的“只留最近”"),
        ("跨层共享的层", "models/gemma3n/modeling_gemma3n.py", "Gemma3nTextAttention.__init__", "最后 `num_kv_shared_layers` 层是共享层：`is_kv_shared_layer` 为真时不再有自己的 K、V 投影，记下要借用哪一层（同类型的最后一个非共享层）"),
        ("借用上一层的 K、V", "models/gemma3n/modeling_gemma3n.py", "Gemma3nTextAttention.forward", "共享层直接从 `shared_kv_states` 取那一层存下的 K、V，也不往缓存里写；和本章 CLA 的 `share=True` 一样，这是训练时就定下的结构，不能拿一个普通模型直接改"),
    ]),
    "annealing": ("transformers 的 `Trainer` 自带 WSD 调度，也能从检查点恢复优化器；“衰减段换数据”和“汤”不在 transformers 里，要在数据管线和训练脚本里自己做：", [
        ("WSD 的三段", "optimization.py", "_get_wsd_scheduler_lambda", "warmup 之后稳定段一直返回 1.0，衰减段按 `decay_type`（linear、cosine、1-sqrt 三种）降到 `min_lr_ratio`"),
        ("调度器入口", "optimization.py", "get_wsd_schedule", "`num_stable_steps`、`num_decay_steps` 分开给，同一条稳定段可以配不同长度的衰减；在 `TrainingArguments` 里用 `lr_scheduler_type=\"warmup_stable_decay\"` 加 `lr_scheduler_kwargs` 选它；`decay_type` 默认是 `\"cosine\"`，本章用的是 `\"linear\"`"),
        ("从检查点恢复优化器", "trainer.py", "Trainer._load_optimizer_and_scheduler", "从检查点目录读回优化器和调度器的状态；分叉退火时优化器状态（AdamW 的动量）照搬，调度器要换成新的衰减段，不能接着原来的走"),
    ]),
    "long-context": ("transformers 把几种上下文扩展都写成“换一组 `inv_freq`”：配置里 `rope_parameters` 的 `rope_type` 选方法，`factor` 是本章的 s，模型代码一行不改：", [
        ("位置插值", "modeling_rope_utils.py", "_compute_linear_scaling_rope_parameters", "`inv_freq /= factor`：把每一维的旋转速度除以 s，等价于本章把位置除以 s"),
        ("调大 base（动态）", "modeling_rope_utils.py", "_compute_dynamic_ntk_parameters", "`base * ((factor * seq_len / max_position_embeddings) - (factor - 1)) ** (dim / (dim - 2))`：随当前长度调 base，不超过训练长度时不变；`factor=1`、长度为 4 倍时就是本章的 base·4^(d/(d−2))"),
        ("YaRN", "modeling_rope_utils.py", "_compute_yarn_parameters", "`beta_fast=32`、`beta_slow=1` 按“训练长度内转几圈”划出不动、插值和过渡三段，和本章相同；过渡段按维度序号线性（论文按圈数线性），边界取整；`attention_factor = 0.1 * ln(factor) + 1`"),
        ("Llama 3.1 的做法", "modeling_rope_utils.py", "_compute_llama3_parameters", "按波长分段：波长短于原长度的 1/4 不动，长于原长度的除以 `factor`（Llama 3.1 用 8，原长度 8192），中间平滑过渡；思路和 YaRN 一样，但不乘注意力温度"),
        ("温度乘在 cos、sin 上", LLAMA, "LlamaRotaryEmbedding.forward", "`cos = emb.cos() * self.attention_scaling`，q、k 各转一次，所以注意力分数乘它的平方，和本章 `with_rope` 的写法相同"),
    ]),
    "continued-pretraining": ("用 transformers 做继续预训练，就是“加载已有的权重，再起一次新的训练”：模型代码不变，要自己决定优化器、学习率和数据配比；回放（新旧数据按比例混合）在数据管线里做，例如 `datasets.interleave_datasets` 的 `probabilities`：", [
        ("加载已有的权重", "modeling_utils.py", "PreTrainedModel.from_pretrained", "只加载权重，优化器和调度器在新的 `Trainer` 里重新建；本章除了权重还沿用了基线的 AdamW 动量，大模型发布时一般只给权重，拿不到优化器状态"),
        ("从检查点续训", "trainer.py", "Trainer.train", "`resume_from_checkpoint` 恢复的是“同一次训练”：优化器、调度器、数据顺序都接着走，学习率不会重新升；继续预训练要的是一次新的训练，不传这个参数"),
        ("重新升温、再衰减", "optimization.py", "get_linear_schedule_with_warmup", "先线性升到峰值、再线性降到 0，就是本章 `continue_pretrain` 的学习率；`warmup_steps` 和 `learning_rate` 分别对应本章的 warmup 和峰值"),
    ]),
    "instruction-finetuning": ("真实模型的对话模板写在分词器里（一段 Jinja 模板），SFT 一般用 TRL 的 `SFTTrainer`；本章的模板、掩码和补齐在那里都有对应：", [
        ("对话模板", "tokenization_utils_base.py", "PreTrainedTokenizerBase.apply_chat_template", "按模型自带的模板把 `messages` 拼成文本再分词；`add_generation_prompt=True` 在末尾补上助手回合的开头（相当于本章的 `<assistant>`），`return_assistant_tokens_mask=True` 返回哪些 token 属于助手的回答，就是本章的 loss 掩码"),
        ("只在回答上算损失", "trl:trl/trainer/sft_config.py", "SFTConfig", "`completion_only_loss` 默认按数据格式决定：“提示—回答”格式的数据只在回答上算；对话数据要打开 `assistant_only_loss`，只在助手说的话上算"),
        ("补齐与标签", "trl:trl/trainer/sft_trainer.py", "DataCollatorForLanguageModeling.torch_call", "右侧补 pad，标签里补齐的位置和不算损失的位置都是 -100（交叉熵忽略这些位置），等价于本章的掩码；`padding_free=True` 时把一个 batch 首尾相接成一行，用 position_ids 分开（第 14 章的打包）"),
    ]),
    "lora-finetuning": ("LoRA 在 Hugging Face 生态里由 PEFT 库实现：`get_peft_model(model, LoraConfig(...))` 把指定的线性层换成带 LoRA 支路的层，模型代码不用改：", [
        ("配置：秩、α、加在哪里", "peft:src/peft/tuners/lora/config.py", "LoraConfig", "`r` 默认 8、`lora_alpha` 默认 8，支路输出乘 α/r（`use_rslora=True` 时是 α/√r）；`target_modules` 选加在哪些层；`trainable_token_indices` 只训练嵌入表里指定的几行，正是本章给两个新特殊 token 的做法"),
        ("初始化", "peft:src/peft/tuners/lora/layer.py", "LoraLayer.reset_lora_parameters", "A 用 `nn.Linear` 默认的 kaiming 均匀分布，B 全部置零，所以刚加上时模型输出不变，和本章相同"),
        ("前向", "peft:src/peft/tuners/lora/layer.py", "Linear.forward", "`result = result + lora_B(lora_A(dropout(x))) * scaling`：原层的输出加上低秩支路；已经合并过（`self.merged`）时直接走原层"),
        ("合并", "peft:src/peft/tuners/lora/layer.py", "Linear.get_delta_weight", "增量就是 `B @ A` 乘 scaling；`merge()` 把它加回原权重，`merge_and_unload()` 再把 LoRA 层换回普通线性层，对应本章的 `merged`"),
    ]),
    "distillation": ("TRL 的 `DistillationTrainer` 做的是 on-policy 蒸馏：学生先自己写，再在自己写的每个位置上拟合老师的分布；本章的软标签蒸馏在真实的诗上拟合，属于 off-policy，序列级蒸馏则只需要一个能生成文本的老师：", [
        ("蒸馏训练器", "trl:trl/trainer/distillation_trainer.py", "DistillationTrainer", "学生生成回答后，老师和学生在同样的位置上各算一遍分布，按 `beta` 选定的散度求损失；要求两者共用同一个词表（本章的老师和学生也共用分词器）"),
        ("选哪种散度", "trl:trl/trainer/distillation_config.py", "DistillationConfig", "`beta=0` 是本章用的前向 KL(老师‖学生)，`beta=1`（默认）是反向 KL，中间是广义 JSD；`temperature` 同时用于采样和算损失"),
        ("分块算散度", "trl:trl/trainer/distillation_trainer.py", "_chunked_divergence_loss", "不一次算出整张 logits，而是把老师和学生的隐藏状态分块乘输出层、边算边累加；词表有十几万个 token 时，这比存两份完整的 logits 省得多"),
    ]),
    "rlhf": ("TRL 里奖励模型的训练很直接；PPO 训练器在 TRL 1.x 里已经不在了，RLHF 的强化学习部分如今多用不需要价值模型的 GRPO、RLOO（第 43 章）：", [
        ("奖励模型的损失", "trl:trl/trainer/reward_trainer.py", "RewardTrainer.compute_loss", "一个 batch 里前一半是选中、后一半是落选，`-logsigmoid(rewards_chosen - rewards_rejected)`，就是本章的 Bradley–Terry 损失；可选的 `margin` 要求两者至少差一个给定值，`center_rewards_coefficient` 让分数的均值靠近 0"),
        ("偏好数据怎样拼 batch", "trl:trl/trainer/reward_trainer.py", "DataCollatorForPreference", "把选中和落选各自补齐后上下拼在一起，一次前向同时算出两边的分数"),
    ]),
    "preference-alignment": ("TRL 的 `DPOTrainer` 实现了本章的 DPO 和十几种变体，用 `loss_type` 选择，可以组合：", [
        ("β 与损失类型", "trl:trl/trainer/dpo_config.py", "DPOConfig", "`beta` 默认 0.1；`loss_type` 默认 `[\"sigmoid\"]`（标准 DPO），还有 `ipo`、`hinge`、`robust` 等；写成 `[\"sigmoid\", \"sft\"]` 并配上 `loss_weights`，就是本章第 4 节在损失里加“选中”回答的负对数似然"),
        ("标准 DPO 的损失", "trl:trl/trainer/dpo_trainer.py", ("grep", r'if loss_type == "sigmoid"'), "`-F.logsigmoid(self.beta * delta_score)`：默认设置下 `delta_score` 是选中、落选两边“策略对数概率减参考模型对数概率”之差，和本章的 `dpo` 一样"),
        ("加上 NLL", "trl:trl/trainer/dpo_trainer.py", ("grep", r'elif loss_type == "sft"'), "`-chosen_per_token_logps[chosen_mask].mean()`：“选中”回答每个 token 的负对数似然取平均，和 DPO 损失按 `loss_weights` 加权相加"),
        ("参考模型的对数概率", "trl:trl/trainer/dpo_trainer.py", "DPOTrainer._precompute_ref_logps", "参考模型冻住，它对每个对子的对数概率可以在训练前一次算好存进数据集，训练时就不用再加载参考模型"),
    ]),
    "grpo": ("TRL 的 `GRPOTrainer` 就是本章的算法加上大量工程：用 vLLM 生成、多种损失归一化方式、奖励函数可以是任意 Python 函数（可验证奖励）：", [
        ("组内比较", "trl:trl/trainer/grpo_trainer.py", ("grep", r"mean_grouped_rewards = torch\.nanmean\(rewards\.view\(-1, num_generations\)"), "每组 `num_generations` 个回答的奖励求平均，`advantages = rewards - mean_grouped_rewards`，再按 `scale_rewards` 除以组内标准差（加 1e-4），和本章相同"),
        ("KL 项", "trl:trl/trainer/grpo_trainer.py", ("grep", r"torch\.exp\(ref_per_token_logps - per_token_logps\) - \(ref_per_token_logps - per_token_logps\) - 1"), "和本章一样用 k3 估计每个 token 的 KL，乘 `beta` 加进损失"),
        ("默认配置", "trl:trl/trainer/grpo_config.py", "GRPOConfig", "`num_generations` 默认 8；`beta` 默认 0.0，即不加 KL、也不加载参考模型（注释里写 DeepSeek-R1 用 0.001）；`loss_type` 默认 `\"dapo\"`，按整批 token 数归一化，本章按每个回答的长度归一化，相当于其中的 `\"grpo\"`，文档提醒它有长度偏差；`scale_rewards=\"none\"` 就是 Dr. GRPO 建议的不除标准差"),
    ]),
    "llm-agent-interaction": ("transformers 自带的 `transformers serve` 就是本章服务端的完整版：用模型自带的对话模板渲染消息，生成以后按“响应模板”把文字切成 content 和 tool_calls，再按 OpenAI 的格式返回：", [
        ("消息 → token", "tokenization_utils_base.py", "PreTrainedTokenizerBase.apply_chat_template", "`add_generation_prompt=True` 在末尾补上助手这一轮的开头，和本章 `render(..., add_generation_prompt=True)` 相同；`tools` 参数把工具说明交给模板，由模板写进提示词（本章的模板省掉了这一步，因为模型只学了一个工具）"),
        ("工具说明从函数生成", "utils/chat_template_utils.py", "get_json_schema", "从类型标注和 Google 风格的 docstring 生成 JSON Schema，就是 Agent 请求里 `tools` 的那一段"),
        ("工具调用的分隔符", "cli/serving/utils.py", ("grep", r'"open_pattern": r"\\s\*<tool_call>",'), "Qwen 系列的回退模板：工具调用写在 `<tool_call>` 和 `</tool_call>` 之间，对应本章的 `<call>` 和 `<eos>`"),
        ("解析出 tool_calls", "cli/serving/utils.py", "parse_assistant_message", "按响应模板把生成的文字切成 content、reasoning 和 tool_calls；模型没有响应模板时不解析，原样当文字返回"),
        ("arguments 写回字符串", "cli/serving/utils.py", "_normalize_tool_call", "解析出来的参数是 dict，再 `json.dumps` 成字符串，因为协议规定 `arguments` 是 JSON 字符串；本章服务端也这样做，Agent 一侧再 `json.loads` 回来校验"),
        ("id 与 finish_reason", "cli/serving/chat_completion.py", "ChatCompletionHandler._non_streaming", "调用的 id 由服务端生成（请求 id 加序号）；有 tool_calls 时 `finish_reason` 是 `tool_calls`，到长度上限是 `length`，否则 `stop`，和本章一样"),
    ]),
    "speculative-decoding": ("transformers 把投机解码叫“辅助生成”（assisted generation）：`generate(assistant_model=...)` 用小模型起草，`generate(prompt_lookup_num_tokens=...)` 在已有文本里查，起草和验证分在两个地方：", [
        ("小模型起草", "generation/candidate_generator.py", "AssistedCandidateGenerator", "`num_assistant_tokens` 就是每轮起草的个数 γ；`update_candidate_strategy` 里有一条启发式：草稿全部被接受就 +2，否则 −1"),
        ("在已有文本里查", "generation/candidate_generator.py", "PromptLookupCandidateGenerator", "`max_matching_ngram_size` 默认 2：先找最后 2 个 token、找不到再找最后 1 个，取从左往右第一处匹配（本章只找 2 个、取最近的一处）；都找不到就返回原输入，这一轮退回普通 decode"),
        ("MTP 模块起草", "generation/candidate_generator.py", "MTPCandidateGenerator", "模型配置里有 `num_mtp_layers` 时可用：拿主模型最后一层的隐藏状态送进 MTP 层猜后面的 token"),
        ("一次前向验证", "generation/utils.py", "GenerationMixin._assisted_decoding", "目标模型一次前向全部候选；贪心时 `n_matches` 是第一处不同之前的长度，保留匹配的 token 再加目标模型自己的一个，然后 `crop` 掉多余的 KV"),
        ("拒绝采样", "generation/utils.py", "_speculative_sampling", "`p_i / q_i` 当接受概率，第一次被拒后从 `clamp(p - q, min=0)` 归一化的分布里重抽，全部接受时从最后一个位置多抽一个，和本章 `speculative_sample` 一一对应"),
        ("KV cache 回滚", "cache_utils.py", "DynamicLayer.crop", "沿序列维去掉末尾若干个位置，对应本章的 `KVCache.crop`；线性注意力层（第 3 章）的状态没有序列维，要先记录历史状态才能回滚"),
    ]),
}


class Missing(Exception):
    """SPEC 里的某个文件或名字在源码里找不到。"""


def locate(src: Path, target):
    """返回 (起始行, 结束行)。target 是“类名”“类名.方法名”“函数名”，或 ("grep", 正则) 取单行。"""
    if not src.exists():
        raise Missing(f"文件不存在：{src}（重新运行 --fetch）")
    text = src.read_text(encoding="utf-8")
    if isinstance(target, tuple):
        for i, line in enumerate(text.splitlines(), 1):
            if re.search(target[1], line):
                return i, i
        raise Missing(f"{src.name} 里找不到正则 {target[1]}")
    parts = target.split(".")
    nodes = ast.parse(text).body
    node = None
    for part in parts:
        node = next((n for n in nodes if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == part), None)
        if node is None:
            raise Missing(f"{src.name} 里找不到 {target}")
        nodes = node.body
    return node.lineno, node.end_lineno


def section(slug: str, base: Path, problems: list) -> str | None:
    """生成一章的“在真实模型里”。找不到的条目记进 problems 并跳过；一条都没找到时返回 None。"""
    intro, rows = SPEC[slug]
    repos = sorted({split_file(row[1])[0] for row in rows})
    names = "、".join(f"{'Hugging Face ' if i == 0 else ''}{r} 的固定版本 `{TAG if r == 'transformers' else OTHER[r][0]}`"
                     for i, r in enumerate(["transformers"] * ("transformers" in repos) + [r for r in repos if r != "transformers"]))
    out = [START, "", "## 在真实模型里", "",
           f"{intro.rstrip('：')}。下表的链接都指向 {names}，精确到行。"
           "读代码时可以先跳过缓存、掩码、并行这些工程细节，只看和本章对应的那几行。", "",
           "| 本章的零件 | 真实代码 | 对照要点 |", "| --- | --- | --- |"]
    found = 0
    for what, file, target, note in rows:
        try:
            start, end = locate(local_path(base, file), target)
        except Missing as e:
            problems.append((slug, what, str(e)))
            continue
        found += 1
        name = target if isinstance(target, str) else f"{Path(file).name} 第 {start} 行"
        anchor = f"#L{start}" if start == end else f"#L{start}-L{end}"
        out.append(f"| {what} | [`{name}`]({blob_url(file)}{anchor}) | {note} |")
    if found == 0:
        return None
    out += ["", footer(repos, rows), "", END]
    return "\n".join(out)


def footer(repos: list, rows: list) -> str:
    """“在本机看源码”的提示：装这一章表里用到的包；示例取表里第一个 TRL/PEFT 的类，只有 transformers 时用 LlamaMLP。"""
    example = "transformers.models.llama.modeling_llama:LlamaMLP"
    for _, file, target, _ in rows:
        repo, rel = split_file(file)
        if repo != "transformers" and isinstance(target, str) and target[:1].isupper():
            module = rel.removeprefix("src/").removesuffix(".py").replace("/", ".")
            example = f"{module}:{target.split('.')[0]}"
            break
    return (f"想在本机看源码，可以先 `pip install {' '.join(repos)}`，再用 `python -m inspect {example}` "
            "这样的命令打印出任意一个类。")


def needed_files(repo: str = "transformers") -> list[str]:
    """SPEC 里用到的某个仓库的全部源码文件（transformers 相对 src/transformers/，其他仓库相对仓库根目录）。"""
    return sorted({split_file(row[1])[1] for _, rows in SPEC.values() for row in rows if split_file(row[1])[0] == repo})


def all_needed() -> list[str]:
    """全部需要的文件，写成 SPEC 里的形式（其他仓库带前缀）。"""
    return sorted({row[1] for _, rows in SPEC.values() for row in rows})


def fetch(dest: Path) -> None:
    """浅克隆 transformers 的 TAG，只检出 needed_files()。"""
    def git(*cmd):
        print("$ git " + " ".join(cmd))
        subprocess.run(["git", *cmd], check=True)
    paths = [f"/src/transformers/{f}" for f in needed_files()]
    if not (dest / ".git").exists():
        if dest.exists() and any(dest.iterdir()):
            raise SystemExit(f"{dest} 已存在但不是 git 克隆，换一个目录或先删掉它")
        git("clone", "--depth", "1", "--branch", TAG, "--filter=blob:none", "--no-checkout", REPO, str(dest))
    git("-C", str(dest), "sparse-checkout", "set", "--no-cone", *paths)
    git("-C", str(dest), "checkout", "--detach", TAG)
    missing = [f for f in needed_files() if not (dest / "src/transformers" / f).exists()]
    if missing:
        raise SystemExit("检出后仍然缺这些文件（TAG 里可能没有它们，改 SPEC）：\n  " + "\n  ".join(missing))
    print(f"已取到 {len(needed_files())} 个文件：{dest}（transformers {TAG}）")
    for repo, (tag, url, _) in OTHER.items():
        files = needed_files(repo)
        if not files:
            continue
        sub = dest / "_repos" / repo
        if not (sub / ".git").exists():
            git("clone", "--depth", "1", "--branch", tag, "--filter=blob:none", "--no-checkout", url, str(sub))
        git("-C", str(sub), "sparse-checkout", "set", "--no-cone", *[f"/{f}" for f in files])
        git("-C", str(sub), "checkout", "--detach", tag)
        print(f"已取到 {len(files)} 个文件：{sub}（{repo} {tag}）")


def main() -> None:
    args = sys.argv[1:]
    check, do_fetch = "--check" in args, "--fetch" in args
    args = [a for a in args if a not in ("--check", "--fetch")]
    if len(args) != 1:
        raise SystemExit(__doc__)
    base = Path(args[0])
    if do_fetch:
        fetch(base)
        return
    missing = [f for f in all_needed() if not local_path(base, f).exists()]
    if missing:
        print(f"{base} 下缺 {len(missing)}/{len(all_needed())} 个源码文件：")
        for f in missing:
            print(f"  {local_path(base, f).relative_to(base)}")
        raise SystemExit(f"先运行：python scripts/tinyllm-real-model-refs.py --fetch {base}")
    problems = []
    for slug in SPEC:
        md = DOCS / f"{slug}.md"
        before = len(problems)
        block = section(slug, base, problems)
        status = f"{len(SPEC[slug][1]) - (len(problems) - before)}/{len(SPEC[slug][1])} 条找到"
        if check or block is None:
            print(f"[{'check' if check else 'skip'}] {slug}: {status}")
            continue
        newline = "\r\n" if b"\r\n" in md.read_bytes() else "\n"   # 保持原文件的换行风格，避免 Windows 上整篇文件都显示为改动
        text = md.read_text(encoding="utf-8")
        if START in text and len(problems) > before:              # 已经有一节，这次又不完整：保留原样，不拿残缺的覆盖
            print(f"[keep] {slug}: {status}，保留已有的一节")
            continue
        if START in text:
            text = text[: text.index(START)] + block + text[text.index(END) + len(END):]
        else:
            # 放在本章结论之前；规划中的章节还没有结论，就放在检查理解之前
            anchor = text.index("\n## 本章结论") if "\n## 本章结论" in text else text.index("\n## 检查理解")
            text = text[:anchor] + "\n" + block + "\n" + text[anchor:]
        md.write_text(text, encoding="utf-8", newline=newline)
        print(f"[real-model] {md.relative_to(ROOT)}（{status}）")
    if problems:
        print(f"\n{len(problems)} 个条目找不到，已跳过（改 SPEC 后重新运行即可）：")
        for slug, what, msg in problems:
            print(f"  {slug} · {what}：{msg}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
