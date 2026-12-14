---
title: "附录 C · 最小 Python 参考实现"
description: "下载并运行 Python 样例，逐块检查解析和解码结果。"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 fb0e2be / appendix-c -->

# 附录 C · 最小 Python 参考实现

[全书总览](./index.md) · [上一篇](./byte-layouts.md) · [下一篇](./gguf-py.md)

::: tip 查阅提示
下载并运行 Python 样例，逐块检查解析和解码结果。
:::

<GgufMap active="reference" />

::: info 本站校订版 · Python 3.9 及以上
<a href="/gguf-quant-internals/code/reference.py" download>下载完整脚本 reference.py</a>，运行 `python reference.py` 检查手工构造的字节样例。安装 `gguf==0.19.0` 和 `numpy` 后，还可以运行 `python reference.py model.gguf`，抽查本地模型的 Q4_0、Q4_K 和 Q6_K 张量。IQ1_S 仅展示部分码表，三值示例按附录 B 演示布局，未验证特定分支的模型。
:::

本附录为你提供一套<strong>可独立运行</strong>的最小 Python 参考实现，内容包括：一个 GGUF 解析器、六个格式的解码器（Q4_0 / Q4_K / Q6_K / IQ1_S / STQ1_0 / PTQ1_0），以及和官方 `gguf` 库做交叉验证的脚本。

设计原则：

- C.1–C.9 只使用 Python 标准库，因此可以直接 `python3` 运行；
- 每个解码器都配<strong>手工字节验证断言</strong>——构造一块已知字节，断言解码结果与期望一致；
- 位序严格对齐 llama.cpp 主线 `ggml-quants.c`（Q4_K 的 `get_scale_min_k4`、Q6_K 的 `ql`/`qh` 位移、IQ1_S 的 `qh` 低 12 位索引扩展 + `IQ1S_DELTA`）；
- STQ1_0 / PTQ1_0 不在主线，是 fork/PR 格式，本附录按细纲记载的布局实现，<strong>落地使用前须以实际 fork 文档复核</strong>。

> 术语（已在第 4、7、9、11、13 章定义）：<strong>块（block）</strong>是共享尺度的最小量化单元；<strong>bpw</strong> = 块字节数×8÷块内权重数；<strong>nibble</strong> 是半字节（4 bit）；<strong>grid/codebook</strong> 是码本查表；<strong>trit</strong> 是三值单位。本示例按小端（`<`）解释文件。

## C.1 工具函数：FP16 位模式 ↔ 浮点

GGUF 里的尺度 `d`，大多以 FP16 的位模式存储（也就是 2 个字节）。好在这件事 Python 早就替我们想好了——`struct` 模块用 `'<e'` 就能直接完成转换：

<<< @/public/gguf-quant-internals/code/reference.py#float16

## C.2 GGUF 解析器

GGUF 的文件布局（第 3 章详述）依次是：header → KV 数组 → tensor_infos 数组 →（对齐填充）→ 数据段。

<<< @/public/gguf-quant-internals/code/reference.py#reader

<strong>手工验证</strong>：构造一个 1 个 KV（`test.arch = "llama"`）+ 1 个 F32 张量的最小 GGUF，解析它：

<<< @/public/gguf-quant-internals/code/reference.py#fixture

> <strong>注意</strong>：`tensor_infos[i].offset` 是相对数据段起点的偏移。读一个张量的原始字节 = `buf[data_offset + offset : data_offset + offset + n_bytes]`。`n_bytes` 由 `ggml_type` 决定（见 C.3 的表）。

## C.3 解码器公共骨架

每个解码器的签名统一为 `decode_xxx(block_bytes, n) -> list[float]`：输入若干块字节，输出 `n` 个 float。`BLOCK_BYTES`、`BLOCK_VALUES`、`BITS_PER_WEIGHT` 是每个格式的元数据。

<<< @/public/gguf-quant-internals/code/reference.py#formats

## C.4 Q4_0 解码器

Q4_0：18 字节/32 值。`d`(f16) + `qs[16]`，每个字节低 nibble = 第 j 个权重、高 nibble = 第 j+16 个权重。公式 `y = d·(q − 8)`。

<<< @/public/gguf-quant-internals/code/reference.py#q4-0

## C.5 Q4_K 解码器

Q4_K：144 字节/256 值。`dm`(4，含 `d`+`dmin`) + `scales[12]` + `qs[128]`。关键在 6-bit 交错打包（第 7 章）：<strong>`scales[12]` 不是"尺度 6 字节 + 最小值 6 字节"，而是交错位流</strong>，必须用 `get_scale_min_k4` 解包。解码端 `y = d·sc·q − dmin·m`，<strong>sc/m 是 6-bit 整数、不再除以 63/64</strong>（归一化已由量化端折进 `d`/`dmin`）。

<<< @/public/gguf-quant-internals/code/reference.py#q4-k

## C.6 Q6_K 解码器

Q6_K：210 字节/256 值。`ql[128]`（低 4 位）+ `qh[64]`（高 2 位）+ `scales[16]`（int8）+ `d`。16 个子块 × 16 值，公式 `y = d·scales[j]·(q − 32)`，无 `dmin`。

位序（第 9 章）：以 128 值段为单位，`ql[l]`/`qh[l]` 的 4 个 2-bit 组分别给位置 `l, l+32, l+64, l+96`：

<<< @/public/gguf-quant-internals/code/reference.py#q6-k

## C.7 IQ1_S 解码器

IQ1_S：50 字节/256 值。`d`(f16) + `qs[32]` + `qh[8]`（uint16）。<strong>这是码本查表格式</strong>：每 32 值一组，组尺度 `dl = d·(2·((qh[ib]>>12)&7)+1)`（∈ {1,3,5,...,15} 倍 d），每 8 值查一次 `iq1s_grid`（2048 项、每项 8 个 int8），索引 11 bit = `qs[l]` 8 bit + `(qh[ib]>>3l)&7` 3 bit。反量化 `y = dl·(grid[j] + delta)`，`delta = ±0.125`（`IQ1S_DELTA`）由 `qh[ib]` 的 bit15 决定。

> 完整 `iq1s_grid` 有 2048 项，在 llama.cpp 的 `ggml-common.h`（`GGML_TABLE_BEGIN(uint64_t, iq1s_grid, NGRID_IQ1S)`）。下面只列前几项作演示；真实使用时需完整导入该表。

<<< @/public/gguf-quant-internals/code/reference.py#iq1-s

## C.8 STQ1_0 解码器（fork 格式，按细纲布局）

STQ1_0 是 <strong>3:4 稀疏三值</strong>格式（第 13 章）：每 4 个权重恰好 1 个零、3 个 ±d；32 种模式用 5 bit 编码（4-bit 模式索引 + 1-bit 符号）。细纲记载块为 42 字节/256 值：`qs[32]`（码本索引）+ `sign[8]` + fp16 `d`。<strong>stride-16 分组</strong>：每组 4 个权重取 `w0, w16, w32, w48`（而非连续四个），便于 SIMD 无重排解码。

> 该格式不在 llama.cpp 主线，以下为按细纲布局的最小解码骨架，<strong>字段名/模式表须以实际 fork 文档复核</strong>。

<<< @/public/gguf-quant-internals/code/reference.py#stq1

> <strong>验证要点（第 18 章）</strong>：检查每个 4-lane 组恰好一个零；任何"一组两个零"或"一组没零"都说明模式表/打包实现有误。

## C.9 PTQ1_0 解码器（fork 格式，按细纲布局）

PTQ1_0 是<strong>稠密三值</strong>格式：不强制稀疏位置，任何权重都可是零，因此用 <strong>base-3 编码</strong>。细纲记载块为 28 字节/128 值：24 字节装 5 trits/字节（3⁵=243 < 256）+ 2 字节余数（4 trits/字节）+ fp16 `d`。

<<< @/public/gguf-quant-internals/code/reference.py#ptq1

> ⚠ <strong>Hadamard 折叠</strong>：PTQ1_0 的磁盘权重以 Hadamard 折叠形式存储。上面的解码器只还原"折叠后的值"；真正推理时<strong>必须</strong>在激活侧做 Hadamard 变换（见第 13.3.4 节），否则 logits 完全错误。<strong>格式正确但缺失旋转仍然是错的。</strong>

## C.10 与 gguf-py 的交叉验证脚本

这里检查 Q4_0、Q4_K 和 Q6_K。IQ1_S 只收录四个演示码本项。把我们的解码器当作"自研实现"，与官方 `gguf.dequantize` 逐块比较。这是第 18 章"参考实现交叉验证"的可执行版。

<<< @/public/gguf-quant-internals/examples/reference.txt#bash-1{bash} [Shell]

<<< @/public/gguf-quant-internals/code/reference.py#compare

> 若某格式交叉验证 `FAIL`，先怀疑自研解码器（位序/打包），而不是官方库——第 18 章的原则：<strong>任何偏差都应先怀疑自己</strong>。
> 注意 STQ1_0 / PTQ1_0 不在主线 gguf-py 中，交叉验证需使用对应 fork 的实现。

## C.11 使用速查

| 目的 | 代码 |
|---|---|
| 解析一个 GGUF 文件 | `r = GgufReader.load('model.gguf')` |
| 打印张量类型分布 | `from collections import Counter; Counter(t.ggml_type for t in r.tensors)` |
| 取某个张量的原始字节 | `b = buf[r.data_offset + t.offset : ...]`（见 C.2 注释） |
| 反量化一个张量 | `decode_q4_k(raw, n_elements)` 等 |
| 与官方库交叉验证 | C.10 的 `cross_check()` |
| 确认格式的 bpw | `FORMAT_TABLE['Q4_K'][2]  # 4.5` |

本附录的代码追求<strong>清晰和正确</strong>，不追求速度。真实推理引擎的反量化用 SIMD 一次处理一整块（见第 17 章），但无论多快，字节规则都和这里逐行一致。

继续阅读 [附录 D · gguf-py API 速查](./gguf-py.md)
