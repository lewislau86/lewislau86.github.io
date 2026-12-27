---
title: "15.13 · 推理服务与系统权衡"
description: "从请求时间线计算等待、端到端延迟和平均在途数，解释批处理、吞吐与服务目标之间的约束。"
pageClass: math-book
outline: 2
---

# 15.13 · 推理服务与系统权衡

[全书目录](./index.md) · [上一节](./retrieval-and-rag.md) · [术语表](./glossary.md) · [下一节](./data-formats.md)

::: tip 本章学习目标
从请求时间线计算等待、端到端延迟和平均在途数，解释批处理、吞吐与服务目标之间的约束。

**前置：** [15.9 高效注意力与推理](./efficient-inference.md) · [15.12 检索与 RAG](./retrieval-and-rag.md)。

**实践方式：** [serving-tradeoffs.ipynb](/math-for-llms/notebooks/serving-tradeoffs)（打开实验室可逐格运行） · <a href="/math-for-llms/code/serving-tradeoffs.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

服务台只处理一项工作，按到达顺序执行，任务开始后不能被打断。A 在零时刻到达，运行 80 毫秒。B、C 分别在第 10 和 20 毫秒到达，各只需 20 毫秒。最后 D 在第 130 毫秒到达，运行 10 毫秒。哪一个请求在系统里待得最久？

## 1. 用三个时刻还原一次请求

第 $i$ 个请求到达于 $a_i$，需服务 $s_i$，开始于 $b_i$，结束于 $f_i$。按到达顺序编号，空系统令 $f_0=0$：

$$
b_i=\max(a_i,f_{i-1}),\quad f_i=b_i+s_i,\quad
W_i=b_i-a_i,\quad R_i=f_i-a_i.
$$

A 在 80 时结束。B 从 10 等到 80，服务到 100，共经历 90 毫秒。C 从 20 等到 100，完成时已是 120，共经历 100 毫秒。D 到达时系统已经空闲 10 毫秒，直接执行。四个请求的响应时间为 80、90、100、10 毫秒。

[![沿横轴读到达、橙色等待、绿色服务和结束。再竖直看同一时刻有几份请求在途，就能核对下面阶梯曲线的高度与面积。](/math-for-llms/figures/serving-tradeoffs.svg)](/math-for-llms/figures/serving-tradeoffs.svg)

沿横轴读到达、橙色等待、绿色服务和结束。再竖直看同一时刻有几份请求在途，就能核对下面阶梯曲线的高度与面积。

## 动手实验 · 同一批请求在单个服务台依次执行 {#lab}

从头播放，先用上一个请求的结束时刻推算下一行。最后用每毫秒的在途计数复核所有响应时间之和。

<MathSteps lesson="serving-tradeoffs" title="同一批请求在单个服务台依次执行">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/serving-tradeoffs.md)。</MathSteps>

<<< @/public/math-for-llms/code/serving-tradeoffs.py#model

下面是脚本的实际输出，前四列依次为请求、到达毫秒、等待毫秒、完成毫秒。

```text
A  0  0  80
B  10  70  100
C  20  80  120
D  130  0  140
平均延迟 70.0 ms，平均在途 2.0
```

## 2. 从时间线验证利特尔定律

把每个请求从到达到完成的区间画成一条横线。在某个时刻竖切，交点数就是在途数 $N(t)$，包含排队者和正在服务者。把所有横线长度相加，得到 280 请求·毫秒。再除以观察窗 140 毫秒，平均在途数为 2。

同一窗口的吞吐率是 $4/0.14\approx28.57$ 请求每秒，平均响应时间是 $0.07$ 秒，二者相乘也为 2。这是 $L=\lambda W$ 的一次有限窗口核对。这里窗口起止都没有跨界请求。在生产日志中，窗口开始前到达或窗口结束后才完成的请求需要一致处理。

服务台真正工作的时间只有 $80+20+20+10=130$ 毫秒，忙碌比例约为 92.9%。平均在途数可以超过一，因为它还有等待中的请求。只看忙碌比例无法还原谁等得最久。

## 3. 生成服务有两个不同的时钟

流式接口的首词元延迟（TTFT）从发出请求算到收到第一个词元，可能包含网络、检索、排队、预填充和首次采样。若收到 $n>1$ 个词元，可用末词元与首词元的时间差除以 $n-1$，得到本次平均词元间隔。

假设首词元用时 300 毫秒，随后 20 个间隔各 25 毫秒，则最后一个词元在 800 毫秒到达。减少 100 毫秒排队能直接改善首字等待。若把每个间隔减小 5 毫秒，总时间同样少 100 毫秒，首字却没有提前。

## 4. 批量怎样改变等待

静态批处理会等一批请求聚齐。一次矩阵运算可以给多行输入复用权重，但排在最前面的请求可能为凑批而等待。连续批处理在解码轮次之间接纳新请求并移走完成者。若长提示的预填充长时间占住执行资源，可将它分块，与短解码交替调度。

批量的上限还受 [KV 缓存](./efficient-inference.md) 约束。长度悬殊时，限制同时处理的词元数和缓存块数往往比只限制请求条数更能反映资源用量。按短任务优先调度还要设置等待上限，防止长请求长期得不到服务。

## 5. 用什么标准选配置

先固定输入与输出长度分布、到达节奏、缓存命中率和错误重试口径，逐步提高压力。分别记录首词元延迟、词元间隔、完成率以及总输出词元每秒。报告分位数时说明按请求还是按词元加权。四个样本可以解释排队机制，却不足以估计稳定的线上尾延迟。

若每小时成本为 $C$，同一小时内有 $M$ 个请求既完成又满足服务目标，单位合格请求成本为 $C/M$。提高总吞吐却让更多请求超时，可能使这个成本上升。决定横向增加副本还是拆分单个模型前，先找出是等待队列、权重容量还是单步解码拖慢了请求。

::: warning 常见误区
这是确定性、单服务台、先到先服务的离散算例。它没有模拟真实 GPU 上的动态批处理，也没有对具体服务做性能承诺。
:::

## 本章结论

一次请求的时间包含等待与执行。将首词元、后续间隔和端到端延迟分开，才能判断优化究竟改善了哪段体验。

## 检查理解

<details><summary>1 · 若只统计 C 的服务时间，漏掉了多少毫秒？</summary>

漏掉从第 20 到第 100 毫秒的排队，共 80 毫秒。

</details>

<details><summary>2 · D 为什么不用等到第 140 毫秒才开始？</summary>

第 120 毫秒时 C 已完成，D 在 130 到达后立即开始，140 是它的完成时刻。

</details>

<details><summary>3 · 只生成一个词元时，平均词元间隔是多少？</summary>

没有相邻词元，间隔指标未定义。可以报告首词元和完成延迟。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/13-Serving-and-Systems-Tradeoffs/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/13-Serving-and-Systems-Tradeoffs/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/13-Serving-and-Systems-Tradeoffs/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/serving-tradeoffs.md) · [打开静态图](/math-for-llms/figures/serving-tradeoffs.svg)。

下一节：[16.1 数据格式标准](./data-formats.md)。
