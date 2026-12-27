---
title: "15.7 · 微调原理"
description: "写出只监督回答的损失，计算 LoRA 参数量与梯度，验证合并权重前后的线性输出。"
pageClass: math-book
outline: 2
---

# 15.7 · 微调原理

[全书目录](./index.md) · [上一节](./training-at-scale.md) · [术语表](./glossary.md) · [下一节](./scaling-laws.md)

::: tip 本章学习目标
写出只监督回答的损失，计算 LoRA 参数量与梯度，验证合并权重前后的线性输出。

**前置：** [3.2 奇异值分解](./svd.md) · [15.6 大规模训练](./training-at-scale.md)。

**实践方式：** [fine-tuning.ipynb](/math-for-llms/notebooks/fine-tuning)（打开实验室可逐格运行） · <a href="/math-for-llms/code/fine-tuning.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

有一个线性层把 512 维输入映射到 768 维。现在要为客服、检索和代码三个任务各存一份改动。每个任务都需要再保存 393216 个权重吗？

## 1. 先决定监督哪些位置

监督微调（SFT）把指令、上下文和回答串成一条序列。令 $m_t$ 指示第 $t$ 个目标是否计入损失，则

$$
L=-\frac{\sum_t m_t\log p_\theta(x_t\mid x_{<t})}{\sum_t m_t}.
$$

若只学习回答，提示部分的 $m_t$ 为零，回答位置仍能读取提示。训练前打印一次移位后的输入、目标和掩码，检查首个答案词元以及结束标记。若截断刚好删掉全部答案，应在进入批次前过滤，避免分母为零。

## 2. 用低秩增量表示改动

用列向量表示输入。原权重 $W\in\mathbb R^{d_o\times d_i}$ 冻结，另学两个矩阵 $A\in\mathbb R^{r\times d_i}$ 和 $B\in\mathbb R^{d_o\times r}$。采用常见缩放 $s=\alpha/r$，前向为

$$
y=Wx+sB(Ax),\qquad \Delta W=sBA.
$$

$Ax$ 只有 $r$ 个数，$B$ 再把它送回输出空间。增量秩至多为 $r$。原矩阵的秩没有这个限制。取 $r=8$，两张表合计 $8(512+768)=10240$ 个参数，约为原权重的 2.60%。

[![先看冻结的 W 路径，再看 512 → 8 → 768 的增量路径。两路输出相加；B 零初始化时，第一步 A 的梯度为零，B 的梯度可能非零。](/math-for-llms/figures/fine-tuning.svg)](/math-for-llms/figures/fine-tuning.svg)

先看冻结的 W 路径，再看 512 → 8 → 768 的增量路径。两路输出相加；B 零初始化时，第一步 A 的梯度为零，B 的梯度可能非零。

<MathLens lesson="fine-tuning" figure="fine-tuning" />

## 动手实验 · 固定输入，逐步增加适配器秩 {#lab}

按秩从 1 到 32 查看存储变化。脚本末尾用一个二维例子验证低秩分支与显式合并得到同一个增量。

<MathSteps lesson="fine-tuning" title="固定输入，逐步增加适配器秩">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/fine-tuning.md)。</MathSteps>

<<< @/public/math-for-llms/code/fine-tuning.py#model

下面是脚本的实际输出，前四列依次为秩、可训练参数、稠密参数、占比。

```text
1  1280  393216  0.33%
4  5120  393216  1.30%
8  10240  393216  2.60%
16  20480  393216  5.21%
32  40960  393216  10.42%
低秩增量 [3, 2]
```

## 3. 先乘矩阵还是先乘输入

取 $s=1$，$A=[1,-1]$，$B=[3,2]^\top$，输入 $x=[2,1]^\top$。首先 $Ax=1$，所以增量输出为 $(3,2)^\top$。若先把 $BA$ 展开，两行分别为 $(3,-3)$ 与 $(2,-2)$，再乘相同输入仍得到 $(3,2)^\top$。

在无 dropout 的推理模式下，可以把增量并回 $W$。若还要切换多个适配器，保持分离可能更省存储。若底座已经量化，合并后再次舍入可能改变结果，应用相同样本核对合并前后的分数差。

## 4. 为什么常把其中一个矩阵初始化为零

记输出梯度为 $g$，按链式法则，

$$
\nabla_B L=s g(Ax)^\top,\qquad
\nabla_A L=s B^\top g x^\top.
$$

取非零随机 $A$、零 $B$，初始增量为零，第一步仍可能更新 $B$。若两者都为零，这条双线性分支的两组梯度也都为零。冻结底座只省掉它的参数更新，向更早的适配器传递梯度仍需要中间激活。

## 5. 从示范答案到偏好对

有完整优质答案时，可以直接优化目标词元的似然。若只有同题的好坏回答对，可以比较策略相对参考模型的序列对数概率变化。记 $r(y)=\log p_\theta(y\mid x)-\log p_{\rm ref}(y\mid x)$，DPO 的单对损失可写成 $-\log\sigma(\beta[r(y_+)-r(y_-)])$。偏好差为零时损失为 $\log 2$。

比较全量微调、LoRA 与量化底座适配时，固定数据切分、提示模板、评测解码方式和训练预算。分别报告任务成绩、通用能力保留与资源消耗。可训练参数少，只能说明更新规模小。

::: warning 常见误区
表格只统计一个无偏置线性层。优化器、激活、冻结权重和量化尺度都还要占空间。
:::

## 本章结论

秩决定增量能够使用的方向数。缩放和初始化决定起点及梯度，监督掩码决定优化的目标。

## 检查理解

<details><summary>1 · 若秩从 8 增到 16，参数量怎样变化？</summary>

两张表都翻倍，合计 20480 个参数。

</details>

<details><summary>2 · 把输入换成 (1,1)，二维例子的增量是多少？</summary>

第一步相减得到零，所以两个输出增量都为零。

</details>

<details><summary>3 · 为何合并时要切换到推理模式？</summary>

训练中的随机失活会改变每次使用的输入，固定合并矩阵不能复现每一次随机抽样。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/07-Fine-Tuning-Math/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/07-Fine-Tuning-Math/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/07-Fine-Tuning-Math/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/fine-tuning.md) · [打开静态图](/math-for-llms/figures/fine-tuning.svg)。

[下一节 · 15.8 规模定律 →](./scaling-laws.md)
