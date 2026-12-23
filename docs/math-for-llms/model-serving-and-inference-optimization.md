---
title: "19.4 · 模型服务与推理优化"
description: "给同一段请求记录重放十种批量，分解等批、排队和计算时间，推导满载吞吐量与 Little 定律，再按延迟目标和成本选择方案。"
pageClass: math-book
outline: 2
---

# 19.4 · 模型服务与推理优化

[全书目录](./index.md) · [上一节](./feature-stores-and-data-contracts.md) · [术语表](./glossary.md) · [下一节](./monitoring-drift-and-retraining.md)

::: tip 本章学习目标
能把单批计算时间还原成用户等待时间，解释吞吐、利用率和尾延迟的差异，按服务目标筛选批量，并设计可以暂停和回退的上线步骤。

**前置：** [推理服务与系统权衡](./serving-tradeoffs.md)、[描述统计](./descriptive-statistics.md) 和 [在线实验与 A/B 测试](./online-experimentation-and-ab-testing.md)。

**实践方式：** [model-serving-and-inference-optimization.ipynb](/math-for-llms/notebooks/model-serving-and-inference-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/model-serving-and-inference-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 把四个问题一起算，谁等得最久 {#capacity}

图书馆在午休前收到了密集的续借咨询。负责核对证据的模型每处理一个请求都要付出一次固定开销。工程师想把几个请求合成一批，馆员则希望第一位读者也能尽快得到结果。

我们只模拟**证据核对这个服务端点**，从请求到达它的队列开始，到这条请求完成为止。模型回答质量假设不随批量改变。下面的时间是人为设定的服务函数，单位为毫秒，没有测量真实 GPU、网络或完整的语言模型。

设一批有 $b$ 条请求，一次固定开销为八毫秒，批内每条增加两毫秒。当队列里总有足够的请求，单个工作进程可以连续处理满批。每秒容量为

$$
S(b)=8+2b,\qquad
\mu(b)=\frac{1000b}{8+2b}.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/model-serving-and-inference-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/model-serving-and-inference-optimization.py" download>下载完整脚本</a>后运行 `python model-serving-and-inference-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/model-serving-and-inference-optimization.py)。
:::

<<< @/public/math-for-llms/code/model-serving-and-inference-optimization.py#capacity

```text
批量 1，服务 10 ms，满载 100.0 请求/秒
批量 2，服务 12 ms，满载 166.7 请求/秒
批量 4，服务 16 ms，满载 250.0 请求/秒
批量 8，服务 24 ms，满载 333.3 请求/秒
```

单批从十毫秒增加到二十四毫秒，平均每条分摊的忙时却从十毫秒降到三毫秒。让 $b$ 越来越大，$S(b)/b=8/b+2$ 逼近两毫秒，对应每秒五百条的理论上限。真实设备还受显存、算子形状和序列长度限制，不能据这个函数外推硬件能力。

## 2. 在到达记录上重放一次 {#queue}

准备四十条请求，第一条在第零毫秒到达，此后每六毫秒来一条，最后一条在第 234 毫秒到达。所有方案使用这同一条确定的输入序列。只有一个工作进程，先到先服务，凑齐一批才开始算。记录结束时，最后不足一批的请求在最后一条到达后允许开工。

记第 $j$ 批最后一条的到达时刻为 $a_j^{\rm last}$，上一批结束时刻为 $C_{j-1}$。当前批必须等到人齐、机器空闲这两个条件一起成立。

$$
B_j=\max(a_j^{\rm last},C_{j-1}),\qquad C_j=B_j+S(b_j).
$$

对这一批中到达时刻为 $a_i$ 的读者，延迟可以拆成三段。

$$
T_i=\underbrace{a_j^{\rm last}-a_i}_{\text{等同批请求}}
+\underbrace{B_j-a_j^{\rm last}}_{\text{等机器}}
+\underbrace{S(b_j)}_{\text{计算}}.
$$

<<< @/public/math-for-llms/code/model-serving-and-inference-optimization.py#replay

```text
到达  0，开工 18，完成 34，延迟 34 ms
到达  6，开工 18，完成 34，延迟 28 ms
到达 12，开工 18，完成 34，延迟 22 ms
到达 18，开工 18，完成 34，延迟 16 ms
```

第一批四个人在第 0、6、12、18 毫秒到达。机器原本空闲，等批花掉十八毫秒，真正计算用了十六毫秒。四个人都在第 34 毫秒收到结果。第一位读者看到的延迟超过模型单次调用时间的两倍。

再看批量一。每六毫秒来一条，服务一条却需要十毫秒。第二条到达时要多等四毫秒，第三条多等八毫秒。第 $i$ 条从一开始计数，延迟是 $10+4(i-1)$。这个式子可以直接拿来核对下面的尾延迟。

## 3. 平均值很好，为什么还会错过时限 {#tail}

约定服务目标为「至少 95% 的请求在四十毫秒内完成」。把延迟从小到大排列成 $T_{(1)},\ldots,T_{(n)}$。这里用最近秩定义经验分位数，并且将恰好四十毫秒算达标。

$$
\widehat Q_{0.95}=T_{(\lceil0.95n\rceil)},\qquad
\widehat G=\frac1n\sum_i\mathbf 1\{T_i\le40\}.
$$

四十条请求中至少要有三十八条通过。批量一时，第 38 条的延迟为 $10+4\times37=158$ 毫秒。先猜猜批量五的情况。每五条间隔覆盖二十四毫秒，计算十八毫秒，第一条一共等四十二毫秒。

<<< @/public/math-for-llms/code/model-serving-and-inference-optimization.py#tail

```text
批量  1，均值  88.0，P95 158 ms，达标 20.0%
批量  2，均值  15.0，P95  18 ms，达标 100.0%
批量  3，均值  19.9，P95  26 ms，达标 100.0%
批量  4，均值  25.0，P95  34 ms，达标 100.0%
批量  5，均值  30.0，P95  42 ms，达标 80.0%
批量  6，均值  34.0，P95  50 ms，达标 70.0%
批量  7，均值  38.8，P95  58 ms，达标 60.0%
批量  8，均值  45.0，P95  66 ms，达标 37.5%
批量  9，均值  47.7，P95  74 ms，达标 40.0%
批量 10，均值  55.0，P95  82 ms，达标 30.0%
```

![批量从一增到二时尾延迟陡降，此后逐渐升高，只有二、三、四三个批量的 P95 落在四十毫秒之内。](/math-for-llms/figures/model-serving-and-inference-optimization.svg)

先看图中最左边的陡降。批量一时机器跟不上输入，排队时间不断累积。右半段则是另一种代价，机器有空闲，排在前面的读者却要等后面的人到齐。批量五的平均延迟只有三十毫秒，每五条仍有一条超过时限。

<MathSteps lesson="model-serving-and-inference-optimization" title="用同一段请求比较十种批量">从批量二走到批量五。留意达标率首次掉到九成五以下时，平均延迟有没有越过四十毫秒。</MathSteps>

一个容易忽略的细节是末批。批量九时，最后四条提前排空。它的达标率略高于批量八，不能据此推断长期运行也有同样顺序。真实在线服务看不到「最后一条」，需要最大等批时间、请求截止时间或队列调度来决定何时发出不足一批的请求。

## 4. 服务器里平均有多少条请求 {#little}

按每六毫秒一条的节奏，持续到达率为 $\lambda=1000/6$ 条每秒。若满批服务容量为 $\mu$，可以先用 $\rho=\lambda/\mu$ 做负载估算。批量一的比值大于一，批量二恰好等于一。后者在这个整齐的时钟下刚好跟得上，若到达间隔或计算时间有随机波动，就缺少消化积压的余量。

再换一种量。令 $N(t)$ 为已经到达而尚未完成的请求数。每条请求从到达到离开的整段时间都给 $N(t)$ 贡献一。若观察从空系统开始，最后也排空，在途曲线下面积恰好等于所有请求逗留时间之和。

$$
\int_0^H N(t)\,dt=\sum_{i=1}^n T_i.
$$

两边除以观察时长 $H$，再把右边乘除请求数，就得到 Little 定律在这段完整记录上的面积形式。

$$
\bar N=\frac nH\left(\frac1n\sum_iT_i\right)
=\lambda_{\rm obs}\bar T.
$$

<<< @/public/math-for-llms/code/model-serving-and-inference-optimization.py#little

```text
历时 250 ms，完成速率 160.00 请求/秒
平均在途 4.000，速率乘平均延迟 4.000
```

这里用的是整个两百五十毫秒窗口里的实际完成速率。$160$ 条每秒乘以 $0.025$ 秒，平均有四条请求在系统里，既包括等待也包括正在计算的请求。若随意截取中间一分钟，有的请求从窗口前就已经在排队，有的直到窗口后才完成，直接相乘要先处理这两端的截断。

## 5. 用什么条件挑一个批量 {#budget}

设工作进程每忙一毫秒收费一个教学单位，空闲不计费。所有批次总忙时为 $\sum_j S(b_j)$。如果四十条请求都被处理，逐条开销合计八十个单位，每增加一个批次再加八个单位。

$$
C(b)=80+8\left\lceil\frac{40}{b}\right\rceil,\qquad
b^*=\arg\min_{b:\widehat G(b)\ge0.95} C(b).
$$

<<< @/public/math-for-llms/code/model-serving-and-inference-optimization.py#budget

```text
合格批量 [2, 3, 4]
最低忙时成本批量 4，每请求 4.00 单位
```

若只拿最低 P95 做选择，批量二会赢。按这份服务目标，批量二、三、四全部合格，四的忙时开销最小。若租用固定实例，空闲也计费，成本函数就要改成实例数、使用时长和单价的乘积。若回答存在失败和重试，分母还要换成实际完成的任务数。

「四十毫秒内完成的请求比例」是服务水平指标（SLI），「至少 95%」是服务水平目标（SLO）。在本例的四十条里最多容许两条不达标，称为这个窗口的错误预算。与客户约定的服务水平协议（SLA）还可能包含补偿条款、计算周期和例外，不能从演练数字直接推出。

## 6. 放到语言模型服务里，哪些假设会失效 {#release}

| 本节简化条件 | 实际服务会遇到什么 | 应该补测什么 |
| --- | --- | --- |
| 全批同时结束 | 流式回答先吐出词元，序列结束时间也不同 | 首词元延迟、后续词元间隔、完整回答延迟 |
| 每条都增加两毫秒 | 长提示要预填充，长回答会持续占用 KV 缓存 | 输入与输出长度分桶、显存峰值、吞吐 |
| 一条固定队列 | 模型路由、缓存和降级分开处理请求 | 各路径的命中率、成功率、延迟和成本 |
| 计算方式相同 | 量化、蒸馏和不同设备可能改变输出质量 | 在相同保留题上重新判分并核对资源节省 |

离线批处理可以按任务截止时间调度，在线接口还要约定超时、取消和重试。用 HTTP 或 gRPC 暴露端点时，保持版本、请求编号和错误语义清楚。只读的规则检索可以受控重试，涉及实际续借时要保证同一业务请求不会重复执行。缓存可复用的规则说明时，也要把 [生效版本](./data-versioning-and-lineage.md#recipe) 和可见范围纳入键。

部署时可以先让影子版本读取一份脱敏的请求副本，不交付它的回答，也不让它重复写入借阅系统。之后小比例切入真实流量，观察超时、失败、内容质量和成本。蓝绿两套环境切换前确认旧环境仍能读取当前规则。遇到持续排队，优先限制队列、拒绝过期工作或回退已验收版本，避免让重试继续放大负载。

**动手检查。** 把服务目标改成所有请求都要在三十毫秒内完成。同步修改计算比例和筛选条件，预测批量四为何会出局。另一次只把请求间隔改成八毫秒，重新观察哪一段时间花在等人，哪一段花在等机器。

::: warning 常见误区
满载容量假定一直有足够的任务，有限窗口的完成速率还受请求到达和排空时间限制。只监测模型运行时间会漏掉等批与排队。只有四十条请求的合成演练也无法给出长期尾延迟承诺。
:::

## 本章结论

把每条请求从到达到完成画在同一条时间线上，就能找到延迟来源。给定本例的请求间隔、忙时计费和四十毫秒时限，批量四在合格方案中最省。换一段流量或成本定义，要重新重放。

## 检查理解

<details><summary>1 · 四条合算只用十六毫秒，第一位为什么等了三十四毫秒？</summary>

他在第零毫秒到达，等其他三位用了十八毫秒，再计算十六毫秒。

</details>

<details><summary>2 · 批量一没有等批时间，为什么越来越慢？</summary>

每条服务十毫秒，每六毫秒就来一条，积压让下一条多等四毫秒。

</details>

<details><summary>3 · 四十条请求的 P95 取第几条？</summary>

按本例最近秩定义，取从小到大第 $\lceil0.95\times40\rceil=38$ 条。

</details>

<details><summary>4 · 批量五的平均延迟低于四十毫秒，是否达标？</summary>

每批首条耗时四十二毫秒，八批共八条超时，只有八成达标。

</details>

<details><summary>5 · 为什么算在途数时用每秒 160 条？</summary>

观察窗口包含凑批和排空，总计 250 毫秒内完成四十条。满载容量没有计入这些空闲时段。

</details>

<details><summary>6 · 系统平均有四条在途，能推出队列总长恒为四吗？</summary>

不能。在途包括正在计算的请求，数量随时间变化。四是时间平均。

</details>

<details><summary>7 · 只对忙时收费时如何求批量四的单条成本？</summary>

十批各十六个单位，共一百六十，除以四十条为四个单位。

</details>

<details><summary>8 · 影子版本为什么要关闭实际续借写入？</summary>

原版本已经处理真实请求，副本只用于比较。再执行一次会对读者产生重复副作用。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/04-Model-Serving-and-Inference-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/04-Model-Serving-and-Inference-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/04-Model-Serving-and-Inference-Optimization/exercises.ipynb)。
- Google SRE：[Implementing SLOs](https://sre.google/workbook/implementing-slos/)，对照指标、目标和错误预算。
- 本站延伸：[15.9 高效注意力与推理](./efficient-inference.md) · [15.11 量化与蒸馏](./quantization-and-distillation.md)。

下一节：[19.5 监控、漂移与再训练](./monitoring-drift-and-retraining.md)。
