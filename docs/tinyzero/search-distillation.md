---
title: "第 21 章：关掉搜索，还能下对吗"
description: "高预算搜索能提供更准的原题标签。学生能复现这些标签，仍可能不会处理未练过的棋形。"
pageClass: tinyzero-course
---

# 第 21 章：关掉搜索，还能下对吗

[全书目录](./index.md) · [第 20 章 · 和自己下棋，谁在教谁](./policy-iteration.md) · [第 22 章 · 时间花在训练还是落子上](./compute-budget.md)

::: tip 本章学习目标
- 把搜索票数作为软标签训练两组学生。
- 分别测原题记忆、新题迁移和学生自己搜索的贡献。

**前置**　[第 20 章 · 和自己下棋，谁在教谁](./policy-iteration.md)

**实践方式**　[search-distillation.ipynb](./notebooks/search-distillation.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

假如一位老师每手能想 1,024 次，而你的手机只能让学生看一眼，能把老师多想的那些步留进学生的权重吗？

<TinyZeroMap active="search-budget" />

::: info 实验代码
<a href="/tinyzero/standalone/search-distillation.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/search-distillation.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/search-distillation.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 对照用初始化种子 7、17、27，方括号前为均值，括号内为最小值和最大值。
:::

## 1. 只让老师多想一会儿

第一道题是反复见过的 H6，另加 15 道横竖进攻题。每题都有裁判能直接证明的胜点，所以价值目标都取 $+1$。另留 16 道斜线题，测试发现新方向的能力。

<<< @/public/tinyzero/code/search-distillation.py#step1

```text
训练题 16 斜线留出题 16
```

同一位冻结教师用两档预算作答。学生看到的是全部 81 格的访问比例。假如两个点各得一半票，学生应当学到两个备选点。

## 2. 检查教师自己的成绩

<<< @/public/tinyzero/code/search-distillation.py#step2

```text
教师 12 首选正确 3 H6 票数 0
教师 1024 首选正确 16 H6 票数 991
```

低预算老师首选正确 3 题，高预算老师答对了 16 题。两组学生的初始化逐一配对，同一批次表抽取 100 批，每批 16 题。价值标签、优化器和训练步数保持相同。

策略蒸馏损失 $-\sum_a\pi_a\log p_\theta(a)$ 可以拆成 $H(\pi)+D_{\mathrm{KL}}(\pi\Vert p_\theta)$。教师的分布越分散，第一项可能越大。比较两位老师，直接看训练损失容易把标签本身的熵也算成学生的错误。

## 3. 先撤掉搜索，再给回 12 次

<<< @/public/tinyzero/code/search-distillation.py#step3

```text
12 0 训练 0.188 [0.125, 0.250] 留出 0.042 [0.000, 0.062]
12 12 训练 0.271 [0.250, 0.312] 留出 0.188 [0.188, 0.188]
种子 7 选中教师最高票错点 12
C5 H7 D7 E7 H3 E4 G5 G7 F4 G9 I6 C6 H5 D5 D9 D1 C4 A2 A9 D6 E3 I8 C7 B6 E8 G6 F3 C9 I5 A5 A3 I2 F8 E2 C8 A1 I7 H1 G1 H2 学生选 H8 胜点 H6
1024 0 训练 1.000 [1.000, 1.000] 留出 0.000 [0.000, 0.000]
1024 12 训练 1.000 [1.000, 1.000] 留出 0.104 [0.062, 0.125]
种子 7 选中教师最高票错点 0
```

[![四组斜线题首选正确率都低于 20%，教师搜索 1024 次而学生不搜索时为零。](/tinyzero/figures/search-distillation.svg)](/tinyzero/figures/search-distillation.svg)

读图时先看斜杠左侧的教师预算，再看右侧学生答题时的预算。高预算组关掉搜索，训练题全对，斜线题全错。给回 12 次搜索，新题平均正确率约 10.4%。

[![高预算教师组的学生关闭搜索后答对全部原题，未答对任何一道斜线留出题。](/tinyzero/figures/teacher-transfer.svg)](/tinyzero/figures/teacher-transfer.svg)

沿右列从上看到底。老师全对，学生在原题上也全对，但换一个方向出题，结果降到了零。比较最后两行时，学生的权重和答题预算都没变。

再看种子 7 的低预算组。代码只统计真正的胜点没有票、学生却选中教师最高票错点的情况，含并列。H6 那道题学生走了 H8。它确实复现了错误偏好，单次重合还不足以证明是哪次更新造成的。

## 动手实验

把测试集改成新生成的横竖题，检查与训练集的八种对称重复。比较同方向新题和斜线题，区分记住原题和迁移到新方向。

::: warning 常见误区
教师仅有一个冻结版本，三个种子衡量学生初始化的波动。所有训练题都是一步进攻题，不能代表整盘攻防。
:::

## 本章结论

高预算搜索能提供更准的原题标签。学生能复现这些标签，仍可能不会处理未练过的棋形。

## 检查理解

**为什么价值目标都相同？**

<details><summary>参考答案</summary>

裁判已经证明当前行动方能立即胜。统一价值标签有助于隔离策略目标的变化。

</details>

**哪一列最接近学生独立下棋的能力？**

<details><summary>参考答案</summary>

学生预算为零时在未见题上的正确率。完整棋力还要另外比赛。

</details>

## 参考资料

- [TinyLLM · 知识蒸馏](../tinyllm/distillation.md)
- [大模型后训练 · 合成数据与蒸馏](../post-training/rlhf/synthetic.md)

[第 22 章 · 时间花在训练还是落子上 →](./compute-budget.md)
