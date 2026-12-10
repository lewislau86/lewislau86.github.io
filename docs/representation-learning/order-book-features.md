---
title: "第 19 章：盘口、订单流与人工表征"
description: "解释相对报价、队列不平衡和深度占比改变了什么学习难度。"
pageClass: representation-learning-course
prev:
  text: 第 18 章 · 从 L1／L2 数据到预测任务
  link: /representation-learning/market-data-and-targets
next:
  text: 第 20 章 · 序列编码与自监督预训练
  link: /representation-learning/sequence-representations
---

# 第 19 章：盘口、订单流与人工表征

<a href="/representation-learning/notebooks/order-book-features.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/order-book-features.md)

[全书目录](./index.md#book-contents) · [上一章](./market-data-and-targets.md) · [实验 notebook](./notebooks/order-book-features.md)

::: tip 本章学习目标
- 解释相对报价、队列不平衡和深度占比改变了什么学习难度。
- 手算并核对快照最优档 OFI，区分快照变化与逐笔事件。
- 固定标签、切分和线性预测器，比较原始、人工和组合表征。

**前置：** [上一章](./market-data-and-targets.md)的输入、标签与实验口径。

**实践方式：** [已执行 notebook](./notebooks/order-book-features.md)与[行情实验环境](./setup.md#market-labs)。使用本地合成三档快照，CPU 即可，不下载行情或预训练权重。
:::

上一章建立了相同的窗口和标签。现在把 100 元的报价、几百手的队列直接输入模型，和先计算相对价格、买卖不平衡相比，哪个更容易学？本章不更换预测器，只改变交给它的坐标。

<RepresentationLearningMap active="order-book-features" />

::: info 实验与代码范围
正文片段来自<a href="/representation-learning/code/order-book-features.py" download>完整独立脚本</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/representation-learning/code/order-book-features.py)），关键数据边界、形状与训练步骤已加注释。notebook 由脚本生成并实际执行。第 18 章是确定性机制检查，第 19～21 章的训练比较报告三个初始化；全部为合成行情，没有接入你的真实 L1／L2，也没有计算交易盈亏。
:::

## 入门例子：把同一张盘口换成 12 个数

继续用买价 $(100,99.99,99.98)$、卖价 $(100.02,100.03,100.04)$、tick=0.01，买量 $(30,20,10)$、卖量 $(10,20,10)$。中间价为 100.01，相对买价为 $(−1,−2,−3)$ tick，相对卖价为 $(1,2,3)$ tick。

各档不平衡依次为 $((30-10)/40,(20-20)/40,(10-10)/20)=(0.5,0,0)$。正数表示该档买量较多。双侧深度为 $(40,40,20)$，除以总深度 100 后为 $(0.4,0.4,0.2)$，再分别取对数。六个相对价格、三个不平衡、三个对数占比组成 12 维快照。

最优档 microprice 为 $(100.02\times30+100\times10)/40=100.015$，比中间价更靠近卖价，表达当前较大的买队列；它只是候选特征，尚未加入本章训练。

若最优价格保持不变，买量由 30 变 33、卖量由 10 变 8，OFI 四项分别是 $+33-30-8+10=5$，可理解为买侧净增 3，加上卖侧净减 2。先在 notebook 核对，再只增加卖量，观察符号。快照变化不能确定队列减少究竟来自成交还是撤单；本章 OFI 只作机制核对。

## 1. 为什么原始盘口会增加学习负担

买一 100、卖一 100.02，与买一 1000、卖一 1000.2，可以拥有相同的相对结构。把价格与数量的绝对值直接交给线性模型，它需要同时适应价格水平、队列总规模和任务信号。

本例固定过去 12 条、未来 4 条的任务。原始快照有 12 维，展平窗口后为 144 维。人工快照也保持 12 维；组合快照为 24 维，展平后为 288 维。三组模型都是一个线性层，参数分别为 145、145、289，包含偏置。

## 2. 给价格和数量换一组坐标

对每档 $\ell$，相对报价和数量不平衡写为

$$
\widetilde b_t^{(\ell)}=\frac{b_t^{(\ell)}-m_t}{\delta},\quad
\widetilde a_t^{(\ell)}=\frac{a_t^{(\ell)}-m_t}{\delta},\quad
I_t^{(\ell)}=\frac{q_{b,t}^{(\ell)}-q_{a,t}^{(\ell)}}{q_{b,t}^{(\ell)}+q_{a,t}^{(\ell)}}.
$$

$\delta$ 是该资产 tick。再把每档双侧总深度除以当前三档总深度，取对数，得到 3 个深度结构特征。最终是相对买卖报价 6 维、不平衡 3 维、对数深度占比 3 维。

<<< @/public/representation-learning/code/order-book-features.py#features

这些变换写入了先验：相对距离和买卖结构比绝对价格、总队列规模更重要。它们也主动舍弃绝对深度；如果绝对流动性与交易冲击相关，应把该量另行保留并做消融。

常见的 L1 量还有加权报价

$$
p_t^{\mathrm{micro}}=\frac{a_t^{(1)}q_{b,t}^{(1)}+b_t^{(1)}q_{a,t}^{(1)}}{q_{b,t}^{(1)}+q_{a,t}^{(1)}}.
$$

它把更大买侧队列对应到更靠近卖价的位置。本章未把这个量加入训练；公式提供后续特征候选，是否有额外预测价值要单独验证。

## 3. 订单流需要前后状态

同样的买一队列，可能来自新增买单、成交减少，或价格档位切换。Cont 等人的最优档 OFI 通过前后价格比较区分数量贡献。记买一价格数量为 $b_t,q_{b,t}$，卖一为 $a_t,q_{a,t}$，相邻状态贡献为

$$
e_t=\mathbf1[b_t\geq b_{t-1}]q_{b,t}
-\mathbf1[b_t\leq b_{t-1}]q_{b,t-1}
-\mathbf1[a_t\leq a_{t-1}]q_{a,t}
+\mathbf1[a_t\geq a_{t-1}]q_{a,t-1}.
$$

价格相同，取队列数量变化；买价上移取新买量，卖价上移则取旧卖量。脚本的三条状态得到 `[0,3,20]`，其中首条因没有前态记零。

<<< @/public/representation-learning/code/order-book-features.py#ofi_check

论文使用订单簿事件研究价格变化。我们这里检查的是**相邻采样快照的 OFI 形式**，采样之间多个事件可能抵消，不能恢复逐笔成交量或委托原因。本章训练对照只用上述 12 维快照特征，OFI 是独立机制检查，避免把“使用了订单流”当成实际结果。

同一段代码还把价格与 tick 同时乘 10、数量乘 5，检查人工表示近似不变；float32 价差运算存在约 $6.1\times10^{-4}$ 的最大坐标误差。

## 4. 固定预测器，再改变表示

使用模拟片段 0～3 训练、4～5 验证、6～7 测试，分别有 1476、738、738 个窗口。各日单独切窗，训练统计量只来自训练窗口。

<<< @/public/representation-learning/code/order-book-features.py#training

每组用 Adam、学习率 0.003、400 次更新、batch 64。三个初始化共用同一份批次计划。模型预测经训练标签标准差缩放的收益，评价时恢复到 bps。验证结果保存，但本章超参数事先固定，没有按测试或验证挑一组更好配方。

<<< @/public/representation-learning/code/order-book-features.py#experiment

这是“表示＋训练标准化＋同类预测器”的对照。组合组参数更多，不能只把它的结果归因为信息互补。重叠窗口也使相邻标签相关，738 个窗口不等于 738 次独立市场试验。

## 5. 回归误差和方向分别读

<<< @/public/representation-learning/outputs/order-book-features.txt

![人工表征在本组合成未来时段降低了线性预测的均方误差；组合输入的方向略高，但收益误差没有继续降低。](/representation-learning/figures/order-book-features-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/order-book-features-experiment.svg)

原始输入 MSE 均值约 3.794 bps²，人工表征约 3.404，组合约 3.472。人工表征的平衡方向准确率约 0.715，组合约 0.719；微小差异只描述这次三种子范围，不下通用优劣结论。

零收益预测的 MSE 约 4.623。测试 738 个窗口包含 278 上涨、322 下跌、138 平价。方向准确率只在非平价样本计分；平衡方向准确率为上涨识别率与下跌识别率的平均，预测恰为零时两类均不算识别成功。

这里的改善符合模拟器设计：共同深度噪声较大，数量比率可以消除这一尺度。真实数据若绝对深度、订单类型或成交行为更重要，当前表示可能丢失有用信息。

## 6. 怎样形成可用的特征版本

把字段映射、tick、层数、归一化、缺档掩码和窗口长度写入特征版本。多资产时先确认价格单位与数量单位，盘口不足三档时显式处理，不把缺档当真实零价格。

增加特征时逐项做消融：先加 OFI，再加成交方向和交易强度，分别保存同一切分下的验证结果。目标是知道哪类结构有贡献，再决定交给线性模型、树模型还是序列编码器。

## 实验补充：观察处理前后的数据

![原始数据与处理后的特征，来自脚本实际保存的同一批实验记录。](/representation-learning/figures/order-book-features-before-after.svg)

[打开前后对照原图](/representation-learning/figures/order-book-features-before-after.svg)

同一批 160 条快照与其精确缩放副本，依次展示绝对价格、相对中间价的 tick 坐标、最优档两侧数量和不平衡比率。价格乘十、tick 乘十、数量乘五后，相对价与比率近似重合；这是输入变换机制的证据，未使用未来收益。图中数量不是归一化前后的预测结果。

涉及 PCA 的坐标轴只在训练特征拟合，不同空间各自拟合，不能跨图直接比较距离。二维图只展示部分信息，效果仍由留出指标核验。绘图代码已放入完整脚本与可下载 notebook 的 `plotting` 区域。

## 本章结论

人工表示把相对距离和队列结构写成容易读取的坐标。在受控合成任务中，它改善了线性预测，但组合输入和更多参数没有在所有指标上继续改善。

::: warning 常见误区
快照不平衡是状态，OFI 是前后变化，两者都不自动代表成交方向。比例特征会舍弃绝对规模；组合模型参数更多，较高方向分数也不自动对应较低收益误差。
:::

## 检查理解

1. 人工坐标为什么可能帮助线性模型？

   <details><summary>参考答案</summary>

   数量比率是原始数量的非线性函数，预先计算它让线性头能够直接读取不平衡，而不必从绝对值学习除法。

   </details>

2. 本章是否验证了 OFI 增加预测能力？

   <details><summary>参考答案</summary>

   没有。OFI 只做手算和代码一致性检查，训练比较使用12维快照表示。加入 OFI 需要单独消融。

   </details>

3. 整体数量乘5后，丢失了什么？

   <details><summary>参考答案</summary>

   不平衡与深度占比不变，所以模型无法仅凭这些量识别绝对流动性放大；需要绝对深度时必须另加字段。

   </details>

## 参考资料

- Cont, Kukanov & Stoikov, [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402)：最优档 OFI 与价格变化；区分事件研究和采样快照。
- [Nasdaq TotalView-ITCH 5.0 规范](https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/NQTVITCHSpecification.pdf)：订单消息和字段单位，生产适配时需核对。
- Zhang et al., [DeepLOB](https://arxiv.org/abs/1808.03668)：以深层网络处理订单簿空间与时间结构的参考。

继续阅读：[第 20 章：序列编码与自监督预训练 →](./sequence-representations.md)。
