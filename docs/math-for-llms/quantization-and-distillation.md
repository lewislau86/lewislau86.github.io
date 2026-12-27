---
title: "15.11 · 量化与蒸馏"
description: "手算对称量化的舍入与截断误差，对照分组尺度和蒸馏目标，设计压缩后的质量检查。"
pageClass: math-book
outline: 2
---

# 15.11 · 量化与蒸馏

[全书目录](./index.md) · [上一节](./expert-routing.md) · [术语表](./glossary.md) · [下一节](./retrieval-and-rag.md)

::: tip 本章学习目标
手算对称量化的舍入与截断误差，对照分组尺度和蒸馏目标，设计压缩后的质量检查。

**前置：** [10.1 浮点运算](./floating-point-arithmetic.md) · [9.2 KL 散度](./kl-divergence.md)。

**实践方式：** [quantization-and-distillation.ipynb](/math-for-llms/notebooks/quantization-and-distillation)（打开实验室可逐格运行） · <a href="/math-for-llms/code/quantization-and-distillation.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

一个权重组里有五个值，分别是 −0.6、−0.3、0.3、0.6 和 7。你有一把只有十五个刻度的对称尺子。若正好把 7 放在最外面，距离零最近的两个非零刻度在哪里？

## 1. 先约定整数能取哪些值

用四位存储，选取 $-7$ 到 7 的十五个整数，留一个码不用。给定正截断值 $a$，尺度 $s=a/7$。对实数权重 $w$，编码与重建分别为

$$
q=\operatorname{clip}(\operatorname{round}(w/s),-7,7),\qquad
\widehat w=sq.
$$

$a=7$ 时步长为一。两个 0.3 的绝对值都小于半步，因此都变为零。两个 0.6 则分别重建为 −1 和 1。离群值没有误差，整个组的平方误差均值为 $(2\times0.4^2+2\times0.3^2)/5=0.1$。

## 2. 把尺子缩短

把 $a$ 改成 0.7，步长变为 0.1。四个小值几乎都能精确表示，7 却只能重建成 0.7。仅这一项的平方误差就有 39.69。落在量程内的最近舍入误差至多半个步长，量程外的饱和误差没有这条保证。

[![两条轴都放大原点附近，以便看清小权重的舍入。下轴步长更细，但右侧的离群值 7 已被截断到 0.7。](/math-for-llms/figures/quantization-and-distillation.svg)](/math-for-llms/figures/quantization-and-distillation.svg)

两条轴都放大原点附近，以便看清小权重的舍入。下轴步长更细，但右侧的离群值 7 已被截断到 0.7。

## 动手实验 · 同一组权重使用不同截断范围 {#lab}

每行只换量程。第三列仅统计前四个小权重，第四列包含离群值。观察哪个量程对这两项指标的影响方向相反。

<MathSteps lesson="quantization-and-distillation" title="同一组权重使用不同截断范围">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/quantization-and-distillation.md)。</MathSteps>

<<< @/public/math-for-llms/code/quantization-and-distillation.py#model

下面是脚本的实际输出，前四列依次为截断值、量化步长、小值均方误差、总均方误差。

```text
0.7  0.10  0.0000  7.9380
2.1  0.30  0.0000  4.8020
4.2  0.60  0.0450  1.6040
7.0  1.00  0.1250  0.1000
重建结果 [-1.0, 0.0, 0.0, 1.0, 7.0]
```

## 3. 为什么权重误差小，输出仍可能差

给线性层同一个输入 $x$，输出差为 $(\widehat W-W)x$。若经常出现的输入恰好放大某一列，那一列的小误差也可能支配最终输出。对上面的五个权重，若输入只在第五维非零，保留 7 很重要。若第五维一直为零，截断它反而可以换来更细的小值刻度。

分通道或分组量化可以把离群值隔开，但每组要保存额外信息。若每 32 个权重共用一个 16 位尺度，不计零点、对齐与容器开销，平均每权重为 $4+16/32=4.5$ 位。实际文件大小还包括未压缩的层。

## 4. 在什么时候引入误差

训练后量化（PTQ）在已有模型上选尺度和表示方式。若依赖激活分布校准，要覆盖真实输入中的语言、长度和异常值。量化感知训练（QAT）在前向模拟舍入和截断，反向常用近似梯度。QLoRA 则在冻结的量化底座上学习低秩增量，参数公式见 [15.7](./fine-tuning.md)。

## 5. 用教师的分布训练学生

蒸馏改变的是训练监督。令教师和学生的输出分数为 $z_T,z_S$，温度为 $\tau$，分别得到 $p_T^\tau$ 和 $p_S^\tau$。一种组合损失是

$$
L=(1-\lambda)\operatorname{CE}(y,p_S^1)
+\lambda\tau^2D_{\rm KL}(p_T^\tau\Vert p_S^\tau).
$$

教师在正确答案以外分配的概率也提供信息。较高温度可以展现次优候选的相对差别，平方因子用来补偿高温下常见的梯度缩小。逐词元对齐需要兼容的词表和位置。若分词方式不同，可改用教师生成的完整回答训练学生，并另查错误继承和数据覆盖。

## 6. 上线前按层次复核

先用相同输入比较权重重建和线性层输出，再比较同一批有效词元上的负对数似然、关键任务正确率和少数类别错误。最后用目标设备、固定批量和上下文长度实测峰值显存与延迟。存储位宽下降不能保证现有内核更快。

::: warning 常见误区
实验使用均匀对称刻度和 Python 的就近舍入。半步附近还要考虑浮点表示。这里未复现具体模型文件的码本或训练蒸馏模型。
:::

## 本章结论

截断与舍入相互制约，选择尺度要结合输入分布。蒸馏可以训练另一套参数去模仿教师，是否值得采用要看任务指标。

## 检查理解

<details><summary>1 · 为什么对称区间只用了十五个码？</summary>

要包含零并让两侧非零码一样多，本例各留七个。

</details>

<details><summary>2 · 若每组扩大到 64 个权重，尺度摊销是多少？</summary>

每权重多 16/64，即 0.25 位，总计 4.25 位，仍未计其他元数据。

</details>

<details><summary>3 · 教师和学生概率完全相同时，蒸馏项为多少？</summary>

两个分布相同，KL 散度为零。真实标签的交叉熵仍可能非零。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/11-Quantization-and-Distillation/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/11-Quantization-and-Distillation/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/11-Quantization-and-Distillation/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/quantization-and-distillation.md) · [打开静态图](/math-for-llms/figures/quantization-and-distillation.svg)。

[下一节 · 15.12 检索与 RAG →](./retrieval-and-rag.md)
