---
title: "第 29 章：两个 AI 一起练"
description: "独立学习让双方都能改变对方下一轮所处的环境。换色有助于处理先手差异，固定对手才能提供跨轮参照。"
pageClass: tinyzero-course
---

# 第 29 章：两个 AI 一起练

[全书目录](./index.md) · [第 28 章 · 从模仿人类到超越人类](./beyond-imitation.md) · [第 30 章 · 陪练能改变棋风吗](./playing-style.md)

::: tip 本章学习目标
- 验证两份网络的参数和优化器相互独立。
- 对照共享权重自我对弈与两个学习者同时进步的情形。

**前置**　[第 28 章 · 从模仿人类到超越人类](./beyond-imitation.md)

**实践方式**　[two-agents.ipynb](./notebooks/two-agents.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

把同一个真人模仿版放在棋盘两边。甲输一盘，给甲做一次更新，乙的下一手会跟着变吗？先看两位棋手是不是指向同一块内存。

<TinyZeroMap active="league" />

::: info 实验代码
<a href="/tinyzero/standalone/two-agents.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/two-agents.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/two-agents.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 对照用初始化种子 7、17、27，方括号前为均值，括号内为最小值和最大值。
:::

## 1. 一张棋盘可以有几套参数？

<<< @/public/tinyzero/code/two-agents.py#step1

```text
权重数值相等 True 共用对象 False
```

共享权重时，黑白都调用 $\pi_\theta$，靠[行动方视角](./encoding.md)区分输入。独立学习时，双方分别用 $\pi_{\theta_A}$ 和 $\pi_{\theta_B}$。刚复制完时数值相同，写入甲的参数却不会直接改变乙。

## 2. 等双方下完再分别训练

<<< @/public/tinyzero/code/two-agents.py#step2

```text
两边各自的样本数 (17, 16)
```

一个回合包含两局，甲乙交换先后手。每手搜索 6 次，采集阶段双方不改权重。黑胜时黑方所有样本的价值标签为 $+1$，白方为 $-1$。行动者自己的搜索票作为策略标签。下完才将数据按行动者分池，先更新甲，逐项核对乙，再更新乙。

[![甲先黑后白，乙先白后黑，两人各自收集两局中自己行动时的样本。](/tinyzero/figures/ownership.svg)](/tinyzero/figures/ownership.svg)

沿甲那一列向下读。第一局收黑方样本，第二局收白方样本，两局都交给甲的优化器。按颜色永久分池，就会把第二局的经验送错人。

这里的对抗来自真实的零和棋局 $z_A+z_B=0$。在 GAN 中生成器产生样本，判别器学习区分来源。两位棋手都在选择合法落点，胜负由棋盘规则给出，没有负责判断样本真假的网络。

## 3. 为什么乙也在学，甲的成绩会下降？

::: details 展开代码 · 对手在变，参照物固定

<<< @/public/tinyzero/code/two-agents.py#step3

:::

```text
1 共享对旧 0.500 [0.375, 0.625]
1 甲对旧 0.542 [0.500, 0.625]
1 乙对旧 0.479 [0.312, 0.688]
1 甲对乙 0.479 [0.438, 0.562]
2 共享对旧 0.438 [0.375, 0.562]
2 甲对旧 0.458 [0.438, 0.500]
2 乙对旧 0.438 [0.375, 0.500]
2 甲对乙 0.271 [0.250, 0.312]
```

[![交换先后手后，甲对乙的得分率从第一轮约 48% 降到第二轮约 27%。](/tinyzero/figures/two-agents.svg)](/tinyzero/figures/two-agents.svg)

每一路两局、合计 16 次更新。共享组的一个网络拿到 16 次，独立组各拿 8 次。这样对齐了两条路线的更新总量，也改变了单个棋手可用的样本量。每轮保留冻结的第 0 轮真人模仿版作为共同对手，评测一律关搜索。

甲对乙的平均得分率从 0.479 到 0.271。再读甲对旧版和乙对旧版的两列。第二轮二者都没有超过半分。单看甲乙之间的比分，我们不知道它们在外部参照下各自走到了哪里。

## 动手实验

让乙第二轮跳过 `fit`。用第一轮结束的乙作为固定陪练，确认每一项权重都没变，再比较甲对固定基准和乙的两列分数。

::: warning 常见误区
复制网络后也要为各自的参数构造优化器。对局角色、参数对象和优化器状态是三件不同的事。
:::

## 本章结论

独立学习让双方都能改变对方下一轮所处的环境。换色有助于处理先手差异，固定对手才能提供跨轮参照。

## 检查理解

**如果甲乙引用同一个模型，先更新甲会怎样？**

<details><summary>参考答案</summary>

乙读取的也是刚写入的参数，隔离断言会失败。

</details>

**两个独立网络会自动形成两种棋风吗？**

<details><summary>参考答案</summary>

只有学习经历和行为真的出现差异时才能观察到，独立存储本身没有这个保证。

</details>

## 参考资料

- [深度强化学习 · 多智能体环境](../deep-rl/marl-multi-agent-setting.md)
- [生成对抗网络原论文](https://arxiv.org/abs/1406.2661)
- [第 28 章 · 固定评测基准](./beyond-imitation.md#criteria)

[第 30 章 · 陪练能改变棋风吗 →](./playing-style.md)
