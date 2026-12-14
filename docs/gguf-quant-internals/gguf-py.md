---
title: "附录 D · gguf-py API 速查"
description: "按操作查找 gguf-py 的读取、写入与编辑接口。"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 fb0e2be / appendix-d -->

# 附录 D · gguf-py API 速查

[全书总览](./index.md) · [上一篇](./reference.md) · [下一篇](./function-index.md)

::: tip 查阅提示
按操作查找 gguf-py 的读取、写入与编辑接口。
:::

<GgufMap active="gguf-py" />

`gguf`（也叫 gguf-py）是 GGUF 的官方 Python 库，第 3 章介绍了它的三个核心对象，本附录把它们整理成一份<strong>开箱即用的速查表</strong>：常用调用模式、容易踩的坑、以及可运行的示例。

> 版本：本附录基于 gguf-py 0.19.0（2026 年主线）。
> 安装：`pip install gguf`；要可视化编辑用 `pip install gguf[gui]`（附带 Qt 界面，见官方仓库 README）。

## D.1 顶层导出与类型

`from gguf import ...` 可直接拿到这些名字：

| 名字 | 类型 | 作用 |
|---|---|---|
| `GGUFReader` | class | 读取 GGUF（`mode` 支持 `'r'` / `'r+'` / `'c'`） |
| `GGUFWriter` | class | 写入 GGUF（三步流程） |
| `GGMLQuantizationType` | enum | 量化类型枚举（`F32=0`、`Q4_0=2`、`Q4_K=12`、`Q6_K=14`、`IQ1_S=19`、`TQ1_0=34`……见 [原书核对记录](https://github.com/datawhalechina/gguf-quant-internals/blob/fb0e2be4a37717f1683d08cc1861db821761daad/docs/asset/facts-verified.md) §1 全表） |
| `GGUFValueType` | enum | KV 值类型（`UINT8..FLOAT64`、`BOOL`、`STRING`、`ARRAY` 等） |
| `dequantize(data, qtype)` | function | 量化字节 → `np.float32` 数组 |
| `quantize(data, qtype)` | function | `np.float32` 数组 → 量化字节（存在但非无损） |

## D.2 `GGUFReader`：读文件

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-1{python} [Python]

<strong>`ReaderField` 关键成员与方法：</strong>

| 成员 | 含义 |
|---|---|
| `.name` | 字段名（不含前缀，就是 KV key） |
| `.offset` | 字段在文件中的偏移 |
| `.types` | value 类型列表 |
| `.contents([index_or_slice])` | 解码值。字符串数组传切片/索引；标量直接调用 |
| `.parts` / `.data` | 内部数据分片（一般不需要动） |

<strong>`ReaderTensor` 关键成员（NamedTuple）：</strong>

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-2{python} [Python]

> <strong>维度顺序陷阱</strong>：`shape` 是 ggml 的内存维度序（最后一维是行）。PyTorch/numpy 通常按反序理解。做形状还原时先 `list(t.shape)[::-1]`。

### 类型分布统计（第 3 章已有，此处给完整版）

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-3{python} [Python]

## D.3 `dequantize`：反量化张量

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-4{python} [Python]

<strong>三个关键认知：</strong>

1. <strong>签名</strong>：`dequantize(data: np.ndarray, qtype: GGMLQuantizationType) -> np.ndarray`。`t.data` 已是 `uint8` 视图，无需再转。
2. <strong>返回值是新数组</strong>：反量化分配新内存，不修改原始字节。它是只读操作。
3. <strong>不可无损往返</strong>（第 2/19 章）：反量化后 `quantize` 回同样类型，得到的字节通常不同。量化是真有损的。

未实现的类型会抛 `NotImplementedError`——比如主线 gguf-py 没有 STQ1_0/PTQ1_0 的解码器，需要你自己写（见附录 C）或使用对应 fork。

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-5{python} [Python]

## D.4 `GGUFWriter`：写文件

三步流程：`write_header_to_file()` → `write_kv_data_to_file()` → `write_tensors_to_file()`。<strong>先把信息全部登记好，再一次性落盘</strong>，这样写入器才能正确计算每个张量的相对偏移。

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-6{python} [Python]

`add_tensor` 接受 `data`（np.ndarray），会自动完成编码。若要<strong>只登记元信息、数据稍后再给</strong>，可先用 `add_tensor_info(name, type, shape)` 登记，随后再调用 `write_tensors_to_file`（数据通过 `.set_tensor` 或类似机制提供）。

<strong>关键方法速查：</strong>

| 方法 | 作用 |
|---|---|
| `add_type(type_name)` | 写通用类型键 |
| `add_architecture()` | 写 `general.architecture`（用构造时的架构名） |
| `add_quantization_version(v)` | 写量化版本号 |
| `add_custom_alignment(n)` | 写 `general.alignment`，<strong>改变数据段对齐</strong>（默认 32） |
| `add_file_type(ftype_int)` | 写 `general.file_type` |
| `add_*`（`add_uint8`/`add_int16`/`add_float32`/`add_bool`/`add_string`/...） | 标量 KV |
| `add_array(key, list)` | 数组 KV |
| `add_tensor_info(name, type, shape)` | 登记张量元信息（先于数据） |
| `add_tensor(name, tensor_type, data)` | 登记 + 提供数据 |
| `add_shard_kv_data()` | 多分片时写入分片 KV |
| 三个 `write_*_to_file()` | header → kv → tensor data，按序调用 |

### 关于 `add_custom_alignment` 的一个坑

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-7{python} [Python]

它写一个 `general.alignment = 64` 的 KV，并让数据段起点对齐到 64。<strong>读取端必须尊重该字段</strong>（`GGUFReader` 会自动做）。如果你自己写解析器（附录 C），别写死 32——要读 `general.alignment`。这是"偏移/对齐"系统最容易出 bug 的地方。

## D.5 常用调用模式

### 模式 1：读取并检查模型

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-8{python} [Python]

### 模式 2：统计类型 + 体积

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-9{python} [Python]

### 模式 3：反量化并送入 numpy/PyTorch

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-10{python} [Python]

### 模式 4：写最小文件

见 D.4 的完整示例。

## D.6 原地修改的边界：`r+` 与复制式工具

`GGUFReader(path, mode='r+')` 允许"原地改"，但<strong>只有定长标量安全</strong>：

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#python-11{python} [Python]

<strong>绝不能原地改的</strong>：字符串变长、数组增删、KV 增减。GGUF 用"偏移 + 对齐"组织，任何长度变化都会让后续偏移全部失效（第 3.3.5 节）。

官方为这类需求提供了<strong>复制式工具</strong>（它们重写整个文件而不是原地改）：

<<< @/public/gguf-quant-internals/examples/gguf-py.txt#bash-12{bash} [Shell]

> 这些脚本的入口名在库里是 `gguf.scripts.gguf_dump` 等。`gguf_dump` 等价于把 `reader.fields` 的内容打印出来。

## D.7 常见坑速记

| 坑 | 说明 |
|---|---|
| `shape` 是 ggml 维度序 | PyTorch 视角要 `[::-1]` |
| `tensor.data` 是映射视图 | 对接 PyTorch 用 `.copy()`，避免共享内存被写坏 |
| `dequantize` 不可无损往返 | 反量化→再量化 ≠ 原始字节 |
| `r+` 只能改定长标量 | 变长 KV 必须走复制式工具 |
| 未实现类型抛 `NotImplementedError` | STQ/PTQ 等 fork 格式需自研或换 fork 库 |
| `general.alignment` 别写死 32 | 读取端必须读该字段 |

## D.8 与本附录其他部分的关系

- 附录 C 给出了<strong>不依赖 gguf-py</strong> 的最小解析器与解码器——当你想理解字节级别的细节、验证库的行为、或移植到其他语言时，可以看它。
- 本附录的 `dequantize` 是"官方参考语义"，可以作为附录 C 交叉验证的 ground truth（第 19.1.2 节：<strong>任何自研读取器的偏差都应先怀疑自己</strong>）。
- 三值格式 STQ1_0/PTQ1_0（第 13 章）在主线 gguf-py 中不存在；要读取它们，必须使用对应 fork 的 gguf-py，或者你自己写的解析器。

继续阅读 [附录 E · llama.cpp 关键函数索引](./function-index.md)
