---
title: "17.2 · 校准与不确定性"
description: "从一百道文库问答画出可靠性图，比较分箱误差、Brier 分数与对数损失，用独立校准集选温度，再决定何时转人工。"
pageClass: math-book
outline: 2
---

# 17.2 · 校准与不确定性

[全书目录](./index.md) · [上一节](./capability-benchmarks.md) · [术语表](./glossary.md) · [下一节](./robustness-and-distribution-shift.md)

::: tip 本章学习目标
能把「我有多大把握」写成一个可标注的事件，手算分箱校准误差，区分概率质量与排序能力，并按成本解释选择性回答和预测集。

**前置：** [条件概率与联合分布](./joint-distributions.md)、[损失函数](./loss-functions.md) 和 [能力基准](./capability-benchmarks.md)。

**实践方式：** [calibration-and-uncertainty.ipynb](/math-for-llms/notebooks/calibration-and-uncertainty)（打开实验室可逐格运行） · <a href="/math-for-llms/code/calibration-and-uncertainty.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 你说的九成把握指什么 {#event}

问答助手找到了两本书的安装说明，给出「可以共用同一个环境」的结论，还显示了一个 93%。值班编辑准备让所有超过九成的回答直接发布。你会先检查哪一列数据？

如果 93% 来自模型生成「可以」时第一个词元的概率，编辑就用错了分数。读者在意的是整条结论能否被两份材料同时支持。先沿用 [17.1 的判分协议](./capability-benchmarks.md#protocol)，把这个事件记为 $Y=1$。任何必要条件遗漏都记 $Y=0$。冻结回答，再用一个单独的打分器给它配上置信度 $C$。

一个校准良好的分数满足

$$
\mathbb E[Y\mid C]=C.
$$

换成频率语言，在足够多、来自同一环境且都报九成把握的回答中，大约九成应该合格。给某一条回答下结论时，仍然可能出错。连续分数很少恰好相等，实践中会把相近的分数放进一箱，近似观察这条条件期望曲线。

这里给前一节新版的 84 道对题、16 道错题补上一份**合成分档表**。四档各 25 题，使用离散分数，便于复算。只有边际总数与前节对齐，没有给题型和置信度指定联合分布，因而不能从这张表倒推出跨篇题的校准情况。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/calibration-and-uncertainty.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/calibration-and-uncertainty.py" download>下载完整脚本</a>后运行 `python calibration-and-uncertainty.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/calibration-and-uncertainty.py)。
:::

<<< @/public/math-for-llms/code/calibration-and-uncertainty.py#bins

```text
报告 60%，实际 48%，题数 25
报告 84%，实际 92%，题数 25
报告 93%，实际 96%，题数 25
报告 99%，实际 100%，题数 25
```

## 2. 平均分刚好对，偏差去了哪里 {#bins}

先算所有分数的均值，$(0.60+0.84+0.93+0.99)/4=0.84$，正好等于总体合格率。再看第一档。系统期望 $25\times0.60=15$ 条合格，实际只有 12 条。剩下三档总计恰好多出了三条，把这笔差额抵消了。

![可靠性图中六成这一点低于对角线，其余三个点在对角线上方](/math-for-llms/figures/calibration-and-uncertainty.svg)

图上横坐标是箱内平均置信度 $c_b$，纵坐标是经验合格率 $a_b$。对角线下方表示报高了。若每档数目不同，点的疏密不能反映流量，需要另画频数直方图，或像这里一样列出每档题数。

$$
\begin{aligned}
\widehat{\mathrm{ECE}}&=\sum_{b:n_b>0}\frac{n_b}{n}|a_b-c_b|,\\
\widehat{\mathrm{MCE}}&=\max_{b:n_b>0}|a_b-c_b|.
\end{aligned}
$$

<<< @/public/math-for-llms/code/calibration-and-uncertainty.py#ece

```text
合成一箱 0.0%，分四箱 ECE 6.0%，MCE 12.0%
```

四个绝对偏差分别为 12、8、3、1 个百分点，均值是 6 个百分点。由三角不等式可知，先把有正有负的误差聚合再取绝对值，结果不会更大。把所有样本扔到同一个箱里，只能检查总体平均值是否合拍。

箱也不宜无限细。每箱只有一道题时，纵坐标只能取零或一，哪怕总体完美校准，也会被观测噪声拉离对角线。等宽箱便于跨版本对比，等频箱让每箱拥有接近的样本数。报告时保留边界、空箱处理和各箱题数。可以按独立问题重采样，重复整套分箱流程，检查结论对小样本波动是否敏感。

## 3. 为什么不能只追求 ECE 小 {#proper}

给每条回答都报 84%，这张测试表上的平均校准偏差就是零。可是编辑只够复核四分之一的题，这个打分器连第一条该复核谁都答不上来。一个有用的预报还应把容易和困难的题分开。

以二元 Brier 分数为例。假设给定可用信息后，真实合格概率为 $r$，我们报告 $q$。先对未知结果取期望，再把关于 $q$ 的项配方。

$$
\begin{aligned}
\mathbb E[(q-Y)^2]
&=r(1-q)^2+(1-r)q^2\\
&=(q-r)^2+r(1-r).
\end{aligned}
$$

第一项衡量报错概率的代价，第二项即便知道真实概率也躲不开。唯一最优报告是 $q=r$，所以称为严格适当评分规则。这里采用单个二元事件的平方误差。若把两类概率各算一次平方误差再求和，结果会多一倍。

对数损失也有类似分解。预测越接近肯定，一个反例的代价越大。

$$
-r\log q-(1-r)\log(1-q)
=H(r)+D_{\mathrm{KL}}(\mathrm{Ber}(r)\Vert\mathrm{Ber}(q)).
$$

拿一句报 99% 却答错的话来说，平方损失为 $0.99^2$，对数损失为 $-\log 0.01$。后者会强烈惩罚这种自信的错误。若预测可能恰好为零或一，应用稳定的原始分数实现，或明确说明概率截断规则。

## 4. 调温度，哪张卷子负责验收 {#temperature}

把原始分数还原为对数几率 $z=\log(p/(1-p))$，再输出 $q_T=\sigma(z/T)$。正温度保证这里的二元分数顺序不变。$T>1$ 时分数向一半收缩，$T<1$ 时往两端推。回答文本保持冻结，所以被判合格的条数也保持不变。

拿**另一百道合成校准题**，四档分别有 14、19、22、24 条合格。预先给定五个温度，只在这批题上比较平均负对数似然（NLL）。选定以后，才打开原测试表。

<<< @/public/math-for-llms/code/calibration-and-uncertainty.py#temperature

```text
T=1.0 校准 NLL 0.4596，测试 Brier 0.0959，NLL 0.3037
T=1.5 校准 NLL 0.4441，测试 Brier 0.1030，NLL 0.3402
```

从校准集看，温度 1.5 胜出。回到测试集，Brier 与 NLL 却都变差了。检查第二档就能看到冲突。校准题只有 $19/25$ 合格，把 84% 往下拉方向合适。测试题有 $23/25$ 合格，同一次调整会让偏差继续扩大。

若偏差里有稳定的整体偏移，可以用 Platt 缩放学习斜率和截距。若有充足校准样本，可用保序回归拟合更灵活的单调曲线。每多一个自由度，都应留意分数稀疏区域的波动。反复看测试结果挑方法后，那批测试题也参与了调参，应另取未碰过的数据验收。

## 5. 转人工能换来什么 {#coverage}

编辑决定按原始分数排队。只自动处理 $C\ge t$ 的回答。设 $I_i=\mathbf 1\{C_i\ge t\}$，一共自动处理 $m=\sum_i I_i$ 条。

$$
\widehat{\mathrm{coverage}}=\frac mn,\qquad
\widehat R_{\mathrm{sel}}=\frac{\sum_i I_i(1-Y_i)}{m}.
$$

分母 $m$ 变了。把错题数除以原先的一百，得到的是所有来件中被自动答错的占比，它等于覆盖率乘选择风险。若全部转人工，覆盖率为零，选择风险无定义。

<<< @/public/math-for-llms/code/calibration-and-uncertainty.py#selective

```text
阈值 0.60，覆盖 100%，自动答错 16，风险 16.00%
阈值 0.84，覆盖 75%，自动答错 3，风险 4.00%
阈值 0.93，覆盖 50%，自动答错 1，风险 2.00%
阈值 0.99，覆盖 25%，自动答错 0，风险 0.00%
```

<MathSteps lesson="calibration-and-uncertainty" title="编辑一天能复核几题？">每提高一次门槛，就少自动处理一档。对照转人工的数量和剩余回答的错误比例。</MathSteps>

编辑若只能看 25 题，可以把第一档全部送审。自动回答 75 题，其中错 3 题，风险为 4%。若错答损失为 $L$，每次复核成本为 $c$，假设复核一定正确，且分数能代表当前条件下的合格概率，那么自动处理的期望损失是 $(1-p)L$。比较两项得到自动处理条件 $p\ge1-c/L$。人力约束、复核错误和题目严重度都会改变这个选择。

最高一档 25 题零错误，仍要问还有多少风险未被观察到。假设独立同分布，真实错误率为 $r$，全对的概率是 $(1-r)^{25}$。令其为 0.05，得到单侧 95% 上界约 11.3%。有限样本里的零不能当作长期承诺。

## 6. 回答可以是一组候选吗 {#sets}

再换一项独立任务。读者想定位出处，系统为甲、乙、丙三篇文章打分，允许给出多篇备选。如果希望新问题的真出处以至少八成的概率被列入，可以演示拆分保形预测。

先冻结打分器，用 $m$ 条另外的校准数据计算真类的不符合度 $s_i=1-p_{y_i}(x_i)$。取从小到大第 $k$ 个元素作为阈值，若 $k=m+1$ 就取无穷大。

$$
k=\lceil(m+1)(1-\alpha)\rceil,\qquad
\Gamma(x)=\{y:1-p_y(x)\le s_{(k)}\}.
$$

<<< @/public/math-for-llms/code/calibration-and-uncertainty.py#conformal

```text
第 8 小，阈值 0.69，候选 甲、乙
```

为什么有 $m+1$？在校准例和新例可交换、打分器独立固定的条件下，把新例的真实分数插进排序表，无并列时名次在十个位置上等可能。取第八个位置就覆盖其中八个。并列时把边界也纳入，可使保证偏保守。保证对校准样本与新例的随机性取平均，不能解读成「每一类问题都达到八成」，还要报告平均集合大小。

开放问答里，措辞不同可能表达同一结论。若做多次采样，可先按含义分组再看分歧，同时检查是否共用了同一条错误证据。缺少关键信息带来的认知不确定性，可能通过补检索缓解。问题本身允许多个答案造成的歧义，往往更适合向读者澄清。只看模型语气，很难区分这两种来源。

**动手检查。** 把测试表第一档的合格数从 12 改成 15。其余三档保持不变，预测一箱与四箱的误差是否还会不同。保持校准表不变，检查温度选择有没有被测试表影响。

::: warning 常见误区
选择性回答的覆盖率统计系统愿意接多少题。保形预测的覆盖率统计候选集包含真值的概率。即便两个数字都写成 80%，服务承诺也完全不同。
:::

## 本章结论

先定清楚置信度对应的事件，再看分档偏差、概率损失与复核预算。平均把握恰好等于正确率时，最低一档依旧可能报高十二个百分点。

## 检查理解

<details><summary>1 · 一句话首词概率高，能直接推断整句可靠吗？</summary>

不能。首词事件与整句证据充分是两个不同的事件，需要针对后者收集标签。

</details>

<details><summary>2 · 四档各二十五题，第一档实际比报告少三条，偏差是多少？</summary>

$3/25=12\%$，它给全体 ECE 贡献三个百分点。

</details>

<details><summary>3 · 校准得好就能优先找出错题吗？</summary>

常数预测也能在总体上校准，却不能给题目排序。还要看选择风险随覆盖率如何变化。

</details>

<details><summary>4 · Brier 期望中哪一项能靠改报告消掉？</summary>

报告真实概率时 $(q-r)^2$ 消失，条件方差 $r(1-r)$ 仍保留。

</details>

<details><summary>5 · 二元温度缩放后，按分数取前二十五条会换人吗？</summary>

正温度的变换严格单调，若并列处理不变，名单不变。固定数值阈值的名单可能变。

</details>

<details><summary>6 · 自动答七十五条错三条，为什么有人说是 3%？</summary>

他除以了全部一百条来件。只在自动答复中计算，错误率为 $3/75=4\%$。

</details>

<details><summary>7 · 校准样本只有九条，却想要 95% 保形覆盖怎么办？</summary>

名次为 $\lceil10\times0.95\rceil=10$。按这里的保守规则阈值无穷大，所有候选都会入选。

</details>

<details><summary>8 · 新流量全是跨篇题，还能沿用旧表的承诺吗？</summary>

要重新核查组内表现、置信度分布与可交换性。总体校准并不蕴含每个题型都校准。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/02-Calibration-and-Uncertainty/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/02-Calibration-and-Uncertainty/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/17-Evaluation-and-Reliability/02-Calibration-and-Uncertainty/exercises.ipynb)。
- Guo 等：[On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html)，对照温度缩放与可靠性图。
- Angelopoulos 与 Bates：[A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification](https://arxiv.org/abs/2107.07511)，对照有限样本分位点。

下一节：[17.3 鲁棒性与分布偏移](./robustness-and-distribution-shift.md)。
