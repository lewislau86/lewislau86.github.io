---
title: "第 15 章：没有标准答案，梯度从哪来"
description: "策略梯度用自己采到的动作和回报估计更新方向。即便没有正确落点标签，仍可对动作的对数概率求导。"
pageClass: tinyzero-course
---

# 第 15 章：没有标准答案，梯度从哪来

[全书目录](./index.md) · [第 14 章 · 明明能赢，为什么越练越悲观](./policy-value.md) · [第 16 章 · 和棋也值得鼓励吗](./advantage.md)

::: tip 本章学习目标
- 从两动作期望推导 REINFORCE。
- 核对抽样、求导和更新分属哪些步骤。

**前置**　[第 14 章 · 明明能赢，为什么越练越悲观](./policy-value.md)

**实践方式**　[policy-gradient.ipynb](./notebooks/policy-gradient.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

假如棋谱没有写 H6，只告诉你“刚才输了”，优化器究竟该往哪个方向走？先把棋盘盖住，只露出 H6 和 B7。

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/policy-gradient.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/policy-gradient.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/policy-gradient.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 两个选项就可以算完期望 {#derive}

设两个分数为 $u_H,u_B$，经过 softmax 得到 $p_H,p_B$。规则白棋会惩罚 B7，所以 $J=p_H-p_B=2p_H-1$。两项都从 0 开始，$p_H=1/2$，对 $u_H$ 的导数是 $2p_H(1-p_H)=1/2$。

<<< @/public/tinyzero/code/policy-gradient.py#step1

```text
期望 0.0 上升方向 [0.5, -0.5]
抽中 0 上升方向 [0.5, -0.5]
抽中 1 上升方向 [0.5, -0.5]
```

[![在两个等概率动作中，抽到胜点和抽到败着都给出提高 H6、降低 B7 分数的方向。](/tinyzero/figures/gradient-sign.svg)](/tinyzero/figures/gradient-sign.svg)

先比较中间一列。抽到不同落点，两个导数的符号对调。再看第二行，乘上负回报，方向又翻了一次。

抽中 H6 得正分，抽中 B7 得负分。恰好在这个对称例子里，两次抽样都给出同样的上升方向。

## 2. 真正落子时不用知道全部答案

对一个固定起点、后续策略固定的决策，可以写成

$$
\nabla J=\sum_a Q(a)\nabla p_\theta(a)
=\mathbb E_{a\sim p_\theta}\left[Q(a)\nabla\log p_\theta(a)\right].
$$

第二步用了 $\nabla p=p\nabla\log p$。既然一次续弈的回报 $G$ 在给定动作下的期望是 $Q(a)$，就能用 $G$ 构造抽样估计。回到真正的 41 个空位，先屏蔽占用点，再按相同分布抽样和取对数。

<<< @/public/tinyzero/code/policy-gradient.py#step2

```text
采样 E6 黑方回报 -1
```

这里网络只负责黑方第一步。若网络还负责后面的多步，轨迹中每个由它抽出的动作都要贡献一项，见[策略梯度定理](../deep-rl/policy-pg-theorem.md)。

## 3. 哪一行改动了权重？

<<< @/public/tinyzero/code/policy-gradient.py#step3

```text
采样点概率 0.021418 → 0.016551
```

[![做一次 REINFORCE 更新后，抽中落点的概率从约 2.14% 降至 1.66%。](/tinyzero/figures/policy-gradient.svg)](/tinyzero/figures/policy-gradient.svg)

优化器做下降，所以损失取 $-G\log p_\theta(a\mid s)$。回报为 −1 时，降低刚才那一手的对数概率就能减小损失。抽样只产生动作编号，反向传播计算梯度，最后 `step()` 写入参数。推理时少了最后两步，权重就保持原值。

## 动手实验

把第一格两个分数改成 1 和 0。检查两个样本的上升方向是否仍然相同，再看按抽样概率加权的结果是否通过断言。

::: warning 常见误区
如果强行把动作换成棋谱里的 B7，抽样分布就改变了。直接套用本章公式会遗漏分布修正。
:::

## 本章结论

策略梯度用自己采到的动作和回报估计更新方向。即便没有正确落点标签，仍可对动作的对数概率求导。

## 检查理解

**为什么不对落子的整数编号反传？**

<details><summary>参考答案</summary>

编号只用于选择对应的对数概率，参数影响的是被抽中的概率。

</details>

**对手的参数会变吗？**

<details><summary>参考答案</summary>

本章白方执行固定规则，优化器只接收黑方网络的参数。

</details>

## 参考资料

- [深度强化学习 · REINFORCE](../deep-rl/policy-policy-gradient.md)
- [TinyLLM · 自动求导](../tinyllm/tensors-and-autograd.md)
- [TinyLLM · 优化器](../tinyllm/optimizers.md)

[第 16 章 · 和棋也值得鼓励吗 →](./advantage.md)
