---
title: "附录 F · 实验脚本与命令"
description: "查阅构建、格式转换、校准、质量评测与速度测试命令。"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 fb0e2be / appendix-f -->

# 附录 F · 实验脚本与命令

[全书总览](./index.md) · [上一篇](./function-index.md) · [下一篇](./glossary.md)

::: tip 查阅提示
查阅构建、格式转换、校准、质量评测与速度测试命令。
:::

<GgufMap active="experiments" />

> 本附录把正文里反复出现的工具命令整理成一套<strong>可以直接照抄运行</strong>的端到端流程：从 Hugging Face 权重出发，依次经过转换、imatrix、量化、PPL/KL 校验，到最后在端侧冒烟。命令以 llama.cpp 主线（2026-10）与 gguf-py 0.19.0 为准。所有输出数字都是示意，请以你自己的模型与设备为准。

## F.1 环境准备

llama.cpp 从源码构建（支持 CMake 或 make），构建产物在 `build/bin/`；`convert_hf_to_gguf.py` 在仓库根目录，`gguf` Python 包用 pip 安装：

<<< @/public/gguf-quant-internals/examples/experiments.txt#bash-1{bash} [Shell]

常用可执行文件（`build/bin/` 下）：

| 工具 | 作用 | 正文章节 |
|---|---|---|
| `llama-quantize` | 量化（F16 GGUF → 量化 GGUF） | 第 15 章 |
| `llama-imatrix` | 生成重要性矩阵（imatrix） | 第 11、15 章 |
| `llama-perplexity` | 计算 PPL / KL 散度 | 第 2、18 章 |
| `llama-cli` | 命令行生成（冒烟测试） | 第 18 章 |
| `llama-bench` | 吞吐基准 | 第 17 章 |

## F.2 完整流水线（一条龙脚本）

下面的 bash 脚本把六步串起来。假设已经有一个 Hugging Face 格式的模型目录 `./hf-model` 和一份纯文本校准文件 `./data/wiki_sample.txt`。

<<< @/public/gguf-quant-internals/examples/experiments.txt#bash-2{bash} [Shell]

下面把每个步骤拆开，逐一说明要点：

<strong>步骤①</strong> `convert_hf_to_gguf.py` 的三个要点：
- 输出用 `--outfile`/`-o` 指定文件名，用 `--outtype` 指定精度：`f32`/`f16`/`bf16`/`q8_0`/`auto`。<strong>`auto` 按张量原始精度决定</strong>，通常表现为大部分 `bf16`。
- 转换阶段<strong>不做量化</strong>，只做容器转换与张量命名映射（HF 的 `model.layers.0.mlp.gate_proj.weight` → GGUF 的 `blk.0.ffn_gate.weight` 等）。输出 F16 GGUF 是后续量化和 imatrix 的<strong>唯一共同起点</strong>。
- 转换脚本按架构自动推断映射；对稀疏（MQA/GQA）模型会打印 attention 头数的协助提示，必要时用 `--ctx` 等参数显式指定。

<strong>步骤②</strong> `llama-imatrix` 的参数权衡：
- `--chunks`：把校准文本切成的块数。越大，重要性估计越稳定，但耗时越长；512 是常用值，质量敏感可加到 2k。
- `-c` 上下文长度：默认较小时，每块只影响前 2048 token 的激活；`-c 2048` 与模型训练长度一致时估计最准。
- `-ngl 99`：全部层 offload 到 GPU，让校准过程更快；纯 CPU 机器可省略。
- `-o` 输出 imatrix 文件路径（如 `imatrix.dat`）。
- 校准数据<strong>领域最好与最终部署数据接近</strong>——imatrix 的本质是"哪些权重输出影响大"，一个针对代码的模型用纯英文小说校准，界外误差会变差（第 11 章）。

<strong>步骤③</strong> `llama-quantize`：
- 第三参数是<strong>策略名</strong>（`Q4_K_M`、`Q5_K_M`、`IQ3_XXS` …），不是单一 `ggml_type`。`_S`/`_M`/`_L` 表示内部混合规则的激进程度（第 14 章）。
- `--imatrix` 传 imatrix 文件。<strong>IQ 系列必须传</strong>：IQ 格式没有"无 imatrix 的参考量化实现"（第 3 章/附录 E 提到 `from_float_ref = NULL`），不传 imatrix 时 `llama-quantize` 会拒绝或质量显著下降。
- 常见错误：`-ngl` 只在运行工具、不在量化时指定；量化是离线批处理，与 GPU 无关。

## F.3 PPL 与 KL：两种校验的区别

`llama-perplexity` 输出形如：

```text
perplexity: 6.2345
```

`--kl-divergence-base model-f16.gguf` 会额外打印相对基础模型的 KL 散度与每种度量下的劣化百分比：

```text
...
  ▏F16 (base)  : 6.0450
  ▏Q4_K_M     : 6.2345   (KL: 0.1234)   (PPL: +3.1%)
```

- <strong>PPL（困惑度）</strong>：衡量模型对测试文本的平均负对数似然，越低越好。PPL 按整体分布打分，对"整体丢了一点"敏感。
- <strong>KL 散度</strong>：量化模型 logits 相对基础模型 logits 的差异，对"输出形状/锐度变了"敏感。
- 用法建议（第 2、18 章）：<strong>K-quants 用 PPL 劣化百分比</strong>（如 `+0.8%`），<strong>IQ/三值格式更依赖 KL</strong>，因为它们的误差是"查表走偏"而非平滑劣化，单一 PPL 数字会掩盖任务能力变化。

## F.4 类型分布检查脚本（gguf-py）

量化之后第一件事是：<strong>确认文件内部真的如策略所声明</strong>。这个脚本直接打开 GGUF，按 `ggml_type` 统计张量：

<<< @/public/gguf-quant-internals/examples/experiments.txt#python-3{python} [Python]

运行 `python check_types.py model-q4_k_m.gguf` 的期望输出大致像：

```text
architecture = llama
file_type    = 15
类型分布（数量 / 占比）:
  Q4_K              384  (87.7%)
  F32                52  (11.9%)
  Q6_K                2  ( 0.5%)
```

`file_type = 15` 对应 `MOSTLY_Q4_K_M`（策略名）；但文件内部实际上是三种类型并存（这正是第 3、14 章反复强调的证据）。

## F.5 端侧基准的命令（第 17 章）

<<< @/public/gguf-quant-internals/examples/experiments.txt#bash-4{bash} [Shell]

第 17 章提醒我们：<strong>端侧基准不能只看平均 tok/s</strong>。真正决定"可不可用"的是 TTFT（首 token 延迟）和 P95 延迟。不同芯片组（Snapdragon / Tensor / Dimensity / Exynos）的 GPU delegate 延迟方差可达 ±12% 到 ±52%，所以脚本里"让同一模型在不同后端各跑一次"比"跑一次跑得飞快"更有参考意义。

## F.6 三值格式的额外步骤（第 13 章）

STQ1_0 / PTQ1_0 不在主线（facts-verified §1）。如果你在某个 fork 构建中使用：

<<< @/public/gguf-quant-internals/examples/experiments.txt#bash-5{bash} [Shell]

<strong>正确的三值部署 = 格式正确 + 变换正确 + 后端覆盖正确</strong>。三者缺一，logits 都会出错（第 13 章的"Hadamard 陷阱"）。

## F.7 附录小结

- <strong>一条流水线</strong>：`convert → imatrix → quantize → check_types → perplexity → llama-cli`。
- <strong>两个必查</strong>：量化后用 gguf-py 确认类型分布；部署前在目标后端跑一次短生成。
- <strong>三组命令</strong>：`llama-imatrix -m f16.gguf -f cal.txt -ngl 99 --chunks 512 -c 2048 -o im.dat`、`llama-quantize f16.gguf out.gguf Q4_K_M --imatrix im.dat`、`llama-perplexity -m out.gguf -f test.txt --kl-divergence-base f16.gguf`。

继续阅读 [附录 G · 术语表](./glossary.md)
