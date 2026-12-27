---
title: "15.9 · 高效注意力与推理"
description: "从键值张量形状计算缓存字节数，拆分预填充和解码成本，判断分块、分页与分组查询分别节省什么。"
pageClass: math-book
outline: 2
---

# 15.9 · 高效注意力与推理

[全书目录](./index.md) · [上一节](./scaling-laws.md) · [术语表](./glossary.md) · [下一节](./expert-routing.md)

::: tip 本章学习目标
从键值张量形状计算缓存字节数，拆分预填充和解码成本，判断分块、分页与分组查询分别节省什么。

**前置：** [15.3 注意力机制](./attention.md) · [14.5 Transformer 架构](./transformer-architecture.md)。

**实践方式：** [efficient-inference.ipynb](/math-for-llms/notebooks/efficient-inference)（打开实验室可逐格运行） · <a href="/math-for-llms/code/efficient-inference.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

一张卡放入权重和工作区后，给缓存留下 10 GiB。每路请求都已积累 8192 个词元。模型有 32 层、32 个查询头、每头宽 128。能不能同时跑八路？还缺两个数：保留多少个键值头，每个元素占几字节。

## 1. 先区分第一次读入和后续续写

预填充（prefill）一次处理提示词的多个位置。长度为 $T$ 的完整分数矩阵每头有 $T^2$ 个位置。因果结构只需要下三角的 $T(T+1)/2$ 个有效分数，密集实现仍可能计算被遮住的部分。

逐词元解码（decode）时，历史键和值已经存下。当前查询只需与历史的键做一行点积，再按权重读取值。单步注意力随历史长度线性增长。若生成 $G$ 步，第一个新查询读取 $T$ 个旧位置，总历史读取位置数是 $GT+G(G-1)/2$，还未计入各步自身。

## 2. 从一层的一对向量算起

设层数为 $L$，键值头数为 $H_{kv}$，头宽为 $d_h$，元素字节数为 $b$。请求长度分别是 $T_i$。在每层形状相同、没有共享前缀或填充时，

$$
M_{KV}=2L H_{kv} d_h b\sum_i T_i.
$$

最前面的 2 分别给键和值。取 $H_{kv}=8,b=2$，每词元要 $2\times32\times8\times128\times2=131072$ 字节，也就是 128 KiB。8192 个位置恰好 1 GiB，八路共 8 GiB。若有 32 个键值头，八路就要 32 GiB。

## 动手实验 · 相同上下文下改变键值头数 {#lab}

将查询头数固定为 32，只改变键值头数。按二进制单位换算，1 GiB 等于 1024 MiB。末行单独复核八路各增长一个位置的代价。

<MathSteps lesson="efficient-inference" title="相同上下文下改变键值头数">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/efficient-inference.md)。</MathSteps>

<<< @/public/math-for-llms/code/efficient-inference.py#model

下面是脚本的实际输出，前四列依次为键值头、每词元KiB、单请求GiB、八请求GiB。

```text
32  512  4.000  32.00
16  256  2.000  16.00
8  128  1.000  8.00
4  64  0.500  4.00
1  16  0.125  1.00
多生成一步，八路新增字节 1048576
```

## 3. 三种常被混在一起的节省

**分组查询注意力（GQA）** 让多个查询头共用一组键和值。本例从 32 个键值头降到 8 个，缓存降为四分之一。查询头仍有 32 个，不能据此把全部矩阵运算也除以四。若只有一组键值头，就是多查询注意力的常见形式。

**分块注意力** 在片上分批处理分数，用运行最大值、指数和与加权值累加器合并结果。它可以减少分数矩阵在显存中的读写。保留全部可见键时，仍计算同一组查询与键的交互。合并公式见 [15.3 的分块实验](./attention.md#blocks)。

**分页缓存** 按需给请求分配固定长度的块。若每块装 16 个位置，长度 17 的请求需要两块，末块空 15 格。它能减轻连续空间预留造成的浪费，不能消除尾块空位。前缀复用还要求模型、位置、词元和缓存内容兼容。

[![上下对应同一批 32 个查询头。绿色每一段是一组共享 KV，头数从 32 减到 8、1 时，按本节配置计算的缓存也同比缩小。](/math-for-llms/figures/efficient-inference.svg)](/math-for-llms/figures/efficient-inference.svg)

上下对应同一批 32 个查询头。绿色每一段是一组共享 KV，头数从 32 减到 8、1 时，按本节配置计算的缓存也同比缩小。

## 4. 还剩的两 GiB 能撑多久

在 8 个键值头的配置下，八路同时各生成一个词元要新添 1 MiB。理想情况下 2 GiB 可以再支持 2048 个同步步。若各路完成时间不同，及时释放已结束请求的块，其他请求可能获得更多余量。实际还要扣掉页表、对齐和临时峰值。

若单步需要移动 $M$ 字节，有效带宽为 $B$ 字节每秒，仅移动就需要至少 $M/B$ 秒。将这个下界与算力下界比较，再用运行轨迹检查哪一项接近真实瓶颈。量化可以减少读取量，也会引入解码开销。

## 5. 速度指标要与请求形状一起记录

报告首词元延迟时区分排队和预填充，报告后续速度时记录并发数、输入长度与生成长度。连续批处理让新请求填上已结束请求的位置。推测解码先由草稿模型提议多个位置，再让目标模型验证，收益取决于接受长度和额外验证成本。仅从缓存大小无法推算这些策略的提速。

::: warning 常见误区
这是密集 KV 存储的理论净载荷。不同层的局部窗口、跨卡分片、量化元数据和分配器保留空间都可能改变每卡峰值。
:::

## 本章结论

用实际存储的键值头数和各路长度之和计算缓存。分块主要改变中间读写，分页改变分配方式，分组查询改变每词元要存多少元素。

## 检查理解

<details><summary>1 · 每个元素从两字节变成一字节，净载荷怎样变？</summary>

在形状不变且不计额外尺度时减半。

</details>

<details><summary>2 · 为什么没有为历史查询再乘一份？</summary>

普通自回归解码下一步需要历史键和值，旧查询已经完成自己的读出。

</details>

<details><summary>3 · 一条 8192 和两条 4096 占用相同吗？</summary>

在本节无共享、无补齐的净载荷公式下相同。实际请求元数据和计算形状不同。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/09-Efficient-Attention-and-Inference/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/09-Efficient-Attention-and-Inference/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/09-Efficient-Attention-and-Inference/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/efficient-inference.md) · [打开静态图](/math-for-llms/figures/efficient-inference.svg)。

[下一节 · 15.10 混合专家与路由 →](./expert-routing.md)
