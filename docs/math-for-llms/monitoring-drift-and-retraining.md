---
title: "19.5 · 监控、漂移与再训练"
description: "八个窗口中只有一次新告警。手算 PSI、JS 和一维 Wasserstein 距离，等标签成熟后分解错误增长，再用同题回放选择修复路径。"
pageClass: math-book
outline: 2
---

# 19.5 · 监控、漂移与再训练

[全书目录](./index.md) · [上一节](./model-serving-and-inference-optimization.md) · [术语表](./glossary.md) · [下一节](./llm-evaluation-and-observability.md)

::: tip 本章学习目标
能区分输入、输出与真实表现的变化，解释三种漂移量的单位和局限，写出连续窗口告警规则，并为再训练、重新建索引和回退设置可核对的条件。

**前置：** [KL 散度](./kl-divergence.md)、[鲁棒性与分布偏移](./robustness-and-distribution-shift.md) 和 [人工参与与监控](./human-review-and-monitoring.md)。

**实践方式：** [monitoring-drift-and-retraining.ipynb](/math-for-llms/notebooks/monitoring-drift-and-retraining)（打开实验室可逐格运行） · <a href="/math-for-llms/code/monitoring-drift-and-retraining.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 没收到新标签，先看什么 {#window}

续借助手上线一段时间后，来咨询的读者越来越常问「这本书有预约、我还欠费、又碰上闭馆，续借条件怎么算」。答一道题要查的材料从一份变成三份。监控页上最先变化的是检索请求，人工复核要到第二天才回来。

这时可以知道流量正在变化。至于新问题是否更容易答错、是否应该开始训练，手里的证据还不够。先按请求需要核对的材料数分为一份、两份、三份三档。演练中三档覆盖全部请求，分类口径固定，每个窗口取一百条不重叠的合成咨询。这个计数表示问题需要的证据数，实际检索返回几篇另行记录。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/monitoring-drift-and-retraining.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/monitoring-drift-and-retraining.py" download>下载完整脚本</a>后运行 `python monitoring-drift-and-retraining.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/monitoring-drift-and-retraining.py)。
:::

<<< @/public/math-for-llms/code/monitoring-drift-and-retraining.py#windows

```text
参考 [0.7, 0.2, 0.1] 第六窗 [0.4, 0.3, 0.3]
```

记基准分布为 $P=(0.7,0.2,0.1)$，第六窗为 $Q=(0.4,0.3,0.3)$。若第六窗刚好落在开学季，和普通工作日相比可能天然不同。选择参考期时要记录日期、服务版本、节假日和入口组成。固定基线能发现缓慢累积的变化，近期滚动基线更容易发现突变。两者也可能给出不同的告警。

| 可获得的信号 | 最早可以问的问题 | 还要核查什么 |
| --- | --- | --- |
| 输入与数据质量 | 请求语言、长度、材料数、缺失比例是否改变 | 分箱或采集代码是否换过 |
| 输出与行为 | 转人工、拒答、引用条数、置信度是否变化 | 提示、策略阈值和路由版本 |
| 服务资源 | 延迟、错误、词元与单位成功任务成本是否增加 | 缓存、重试和队列积压 |
| 真实结果 | 经复核的错误率、续借完成率有无变化 | 观察期是否足够，复核样本是否代表总体 |

没有标签时，前三类观测能决定先去哪里检查。若系统只接收自己愿意回答的题的反馈，被转人工的问题就会从质量曲线消失，必须另设抽样通道。

## 2. 同一个变化，三个数字各量了什么 {#distances}

先问相对比例变动有多大。以自然对数定义 $D(P\Vert Q)=\sum_i p_i\log(p_i/q_i)$。把两个方向相加，得到常用的群体稳定性指数 PSI。

$$
\begin{aligned}
\mathrm{PSI}(P,Q)
&=D(P\Vert Q)+D(Q\Vert P)\\
&=\sum_i(q_i-p_i)\log\frac{q_i}{p_i}.
\end{aligned}
$$

相对参考期，第三档从一成增到三成，贡献 $0.2\log3$。即使两个档位增加了同样的绝对份额，原本稀少的那一档也可能产生更大的相对变化。如果一边为零、另一边有质量，对应 KL 项会发散。实验要求每档都为正。生产中可以保留新类别告警，或事先约定伪计数与重归一化，再用一致的处理重算历史阈值。

再问能否把量纲固定在有界范围。取两分布的中点 $M=(P+Q)/2$，分别看两边离中点有多远，取平均就得到 Jensen–Shannon 散度。

$$
\mathrm{JS}(P,Q)=\tfrac12 D(P\Vert M)+\tfrac12 D(Q\Vert M).
$$

第六窗的中点为 $(0.55,0.25,0.20)$。只要某边在一档有质量，中点就至少含有该质量的一半，因此概率比至多为二。配合 KL 非负性，得到 $0\le\mathrm{JS}\le\log2$。用自然对数计算。若改用以二为底的对数，数值和告警阈值要一起换算。

最后问从一份材料变成三份，要多跨几级。对于有序取值 $x_1<\cdots<x_k$，一维 Wasserstein 距离可以逐段累加两条累积分布曲线之间的面积。

$$
W_1(P,Q)=\sum_{i=1}^{k-1}
|F_P(x_i)-F_Q(x_i)|(x_{i+1}-x_i).
$$

在第一、二档之后，累计比例的差依次是 $0.7-0.4=0.3$ 和 $0.9-0.7=0.2$，间隔均为一份。要将旧分布搬成新分布，每次请求平均最少要跨越半份材料的距离。若类别只是「馆甲、馆乙、馆丙」，随意编号会强加一个虚假的远近关系。

<<< @/public/math-for-llms/code/monitoring-drift-and-retraining.py#metrics

```text
窗 1，PSI 0.0020，JS 0.0003，W1 0.03 份
窗 3，PSI 0.2884，JS 0.0353，W1 0.40 份
窗 6，PSI 0.4282，JS 0.0519，W1 0.50 份
```

三列数值没有共用刻度，不能通过比较谁的数字大来挑指标。PSI 对稀有档相对变化很敏感，JS 适合在统一对数底和分箱下比较多个窗口，$W_1$ 让有物理单位的变化更容易解释。三者都在度量分布差异，单个值不能直接解读为显著性概率。

## 3. 一个尖峰要打几次电话 {#alert}

先设一个教学规则。JS 严格超过 0.015 算越界，连续两窗越界才发出一次新告警。持续越界保留事件状态，回到阈值以内清零。阈值只为这组演练设计，真实告警需要用历史稳定期和已知事故回放来定。

令 $c_t$ 为连续越界的窗口数，初值 $c_0=0$。把状态机写成递推式：

$$
c_t=\mathbf 1\{\mathrm{JS}_t>\tau\}(c_{t-1}+1),\qquad
A_t=\mathbf 1\{c_t=2\}.
$$

<<< @/public/math-for-llms/code/monitoring-drift-and-retraining.py#alert

```text
窗 1，JS 0.0003，连续 0 窗
窗 2，JS 0.0015，连续 0 窗
窗 3，JS 0.0353，连续 1 窗
窗 4，JS 0.0001，连续 0 窗
窗 5，JS 0.0219，连续 1 窗
窗 6，JS 0.0519，连续 2 窗
窗 7，JS 0.0594，连续 3 窗
窗 8，JS 0.0003，连续 0 窗
新告警 [6]
```

![第三窗单独越界后恢复，第五至第七窗连续越界，只有第六窗首次满足连续两窗条件。](/math-for-llms/figures/monitoring-drift-and-retraining.svg)

第三窗比第五窗偏移更大，为什么第三窗没有触发调查？沿横轴多走一步就能看到答案。第四窗回到了参考附近，连续计数清零。第五窗才是下一段变化的开始。

<MathSteps lesson="monitoring-drift-and-retraining" title="看一次报警如何出现和解除">在第六窗停一下，再看第七窗。偏移更大时，已有告警仍然有效，无需每个窗口重复开单。</MathSteps>

用连续条件抑制噪声会引入检测延迟。假如独立稳定窗口误越界的概率是 $p$，一对事先指定的相邻窗口都误越界的概率为 $p^2$。若窗口共享数据或同受开学季影响，独立性不成立。长期扫描还包括很多相邻对，单对概率不能代表一个月出现误报的概率。

报告时给出最小样本量、窗口跨度、恢复条件与责任人。系统不可用、错误执行借阅操作等严重故障应有即时处理路径，无需等第二个统计窗口。一次分布变化和一次用户权益事故也应设不同级别。

## 4. 标签回来后，多出的错误从哪里来 {#diagnosis}

现在拿到第六窗全部一百条咨询的人工判分，三组错误数分别为 2、3、12。历史组内错误率假定为 5%、10%、20%，取作已知参考值。先让题型构成改变，仍沿用旧组内表现，然后才加入观测到的新表现。

<<< @/public/math-for-llms/code/monitoring-drift-and-retraining.py#labels

```text
参考风险 7.5%，仅换构成 11.0%，实际 17.0%
三份材料组 12/30，超出旧率预期 6 条
```

| 组别 | 第六窗请求 | 按旧率预计错 | 观察到错 | 差额 |
| --- | ---: | ---: | ---: | ---: |
| 一份 | 40 | 2 | 2 | 0 |
| 两份 | 30 | 3 | 3 | 0 |
| 三份 | 30 | 6 | 12 | +6 |

总体从参考的 7.5% 增到 17%，增加 9.5 个百分点。沿用 [17.3 的风险分解](./robustness-and-distribution-shift.md#decomposition)，3.5 个百分点来自咨询构成，另 6 个百分点来自组内表现。后者全部集中在三份材料组。三十题中观察到十二个错误，抽样不确定性仍然很大，先用它确定调查方向。

接下来逐项核对。三份材料组是否突然出现更多缺失字段？同一批段落在新旧索引中的召回有何差异？在相同答案上，新旧裁判是否给出一致结论？如果向量分布也在移动，先确认编码器本身没换，再固定一批探针文本比较。只有标签规则、评估器和数据链路稳定后，才有条件讨论模型本身的退化。

## 5. 接到告警后，先重建还是先训练 {#retrain}

假设追踪记录显示若干请求只找到了两份材料。固定同样的问题、模型和评分规则，单独替换修复后的索引，观察哪些问题变好了。下面用集合构造一组同题回放结果，题号只为演示集合差，样本来自刚用于诊断的这批题。

<<< @/public/math-for-llms/code/monitoring-drift-and-retraining.py#decision

```text
同题修复 6，回退 1，剩余错误 12
允许替换线上版本 False
```

修复了六道，却新增一道错误。净少五题。不要因为这个「六」恰好等于上表的超额错误，就断言它们是同一批题。表中六条是相对历史期望的统计差额，回放里的六条是可以逐题定位的修复集合。只有后者能拿出具体的前后证据做核对。

面对不同的证据，可选的处理也不同。

- 数据延迟、契约失效或索引缺段，先修复生产输入，重放相同请求并检查回退。
- 评估器更新引起评分变化，先在冻结回答上对齐标准，保留两套版本的差异报告。
- 新问题长期出现、旧模型在正确证据下仍表现不佳，可以准备新训练集，按时间保留独立验收题，与当前线上版本配对比较。
- 候选通过后先小流量验证，保留有效回退包。监控新版本的组内错误、延迟和成本，确认恢复后再结束事件。

定期再训练便于安排资源，触发式再训练能对持续变化更快反应。两种方式都要规定数据截止日、最小新标签量、冷却期和验收条件。新模型上线会影响接下来收集到的数据，还应保留覆盖未回答题的独立抽检，避免把系统自己的选择当作世界的全部变化。

**动手检查。** 把第四窗改成与第三窗相同，预测告警会移到哪一窗。再保持窗口不变，把第六窗第三组的错误数改成 6，并同步调整回放里原错误集合的大小。观察 JS 曲线为什么完全不动。

::: warning 常见误区
某一窗没有越界，可能只是输入分布与基准接近，标签规则仍可能变化。某一窗越界也未必需要再训练。将告警、调查、修复、独立验收和正式发布分开记录。
:::

## 本章结论

第六窗触发调查，人工标签把额外风险定位到三份材料的咨询。修复索引的同题回放显示净少五题错误，但独立验收还没完成。漂移量决定先看哪里，替换线上版本需要另外的证据。

## 检查理解

<details><summary>1 · 为什么参考期也要登记版本？</summary>

分箱、采集逻辑和服务版本可能改变。没有这些信息，很难判断差异来自用户还是统计口径。

</details>

<details><summary>2 · PSI 在空箱上有什么问题？</summary>

若一边为零而另一边非零，对数比会发散。应事先固定空箱处理，并同步校准阈值。

</details>

<details><summary>3 · 用自然对数时 JS 的上限为什么是对数二？</summary>

每一项相对于中点的概率比不超过二，两边的 KL 加权平均也不超过 $\log2$。

</details>

<details><summary>4 · 第六窗的 Wasserstein 距离为何是半份？</summary>

累计质量在两个相邻边界分别差 0.3 和 0.2，间隔都是一份，相加为半份。

</details>

<details><summary>5 · 为什么第七窗没有再发一条新告警？</summary>

这次越界已经持续三窗。状态机只在连续计数首次等于二时发出新事件。

</details>

<details><summary>6 · 输入构成改变能解释多少错误率增长？</summary>

按旧组内表现，错误率从 7.5% 到 11%，即 3.5 个百分点。

</details>

<details><summary>7 · 额外六个错误和修好的六题是一回事吗？</summary>

前者是相对预期的差额，后者来自同题前后结果的集合差，不能仅凭数字相等认定对应。

</details>

<details><summary>8 · 修复后为什么还要留独立验收集？</summary>

诊断集已经影响了修复方案，需用未参与调试的样本检验迁移效果和新回退。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/05-Monitoring-Drift-and-Retraining/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/05-Monitoring-Drift-and-Retraining/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/05-Monitoring-Drift-and-Retraining/exercises.ipynb)。
- Google SRE：[Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)，对照服务信号、可操作的告警和故障排查。
- 本站延伸：[17.4 错误台账](./error-analysis-and-ablations.md#ledger) · [19.3 训练与服务偏差](./feature-stores-and-data-contracts.md#skew)。

下一节：[19.6 大模型评估、可观测性与防护](./llm-evaluation-and-observability.md)。
