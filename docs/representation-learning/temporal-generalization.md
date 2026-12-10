---
title: "第 21 章：跨日期、跨资产与市场状态"
description: "用扩展训练窗和下一日验证选择配置，再评价未来日。"
pageClass: representation-learning-course
prev:
  text: 第 20 章 · 序列编码与自监督预训练
  link: /representation-learning/sequence-representations
next:
  text: 第 22 章 · 视觉表征：从像素到语义
  link: /representation-learning/visual-representations
---

# 第 21 章：跨日期、跨资产与市场状态

<a href="/representation-learning/notebooks/temporal-generalization.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/temporal-generalization.md)

[全书目录](./index.md#book-contents) · [上一章](./sequence-representations.md) · [实验 notebook](./notebooks/temporal-generalization.md)

::: tip 本章学习目标
- 用扩展训练窗和下一日验证选择配置，再评价未来日。
- 固定模型检查未见资产、高噪声和关系反转。
- 分别报告方向、收益误差和状态分组，建立生产验收边界。

**前置：** [上一章](./sequence-representations.md)的输入、标签与实验口径。

**实践方式：** [已执行 notebook](./notebooks/temporal-generalization.md)与[行情实验环境](./setup.md#market-labs)。使用本地合成三档快照，CPU 即可，不下载行情或预训练权重。
:::

在未来两天得到了一个平均分数，还不足以回答每天是否稳定。如果报价尺度变了、波动突然放大，或者原先有用的盘口压力与价格关系反了，冻结后的模型会怎样？本章先用过去选择，再让固定模型接受不同条件的检验。

<RepresentationLearningMap active="temporal-generalization" />

::: info 实验与代码范围
正文片段来自<a href="/representation-learning/code/temporal-generalization.py" download>完整独立脚本</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/representation-learning/code/temporal-generalization.py)），关键数据边界、形状与训练步骤已加注释。notebook 由脚本生成并实际执行。第 18 章是确定性机制检查，第 19～21 章的训练比较报告三个初始化；全部为合成行情，没有接入你的真实 L1／L2，也没有计算交易盈亏。
:::

## 入门例子：时间推进后，旧测试已经成为过去

把三个滚动折看成三次按时出发的研究：

| 时点 | 此时已有的历史 | 用来选步数的下一段 | 仍未打开的测试 |
| --- | --- | --- | --- |
| 第一次 | 片段 0～2 | 3 | 4 |
| 第二次 | 片段 0～3 | 4 | 5 |
| 第三次 | 片段 0～4 | 5 | 6 |

第二次出发时，片段 4 已经发生，可以用于预先规定的顺序更新。规则若在看完测试后反复改变，仍需新的最终未来段。独立性问题与时间是否可见是两个检查。

关系反转也可以用两个数理解：原来输入不平衡 $x=1$ 对应未来 $y=1$，后来相同 $x=1$ 对应 $y=-1$；输入数值没有变化，旧模型依旧预测 1，关系却失效了。先在 notebook 保持输入完全不变、只改变标签，观察旧预测误差；再读后面的高噪声与反转情景。

## 1. 让选择发生在未来测试之前

本章用扩展训练窗做三个滚动折。每折从训练数据拟合标准化与模型，用下一片段验证，再用下一片段测试。

| 折 | 训练片段 | 验证片段 | 未来测试片段 |
| --- | --- | --- | --- |
| 1 | 0～2 | 3 | 4 |
| 2 | 0～3 | 4 | 5 |
| 3 | 0～4 | 5 | 6 |

模型是第 19 章的人工特征线性回归。只在 100、400 次更新中选择，按三个初始化的平均验证 MSE 确定步数，然后评价该折测试。没有把多个种子预测平均成集成模型，结果是单模型指标的均值与范围。

<<< @/public/representation-learning/code/temporal-generalization.py#walk_forward

前一折测试片段在后一折成为过去，允许纳入训练或验证，符合顺序推进。三个折共享历史，分数不是三次独立抽样。看完滚动结果再改方案时，应另留新的未来段；本例所有候选和规则事先固定。

## 2. 重叠窗口怎样处理

一个样本覆盖 $[t-W+1,t+H]$。随机划分会把高度相似的历史和相互重叠的未来收益分到两侧。本部分按连续片段先切分，再独立生成窗口；段内仍保留滑动窗口，以方便演示。

有些部署协议允许测试窗口使用训练截止前的已知历史。此时应明确哪些历史可借用，并继续剔除跨入测试范围的训练标签。若标签使用未来平均、事件障碍或持有到触发时刻，清除边界需依据实际标签终点计算。

scikit-learn 的 `TimeSeriesSplit(gap=...)` 提供按样本数留间隔的接口；不规则事件、跨资产与可变标签期限还需要自己的时间和区间检查。本例的严格边界逻辑见[第 18 章](./market-data-and-targets.md)。

## 3. 先固定最后一折模型，再改变条件

最后一折只使用 0～4 训练、5 验证。确定模型、训练步数和标准化器后，再建立四组评价数据：

| 条件 | 与训练相比改变什么 | 希望观察什么 |
| --- | --- | --- |
| 资产 A，片段 6 | 新的未来片段 | 同机制的未来表现 |
| 未见资产 B，片段 6 | 新随机序列，价格与 tick ×10，数量 ×5 | 相对表示能否适应单位和规模变化 |
| 高噪声，片段 7 | 价格创新噪声 ×2.5 | 波动放大后的误差与方向 |
| 关系反转，片段 8 | 队列压力到下一价格的系数取反 | 原关系失效时是否还会自信出错 |

<<< @/public/representation-learning/code/temporal-generalization.py#stress

B 从未用于预训练、拟合或选择。它仍来自相同类型的合成生成器，只检验这种受控变化，不能当作股票到期货的真实跨资产证据。高噪声与反转是预先构造的情景，不是从真实未来行情中自动识别出的状态。

## 4. 先看每天，再看状态

<<< @/public/representation-learning/outputs/temporal-generalization.txt

![滚动验证选出的更新步数随片段变化；固定最终模型在高噪声下退步，在压力关系反转后方向准确率低于一半。](/representation-learning/figures/temporal-generalization-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/temporal-generalization-experiment.svg)

三个折分别选择 400、100、400 步，测试 MSE 均值约 3.256、2.730、3.742 bps²。平均分之外还要保留每个测试日的样本数、平价比例和方向分布，避免把一个活跃日当整个市场。

固定最终模型的平衡方向准确率：A 约 0.715、B 约 0.776、高噪声约 0.591、关系反转约 0.260。高噪声 MSE 约 13.056，反转约 9.526。反转结果说明模型仍在使用旧关系；这里未做在线检测或重新训练。

不同状态的收益波动幅度不同，MSE 也会随之变化。本章同时保存 MAE、相关系数、方向与类别计数，进一步评估可加入按历史波动归一化的误差和零收益基线。指标的口径要在验证阶段固定。

## 5. 预测分数怎样进入工程决策

先建立按日期、资产、交易时段和流动性分桶的报告。状态标签必须能解释来源：用决策前历史波动定义的状态可以在线使用，事后按未来波动分桶只适合分析，不能回填成模型输入。

模型输出和真实收益持续对齐后，再决定重训频率与回退规则。特征分布变化可以提示输入变了，但无法单独证明预测关系已经反转。监控需要同时记录输入契约、延迟、预测分布与标签到齐后的效果。

训练数据索引、标准化、候选选择记录和模型版本一起保存。本例保留各候选的验证 MSE，足以复核为何选择 100 或 400 步；尚未实现生产监控系统。

## 6. 方向正确与赚到钱之间还有什么

未来中间价上涨不代表扣除价差和费用后可盈利。策略验收还要固定信号阈值、下单延迟、买卖报价、成交模型、费用、头寸限制与撤单规则，再在独立未来数据上执行。

本部分完成的是表征与预测的研究流程。与其直接把方向分数换算成年化收益，更有价值的下一步是把你的真实数据接入第 18 章的契约，逐个复核窗口，再沿四章重新运行。真实数据可能信号更弱、状态更多，届时保留简单基线尤为关键。

## 实验补充：观察处理前后的数据

![原始数据与处理后的特征，来自脚本实际保存的同一批实验记录。](/representation-learning/figures/temporal-generalization-before-after.svg)

[打开前后对照原图](/representation-learning/figures/temporal-generalization-before-after.svg)

这些图补充观察固定输入处理面对情景变化时的数据分布：上图是最终训练统计标准化后的不平衡通道，下图是各自未来收益。不同情景不是同一路径的配对副本，曲线只展示各自前 160 个窗口；不应逐点归因。模型与归一化均固定，高噪声或关系反转仍可改变预测质量。

涉及 PCA 的坐标轴只在训练特征拟合，不同空间各自拟合，不能跨图直接比较距离。二维图只展示部分信息，效果仍由留出指标核验。绘图代码已放入完整脚本与可下载 notebook 的 `plotting` 区域。

## 本章结论

按过去训练、下一段验证、再下一段测试，可以复核每次选择。尺度变化、噪声放大和关系反转是不同难题，单一总体分数不能替代逐段分析。

::: warning 常见误区
滚动折共享历史，初始化范围不是市场置信区间。未来状态分桶只用于事后分析；合成跨资产结果和中间价预测不构成真实策略收益证据。
:::

## 检查理解

1. 为什么验证日可以在后一折成为历史？

   <details><summary>参考答案</summary>

   真实时间推进后它已可见。关键是每一折的训练和选择发生在本折测试之前，研究规则不能根据测试结果反复修改。

   </details>

2. 资产 B 分数更高能否说明已解决跨资产迁移？

   <details><summary>参考答案</summary>

   不能。B只是同类合成机制下的新序列及尺度变化，未包含真实资产之间的制度、流动性或行为差异。

   </details>

3. 特征分布没变，模型为何仍可能失效？

   <details><summary>参考答案</summary>

   输入与标签的关系可以改变。反转情景保持盘口生成形式，却改变其对未来价格的作用，需要标签到齐后的效果监控才能检验。

   </details>

## 参考资料

- [scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)：顺序切分、扩展训练集与样本 gap。
- Zhang et al., [DeepLOB](https://arxiv.org/abs/1808.03668)：订单簿预测任务及跨品种实验背景；本例仍为合成检查。
- Cont et al., [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402)：将盘口机制假设与实际市场验证相连接。

继续阅读：[第 22 章：视觉表征 →](./visual-representations.md)。
