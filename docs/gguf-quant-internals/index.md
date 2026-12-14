---
title: GGUF 量化内幕
description: 从一个量化块的字节布局出发，读懂 GGUF 模型、混合精度和端侧推理。收录 Datawhale 原书 20 章与 8 篇附录。
pageClass: gguf-book
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成 -->

# GGUF 量化内幕

**从块量化、K 量化到码本与三值量化**

一个 4 位权重，为什么落到文件里平均要占 4.5 位？从 Q4_0 的 18 个字节出发，跟着一个权重走过打包、读盘、反量化和矩阵乘，再看这些选择怎样影响模型质量和推理速度。

[从第 1 章开始阅读 →](./why-quantize.md) · [查看字节布局](./byte-layouts.md) · [运行 Python 示例](./reference.md)

<GgufMap />

## 怎样读这本书

- **第一次接触量化**，先读[数值基础](./numbers-and-error.md)和[容器结构](./container.md)，再手算一个 [Q4_0 块](./q4-0.md)。
- **正在选模型**，从[混合精度](./mixed-precision.md)看懂文件名，再对照[性能](./performance.md)和[质量评估](./validation.md)设计自己的测试。
- **正在写读取器**，把[字节图](./byte-layouts.md)与 [Python 参考实现](./reference.md)放在一起看，最后检查[跨引擎兼容性](./interoperability.md)。

::: info 关于这个版本
收录 Datawhale《GGUF 量化内幕》公测版（项目负责人张子辰），共 20 章、8 篇附录。本站补充了导读和自测，原书各语言示意片段按节展示。原书的分支状态、类型编号和实测数据有特定版本与设备背景，详见[附录 H](./references.md)。
:::

## 第一部分 · 数值与容器 {#part-1}

- [第 1 章 · 为什么需要 GGUF 量化](./why-quantize.md)<br>用每权重比特数估算模型体积，解释内存带宽怎样影响解码速度。
- [第 2 章 · 数值基础与量化误差](./numbers-and-error.md)<br>比较浮点和定点表示，分清舍入、截断和任务质量损失。
- [第 3 章 · GGUF 容器与张量类型](./container.md)<br>从文件头找到张量目录，按对齐要求算出张量在文件内的位置。

## 第二部分 · 简单块量化 {#part-2}

- [第 4 章 · Q4_0：块量化的起点](./q4-0.md)<br>拆开一个 Q4_0 块，算出实际位宽，并按正确顺序还原权重。
- [第 5 章 · Q8_0 与简单块家族](./simple-blocks.md)<br>对比 Q8_0、Q4_1、Q5_0 和 Q5_1 各自保存的尺度、偏移和高位。

## 第三部分 · K 系列超级块 {#part-3}

- [第 6 章 · K-quants 总览：超级块与两级尺度](./k-quants.md)<br>区分超级块和子块，追踪子块的尺度怎样由共享参数恢复。
- [第 7 章 · Q4_K：最常用的 K-quant](./q4-k.md)<br>按字节拆解 Q4_K，复原八组子块参数，并跟踪一次反量化。
- [第 8 章 · Q5_K：4-bit 主体加高位平面](./q5-k.md)<br>把独立的高位平面与低四位合并，解释 Q5_K 的存储开销。
- [第 9 章 · Q6_K：6-bit 子块与输出层](./q6-k.md)<br>辨认 Q6_K 的低位、高位和有符号子尺度，按位置恢复六位码。
- [第 10 章 · Q2_K 与 Q3_K：极端压缩的边界](./low-bit-k.md)<br>对照 Q2_K 和 Q3_K 的编码方式，计算更低位宽的收益与误差。

## 第四部分 · 码本与混合精度 {#part-4}

- [第 11 章 · IQ 系列：重要性矩阵与码本量化](./iq-codebooks.md)<br>跟踪重要性矩阵怎样影响量化选择，读懂 IQ1_S 的索引和查表过程。
- [第 12 章 · UD_IQ：Unsloth Dynamic 的模型级混合](./unsloth-dynamic.md)<br>区分模型级混合策略与张量编码，学会核对 UD 模型的实际组成。
- [第 13 章 · 三值量化：STQ1_0 与 PTQ1_0](./ternary.md)<br>对比稀疏三值与稠密三值的打包方法，识别模型依赖的额外变换。
- [第 14 章 · `_S` / `_M` / `_L` 与逐张量混合精度](./mixed-precision.md)<br>根据张量类型分布估算模型位宽，读懂文件名中的混合精度标记。

## 第五部分 · 工具链与验证 {#part-5}

- [第 15 章 · 量化工具链与工作流](./toolchain.md)<br>串起格式转换、校准、量化和部署前验证，找出各阶段的输入与产物。
- [第 16 章 · llama.cpp 量化代码架构](./llama-cpp.md)<br>从类型编号追到块结构和函数表，理解新格式需要接入哪些环节。
- [第 17 章 · 反量化与矩阵乘性能](./performance.md)<br>区分预填充与逐词解码，用吞吐、首字延迟和尾延迟描述一次基准。
- [第 18 章 · 正确性验证与质量评估](./validation.md)<br>为一个解码器设计从已知字节、完整张量到模型质量的三层检查。
- [第 19 章 · 跨引擎与格式互操作](./interoperability.md)<br>列出跨引擎读取前必须确认的元数据、编号、布局与变换约定。
- [第 20 章 · 未来与标准化](./standardization.md)<br>用布局、解码公式和验证样本评估一种新格式的可移植性。

## 附录 · 实现与速查 {#part-6}

- [附录 A · 公式速查](./formulas.md)<br>按格式查找块大小、有效位宽和反量化公式。
- [附录 B · 字节布局图集](./byte-layouts.md)<br>对照字节图、结构体和字段偏移，检查每个块的存储顺序。
- [附录 C · 最小 Python 参考实现](./reference.md)<br>下载并运行 Python 样例，逐块检查解析和解码结果。
- [附录 D · gguf-py API 速查](./gguf-py.md)<br>按操作查找 gguf-py 的读取、写入与编辑接口。
- [附录 E · llama.cpp 关键函数索引](./function-index.md)<br>从格式名定位 llama.cpp 的量化、反量化与点积函数。
- [附录 F · 实验脚本与命令](./experiments.md)<br>查阅构建、格式转换、校准、质量评测与速度测试命令。
- [附录 G · 术语表](./glossary.md)<br>按容器、编码、误差与推理性能查阅术语。
- [附录 H · 参考文献与版本说明](./references.md)<br>核对原书引用的源码、论文、分支和写作时的版本范围。

## 版本与改动

本站据[原书版本 fb0e2be](https://github.com/datawhalechina/gguf-quant-internals/tree/fb0e2be4a37717f1683d08cc1861db821761daad)整理。保留原书章节顺序、各语言示例与字符图，调整标题、数学公式、代码排版及章间导航，补充学习目标、常见误区与自测题。第 1–4 章校正带宽算例、零点公式、字符串长度与码值示例，附录 A、B 校正部分解码公式和位标记，附录 C 校订解析器、解码顺序和断言。其余示例与实验依原书收录，未逐项复现。

配合本站 [TinyLLM 的量化章节](/tinyllm/quantization)和 [Strata 的量化章节](/strata-inference/chapters/04-quantization)阅读，可以对照训练、文件与推理引擎三个环节。
