---
title: "第 20 章：序列编码与自监督预训练"
description: "把序列编码器的输入、状态和预测头逐项对齐。"
pageClass: representation-learning-course
prev:
  text: 第 19 章 · 盘口、订单流与人工表征
  link: /representation-learning/order-book-features
next:
  text: 第 21 章 · 跨日期、跨资产与市场状态
  link: /representation-learning/temporal-generalization
---

# 第 20 章：序列编码与自监督预训练

<a href="/representation-learning/notebooks/sequence-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/sequence-representations.md)

[全书目录](./index.md#book-contents) · [上一章](./order-book-features.md) · [实验 notebook](./notebooks/sequence-representations.md)

::: tip 本章学习目标
- 把序列编码器的输入、状态和预测头逐项对齐。
- 只在允许的训练日预训练，再比较冻结与微调。
- 分开核算无标签更新、有标签更新及留出预测效果。

**前置：** [上一章](./order-book-features.md)的输入、标签与实验口径，以及[第 8 章](./predictive-learning.md)的预测目标与梯度边界。

**实践方式：** [已执行 notebook](./notebooks/sequence-representations.md)与[行情实验环境](./setup.md#market-labs)。使用本地合成三档快照，CPU 即可，不下载行情或预训练权重。
:::

人工特征已经告诉模型哪些尺度可以相对化。下一步尝试让编码器从大量无收益标签的窗口里学习短期状态，再把少量未来收益标签接上去。关键是分清：预训练看过哪些时间、更新了多少次、最后究竟交付哪个向量。

<RepresentationLearningMap active="sequence-representations" />

::: info 实验与代码范围
正文片段来自<a href="/representation-learning/code/sequence-representations.py" download>完整独立脚本</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/representation-learning/code/sequence-representations.py)），关键数据边界、形状与训练步骤已加注释。notebook 由脚本生成并实际执行。第 18 章是确定性机制检查，第 19～21 章的训练比较报告三个初始化；全部为合成行情，没有接入你的真实 L1／L2，也没有计算交易盈亏。
:::

## 入门例子：状态怎样随历史更新

把递推先简化为 $h_t=0.5h_{t-1}+x_t$，从 0 开始读取 1、2、3，状态依次为 1、2.5、4.25。最后一个状态同时保留当前值与衰减后的历史。GRU 让保留与更新的权重随数据学习，门公式可第二遍再读。

预训练路径是：历史窗口 → 编码器 → 下一特征预测头 → 下一快照误差。接收益任务时，换成：历史窗口 → 同一编码器 → 收益头 → 收益误差。前者的目标来自下一条观测，后者的目标来自未来收益，二者都必须在允许的训练时间内。

五分支表可以先按两个问题读：编码器是否先学过下一特征，收益训练时它是否还更新。`random_frozen / pre_frozen` 只更新头，`scratch / pre_finetune` 更新编码器与头；步数对照再帮助区分额外训练的影响。

先在 notebook 把简化递推的保留系数从 0.5 改为 0，最后状态就只剩 3；解释这会丢掉什么历史。实际 GRU 的形状接在下一节，预训练目标的来源可回读[第 8 章](./predictive-learning.md)。

## 1. 一个窗口变成一个状态向量

窗口 $X_t\in\mathbb R^{12\times12}$ 包含过去 12 个快照，每个快照是上一章的 12 维人工表示。编码器产生 $z_t=f_\theta(X_t)$，预测头再把 $z_t$ 映射到未来收益。

| 编码方式 | 如何聚合时间 | 需要核对的接口 |
| --- | --- | --- |
| 时序卷积 | 共享局部滤波器，逐层扩大感受野 | padding 是否让训练位置看到未来 |
| GRU／LSTM | 递推更新状态，读最后状态或汇总状态 | hidden 的层、方向和批次维度 |
| 注意力 | 在窗口内按内容加权 | 可见范围、位置编码、mask 与池化 |

固定窗口里所有输入都早于当前决策，双向处理这个已知历史窗口可以成立。若一个前向过程同时训练多个预测时点，就必须为每个时点限制可见信息；不能把整个交易日送进去后再声称每个位置都只见过去。

本章实际实现单层 GRU，隐维 12。卷积与注意力在这里说明接口差异，没有混入多架构排名。

<<< @/public/representation-learning/code/sequence-representations.py#encoder

`batch_first=True` 让输入为 `[B,T,C]`。GRU 的最终状态仍为 `[层数,B,隐维]`，取 `final[-1]` 后得到 `[B,12]`。编码器与收益头共 949 个参数；冻结时只训练 13 个头参数。

## 2. 自监督目标向量也有时间边界

本章的预训练目标为下一条快照的人工特征：

$$
z_t=f_\theta(X_t),\qquad
\mathcal L_{\mathrm{pre}}=\|g_\phi(z_t)-\widetilde x_{t+1}\|_2^2.
$$

$\widetilde x$ 使用训练统计量标准化，预测器 $g_\phi$ 只在预训练阶段使用。无标签指不使用人工收益标注，下一快照仍然是未来观测，必须完整落在允许的训练片段内。

同类设计还包括重构窗口中遮住的历史位置，或为两个历史视图构造对比目标。行情增强尤其要谨慎：打乱时间会改变因果顺序，随意翻转买卖方向会改变收益语义，相邻窗口也未必是合适的负例。

TS2Vec 使用多尺度上下文对比来学习通用时间序列表示。本例采用更小的下一特征预测目标，只借此实践“先学状态、再接任务”的流程，没有复现 TS2Vec 或 DeepLOB。

## 3. 少量收益标签从哪里来

沿用上一章训练、验证、测试日，共 1476／738／738 个窗口。预训练使用全部训练窗口；监督阶段只取训练窗口中每隔 8 个的一个，共 185 个收益标签。窗口之间仍有关联，“185 条”描述标签数量，不表示独立样本数。

<<< @/public/representation-learning/code/sequence-representations.py#pretraining

标准化器使用训练窗口，未来特征来自训练日 $t+1$。训练截止已限制到 $t+4$，所以这些 $t+1$ 目标也在训练日内。验证日和测试日从未进入预训练。代码中 `mean`、`scale` 应与编码器一起保存，部署时复用。

## 4. 用五个分支拆开预训练的作用

| 分支 | 无标签更新 | 有标签更新 | 编码器状态 |
| --- | --- | --- | --- |
| random_frozen | 0 | 150 | 随机初始化后冻结，仅拟合头 |
| scratch150 | 0 | 150 | 从头联合训练 |
| scratch300 | 0 | 300 | 增加监督更新，对照总步数 |
| pre_frozen | 150 | 150 | 预训练后冻结，仅拟合头 |
| pre_finetune | 150 | 150 | 预训练后联合微调 |

每个种子从同一 GRU 和收益头起点复制分支。预训练不更新收益头；监督阶段共用固定批次计划，前 150 步样本相同。优化器都从各阶段重新建立。

<<< @/public/representation-learning/code/sequence-representations.py#experiment

`scratch150` 与预训练分支的有标签更新数相同，后者多出预训练；`scratch300` 与预训练分支总更新数相同，但每步计算、目标维度和可训练参数不同。这两种口径都不是严格相等的 FLOPs 或墙钟预算。本例不报告计算效率排名。

## 5. 预训练改善不代表微调必胜

<<< @/public/representation-learning/outputs/sequence-representations.txt

![预训练冻结分支在合成未来日取得较低收益误差；更多监督训练和联合微调在这组配置下都没有超过它。](/representation-learning/figures/sequence-representations-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/sequence-representations-experiment.svg)

MSE 均值从随机冻结的约 3.689、从头 150 步的约 3.647，变为预训练冻结的约 3.407、微调的约 3.478。把监督更新增到 300 步反而升到约 4.456；在这个稀疏且相关的标签集合上，更多拟合并未转化为更好的留出预测。

图中三种子范围反映初始化差异，数据种子、资产和测试日保持固定。它不能估计真实市场的置信区间。验证指标已记录，但实验使用预先固定的最终检查点，没有回看测试挑训练轮数。

还可以和第 19 章的人工表征线性模型做背景比较，其 MSE 约 3.404。两章标签量不同，不能据此进行公平架构排名；现有结果至少没有支持“加入 GRU 必然超过简单基线”。

## 6. 从演示走向大规模序列库

先明确编码器交付的是每事件向量还是每窗口向量，固定特征版本与窗口支持。扩大无标签池时保留日期、资产和接收时间边界，留出资产若参与了预训练，就要把实验标为目标域无标签可见。

下一步可以依次检查更长窗口、掩码重构、对比目标，以及卷积与注意力。每次增加一个因素，并用验证范围选择，再打开下一段未来测试。昂贵预训练也应与更长监督训练和简单人工特征基线对照。

## 实验补充：观察处理前后的数据

![原始数据与处理后的特征，来自脚本实际保存的同一批实验记录。](/representation-learning/figures/sequence-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/sequence-representations-before-after.svg)

第一排把同一个 12×12 标准化历史窗口与其 12 维 GRU 状态并列；两张热图的单位和通道含义不同，色深不能跨图对比。第二排将相同测试窗口分别投影到历史 PCA 和预训练冻结状态 PCA，颜色只区分未来收益大于零与否，平价归入非正；色彩仅供离线诊断，不是模型输入。模型固定为种子 11 的 pre_frozen。

涉及 PCA 的坐标轴只在训练特征拟合，不同空间各自拟合，不能跨图直接比较距离。二维图只展示部分信息，效果仍由留出指标核验。绘图代码已放入完整脚本与可下载 notebook 的 `plotting` 区域。

## 本章结论

序列编码器学习的是特定目标要求保留的状态。预训练冻结在本例改善了少标签读出，微调和更长监督训练却未继续改善；预算与简单基线都要保留。

::: warning 常见误区
无标签预训练也会发生时间泄漏。相同更新次数并不等于相同计算量；随机冻结编码器也是有意义的对照。合成生成器的规律不代表真实市场。
:::

## 检查理解

1. 为什么预训练要排除测试日，即使不用收益标签？

   <details><summary>参考答案</summary>

   测试日特征仍包含未来分布信息。若研究目标是严格未来泛化，预训练也应截止在过去；允许目标域无标签可见时须另行标注。

   </details>

2. 冻结编码器和微调在交付上有何区别？

   <details><summary>参考答案</summary>

   冻结时仅拟合新预测头，表示保持固定；微调会改变编码器与输出空间，需要一起保存更新后的参数和标准化版本。

   </details>

3. scratch300 退步后能否回头挑测试最好的步数？

   <details><summary>参考答案</summary>

   不能用测试选参。可在预先规定的验证范围选择训练长度，再使用未打开的未来数据进行最终评价。

   </details>

## 参考资料

- Yue et al., [TS2Vec](https://arxiv.org/abs/2106.10466) 与[作者代码](https://github.com/zhihanyue/ts2vec)：多尺度时间序列对比表示。
- [PyTorch GRU](https://docs.pytorch.org/docs/2.11/generated/torch.nn.GRU.html)：batch_first 与 h_n 的形状约定。
- Zhang et al., [DeepLOB](https://arxiv.org/abs/1808.03668)：订单簿时空建模的进一步阅读。

继续阅读：[第 21 章：跨日期、跨资产与市场状态 →](./temporal-generalization.md)。
