---
title: "17.3 · 鲁棒性与分布偏移"
description: "用文库问答的两种题型分解风险漂移，推导重要性加权、有效样本量与总变差，再用等义改写和尾部损失检查可靠性。"
pageClass: math-book
outline: 2
---

# 17.3 · 鲁棒性与分布偏移

[全书目录](./index.md) · [上一节](./calibration-and-uncertainty.md) · [术语表](./glossary.md) · [下一节](./error-analysis-and-ablations.md)

::: tip 本章学习目标
能区分输入构成变化和组内错误率变化，判断什么时候可用旧样本重加权，给等义改写设计配对指标，并说明最差组与尾部损失各自揭示的风险。

**前置：** [采样方法](./sampling-methods.md)、[能力基准](./capability-benchmarks.md) 和 [校准与不确定性](./calibration-and-uncertainty.md)。

**实践方式：** [robustness-and-distribution-shift.ipynb](/math-for-llms/notebooks/robustness-and-distribution-shift)（打开实验室可逐格运行） · <a href="/math-for-llms/code/robustness-and-distribution-shift.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 换了入口，同一套系统怎么多错十二题 {#mix}

把新版问答助手放到专题阅读页。原来的搜索页每百题有二十道需要跨篇核对，专题页有六十道。上线前有人问，「模型权重没有改，为什么要重新评测？」

把 [17.1](./capability-benchmarks.md#pairs) 的新版成绩改写成错误率。单篇题错 $8/80=10\%$，跨篇题错 $8/20=40\%$。如果两个题型各自的难度完全不变，专题页仍会多出一批错误。

| 每一百次提问 | 单篇请求 | 单篇预计错 | 跨篇请求 | 跨篇预计错 | 合计预计错 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原入口 | 80 | 8 | 20 | 8 | 16 |
| 专题页 | 40 | 4 | 60 | 24 | 28 |

这是一个**合成流量推演**。表里的后两项错误数由组内比例算出，没有观察真实专题页用户。用 $P,Q$ 分别表示源环境和目标环境，$G$ 是题型，$\ell$ 是答错记一的损失。全期望公式给出

$$
R_Q=\mathbb E_Q[\ell]
=\sum_g Q(G=g)\underbrace{\mathbb E_Q[\ell\mid G=g]}_{r_Q(g)}.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/robustness-and-distribution-shift.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/robustness-and-distribution-shift.py" download>下载完整脚本</a>后运行 `python robustness-and-distribution-shift.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/robustness-and-distribution-shift.py)。
:::

<<< @/public/math-for-llms/code/robustness-and-distribution-shift.py#shift

```text
总变差 40.0%，源风险 16.0%，目标风险 28.0%
```

组别分布的总变差为 $\tfrac12\sum_g|q_g-p_g|=0.4$。可以想成把四成质量从单篇移到了跨篇。每移一份，期望错误率增加 $0.4-0.1=0.3$，相乘得到 $0.12$。如果两个题型难度相同，分布照样移动四成，平均正确率却不会动。

一般地，若两边共享同一个取值在零与一之间的组内风险函数 $r$，有

$$
\left|\sum_g(q_g-p_g)r(g)\right|
\le \sum_{g:q_g>p_g}(q_g-p_g)
=\mathrm{TV}(P_G,Q_G).
$$

理由是所有正增量之和等于所有负增量绝对值之和。要让风险增长最大，可以把正增量对应的风险全设为一，其他全设为零。这个界只约束换比例带来的变化。

## 2. 只有旧答卷，如何模拟新流量 {#weights}

若 $r_Q(g)=r_P(g)$，就可以在求和里乘除同一个 $p_g$，把目标期望改写成源期望。每类题都要在源环境有机会出现，只要目标环境给它分配了正权重。

$$
R_Q=\sum_g p_g\frac{q_g}{p_g}r_P(g)
=\mathbb E_P[w(G)\ell],\qquad w(g)=q_g/p_g.
$$

原来的单篇题每题只代表半题，跨篇题每题代表三题。源答卷里两组各错八题，加权后是 $8\times0.5+8\times3=28$。再除以一百，正好复现专题页预测。把题目复制三份也能得到相同平均值，但没有增加任何独立证据。

<<< @/public/math-for-llms/code/robustness-and-distribution-shift.py#ess

```text
跨篇 20%，加权风险 16.0%，有效样本量 100.0
跨篇 60%，加权风险 28.0%，有效样本量 50.0
跨篇 100%，加权风险 40.0%，有效样本量 20.0
```

观察权重的集中程度，常用下列有效样本量诊断。

$$
n_{\mathrm{eff}}=\frac{(\sum_iw_i)^2}{\sum_iw_i^2}
=\frac{100^2}{80(0.5)^2+20(3)^2}=50.
$$

如果每条观测独立、方差相同，为 $\sigma^2$，固定权重的归一化加权平均方差就是 $\sigma^2/n_{\mathrm{eff}}$。本例两组伯努利方差不同，所以 50 只能当作权重集中的提示。若两层独立、层内样本量固定，可以直接用 $\sum_g q_g^2 r_g(1-r_g)/n_g$ 看哪层主导估计方差。再采样时优先补齐高权重且不确定的组。

如果专题页又出现了从未见过的双语对照题，$p_g=0$ 而 $q_g>0$。拿其他组的权重截断或归一化都填不出这类题的判分，应先补标代表性题目，并在报告中写清未知流量占比。

## 3. 最容易漏掉的第二笔账 {#decomposition}

专题页还换了提示模板，把两篇文档放进同一段文字，标题边界不再醒目。我们另设一个压力情景，单篇错误率保留一成，跨篇错误率从四成变成五成。把目标和源的风险相减，在中间加上再减去 $\sum_g q_g r_P(g)$。

$$
\begin{aligned}
R_Q-R_P
&=\sum_g(q_g-p_g)r_P(g)\\
&\quad+\sum_g q_g\{r_Q(g)-r_P(g)\}.
\end{aligned}
$$

第一行按旧表现换流量，第二行固定新流量换组内表现。两步的顺序有意义。若先换表现再换流量，交叉项会分到另一边，总差不变。这个恒等式能定位变化，单凭它还无法证明模板导致变化。

<<< @/public/math-for-llms/code/robustness-and-distribution-shift.py#drift

```text
实际目标风险 34.0%，构成贡献 12.0%，组内贡献 6.0%
```

![跨篇题占比从零增加到一，两条风险线由同一点出发，组内错误率上升使实线更加陡峭](/math-for-llms/figures/robustness-and-distribution-shift.svg)

<MathSteps lesson="robustness-and-distribution-shift" title="让跨篇题逐渐占满入口">把占比调到六成，比较两列风险。再调到一成，看看同一处模板问题为何很容易在小流量里漏掉。</MathSteps>

如何决定还能否借旧数据？先说明输入 $X$ 与目标标签 $Y$ 各指什么。这里 $Y$ 是参考答案。系统答对与否由输入、标签和整套系统共同决定。

| 变化类型 | 理想化条件 | 文库里该查什么 |
| --- | --- | --- |
| 协变量偏移 | $P(X)$ 变，$P(Y\mid X)$ 不变 | 入口带来更多长问题，给定完整问题后答案规则照旧 |
| 标签偏移 | $P(Y)$ 变，$P(X\mid Y)$ 不变 | 某类意图频率上升，类内问法仍相似 |
| 概念偏移 | $P(Y\mid X)$ 变 | 同一问题未标版本，默认适用的版本更新了 |

即使完整输入满足协变量偏移，粗分成单篇和跨篇两组后，组内也可能涌入更多难题。按题型加权额外依赖组内风险稳定。换模板还会改变系统本身，必须记录变更时间，并用相同题目做对照。

## 4. 总分只降三分，究竟动了几题 {#perturb}

保留原来一百题的证据、数值、单位、否定词和版本条件，只改提问语序。例如把「同时安装甲和乙要满足哪些条件」换成「哪些条件满足时，甲和乙能装在一起」。先请标注者确认参考答案仍适用，再固定索引与解码设置，对两种问法分别判分。

| 原题结果 | 改写对 | 改写错 |
| --- | ---: | ---: |
| 对 | 74 | 10 |
| 错 | 7 | 9 |

<<< @/public/math-for-llms/code/robustness-and-distribution-shift.py#perturb

```text
原题 84%，改写 81%，两次都对 74%
正误翻转 17%，原来答对后失守 11.90%
```

改写救回七道题，同时弄坏十道题。净下降三个百分点，正误状态发生翻转的却有十七题。这里的翻转只看合格与否，九道两次都错的题还可能错在不同地方。

若每个问题 $x_i$ 都有一个经审核的等义改写集合 $\mathcal T_i$，且包含原题，可把每题最差损失取出来再求平均。

$$
\widehat R_{\mathrm{rob}}
=\frac1n\sum_i\max_{t\in\mathcal T_i}\ell(f(t(x_i)),y_i).
$$

本例每题只有两个版本，最坏情况下每百题有 26 道至少错一次。这个数字高于先算两套卷的错误率再取最大值的 19%。前一种允许逐题选出最难的问法，后一种要求整批共用一种问法。

实际测试时要同时写明允许怎样改、每题预算多少、人工如何确认等义。改 Markdown 列表为表格、交换证据顺序、把关键句挪到长上下文中部，分别检验不同习惯。若删掉了必要证据，就要把预期行为改为明确请求补充材料，不能继续把原答案当唯一正确反应。

## 5. 最差的一组与损失最大的十次 {#tail}

原入口两组各错八题。如果跨篇错误可能让读者重装两个环境，暂把这种错误的代价设为五分，单篇错误设为一分。这里的五倍是教学设定，真实业务需要说明代价如何估计。

<<< @/public/math-for-llms/code/robustness-and-distribution-shift.py#tail

```text
最差组错误率 40%，平均损失 0.48，尾部均值 4.20
```

最差组错误率为四成。平均每次损失 $(8+8\times5)/100=0.48$ 分。最差十次里有八次损失五分、两次损失一分，平均 4.2 分。前者按事先定义的组找短板，后者按事后观察的严重度选尾部。

可以用条件风险价值（CVaR）描述最坏一成的平均损失。对损失变量 $L$，取 $\alpha=0.9$，有

$$
\mathrm{CVaR}_{\alpha}(L)=
\min_t\left[t+\frac{\mathbb E[(L-t)_+]}{1-\alpha}\right].
$$

代入 $t=1$，只有八次五分损失超过门槛，得到 $1+10\times8\times4/100=4.2$。分位点存在并列时，只补足所需的尾部质量。直接取所有大于等于一分的记录会把十六次全收进来。

## 6. 没有新标签时，先做哪些检查 {#monitor}

入口上线当天就能统计语言、题长、文档数量、检索为空的频率。对连续特征可以比较经验分布函数的最大距离，也可以看一维 Wasserstein 距离，即沿数轴把一个分布搬到另一个分布所需的最小平均移动量。对向量可以固定编码器和核函数，比较两批样本的核均值嵌入距离（MMD）。若连编码器也换了，先用共同样本校对表示。

这些量适合触发抽检。漂移告警应附上窗口、基准期、样本量和触发后要补标的切片。跨语言小群体既可能被总体均值掩盖，也可能因人数过少而波动剧烈，汇报时应控制可识别信息。对恶意输入、安全策略和生产监控的系统评估，可沿 [第 18 章](./index.md#chapter-18) 和 [第 19 章](./index.md#chapter-19) 的主题继续阅读。

**动手检查。** 把改写表中的 10 改成 7，同时把 74 改成 77。总题数与原题正确数不变。两套卷分数现在相同，仍有十四题翻转，两种问法都答对的只有七十七题。

::: warning 常见误区
只验证输入分布相似，无法排除参考答案规则已经改变。只验证某几种改写，也无法保证所有同义表达都稳定。报告要列出已有覆盖和仍然未知的区域。
:::

## 本章结论

把十六次错误变成三十四次的情景拆开看，十二次来自题型构成，六次来自组内退化。前者可以用旧题估算，后者需要新条件下的判分。判断可靠性还要把同题翻转与严重损失分别列出来。

## 检查理解

<details><summary>1 · 题型分布的总变差是四成，风险一定上升四成吗？</summary>

总变差只是共享有界风险函数时的上界。两组错误率相同，单换题型比例就不会改变平均风险。

</details>

<details><summary>2 · 为什么跨篇题每道权重为三？</summary>

目标占六成，源占两成，比例为 $0.6/0.2=3$。

</details>

<details><summary>3 · 把跨篇题全部复制三次，能当作三倍证据吗？</summary>

复制保留同一观测，不能增加独立信息。置信区间需要尊重原来的抽样单位。

</details>

<details><summary>4 · 两组占比都不变，总风险仍能增加吗？</summary>

能。若跨篇占六成，组内错误率增加十分之一，总风险增加六个百分点。

</details>

<details><summary>5 · 原题和改写都对的比例为何低于两者各自的正确率？</summary>

交集不能大于任一集合。要求两种问法都通过时，任一方向的失守都会扣分。

</details>

<details><summary>6 · 把「允许」改成「不允许」仍能沿用原标签吗？</summary>

通常会改变语义。应先判断目标是否改变，必要时为反事实问题另写标签。

</details>

<details><summary>7 · 为什么尾部十条只取两次一分损失？</summary>

八个五分损失已占八个位置，剩下两个从并列的一分样本补满即可。

</details>

<details><summary>8 · 为何监控嵌入漂移时要冻结编码器？</summary>

表征本身变动也会移动向量，固定编码器才能更清楚地观察输入变化。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/03-Robustness-and-Distribution-Shift/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/03-Robustness-and-Distribution-Shift/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/03-Robustness-and-Distribution-Shift/exercises.ipynb)。
- Gretton 等：[A Kernel Two-Sample Test](https://www.jmlr.org/papers/v13/gretton12a.html)，对照两样本检验和 MMD。
- Ribeiro 等：[Beyond Accuracy: Behavioral Testing of NLP Models with CheckList](https://aclanthology.org/2020.acl-main.442/)，对照不变性与行为测试。

下一节：[17.4 误差分析与消融实验](./error-analysis-and-ablations.md)。
