---
title: "15.5 · 语言模型的概率基础"
description: "把 logits 转为条件概率，推导交叉熵和困惑度，分清序列评分、校准与采样。"
pageClass: math-book
outline: 2
---

# 15.5 · 语言模型的概率基础

[全书目录](./index.md) · [上一节](./positional-encoding.md) · [术语表](./glossary.md) · [下一节](./training-at-scale.md)

::: tip 本章学习目标
把 logits 转为条件概率，推导交叉熵和困惑度，分清序列评分、校准与采样。

**前置：** [9.4 交叉熵](./cross-entropy.md) · [14.7 生成模型](./generative-models.md)。

**实践方式：** [language-model-probability.ipynb](/math-for-llms/notebooks/language-model-probability)（打开实验室可逐格运行） · <a href="/math-for-llms/code/language-model-probability.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

模型给四个正确词元的概率依次为 1/2、1/4、1/2、1/8。有人把四个概率相加除以四，另一个人直接相乘。要比较两段长度不同的文本，究竟该取哪个数？

## 1. 每一步都以正确前缀为条件

训练时，位置 $t$ 的分数用来预测下一个词元。给定起始条件 $c$，整段目标的概率由链式法则给出：

$$
p(x_{1:T}\mid c)=\prod_{t=1}^T p(x_t\mid c,x_{<t}).
$$

这里不需要假设词元独立。上例的乘积是 $1/128$，若还要求在第四个词元后结束，就要再乘结束标记的条件概率。输入提示可以参与注意力，但在只评价回答的任务里，其标签不参与计分。

## 2. 为什么先减去最大的分数

语言模型输出实数分数 $z_i$。对目标编号 $y$，令 $m=\max_i z_i$，则一步损失为

$$
-\log p_y=m-z_y+\log\sum_i e^{z_i-m}.
$$

若两个分数是 1000 和 999，直接算指数可能溢出。减去 1000 后只剩 1 和 $e^{-1}$，第一个候选概率约为 0.731。所有分数同时平移不改变相对概率。在训练中可以直接计算对数概率，避免先把极小概率舍入为零。

## 3. 从总账算到每一步

用二为底，四步各花 1、2、1、3 bit。平均每步 1.75 bit，困惑度为

$$
\mathrm{PPL}=2^{7/4}=\left(\prod_t p_t\right)^{-1/T}\approx3.364.
$$

它等于正确词元概率几何平均数的倒数。若所有位置都在四项里等概率猜，困惑度恰为 4。这里的 3.364 是等效分支数，不要求词表中真的只有三四个词元。

[![条段长度表示目标词元的负对数概率。先相加得到 7 bit，再除以四得到 1.75 bit，最后用 2 的幂换成困惑度。](/math-for-llms/figures/language-model-probability.svg)](/math-for-llms/figures/language-model-probability.svg)

条段长度表示目标词元的负对数概率。先相加得到 7 bit，再除以四得到 1.75 bit，最后用 2 的幂换成困惑度。

## 动手实验 · 把目标概率换算成每词元成本 {#lab}

先看最后一个概率 1/8 会额外增加多少比特。把它换成 1/2，重新执行，比较末行与整段联合概率。

<MathSteps lesson="language-model-probability" title="把目标概率换算成每词元成本">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/language-model-probability.md)。</MathSteps>

<<< @/public/math-for-llms/code/language-model-probability.py#model

下面是脚本的实际输出，前四列依次为步数、目标概率、累计比特、困惑度。

```text
1  0.5  1.00  2.000
2  0.25  3.00  2.828
3  0.5  4.00  2.520
4  0.125  7.00  3.364
联合概率 0.0078125
```

## 4. 两个批次如何合并

第一个批次若只有一个有效标签，花 1 bit，第二个批次有三个，合计 6 bit。平均两个批次的平均值会得到 1.5，正确做法是总比特数除以总有效标签数，得到 1.75。填充和被屏蔽标签既不计损失也不进分母。跨分词器比较时，应在相同原文和边界约定下除以原始字节数。

在真实分布 $p$ 下使用模型 $q$ 的期望编码长度为 $H(p)+D_{\mathrm{KL}}(p\Vert q)$。短样本的经验平均只是一份估计。若要看校准，可以将最高置信度落在 0.8 附近的位置分组，检查真正命中的比例是否也接近 0.8。

## 5. 模型概率与采样概率要分开记

温度采样把分数除以正数 $\tau$ 再归一化。原先概率比为 4 的两个候选，温度为 2 时比值变为 2。Top-k 保留固定数量，核采样保留达到指定累计概率的最短降序前缀。语法约束也会删除候选并重新归一化。

例如某步只允许概率为 0.3 和 0.2 的两项，采样器给第一项的概率变成 0.6。若要复核原始模型似然，仍应记录 0.3。比较不同解码策略时分别报告生成质量和原模型打分，才能判断变化来自哪一步。

::: warning 常见误区
整段概率随长度增加通常会变小。只有对数底、计分范围、分词和有效长度都明确，困惑度才有可比性。
:::

## 本章结论

联合概率回答整段出现的可能性，平均负对数概率衡量每个有效目标的代价。先汇总损失和有效计数，再算指数。

## 检查理解

<details><summary>1 · 四步的概率顺序换了，总困惑度会变吗？</summary>

给定四个数不变，乘积不变。真实文本换序往往改变条件概率，不能直接套用。

</details>

<details><summary>2 · 若去掉最后一步，平均成本是多少？</summary>

前三步共 4 bit，平均每步 4/3 bit。

</details>

<details><summary>3 · 所有目标都被屏蔽时怎么办？</summary>

没有有效分母，应跳过该批的指标计算并检查数据，不能记作零损失。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/05-Language-Model-Probability/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/05-Language-Model-Probability/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/05-Language-Model-Probability/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/language-model-probability.md) · [打开静态图](/math-for-llms/figures/language-model-probability.svg)。

[下一节 · 15.6 大规模训练 →](./training-at-scale.md)
