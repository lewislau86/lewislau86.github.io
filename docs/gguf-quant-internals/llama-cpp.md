---
title: "第 16 章 · llama.cpp 量化代码架构"
description: "从类型编号追到块结构和函数表，理解新格式需要接入哪些环节。"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 fb0e2be / chapter16 -->

# 第 16 章 · llama.cpp 量化代码架构

[全书总览](./index.md) · [上一篇](./toolchain.md) · [下一篇](./performance.md)

::: tip 本章学习目标
从类型编号追到块结构和函数表，理解新格式需要接入哪些环节。
:::

<GgufMap active="llama-cpp" />

前面几章，我们一直在"读"代码：看 `block_q4_K` 怎么布局、`get_scale_min_k4` 怎么解包、`dequantize_row_iq1_s` 怎么查表。这一章要换个视角，从"<strong>写</strong>代码"的角度来解剖 llama.cpp——想象一下，你要往这个项目里加一个全新的量化格式，该改哪些文件？每改一处，又会发生什么？

这可不是一个虚构的问题。第 13 章的三值格式 STQ1_0、PTQ1_0 就是活生生的例子：它们先在自己的 fork 或 PR 里诞生，然后要经过一套固定的"注册流程"，才可能被主线接受。搞懂这套流程，你不仅能读量化代码，还能安全地扩展它。

先给你一个全景式的概览。在 llama.cpp 里加一个新的量化格式，几乎必然要动到三个核心文件，外加一个测试目标：

```text
想新增一个量化格式，需要动的东西

  ┌─────────────────────────────────────────────────────────┐
  │ ① ggml.h       枚举 type id、更新 GGML_TYPE_COUNT、      │
  │                ggml_ftype                               │
  │ ② ggml-common.h 定义块结构体 block_xxx + static_assert  │
  │ ③ ggml.c       在 type_traits[] 注册：块大小/类型大小/   │
  │                反量化函数指针                            │
  │ ④ ggml-quants.c 实现 quantize_row_* / dequantize_row_*  │
  │                （参考版本，保证正确性）                   │
  │ ⑤ tests        test-quantize-fns 通过（参考实现交叉验证）│
  │ ⑥ 各后端        CPU SIMD → Metal → CUDA/Vulkan          │
  └─────────────────────────────────────────────────────────┘
```

照例先把几个术语统一一下。<strong>type id</strong>：`ggml_type` 枚举里给每种格式分配的整数编号，GGUF 文件里每个张量的 `type` 字段就是它（见 3.2 节）。<strong>`GGML_TYPE_COUNT`</strong>：枚举的总长度，用来定义 `type_traits` 数组究竟有多大。<strong>分派（dispatch）</strong>：根据 type id 挑出合适的函数去执行，过程有点像查表。<strong>参考实现（reference implementation）</strong>：最简单、只求正确的实现，完全不追求速度，是验证 SIMD 优化有没有算错的基准。<strong>`vec_dot`</strong>：向量点积的缩写，也是量化矩阵乘的核心算子。

## 16.1 类型注册的三个文件

### 16.1.1 `ggml.h`：type id 与 `GGML_TYPE_COUNT`

第一个要改的文件，是头文件 `ggml.h`，因为<strong>一切的入口，都是"这个格式叫什么编号"</strong>。编号要是没注册，后面所有的表都无从查起。

`ggml.h` 里有一整段枚举，把所有类型逐项列出来。我们看一段真实的 llama.cpp 主线代码（2026 年版本）：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-1{c} [C]

有两处细节需要留意：

<strong>第一，被移除的格式，编号也不会复用。</strong> `Q4_2 = 4`、`Q4_3 = 5` 的注释里写着 "support has been removed"，可 4、5 这两个编号，依然被注释"占着位"留着。为什么？因为<strong>旧的 GGUF 文件里，可能有张量正好带着编号 4 或 5</strong>；读取端看到它，必须能认出"这是已移除的类型"并报错，而不能误当成别的格式。一旦复用了编号，老文件的解读就会彻底错乱。这就是 3.4 节"type id 兼容性"在源码里落地的样子：编号是一种<strong>历史契约</strong>，只能追加，不能回收。

<strong>第二，`GGML_TYPE_COUNT` 决定所有数组的大小。</strong> 在 `ggml.c` 里，`type_traits` 是这样定义的：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-2{c} [C]

`type_traits[]` 数组的长度，正好就是 `GGML_TYPE_COUNT`。新增一个格式，意味着枚举里多一项，`GGML_TYPE_COUNT` 会自动变大一格（它总是待在枚举末尾），数组也跟着扩容。反过来，如果你忘了在枚举里加类型，却直接在 `type_traits[]` 里写 `[GGML_TYPE_MINI1] = {...}`，编译就会因为"下标是未定义枚举值"而报错——<strong>枚举就是强制注册的第一道闸门</strong>。

除了 `ggml_type`，还有第二份枚举需要跟着同步：`ggml_ftype`。它定义在 `ggml.h`（或者 model loader 相关的头文件里），管的是"文件级量化策略"的编号——比如 `MOSTLY_Q4_K_M = 15`（见 3.2.3 节，`general.file_type` 字段就是它）。想新增一个策略（比如"主体 Q3_K + 输出 Q6_K"），就需要在 `ggml_ftype` 里分配一个新编号，并且在 `llama-quantize` 的命令行枚举里挂上对应的字符串。

### 16.1.2 `ggml-common.h`：块结构体与 `static_assert`

编号注册好了，接下来要定义的是"这个格式的块到底长什么样"。块的结构体定义在 `ggml-common.h` 里，这正是第 3 章反复强调的 POD 约束落地的地方。看真实的 `block_q4_K`：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-3{c} [C]

这里有两个写法值得解释一下：

- <strong>`GGML_EXTENSION union { ... }`</strong>：`d` 和 `dmin` 这两个 `ggml_half` 被包进了一个 union，整体又声明成 `ggml_half2`（2 字节 × 2）。这样做的目的，是允许 SIMD 后端一次读 4 个字节，把它们当成一个向量加载。`GGML_EXTENSION` 只是兼容 MSVC 的宏，不影响布局。
- <strong>`static_assert`</strong>：编译期的断言。`sizeof(block_q4_K)` 必须精确等于 `2+2+12+128=144`。第 3 章说过，编译器可能为了对齐而填充字节；这个断言，就把"块大小错了"从运行时崩溃，提前到了编译失败。

<strong>为什么结构体必须定义在这里，而不是藏在实现文件里？</strong> 因为 `ggml-common.h` 会被<strong>所有后端</strong>包含：CPU 的 `ggml-quants.c`、CUDA 的 `ggml-cuda.cu`、Metal 的 `ggml-metal.m`……每个后端，都要按同一份字节布局来解释数据。如果把这个结构体塞进某个后端的私有文件里，其他后端就无从得知磁盘上的那 144 个字节该怎么拆。`static_assert` 放在这里，等于对全世界宣布："我的格式就是这 144 个字节，谁都不许往里塞填充。"

### 16.1.3 `ggml.c`：`type_traits` 分派表

第三个文件是 `ggml.c`，那张决定一切的 `type_traits[]` 表就躺在里面。看真实的注册条目：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-4{c} [C]

这张表把 type id 映射成了五样东西：

- `type_name`：字符串形式的名字，`llama-quantize` 的命令行、各种错误信息，全靠它。
- `blck_size`：每个块覆盖多少个浮点值。
- `type_size`：每个块占多少字节。<strong>`bpw = type_size × 8 / blck_size`</strong>，比如 Q4_0 就是 `18×8/32 = 4.5`（这一路我们从第 4 章算到了现在）。
- `to_float`：反量化函数指针，负责把"量化块"变成"浮点行"。
- `from_float_ref`：参考量化函数指针，负责把"浮点行"变成"量化块"。

<strong>缺少条目会发生什么？</strong> `type_traits[type]` 走的是纯数组下标访问，没有任何"越界检查"。如果某个 type id 在枚举里存在、却没有对应的条目，下标就会落进数组里那个默认的零值条目：`type_size = 0`、`to_float = NULL`。运行时，要么算出 0 字节这种荒谬的尺寸，要么干脆调用空指针直接崩溃。这正是 3.4 节"GGUF 可读 ≠ 构建可分派"在源码层面的原因——<strong>一个构建能不能跑某个格式，就看它 `type_traits[]` 里到底有没有那一行。</strong>

用一张图总结注册流程：

```text
新增格式的注册流程（三个文件一条链）

  ggml.h             ggml-common.h          ggml.c
  ┌──────────────┐   ┌──────────────────┐   ┌─────────────────────┐
  │ 枚举加一项    │   │ 定义 block_mini1  │   │ type_traits[] 里     │
  │ GGML_TYPE_   │──►│ + static_assert  │──►│ [GGML_TYPE_MINI1] = │
  │ MINI1        │   │ 锁定大小          │   │ { .blck_size,       │
  │ COUNT++      │   │                  │   │   .type_size,       │
  └──────────────┘   └──────────────────┘   │   .to_float, ... }   │
                                            └─────────────────────┘
  编号（身份证）       布局（长什么样）         行为（怎么解码）
```

这三者缺一不可：没编号，别人认不出来；没布局，字节没法拆分；没注册，运行时就没有函数可调。

## 16.2 量化与反量化函数契约

### 16.2.1 `quantize_row_*` 与 `dequantize_row_*`

注册表里的函数指针，指向的都是 `ggml-quants.c` 里的实现。这一节，我们先说最基础的契约：两个方向的"行"函数。

看真实的 Q4_K 反量化函数（在 `ggml-quants.c` 里）：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-5{c} [C]

函数名里的那个 `row`，暗示着它的调用约定：<strong>一次处理一行（row）</strong>。签名统一是 `(const block_X * x, float * y, int64_t k)`，其中：

- `x`：指向一块一块的量化数据。
- `y`：输出缓冲，用来接收解出来的浮点值。
- `k`：<strong>总元素数</strong>（注意不是块数），并且必须满足 `k % QK == 0`——所以每个函数开头都必有 `assert(k % QK_K == 0)`。不够一块的尾巴，是不允许存在的；这是"块"这种粒度带来的硬约束（第 4 章讲过，所有张量的元素数，都必须是块大小的整数倍）。

反方向则是 `quantize_row_q4_K_ref`（名字里的 `_ref`，表示这是参考实现）：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#c-6{c} [C]

<strong>参考实现和 SIMD 优化实现，到底是什么关系？</strong> 每个格式通常都有至少两个版本：一个"参考"版（`*_ref`，清晰、慢、保证正确），一到多个"优化"版（AVX2、NEON，快、难读）。优化版不能"自己单独正确"——它必须和参考版产出<strong>完全一致</strong>的字节，否则就是解包打错了。这份一致性，靠测试来保证（16.3.1 会讲 `test-quantize-fns`）。一句话总结：<strong>参考实现是正确性的锚，SIMD 是速度的船，船不能偏离锚。</strong>

下面用三种语言，对照这三个概念的骨架。例子用一个假想的格式 `MINI1` 来做——别紧张，它非常简单：每块 8 个值、1 个 FP16 尺度、8 个 1-bit 码（每个值 1 位）。MINI1 的一个块只有 3 字节：2 字节尺度 + 1 字节码。

<strong>C++（参考反量化 + 量化）：</strong>

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#cpp-7{cpp} [C++]

<strong>C#（.NET 5+）：</strong>

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#csharp-8{csharp} [C#]

<strong>Python：</strong>

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#python-9{python} [Python]

这个 MINI1 虽然简陋，但它的函数签名、断言、结构体布局，和真实的 Q4_K/Q4_0 完全同构——<strong>看懂了它，就等于看懂了 llama.cpp 里几十个量化格式的函数骨架。</strong>

### 16.2.2 `vec_dot_*`：避免完整反量化的点积

`dequantize_row_*` 解决的是"怎么把量化块变回浮点"。可如果矩阵乘的每一步，都先把整行反量化成浮点、再算点积，那么量化全省下来的带宽就白省了——因为反量化这个过程本身，就在搬运和计算数据。llama.cpp 的核心优化是：<strong>直接在 `vec_dot_*` 里消费量化块，边解包边乘加</strong>。

先用文字描述一下，一次"量化点积"到底在做什么。我们要算的是浮点激活向量 $a$ 和量化权重块 $b$ 的内积：

```text
朴素做法：先反量化再点积
  b(量化块) ──dequantize──► b'(浮点) ──►  Σ a[i] * b'[i]

优化做法：vec_dot 直接消费量化块
  a(浮点) ──────────────┐
                        ├──► vec_dot_q4_K(a, b) ──► 内积结果
  b(量化块) ────────────┘
  在块内同步做：解尺度、解 4-bit 码、乘加
```

`vec_dot_*` 的实际实现，会尽量把"解包"和"乘加"融合在一起。以 Q4_K 的 CPU 内核思路为例：对一个 256 值超级块，先解出 8 个子块的 `sc * d` 和 `m * dmin`；然后对每个 4-bit 码，把 `d1 * q - m1` 这种"乘完再加一个负偏移"的式子，拆成 `d1*q + (-m1)`——负偏移可以预先累加，于是内积就变成了"浮点 × 整数码"的乘加，最后再统一减掉。这样，SIMD 就能一次处理一大堆整数乘加。

<strong>也正是在这里，IQ 的查表路径和 K-quants 的算术路径分道扬镳：</strong>

- K-quants（Q4_K、Q6_K 等）走<strong>算术路径</strong>：解码无非是乘法和减法，SIMD 用乘加指令就能搞定。
- IQ 系列（IQ1_S、IQ2_XXS 等）走<strong>查表路径</strong>：解码是"取索引 → 查 `iq1s_grid` → 加符号/修正"，SIMD 需要 `vqtbl` 这类查表指令（第 11 章讲过），GPU 后端的实现难度要高得多。

这就是为什么在同一个模型里，Q4_K 在几乎所有后端上都很快，而 IQ1_S 在某些后端上却可能成为瓶颈（第 17 章会给出对比数据）。<strong>`vec_dot` 是格式差异真正变成性能差异的地方</strong>——反量化函数定义了正确性，`vec_dot` 定义了速度。

## 16.3 新增格式的最小步骤

把前两节的零件拼起来，就得到了一份可以照着做的清单。

### 16.3.1 结构体 → 参考量化/反量化 → type_traits → 测试

按照依赖顺序，一共六步：

```text
新增 MINI1 的最小步骤

  ┌─ ① ggml.h: GGML_TYPE_MINI1 = 43, GGML_TYPE_COUNT = 44
  ├─ ② ggml-common.h: block_mini1 + static_assert(sizeof==3)
  ├─ ③ ggml-quants.c: quantize_row_mini1_ref + dequantize_row_mini1
  ├─ ④ ggml.c: type_traits[GGML_TYPE_MINI1] = { ... 注册指针 ... }
  ├─ ⑤ tests/test-quantize-fns.c: 加 MINI1 到测试表
  └─ ⑥ 用 gguf-py 交叉验证：自己写的最小 GGUF 反量化 == dequantize()
```

第 ⑤ 步的 `test-quantize-fns`，是正确性的守门员。它做的事可以用一句话概括：<strong>对每个格式，随机生成浮点数据 → 参考量化 → 参考反量化 → 比较误差</strong>；与此同时，还要<strong>用 SIMD 优化版去量化 → 与参考版逐字节比对</strong>。新增格式只需要把 `block_mini1` 的 `from_float_ref`/`to_float` 挂进测试表，测试就会自动检查两件事：

1. 参考反量化之后的误差在阈值以内（说明格式定义正确）；
2. 优化实现与参考实现的字节完全一致（说明 SIMD 没有解包错）。

这也是为什么 3.1.4 节要把"参考实现"强调得那么重——<strong>它不只是给 CPU 用的一个慢速版本，更是所有优化版和所有测试的"标准答案"。</strong>

第 ⑥ 步"与 gguf-py 交叉验证"，是最容易被人忽略、却最能揪出位序错误的一步。写完参考实现之后，用 Python 手工构建几个字节（就像第 7 章那样），喂给 `dequantize()`，再和自己 C++ 那套反量化输出的结果对比：

<<< @/public/gguf-quant-internals/examples/llama-cpp.txt#python-10{python} [Python]

如果两个实现的输出对不上，那几乎总是位序或者尺度合成的问题，而不是数学的问题——因为参考反量化的数学，实在是太简单了。<strong>跨实现做逐字节比对，是揪出"位序/打包错误"最有效的手段</strong>，这个原则到第 18 章还会完整展开。

### 16.3.2 后端扩展：CPU SIMD → Metal → CUDA/Vulkan

参考实现通过测试之后，真正的性能工作才开始。后端的扩展顺序，也很讲究：

```text
后端扩展的顺序与验证闭环

  CPU 参考实现 ──test-quantize-fns──► 正确
      │
      ▼
  CPU SIMD（AVX2 / NEON）
      │  每个后端都要重新做"与参考实现字节一致"验证
      ▼
  Metal（Apple）
      ▼
  CUDA / Vulkan（NVIDIA / 通用 GPU）
```

每一步的规则都相同：<strong>新后端的量化/反量化/`vec_dot`，必须和 CPU 参考实现逐字节一致。</strong> 这里有一个常见误解，就是"GPU 上跑通了就算对了"——GPU 内核为了向量宽度，往往会做更激进的解包顺序调整（比如把 6-bit 位序重排），跑通了不代表没有系统性的错误；只有和参考实现逐字节比对过的结果，才算数。

这也正是第 13 章那些三值格式的处境：STQ1_0 有 ARM NEON 和 AVX2 内核，但 Metal 的覆盖还不完整；PTQ1_0 的 Hadamard 变换，还依赖着额外的 PR。<strong>一个格式"在 CPU 测试通过了"，绝不等于"在你部署的后端就能用"</strong>——第 15 章的部署前检查清单，会教你怎么验证这件事。

::: warning 常见误区
只有枚举值还无法执行推理。检查块大小、参考实现和目标后端的运算路径。
:::

## 本章结论

这一章的内容，同样可以压缩成三条事实。

<strong>第一，新增格式的注册，是"三文件一条链"：`ggml.h` 给编号、`ggml-common.h` 给布局、`ggml.c` 给行为。</strong> 编号只能追加、不能回收（这是历史契约）；结构体靠 `static_assert` 锁死大小（这是 POD 约束）；`type_traits` 缺条目，运行时直接崩溃（分派表即是契约）。

<strong>第二，函数契约由一对"行函数"加上一个点积函数构成：`quantize_row_*`/`dequantize_row_*` 保证正确性，`vec_dot_*` 决定性能。</strong> 参考实现是正确性的锚，SIMD 是速度的船；K-quants 走算术路径，IQ 走查表路径，两者在 `vec_dot` 处分叉。

<strong>第三，正确的扩展顺序是"参考实现 → 测试 → 逐后端验证"，而不是"一上来就写最快的内核"。</strong> 每一步都要和参考实现、和 gguf-py 做逐字节交叉验证；三值格式当年的后端缺失，就是没把这条链走完的真实案例。

下一章，我们把视角从"代码怎么组织"，转向"代码跑得有多快"。同样是 4.5 bpw 的 Q4_0 和 Q4_K，解码开销会差多少？IQ1_S 的查表路径，在端侧会不会成为瓶颈？内存带宽、SIMD 覆盖、后端选择——这些，才是真正决定 tok/s 的变量。

## 检查理解

为什么新增格式要先写容易核对的参考实现？

<details><summary>参考答案</summary>

参考实现给出固定输入的预期结果，之后可逐块比较 SIMD 或其他后端的输出，定位偏移与位序错误。

</details>

## 参考资料

[原书本章](https://github.com/datawhalechina/gguf-quant-internals/blob/fb0e2be4a37717f1683d08cc1861db821761daad/docs/chapter16/index.md) · [公式速查](./formulas.md) · [参考文献与版本说明](./references.md)

继续阅读 [第 17 章 · 反量化与矩阵乘性能](./performance.md)
