---
title: 第 29 章：训练性能、显存与计算成本
description: 固定逻辑批次比较梯度累积，区分真实计时、张量内存账本与未测量的 GPU 峰值。
pageClass: representation-learning-course
prev:
  text: 第 28 章 · 可复现的表征学习实验
  link: /representation-learning/reproducible-experiments
next:
  text: 第 30 章 · 从编码器到持续更新的表征系统
  link: /representation-learning/representation-systems
---

# 第 29 章：训练性能、显存与计算成本

[全书目录](./index.md#book-contents) · [上一章](./reproducible-experiments.md) · [实验环境](./setup.md#engineering-labs)

<a href="/representation-learning/notebooks/performance-and-cost.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/performance-and-cost.md) · <a href="/representation-learning/code/performance-and-cost.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 固定样本量与更新次数，公平比较不同分块大小。
- 区分读取与计算计时、吞吐、延迟及预热开销。
- 用明确的内存与成本口径解释性能结果。

**前置：** [评估协议](./evaluating-representations.md)，以及前面至少一个完整表征实验。

**实践方式：** CPU 小实验，安装基础依赖即可。完整脚本带中文注释，notebook 由同一脚本生成并实际执行；不依赖外部数据或模型。
:::

把 batch 从 16 改到 128，运行更快了。这可能来自更少的 Python 循环，也可能来自少做了更新或少读了数据。优化前先写清楚预算，优化后同时检查任务指标与运行成本。

<RepresentationLearningMap active="performance-and-cost" />

## 入门例子：四个样本分两块，仍只更新一次

设每个样本的损失为 $\ell_i(w)=(wx_i)^2$，$x=(1,2,3,4)$、$w=1$。四样本平均梯度为 $2(1+4+9+16)/4=15$。分成两块时，每块仍除以逻辑总数 4，贡献分别为 2.5 和 12.5，加起来仍为 15。若各块除以自己的 2 再相加，会得到 30，尺度翻倍。

先在 notebook 核对完整批次与两块的梯度，再把小块改成 3+1，正确写法仍为 15。这里没有跨样本损失或随机层；完整实验也用相应条件隔离分块影响。

把成本换成费用时，可以先做一个**假设单价的教学算例**：两台设备各占用 3 小时，假定每台每小时 4 元，设备费是 $2\times3\times4=24$ 元；另加存储、网络和失败重跑。这个数字不是市场报价。吞吐表示每秒处理多少样本，请求延迟表示一个请求多久完成，占用时长还可能包含等待；单步更快不保证总账单按同比例下降。

## 1. 性能比较先固定工作量

| 预算 | 固定什么 | 比较时还需报告什么 |
| --- | --- | --- |
| 相同更新数 | 优化器更新次数 | 每次处理样本数、累计样本曝光数 |
| 相同样本量 | 实际处理样本总数 | 更新次数、重复采样、最后不足一批的处理 |
| 相同时间 | 相同墙钟时长 | 预热/编译是否计入、达到的任务质量 |
| 相同质量 | 达到预先规定的验证指标 | 达标时间、未达标的失败运行 |

本章固定 **80 次优化器更新 × 128 条 = 10,240 次样本曝光**，比较 microbatch 16／64／128。曝光数包含重复抽样，不是 10,240 个不同样本。分块只改变一次逻辑更新内部的计算方式，不改变学习率、逻辑批次及样本顺序。

## 2. 梯度累积什么时候近似等价？

对大小为 $B$ 的逻辑批次，梯度应对应：

$$
L=\frac{1}{B}\sum_{i=1}^{B}\ell_i,
\qquad \nabla_\theta L=\sum_j\nabla_\theta\left(\frac{1}{B}\sum_{i\in M_j}\ell_i\right).
$$

每个小块累积 `sum / B` 的损失，在全部小块之后只调用一次 `optimizer.step()`。若每个小块都取均值再直接相加，块数改变就可能改变梯度尺度；最后一块不足时尤其容易出错。

这只是实数计算下的等式。浮点加法顺序不同，参数可能出现微小差异。BatchNorm、随机增强、Dropout、跨样本损失和每块更新都会改变条件。本章使用没有 BatchNorm/Dropout 的 64→128→16→2 MLP、SGD 无动量，便于单独检查分块。

<<< @/public/representation-learning/code/performance-and-cost.py#training

## 3. 先验证结果，再看耗时

数据为独立合成的 1,024 条训练、256 条测试；标签包含线性项和一个交互项。三初始化内各分支加载同一份初始权重，使用独立生成的固定批次计划，SGD 学习率 0.1。训练和初始化不在性能计时内。

<<< @/public/representation-learning/code/performance-and-cost.py#data

<<< @/public/representation-learning/code/performance-and-cost.py#experiment

<<< @/public/representation-learning/outputs/performance-and-cost.txt

三种分块的测试准确率均为均值 0.907552、范围 0.902344～0.910156；交叉熵也在所示精度一致。与 microbatch 128 相比，参数最大差异小于 $10^{-7}$。这是这个确定性小网络的结果，不是任意训练配方的等价证明。

![固定任务预算下的留出准确率及显式激活张量字节账本。](/representation-learning/figures/performance-and-cost-experiment.svg)

## 4. 实测读取与计算，保留每次变化

性能测量使用共同参考权重的副本，先预热 12 步，再测量 12 次更新的平均耗时，重复 5 次；三个初始化共 15 个值／配置。每次重复重载同一参考权重；SGD 无动量，重复间没有需清除的优化器动量。配置顺序按种子轮换，减小固定先后带来的偏差。

脚本用 `perf_counter_ns` 在 CPU 上计时：第一段是内存张量按索引取批，第二段包括清梯度、前向、反向与优化器更新。它没有真实磁盘加载、数据工作进程或主机到 GPU 传输，也不是算子级 profiler；小网络里计时与 Python 开销本身有影响。

![不同分块的真实耗时分布，以及取批和计算的中位耗时。](/representation-learning/figures/performance-and-cost-before-after.svg)

[打开计时原图](/representation-learning/figures/performance-and-cost-before-after.svg)

每个点是 12 次更新的平均值，图中的“repeat index”按初始化 11、22、33 拼接。右图取对应 15 个样本的中位数；分别取中位数的两个分段，不一定相加等于总耗时的中位数。请直接比较实际记录，不预设大分块一定更快。

<!-- timing-results:start -->
本次已执行 notebook 的 CPU 记录（macOS arm64、float32、单线程）：

| microbatch | 每逻辑步中位耗时（ms） | 15 次最小～最大（ms） | 按中位步时换算曝光／秒 |
| --- | --- | --- | --- |
| 16 | 0.657 | 0.630～0.694 | 194,705 |
| 64 | 0.201 | 0.197～0.220 | 638,305 |
| 128 | 0.132 | 0.124～0.153 | 972,997 |
<!-- timing-results:end -->

吞吐按 $128/(t_{\mathrm{ms}}/1000)$ 换算为样本曝光／秒。这里是训练步吞吐，不能冒称端到端服务吞吐或请求延迟。测试推理、批次等待、数据搬运和检索各有自己的计时口径。

耗时每次重跑都会变化。构建器严格核对训练指标、参数差异、数据协议和字节账本；另验证耗时为有限正数、重复数量、分段加和、图与原始采样一致。发布的 JSON 和静态图采用**已执行 notebook 的实际计时**，不会用固定假数据让计时“可复现”。

## 5. 内存：先说清楚数的含义

脚本的激活账本为 `microbatch × (64+128+16+2) × 4` 字节，分别是输入、隐藏层、编码与 logits 的 float32 张量。参数字节数按实际参数计算，梯度约需同量存储；本例 SGD 没有动量张量。

这个账本**不包含全部 autograd 保存张量、临时工作区、分配器缓存、Python 对象或进程 RSS**。它展示分块如何改变显式张量尺寸，不测 CPU 峰值，更不测 GPU 显存。JSON 的 `cuda_peak_bytes` 明确为 `null`。

真实 CUDA 实验应预热、同步、重置峰值统计，在测量范围末尾再次同步，分别记录 `max_memory_allocated` 与 `max_memory_reserved`。异步执行时只围住 Python 提交操作会低估时间。混合精度需要分别检查 autocast、缩放、溢出与评估变化；本章没有运行 CUDA、AMP 或编译优化，参考文档提供进一步实现入口。

## 6. 把实验时间换成费用

训练费用可以写成 $\sum_j t_j p_j$：每台设备占用时长乘以对应租用单价，再计存储、网络、空闲资源和失败重跑。没有给出设备与实际单价时，不能从这个 CPU 小实验推算云端报价。

表征系统还需要核算离线编码、索引重建与双版本共存：$N$ 个 $d$ 维 float32 向量裸存储约为 $4Nd$ 字节，索引结构和元数据另计。追踪“达到同一验证质量需要多少时间和费用”，通常比只追踪单步速度更接近工程目标。

::: warning 常见误区
microbatch 变化不等于逻辑 batch 变化；吞吐提升不能掩盖更新预算变化。张量字节数不是峰值，CPU 结果也不能外推 GPU；不同时间测量范围的数字不可混比。
:::

## 本章结论

优化实验要同时保存工作量、质量与实际耗时。分块能降低显式张量规模，但是否提速、是否保持训练行为，都需要按指定环境测量。

## 检查理解

1. 为什么每块损失除以 128，而不是除以自己的长度？

   <details><summary>参考答案</summary>

   为了累积出整个逻辑批次的平均梯度；各块相加后只更新一次，最后不足块也保持正确权重。

   </details>

2. 为什么重跑时不要求耗时逐字相同？

   <details><summary>参考答案</summary>

   耗时受系统调度、缓存和温度影响。应检查测量协议与实际采样、报告分布；训练数值和证据关联仍严格检查。

   </details>

3. 怎样比较两种优化的费用？

   <details><summary>参考答案</summary>

   先固定验证质量或工作量口径，再记录完整占用时长、设备价格及存储/重建等成本；未达质量的运行也要记录。

   </details>

## 参考资料

- [PyTorch 2.11：Benchmark Utils](https://docs.pytorch.org/docs/2.11/benchmark_utils.html)：预热、重复与微基准工具。
- [PyTorch 2.11：Automatic Mixed Precision examples](https://docs.pytorch.org/docs/2.11/notes/amp_examples.html)：含梯度累积条件。
- [PyTorch 2.11：CUDA memory management](https://docs.pytorch.org/docs/2.11/notes/cuda.html#cuda-memory-management)。

资料核对日期：2026-12-10。正文与实验独立编写；参考文档中的完整系统不属于本章验收范围。

继续阅读：[第 30 章：从编码器到持续更新的表征系统 →](./representation-systems.md)。
