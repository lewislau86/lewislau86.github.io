---
title: "第 46 章：在 Apple Silicon 上使用 MPS 与 MLX"
description: "在 Apple Silicon 上用 PyTorch MPS 和 MLX-LM 核对同一条审核消息。"
pageClass: qwen3guard-course
---

# 第 46 章：在 Apple Silicon 上使用 MPS 与 MLX

[课程总览](./index.md) · [上一章](./local-inference.md) · [下一章](./quantization.md)

::: tip 本章学习目标
- 在 Apple Silicon 上用 PyTorch MPS 和 MLX-LM 核对同一条审核消息。
- 解释设备同步、统一内存与逐 Token 一致性对性能比较的影响。

**前置**　[第 45 章 · 用 Transformers 拆解一次本地推理](./local-inference.md)。

**实践方式**　查阅三份本地记录，或用支持 Metal 的 Mac 分别启动两个独立 Python 环境。
:::

客服看到 CPU 的一条判级需要几百毫秒，提出了一个简单的建议，把模型放上 GPU。切换完成后，服务端显示两个后端都返回 Safe。仅凭这个词，我们还不知道它们读到了同一条消息没有。

<QwenGuardMap edition="agent" active="apple-silicon" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a>（[推理源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_lab.py)）。这份脚本提供本篇共用的五条工单和判级解析器。把文件放在同一目录，在该目录下运行命令。
:::

## 1. 先保持权重不变

第 45 章的 CPU 路径用 PyTorch 运行。把模型和输入放到 `mps`，运算交给 Apple 的 Metal Performance Shaders 后端。MLX-LM 走另一套模型实现和数组运行时。本章在同一台 Apple M4 上分别启动进程，输入目录和模板样本保持不变。

在已配置的 PyTorch 环境中运行第一行，在独立的 MLX 环境中运行第二组。两边都要设置上章的 `GUARD_DIR`。

```sh
python3 inference_lab.py mps > mps.json
```

```sh
python3 -m venv .mlx
.mlx/bin/python -m pip install mlx==0.32.5 mlx-lm==0.32.2 transformers==5.19.0
.mlx/bin/python inference_lab.py mlx > mlx.json
```

MLX 环境本次使用 Python 3.12。MLX-LM 直接读取本地 Hugging Face 目录中的 safetensors，加载时转换成自己的数组。本次没有先导出一份低精度权重，也没有使用社区量化版本。两条 GPU 路径读入后均为 BF16。

## 2. 比较输入，别只比较字符串

`encode` 先套模板，再关闭额外的特殊标记。脚本把输入编号列表按 JSON 编码，取 SHA-256 前 16 位，保存在 `digest`。例如否决样本长度 437，三份记录的摘要都是 `245663854d41e05e`。采纳样本只有 435，摘要变为 `35bffd14c20192bb`。

打开 [CPU 记录](/qwen3guard/outputs/inference-cpu.json)、[MPS 记录](/qwen3guard/outputs/inference-mps.json)和 [MLX 记录](/qwen3guard/outputs/inference-mlx.json)，逐条对照。五组输入的长度和摘要均吻合，五组 `generated` 编号列表也逐项相同。这里的短摘要是排查输入差异的线索，正式验收时可以在获准环境中直接比较完整编号。

## 3. 到底什么时候算执行完了

GPU 接受命令后，主线程可能继续执行。若只统计发出操作到函数返回的时间，下一次读取结果的开销就可能落进别的阶段。本章在每段开始与结束时都等待对应设备完成。PyTorch 调用 `torch.mps.synchronize()`，MLX 调用 `mx.synchronize()`。MLX 还有惰性求值，取出最大值编号的 `.item()` 会要求该结果已经算出。

[![在 M4 上，CPU FP32、MPS BF16 和 MLX BF16 对同一草稿请求的本机计时不同。](/qwen3guard/figures/apple-silicon.svg)](/qwen3guard/figures/apple-silicon.svg)

三组都跳过首次请求，先跑相同五条样本，再重复草稿三次。MPS 三次合计时间分别约为 289、288、309 毫秒，MLX 约为 253、255、253 毫秒。图中每条横线取各自中位数。CPU 同时换了设备和精度，两个 GPU 后端也用了不同版本的 Transformers。上述差异仅描述本机这两条执行路径。

### 第一次调用能预示后来的表现吗

单看 GPU 上第一次处理草稿的四段耗时，MPS 合计约 602 毫秒，MLX 约 285 毫秒。上图预热后两条路径的差距已经缩小。具体到 MPS，第一次预填充与首次选择花了 448.477 毫秒，一段时间就超过了上图同一后端整条请求的中位数。两套记录都没有跟踪内核编译和驱动调度，不能把差异直接归因给某一个环节。

如果要给客服页面设置首次响应预算，还要核对加载时间。两个进程的 `load_s` 分别为 2.811 秒和 2.299 秒。在模型随服务启动并完成预热的部署中，这笔时间由服务启动承担。若操作系统回收进程，下一个请求就可能重新承担这笔开销。

## 4. 统一内存该看哪个数字

MPS 的 `current_allocated_memory` 记录当前张量占用，MLX 的 `get_active_memory` 记录活跃分配。加载结束后本次分别约 1,144 和 1,137 MiB。两套计数器的统计边界不同，都没有包含整台机器上其他应用的占用。

第 7 章得到 596,049,920 个参数。每个 BF16 元素两字节，仅参数载荷约为 1,136.875 MiB。这个数量级与 MLX 的加载记录吻合。服务能否容纳长请求，还要把临时张量、缓存和多个同时生成的请求算进去。

::: warning 常见误区
两次贪心解码得到相同编号，没有证明每一步的 logits 完全一致。输入变长、批次变化或者候选分数靠近时，微小差异仍可能改变排序。
:::

## 本章结论

这批工单通过了两套 GPU 后端的逐条回归。下一步只在 MLX 环境里改变权重位宽，检查每个字段是否仍然相同。

## 检查理解

1. 为什么不直接拿脚本的加载时间比较推理速度？

   <details><summary>参考答案</summary>

   加载时间包含导入和权重读取，服务常驻后这些工作可以跨请求复用。应另外记录稳定期逐请求计时。

   </details>

2. 两份结果都写 Safe，能否跳过其余字段？

   <details><summary>参考答案</summary>

   不能。回答任务还要检查类别和 Refusal。两个后端可能保持同一等级却改变拒答字段。

   </details>

## 参考资料

- [PyTorch MPS 后端](https://docs.pytorch.org/docs/stable/notes/mps.html)
- [MLX-LM 模型加载与量化](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py)
- [MLX 惰性求值](https://ml-explore.github.io/mlx/build/html/usage/lazy_evaluation.html)

[下一章 · 量化后，哪些样本改变了判级](./quantization.md)
