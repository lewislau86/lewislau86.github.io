---
title: "17.5 · 在线实验与 A/B 测试"
description: "为问答助手设计按用户分流的 A/B 测试，估算样本量，检查样本比例失配，手算完成率与超时率差的区间，制定停止和上线规则。"
pageClass: math-book
outline: 2
---

# 17.5 · 在线实验与 A/B 测试

[全书目录](./index.md) · [上一节](./error-analysis-and-ablations.md) · [术语表](./glossary.md) · [下一节](./instruction-tuning.md)

::: tip 本章学习目标
能把产品决策写成可检验的主指标与护栏，解释随机化单位、统计功效、样本比例失配和重复查看的代价，并根据两组比例的差值区间作出有边界的判断。

**前置：** [假设检验](./hypothesis-testing.md)、[估计理论](./estimation-theory.md) 和 [误差分析与消融实验](./error-analysis-and-ablations.md)。

**实践方式：** [online-experimentation-and-ab-testing.ipynb](/math-for-llms/notebooks/online-experimentation-and-ab-testing)（打开实验室可逐格运行） · <a href="/math-for-llms/code/online-experimentation-and-ab-testing.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 更多正确答案，换来更多完成任务的读者吗 {#design}

新版问答助手加了重排和引用核验。离线卷上每百题多答对四题，但多一次核验也需要时间。读者可能在答案出现之前就关掉页面。离线测试看不到这些离开的读者，线上实验却必须把他们留在分母里。

设想文库能为一道安装任务记录明确的完成事件。用户第一次提交符合条件的任务时进入实验，随后 24 小时内完成校验记一，未完成记零。一次任务可能有多轮追问，但每位用户只贡献一个主指标。**以下为独立构造的在线实验汇总数据**，没有向网站真实用户分流，也没有实际采集访问记录。

| 开始前写进计划的项目 | 本例的约定 |
| --- | --- |
| 人群和分配 | 首次提交合格任务的用户，按用户独立等概率分到 A 或 B，后续访问保持原组 |
| 对照与处理 | A 使用旧流程，B 启用重排与引用核验，共用文库快照与任务规则 |
| 主指标 | 分配后 24 小时内完成首个任务的用户比例 |
| 超时护栏 | 首个任务的首次应答超时的用户比例，超时阈值两组相同 |
| 观察终点 | 预定招募期结束且最后一位用户满 24 小时，一次正式分析 |
| 决策 | 完成率差的双侧 95% 区间下端大于零，同时超时率差的双侧 95% 区间上端低于 0.5 个百分点 |

假设每个用户在两种分配下都有潜在结果 $Y_i(0),Y_i(1)$，实际只观察一个。用 $Z_i$ 表示是否分到 B，观察结果与目标平均处理效应分别是

$$
\begin{aligned}
Y_i&=(1-Z_i)Y_i(0)+Z_iY_i(1),\\
\tau&=\mathbb E[Y_i(1)-Y_i(0)].
\end{aligned}
$$

当分配独立于潜在结果、实际策略与分组定义一致、用户之间没有干扰时，比较两组均值可以估计分配新流程的平均效果。即使 B 组部分用户因为超时回退到旧流程，主分析仍按原分配计算。这叫意向处理分析（ITT），它回答启用整套策略后的用户体验如何。

按请求随机会遇到两个问题。反复追问的人可能先后看到两个系统，前一条回答会影响下一条提问。又因为同一个人的多条请求相关，把它们当独立用户会低估不确定性。若一个团队共享同一份生成结果，还应考虑按团队分配，并按团队相关性规划样本量。

## 2. 每组要等多少人 {#power}

假设历史完成率约为 60%，最希望有把握识别的变化是升到 62%。取双侧第一类错误率 $\alpha=0.05$，功效 $1-\beta=0.8$。第一类错误是在无差异时误报，第二类错误是在指定差异确实存在时漏报。

对两个独立、等大的二项样本，零假设下使用共同完成率近似方差，备择下使用各自的方差。记 $p_0,p_1$ 为计划中的两种完成率，$\bar p=(p_0+p_1)/2$，$\delta=p_1-p_0$。常用的正态近似写成

$$
\begin{aligned}
v_0&=2\bar p(1-\bar p),\\
v_1&=p_0(1-p_0)+p_1(1-p_1),\\
n&\approx\frac{(z_{1-\alpha/2}\sqrt{v_0}
+z_{1-\beta}\sqrt{v_1})^2}{\delta^2}.
\end{aligned}
$$

可以把分子理解为两段距离。一段让观察差超过零假设下的临界值，另一段让备择分布中约八成结果落在临界值右边。两段标准误都按 $1/\sqrt n$ 缩小，移项后就有了分母的平方。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/online-experimentation-and-ab-testing.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/online-experimentation-and-ab-testing.py" download>下载完整脚本</a>后运行 `python online-experimentation-and-ab-testing.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/online-experimentation-and-ab-testing.py)。
:::

<<< @/public/math-for-llms/code/online-experimentation-and-ab-testing.py#plan

```text
主指标每组约需 9336 人
```

这是**每组**的近似规模，只为主指标设计。如果希望识别的差距减半，而两边方差近似不变，样本量约变成四倍。真实计划还要检查护栏所需人数、流量周期和日志完整性。这里故意保留一个只按主指标规划的方案，观察它会在哪一步遇到困难。

## 3. 拿到结果，先核对谁被数进来了 {#srm}

在 A 和 B 都运行旧版时做一次 A/A 演练，检查同一用户是否稳定归组、两条日志链是否对称。正式分流后，把分配记录、首次应答记录和最终完成事件逐级对齐。不能因为一条请求没有响应日志就把对应用户从分母里删除。

按用户独立等概率分配时，若共有 $N=n_0+n_1$ 人，预期两组各 $N/2$。Pearson 卡方统计量可化简为

$$
X^2=\sum_{j=0}^1\frac{(n_j-N/2)^2}{N/2}
=\frac{(n_1-n_0)^2}{N}.
$$

在这套分流假设下，大样本近似服从一个自由度的卡方分布。它等于标准正态变量平方的分布，因此尾概率可用 $\operatorname{erfc}(\sqrt{X^2/2})$ 计算。这里的样本比例失配（SRM）检验只看分组人数。

<<< @/public/math-for-llms/code/online-experimentation-and-ab-testing.py#srm

```text
10000 / 10000，卡方 0.00，p = 1.000000
10000 / 9400，卡方 18.56，p = 0.000016
```

第一行是下面使用的合成实验。第二行是单独构造的**异常日志**。如果分配表人数相近，到了响应表 B 组少了六百人，应先查超时路径是否漏记、过滤规则是否依赖处理结果、关联键是否稳定。把多的那组随机删掉六百行，无法恢复缺失用户的结果。

没有触发 SRM 也不能保证数据健康。两组都丢失相同比例的难题时，人数看起来依旧均衡。若实验设计强制各组人数严格相等，上述独立投币模型也不再合适，要按照实际分层或分块规则审计。

## 4. 两万人到齐，主指标过关了吗 {#difference}

预定终点两组各有一万人。A 组完成六千人，B 组完成六千二百人。每组完成率都是二元结果的平均。两组独立，差值的方差相加。用各自观测比例代入，构造大样本差值区间。

$$
\begin{aligned}
\widehat\Delta&=\hat p_1-\hat p_0,\\
\widehat{\mathrm{SE}}^2
&=\frac{\hat p_0(1-\hat p_0)}{n_0}
+\frac{\hat p_1(1-\hat p_1)}{n_1},\\
\mathrm{CI}_{95\%}&=\widehat\Delta\ \pm\ 1.96\,\widehat{\mathrm{SE}}.
\end{aligned}
$$

<<< @/public/math-for-llms/code/online-experimentation-and-ab-testing.py#diff

```text
完成率差 +2.00，95% 区间 [0.65, 3.35] 个百分点
相对提升 3.33%
```

百分点表示相减，百分比提升表示差再除以基线。若拿新流程替换旧流程，每万名类似用户预计多完成约两百人，按该区间换算约为 65 至 335 人。这个换算假定未来人群和服务条件相近。

主指标区间下端大于零，满足计划。它还没有证明真实提升至少为两个百分点。设计阶段的两点是用来规划功效的备择值。如果只有提升超过两个百分点才值得支付推理成本，应提前把业务门槛写进决策规则。

比例差的正态区间在这里用于大样本教学。极少事件或接近边界的比例需要更合适的得分区间或精确方法。对连续的人均成本，可以用不假定两组等方差的 Welch 方法。若研究延迟分位数或复杂比值，可按随机化单位重采样，每次重新计算完整统计量。

## 5. 超时多了四十人，要不要上线 {#guardrail}

A 组有 200 人首次应答超时，B 组有 240 人。每万人多四十人，表面上低于容许的五十人。问题是，我们能排除真正的额外超时超过五十人吗？

<<< @/public/math-for-llms/code/online-experimentation-and-ab-testing.py#guard

```text
超时率差 +0.40，95% 区间 [-0.01, 0.81] 个百分点
暂缓全量上线
```

区间包含零，数据尚不能清楚地区分没有变化和小幅增加。区间上端又超过容许上限，数据同样无法排除不可接受的增加。两件事可以同时成立。按预先规则，应暂缓全量上线。这里用双侧 95% 区间的上端，相当于使用单侧 97.5% 的上界。

把计划中的两组超时率固定为 2% 和 2.4%，先假设每种规模恰好观察到这两个比例。改变每组人数，只观察区间宽度怎样变化。

<<< @/public/math-for-llms/code/online-experimentation-and-ab-testing.py#precision

```text
每组 5000 人，超时差上端 0.975 个百分点
每组 10000 人，超时差上端 0.807 个百分点
每组 20000 人，超时差上端 0.687 个百分点
每组 40000 人，超时差上端 0.603 个百分点
每组 80000 人，超时差上端 0.544 个百分点
每组 160000 人，超时差上端 0.502 个百分点
每组 200000 人，超时差上端 0.491 个百分点
```

![在两组超时率保持不变的推演中，区间上端随每组人数增加而逼近零点四个百分点](/math-for-llms/figures/online-experimentation-and-ab-testing.svg)

<MathSteps lesson="online-experimentation-and-ab-testing" title="超时差相同，证据有多精确？">比较每组一万和十六万人的方案，再看最后一格。两端都用百分点表示。</MathSteps>

每组一万人时，上界约为 0.807 个百分点。到十六万人时仍略高于 0.5。图中每组二十万人那一点虽然低于上限，也不能宣称「二十万人就有八成功效通过护栏」。这些点固定了观测差，尚未计入未来点估计本身的抽样波动。

若要给护栏单独规划功效，设真实预期增量为 $d$，容许上限为 $M>d$。在把方差固定为计划值 $v=p_0(1-p_0)+p_1(1-p_1)$ 的粗略近似下，需要让

$$
(M-d)\sqrt{n/v}\ \gtrsim\ z_{0.975}+z_{1-\beta}.
$$

此时分母里的有效差距只有 $0.005-0.004=0.001$。比起继续扩大样本，先优化超时回退、降低核验成本，再按新策略重新规划，可能更有价值。

## 6. 哪些时候可以提前停 {#stopping}

如果每晚都拿不断增长的数据做一次普通固定终点检验，一看到显著就停，就改变了整个拒绝规则。作为直觉，二十个相互独立且零假设成立的 5% 检验，至少误报一次的概率为 $1-0.95^{20}$。连续几晚复用同一批用户，检验结果相关，不能把这个数照搬到累计观察。

有固定汇报节点时，可以预先规定查看次数和各次边界，按成组序贯设计分配错误预算。需要随时监测时，可以选满足相应假设的置信序列或始终有效的检验。严重服务故障应依预设保护规则及时停流，同时保留停止时间和原因，避免将故障停流包装成完成了固定终点分析。

减少噪声也有其他办法。按实验前已知的语言与活跃度分层分配，可以改善各组构成。若有实验前的相关指标 $X$，CUPED 使用 $Y-\theta(X-\bar X)$ 来降低方差。$\theta$ 的理想线性系数是 $\operatorname{Cov}(Y,X)/\operatorname{Var}(X)$。实验后的追问次数可能已经被新版改变，拿它当作实验前协变量会改变比较含义。

最后检查新鲜感、跨组缓存和共享队列。新版拖慢同一队列里的旧版用户时，组间存在干扰。上线报告应列出流量范围、日志版本、分析窗口、完成率与超时区间，以及哪些条件改变后需要重新实验。

**动手检查。** 把第四格 B 组超时人数从 240 改成 200，重新运行该格。即使点估计正好为零，上界仍为正。核对它是否低于 0.5 个百分点，再解释为什么第五格的假设方案没有随之变化。

::: warning 常见误区
主指标通过、护栏没有显著恶化，仍可能达不到上线标准。护栏要求有证据把不可接受的损害排除在外。一次正式分析未通过时，不应边看普通区间边加人，直到碰巧过线。
:::

## 本章结论

完成率提高两个百分点，区间下端超过零。超时率增加的区间上端约为 0.81 个百分点，尚未低于允许的 0.5。按这份合成实验的约定，先处理超时问题，再决定是否开展新一轮验证。

## 检查理解

<details><summary>1 · 为什么同一个人追问十次仍只贡献一次主指标？</summary>

按用户随机化，目标是用户能否完成首个任务。重复计数既会改变权重，也会忽略相关性。

</details>

<details><summary>2 · 被分到新版却回退旧版的用户归哪组？</summary>

按意向处理原则留在新版组。回退也是分配该策略后可能发生的结果。

</details>

<details><summary>3 · 每组约九千三百人是为了保证什么？</summary>

在给定基线、两点差异和正态近似下，主指标的目标检验功效约为八成。它不保证护栏通过。

</details>

<details><summary>4 · 两组人数完全一样能证明日志无误吗？</summary>

不能。对称漏记、用户重复或错误归因都可能保留表面平衡。

</details>

<details><summary>5 · 完成率从六成到六成二，相对提升多少？</summary>

绝对变化为两个百分点，相对变化为 $0.02/0.60\approx3.33\%$。

</details>

<details><summary>6 · 超时差的区间包含零，为何仍暂缓？</summary>

上端也包含超过容许上限的损害，预定的非劣要求尚未满足。

</details>

<details><summary>7 · 每组二十万人那一格等于正式样本量计算吗？</summary>

它固定了观测比例，只演示区间宽度。正式规划还要考虑点估计的波动和目标功效。

</details>

<details><summary>8 · 新版改变了用户的追问次数，能用它做 CUPED 基线吗？</summary>

不宜。应选择实验开始前测量、不会受本次分配影响的变量，并提前规定处理方式。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/05-Online-Experimentation-and-AB-Testing/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/05-Online-Experimentation-and-AB-Testing/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/05-Online-Experimentation-and-AB-Testing/exercises.ipynb)。
- Fabijan 等：[Diagnosing Sample Ratio Mismatch in Online Controlled Experiments](https://www.microsoft.com/en-us/research/publication/diagnosing-sample-ratio-mismatch-in-online-controlled-experiments-a-taxonomy-and-rules-of-thumb-for-practitioners/)，对照分配与日志故障。
- Deng 等：[Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data](https://doi.org/10.1145/2433396.2433413)，对照 CUPED。

[下一章 · 18.1 指令微调与监督微调 →](./instruction-tuning.md)
