---
title: "15.6 · 大规模训练"
description: "核算全局批量、训练状态与环形通信量，区分数据并行、参数分片和梯度累积。"
pageClass: math-book
outline: 2
---

# 15.6 · 大规模训练

[全书目录](./index.md) · [上一节](./language-model-probability.md) · [术语表](./glossary.md) · [下一节](./fine-tuning.md)

::: tip 本章学习目标
核算全局批量、训练状态与环形通信量，区分数据并行、参数分片和梯度累积。

**前置：** [8.5 随机优化](./stochastic-optimization.md) · [15.5 语言模型的概率基础](./language-model-probability.md)。

**实践方式：** [training-at-scale.ipynb](/math-for-llms/notebooks/training-at-scale)（打开实验室可逐格运行） · <a href="/math-for-llms/code/training-at-scale.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

一个训练任务每次更新要处理 64 条等长序列，每个副本一次只能放 2 条。从 4 个副本换成 8 个副本，若仍像原来一样累积 8 次，更新一次究竟读了多少数据？

## 1. 一次前向、一次反向和一次更新

令 $D$ 为数据并行副本数，$b$ 为每个副本的微批序列数，$A$ 为更新前累积的微批数。假设样本没有重复分配，则

$$
B_{\rm global}=D b A.
$$

原配置是 $4\times2\times8=64$，新配置保持累积次数就变成 128。想维持原批量，需把累积次数减到 4。若每条有 2048 个有效目标，一步实际监督 131072 个词元。长度不一时要加总有效标签数，不能把补齐长度直接当作训练进度。

对第 $j$ 个微批，设损失和为 $S_j$，有效标签数为 $n_j$。整步梯度应对应 $\sum_j S_j/\sum_j n_j$。若分布式框架默认对各副本梯度取平均，还要把这一次除法纳入缩放。先在小批上核对单卡与累积后的梯度，是排查损失突然变小的好办法。

[![同一列小格表示同时计算的各张卡；横向表示依次累积的微批。两排都在处理完 64 条序列后同步梯度并更新一次。](/math-for-llms/figures/training-at-scale.svg)](/math-for-llms/figures/training-at-scale.svg)

同一列小格表示同时计算的各张卡；横向表示依次累积的微批。两排都在处理完 64 条序列后同步梯度并更新一次。

## 2. 权重装得下，优化器还能放下吗

假设有十亿个参数。每个参数保存 2 字节权重、2 字节梯度、4 字节主权重和两个各 4 字节的 Adam 矩，总计 16 字节。按十进制计算，光这几项就是 16 GB。若实现没有主权重，或者把梯度存为 FP32，要重新列账。

激活还与批量、序列长度和层数相关。激活检查点只保留部分中间值，反向时重新计算，换取更低峰值。优化器分片可以分摊状态，但计算前后的参数收集、临时缓冲区与通信也会占用显存。

## 3. 一张卡要发多少数据

设完整梯度大小为 $G$ 字节。理想等分的环形全归约先做分块归约，再把各块汇集到全部副本。每个阶段走 $D-1$ 轮，每轮每个副本发送 $G/D$ 字节，故单副本总发送量为

$$
V_{\rm send}=2\frac{D-1}{D}G.
$$

取 $G=2$ GB，四个副本各发 3 GB，八个副本各发 3.5 GB。若每个微批都同步梯度，会重复这笔开销。实验假设只在累积结束后同步一次。

## 动手实验 · 固定全局批量，改变数据并行度 {#lab}

从单副本增加到 16 个副本，每次都保持全局 64 条序列。最后一列只统计单个副本发送的数据，单位 GB，不把接收量再加一次。

<MathSteps lesson="training-at-scale" title="固定全局批量，改变数据并行度">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/training-at-scale.md)。</MathSteps>

<<< @/public/math-for-llms/code/training-at-scale.py#model

下面是脚本的实际输出，前四列依次为副本数、累积次数、每步序列、每卡通信GB。

```text
1  32  64  0.00
2  16  64  2.00
4  8  64  3.00
8  4  64  3.50
16  2  64  3.75
```

## 4. 先看瓶颈，再切分

| 先遇到的问题 | 可以尝试 | 新增代价 |
| --- | --- | --- |
| 单个副本能装下，训练样本多 | 数据并行 | 副本间梯度同步 |
| 优化器状态太大 | 分片保存状态和梯度 | 分片收集与重分布 |
| 单层矩阵太大 | 张量并行 | 层内频繁交换部分结果 |
| 层数多，单卡放不下 | 流水线并行 | 微批之间有填充和排空气泡 |

总卡数还可能包含多个张量分片和流水线阶段。它们合作处理同一份输入，不应再次乘进数据并行批量。

## 5. 训练中断后怎样核对进度

学习率预热若按更新步数设定，改变全局批量就改变了预热期间经过的词元数。恢复时要连同参数保存优化器矩、学习率进度、随机状态和数据游标。用相同下一批输入比较恢复前后的损失与梯度范数，能尽早发现重复读数或错过调度步的问题。

出现非有限损失时，先在缩放和裁剪之前检查激活、未缩放梯度与有效标签计数。记录每步有效词元数、最慢副本耗时和通信等待，才能判断是算力、数据加载还是同步拖慢了训练。

::: warning 常见误区
本实验是环形通信量的算术模型。带宽、启动延迟、拓扑和通信重叠都未计入，表中数字不能直接换成训练提速倍数。
:::

## 本章结论

全局批量决定一次更新汇集多少样本，模型状态决定常驻内存，通信算法决定每卡发送量。这三项需要分别核算。

## 检查理解

<details><summary>1 · 八副本、每卡两条、累积三次，一步几条？</summary>

48 条。如果每条有效长度不同，还要另算词元总数。

</details>

<details><summary>2 · 为什么单副本的发送量为零？</summary>

全部梯度已在本地，环形算法两个阶段都需要零轮。

</details>

<details><summary>3 · 显存不足时只把累积次数加倍有用吗？</summary>

若单次微批不变，单次前向的激活峰值通常不会降低。应减小微批，再用累积补回全局批量。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/06-Training-at-Scale/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/06-Training-at-Scale/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/06-Training-at-Scale/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/training-at-scale.md) · [打开静态图](/math-for-llms/figures/training-at-scale.svg)。

[下一节 · 15.7 微调原理 →](./fine-tuning.md)
