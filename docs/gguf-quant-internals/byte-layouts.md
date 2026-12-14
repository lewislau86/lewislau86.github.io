---
title: "附录 B · 字节布局图集"
description: "对照字节图、结构体和字段偏移，检查每个块的存储顺序。"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 fb0e2be / appendix-b -->

# 附录 B · 字节布局图集

[全书总览](./index.md) · [上一篇](./formulas.md) · [下一篇](./reference.md)

::: tip 查阅提示
对照字节图、结构体和字段偏移，检查每个块的存储顺序。
:::

<GgufMap active="byte-layouts" />

本附录集中展示全书 16 个核心格式的<strong>逐字节布局</strong>：每个格式都配有一张 ASCII 布局图、一个与 llama.cpp `ggml-common.h` 一致的 C 结构体，以及对应的 Python `struct` 描述。所有字节数都经过 `static_assert` 和 2026-10 主线源码核实（见 [原书核对记录](https://github.com/datawhalechina/gguf-quant-internals/blob/fb0e2be4a37717f1683d08cc1861db821761daad/docs/asset/facts-verified.md)、`asset/ggml-common.h`）。

先说明几条通用约定：

- `d` = FP16 位模式（2 字节，小端），`dm` = `d`+`m`（或 `d`+`dmin`）共 4 字节，`d`(f32) = 4 字节 FP32。
- Python 半精度用小端格式 `'<e'`；多字节整数用 `'<H'`（u16）、`'<I'`（u32）、`'<Q'`（u64）。
- 每张图宽度≤60 字符，偏移以块起始为 0。

## B.1 Q4_0（type 2，32 值 / 18 字节 / 4.5 bpw）

```text
偏移   0    1              17
     ┌─────┬─────────────────────────────┐
     │  d  │        qs[0..15]            │
     │ 2B  │        16 B                  │
     │ f16 │  32 个 4-bit 码（nibble）     │
     └─────┴─────────────────────────────┘
```

- 反量化：$y_i = d\cdot(q_i - 8)$。
- nibble 打包：`qs[j]&0xF` = 块内第 `j` 值，`qs[j]>>4` = 第 `j+16` 值。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-1{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-2{python} [Python]

## B.2 Q4_1（type 3，32 值 / 20 字节 / 5.0 bpw）

```text
偏移   0    1    2    3              19
     ┌─────┬─────┬─────────────────────────────┐
     │  d  │  m  │       qs[0..15]             │
     │ 2B  │ 2B  │        16 B                 │
     └─────┴─────┴─────────────────────────────┘
```

- 反量化：$y_i = d\cdot q_i + m$。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-3{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-4{python} [Python]

## B.3 Q5_0（type 6，32 值 / 22 字节 / 5.5 bpw）

```text
偏移   0    1       4  5               21
     ┌─────┬──────────┬─────────────────────────┐
     │  d  │ qh[0..3] │       qs[0..15]         │
     │ 2B  │  4 B     │       16 B              │
     │ f16 │ 5-th 位  │ 32 个 4-bit 码           │
     └─────┴──────────┴─────────────────────────┘
```

- 5-bit 码 = `qs` 低 4 位 + `qh` 对应位（第 8 章详述）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-5{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-6{python} [Python]

## B.4 Q5_1（type 7，32 值 / 24 字节 / 6.0 bpw）

```text
偏移   0    1    2    3       6  7               23
     ┌─────┬─────┬──────────┬─────────────────────────┐
     │  d  │  m  │ qh[0..3] │       qs[0..15]         │
     │ 2B  │ 2B  │  4 B     │       16 B              │
     └─────┴─────┴──────────┴─────────────────────────┘
```

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-7{cpp} [C++]

## B.5 Q8_0（type 8，32 值 / 34 字节 / 8.5 bpw）

```text
偏移   0    1                33
     ┌─────┬─────────────────────────────┐
     │  d  │     qs[0..31]  (int8)       │
     │ 2B  │         32 B                │
     └─────┴─────────────────────────────┘
```

- 反量化：$y_i = d\cdot q_i$（int8 有符号码，无需减偏移）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-8{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-9{python} [Python]

## B.6 Q2_K（type 10，256 值 / 84 字节 / 2.625 bpw）

注意：<strong>`d` 与 `dmin` 在结构体尾部</strong>（与 Q4_K 的前置布局不同）。

```text
偏移   0              15   16              79  80    81   82   83
     ┌───────────────┬────────────────────┬─────┬─────┐
     │ scales[0..15] │    qs[0..63]       │  d  │dmin │
     │ 16 B          │    64 B            │ 2B  │ 2B  │
     │ 每字节:       │  2-bit 码 4 个/字节 │     │     │
     │ 低4位=尺度系数 │                     │     │     │
     │ 高4位=最小值系数│                     │     │     │
     └───────────────┴────────────────────┴─────┴─────┘
```

- 16 子组 × 16 值；`sc = scales[is]`，`dl = d*(sc&0xF)`，`ml = dmin*(sc>>4)`。
- 2-bit 码：每组 4 字节，`shift` 依子组 0/2/4/6 步进。
- 公式：$y = d\cdot(\text{sc}\&0xF)\cdot((q\gg\text{shift})\&3) - d_{\min}\cdot(\text{sc}\gg4)$。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-10{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-11{python} [Python]

## B.7 Q3_K（type 11，256 值 / 110 字节 / 3.4375 bpw）

注意：`hmask` 在最前、`d` 在尾部。

```text
偏移   0              31   32              95  96          107  108  109
     ┌───────────────┬────────────────────┬──────────────┬─────┬─────┐
     │ hmask[0..31]  │    qs[0..63]       │ scales[0..11]│     │  d  │
     │ 32 B          │    64 B            │ 12 B (int8)  │     │ 2B  │
     │ 每字节 8 个高 1 位│ 2-bit 低 2 位     │ 尺度的 6-bit  │     │     │
     └───────────────┴────────────────────┴──────────────┴─────┴─────┘
```

- 3-bit 码 = `qs` 低 2 位 + `hmask` 高 1 位（hmask 位为 0 时减 4）。
- 尺度：`scales[12]` 解出 16 个 int8，`dl = d*(scales[is]-32)`。
- 公式：$y = d_l\cdot\big((q\&3) - (\mathrm{hm}\&m ? 0 : 4)\big)$。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-12{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-13{python} [Python]

## B.8 Q4_K（type 12，256 值 / 144 字节 / 4.5 bpw）

```text
偏移   0    1    2    3              15               143
     ┌─────┬─────┬────────────────┬─────────────────────────────┐
     │  d  │dmin │  scales[0..11] │         qs[0..127]          │
     │ 2B  │ 2B  │  12 B          │         128 B               │
     │     │     │ 6-bit s/m 交错 │  8 子块 × 16B，nibble 打包   │
     └─────┴─────┴────────────────┴─────────────────────────────┘
```

- 8 子块 × 32 值；`scales[12]` 交错存 8 个 6-bit 尺度 + 8 个 6-bit 最小值（`get_scale_min_k4`，见附录 A 与第 7 章）。
- 反量化：$y_i = d\cdot s_j\cdot q_i - d_{\min}\cdot m_j$。
- 4-bit 码：每 64 值一段，段内 `qs[l]&0xF` 与 `qs[l]>>4` 分属两个子块。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-14{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-15{python} [Python]

## B.9 Q5_K（type 13，256 值 / 176 字节 / 5.5 bpw）

```text
偏移   0    1    2    3              15   16          47           175
     ┌─────┬─────┬────────────────┬──────────┬────────────────────────┐
     │  d  │dmin │  scales[0..11] │ qh[0..31]│      qs[0..127]       │
     │ 2B  │ 2B  │  12 B          │ 32 B     │      128 B            │
     └─────┴─────┴────────────────┴──────────┴────────────────────────┘
```

- = Q4_K 加一个 1-bit 高平面 `qh[]`；5-bit 码 = `qs` 低 4 位 + `qh` 对应位。
- `qh` 位序：`u1=1,u2=2`，随子块步进 `<<=2`（第 8 章）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-16{cpp} [C++]

## B.10 Q6_K（type 14，256 值 / 210 字节 / 6.5625 bpw）

```text
偏移   0             127  128            191  192            207  208  209
     ┌──────────────┬──────────────┬──────────────┬─────┬─────┐
     │ ql[0..127]   │ qh[0..63]    │ scales[0..15]│     │  d  │
     │ 128 B        │ 64 B         │ 16 B (int8)  │     │ 2B  │
     │ 每字节 2 个低 4 位│ 每字节 4 个高 2 位 │ 8-bit 子块尺度 │     │     │
     └──────────────┴──────────────┴──────────────┴─────┴─────┘
```

- 16 子块 × 16 值；6-bit 码 = `ql` 低 4 位 + `qh` 高 2 位。
- 公式：$y_i = d\cdot \mathrm{scales}[j]\cdot(q_i - 32)$，无 `dmin`。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-17{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-18{python} [Python]

## B.11 IQ1_S（type 19，256 值 / 50 字节 / 1.5625 bpw）

<strong>注意</strong>：细纲记载为 74 字节/1.5 bpw，主线实际为 <strong>50 字节/1.5625 bpw</strong>（见 facts-verified）。

```text
偏移   0    1             32   33                   48  49
     ┌─────┬──────────────┬────────────────────────┬───┐
     │  d  │  qs[0..31]   │  qh[0..7]  (uint16)    │   │
     │ 2B  │ 32 B         │  16 B                  │   │
     │     │ 8 值/组 索引低8位│ 每组尺度(高12位)+delta(bit15) │   │
     └─────┴──────────────┴────────────────────────┴───┘
```

- 8 组 × 32 值；`dl = d*(2*((qh[ib]>>12)&7)+1)`；`delta = qh[ib]&0x8000 ? −0.125 : +0.125`。
- 每组内 4 个 8 值子组，索引 `qs[l] | (((qh[ib]>>3l)&7)<<8)` 查 `iq1s_grid`（2048 项）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-19{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-20{python} [Python]

## B.12 IQ2_XXS（type 16，256 值 / 66 字节 / 2.0625 bpw）

```text
偏移   0    1               64   65
     ┌─────┬────────────────┬───┐
     │  d  │ qs[0..31]      │   │
     │ 2B  │ 32 × uint16    │   │
     │     │ = 64 B          │   │
     └─────┴────────────────┴───┘
```

- 32 值一组；8 字节中第 2 个 uint32 的高 4 位 = 子组尺度，低 28 位 = 4 个 8 值子组的符号位。
- 每 8 值查 `iq2xxs_grid`（索引 `aux8[l]`）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-21{cpp} [C++]

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#python-22{python} [Python]

## B.13 IQ3_XXS（type 18，256 值 / 98 字节 / 3.0625 bpw）

<strong>注意</strong>：细纲写 3.4375 bpw，主线实际 IQ3_XXS = <strong>3.0625 bpw</strong>；3.4375 是 IQ3_S（见附录 A）。

```text
偏移   0    1              96  97
     ┌─────┬──────────────┬───┐
     │  d  │ qs[0..95]    │   │
     │ 2B  │ 96 B         │   │
     │     │ 含 4 值表项索引│   │
     │     │ + 符号位/子组尺度│   │
     └─────┴──────────────┴───┘
```

- 每 32 值组：后 4 字节 = 子组尺度（高 4 位）+ 4 组符号位；前 8 字节 = 8 个 `iq3xxs_grid` 索引（每项 4 值）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-23{cpp} [C++]

## B.14 IQ4_NL（type 20，32 值 / 18 字节 / 4.5 bpw）

```text
偏移   0    1              17
     ┌─────┬─────────────────────┐
     │  d  │    qs[0..15]        │
     │ 2B  │ 16 B                │
     │     │ 4-bit 索引 → kvalues_iq4nl │
     └─────┴─────────────────────┘
```

- 布局与 Q4_0 相同，但反量化是查<strong>非线性</strong>格点：`y = d*kvalues_iq4nl[q]`，`q` 为 4-bit 索引（第 11 章）。

<<< @/public/gguf-quant-internals/examples/byte-layouts.txt#cpp-24{cpp} [C++]

## B.15 STQ1_0（fork/PR，256 值 / 42 字节 / 1.3125 bpw）

> ⚠ 此格式<strong>不在 llama.cpp 主线</strong>，下面的布局采用细纲口径；真正落地前，必须再对照实际 fork/PR 文档复核（第 13 章）。

```text
偏移   0                   31  32        39  40  41
     ┌────────────────────┬──────────┬─────┬─────┐
     │  qs[0..31]         │ sign[8]  │  d  │     │
     │ 32 B               │ 8 B      │ 2B  │     │
     │ 4-bit 码本索引      │ 1 位符号/权重 │ f16 │     │
     └────────────────────┴──────────┴─────┴─────┘
```

- 3:4 稀疏：每 4 权重 1 零、3 个 ±d；32 种模式用 5 bit（4-bit 码本索引 + 1-bit 符号）。
- stride-16 分组，便于 NEON `vqtbl2q`/`vdotq_s32` 无重排解码。

## B.16 PTQ1_0（fork/PR，128 值 / 28 字节 / 1.75 bpw）

> ⚠ 同上，此格式不在主线；而且 <strong>Hadamard 折叠是必需变换</strong>，缺失后 logits 会完全错误（第 13 章）。

```text
偏移   0                23  24    25  26  27
     ┌──────────────────┬────────┬─────┬─────┐
     │  base3[0..23]    │ rem[2] │  d  │     │
     │ 24 B             │ 2 B    │ 2B  │     │
     │ 5 trits/字节      │ 4 trits/字节 │ f16 │     │
     └──────────────────┴────────┴─────┴─────┘
```

- 稠密三值，base-3 编码覆盖 128 trits（24×5 + 2×4 = 128）。
- 解码：trit ∈ {−1, 0, +1}，$y_i = d\cdot \mathrm{trit}_i$。

## B.17 附录说明

1. <strong>结构体顺序</strong>就是"磁盘顺序"：Q2_K/Q3_K/Q6_K 的 `d`（及 `dmin`）在尾部，Q4_K/Q5_K 的 `d`/`dmin` 在头部——编写解析器时务必按表处理，不要凭感觉猜布局。
2. <strong>static_assert</strong> 是检查格式正确性的第一道防线（第 3、16 章）；在 Python 侧，对应的检查是 `assert len(block) == N`。
3. STQ1_0/PTQ1_0 的字节数采用细纲口径；主线中相应位置已经被 Q1_0/Q2_0（type 41/42）占用，这正是第 13/19/20 章讨论的 id 冲突实例。

继续阅读 [附录 C · 最小 Python 参考实现](./reference.md)
