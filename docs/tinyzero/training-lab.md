---
title: "第 33 章：我的棋手真的变强了吗"
description: "训练、挑战和替换版本是三个独立操作。网页让你选择是否回退，独立的最终测试才检查这次选择能否迁移到新开局。"
pageClass: tinyzero-course
---

# 第 33 章：我的棋手真的变强了吗

[全书目录](./index.md) · [第 32 章 · 关掉网页，明天接着练](./browser-training.md) · [第 34 章 · 从一手棋到下一个词](./post-training.md)

::: tip 本章学习目标
- 用同一个训练场完成示范、自我对弈、双模型对抗。
- 让候选版挑战冠军，查看败局，测试晋级、导出与回退。

**前置**　[第 32 章 · 关掉网页，明天接着练](./browser-training.md)

**实践方式**　[training-lab.ipynb](./notebooks/training-lab.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

你刚训练了一个新棋手。现在桌上有两个按钮，「与候选版下棋」和「与冠军下棋」。什么时候它们会用到同一组权重？

<TinyZeroMap active="lab" />

::: info 实验代码
<a href="/tinyzero/standalone/training-lab.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/training-lab.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/training-lab.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 三个种子为 7、17、27，方括号内为最小值和最大值。
:::

## 1. 做完三个回合 {#studio}

打开[网页训练场](./play.md#studio)。下面的复现从空白训练记录开始，已有训练进度时请保留它，用另一个浏览器配置复现，或者直接运行 Notebook。

1. 在「自由对局」选「训练前」执白。黑棋沿第一行依次下 A1 到 E1。终局后去训练场选「学习本局黑棋」，点「开始训练」。保留黑方五条示范，回看同一盘不会重复学习。
2. 选「自我对弈」练一局。黑白共用候选权重，每手搜索 4 次，终局后从行动方视角写入回报。
3. 选「双模型对抗」练一局。第二个模型有自己的参数、动量与池。谁先手由累计轮次的奇偶性决定。两边各自训练自己的样本。

::: details 展开代码 · 三种数据进入同一个训练场

<<< @/public/tinyzero/code/training-lab.py#step1

:::

```text
种子 7 已用真人棋谱 1 训练轮次 3
```

::: details 查看网页和 Notebook 共用的采集过程

<<< @/public/tinyzero/tinyzero/local.py#collect

:::

经验池每次截取最近 96 手，每个有新数据的模型抽三批，每批四手。训练时上方正在进行的对局仍用开局时那份权重。在「最近训练棋谱与挑战败局」里查看末手、先验概率和票数。真人记录没有搜索票数。

## 2. 把新版放到冠军对面

点击「挑战冠军」。换四个开局，各交换黑白一次。两边关搜索，直接选概率最高的合法点。满分 8，超过 4 分就复制候选者的完整训练状态作为新冠军，平分时保留旧版。

<<< @/public/tinyzero/tinyzero/local.py#challenge

<<< @/public/tinyzero/code/training-lab.py#step2

```text
7 得分 5.5 晋级 True 冠军轮次 3
17 得分 3.0 晋级 False 冠军轮次 0
27 得分 7.0 晋级 True 冠军轮次 3
```

[![八局挑战中种子 7 和 27 超过四分晋级，种子 17 保留第零轮冠军。](/tinyzero/figures/gate.svg)](/tinyzero/figures/gate.svg)

数一数第一行越过虚线的三小格。每格是半分，所以候选者比晋级线高出 1.5 分。右侧的轮次告诉你下一次谁来守擂。

种子 7 拿到 5.5 分，和网页从新记录开始的操作对应。种子 17 拿到 3 分。网页允许你保留落败的候选版继续训练，或点「回退到冠军」。本章脚本选后者。

这是便于网页快速操作的八局规则。[第 28 章](./beyond-imitation.md#criteria)另用开局重采样估计不确定性。八局里的半分差距还不足以支持稳定领先的结论。

## 3. 把最终试卷锁到最后

<<< @/public/tinyzero/code/training-lab.py#step3

```text
最终对初始 0.750 [0.500, 1.000]
平分保留冠军，回退复核通过
```

[![在四个留出开局上，种子 7、17、27 对初始版的得分率依次是 100%、50%、75%。](/tinyzero/figures/training-lab.svg)](/tinyzero/figures/training-lab.svg)

程序在另外四个开局比较选定模型和最初版本。均值 0.750 包含种子 17 回退后的同模型对局。它衡量的是这次选版流程交出的版本。要判断三种练法谁贡献最大，需要再分别移除一种练法并重新训练。

在网页上点「导出候选模型」，得到第 12 章格式的 JSON。然后打开「与冠军下棋」，从空盘走一局。若两者在选版后又分别练过，先核对轮次和回退记录。

## 动手实验

挑战后立即再挑战一次。若第一次已晋级，双方的推理权重相同，换色后应当平分。再做一局自弈，导出候选版，回退，比较两份导出权重。累计局数依然保留。

::: warning 常见误区
回退只恢复候选者的权重、动量和池。陪练、累计轮次以及学过的真人棋谱清单仍保留。上一次的评测结果带有当时的轮号。
:::

## 本章结论

训练、挑战和替换版本是三个独立操作。网页让你选择是否回退，独立的最终测试才检查这次选择能否迁移到新开局。

## 检查理解

**为什么学过的真人棋谱在回退后仍要记住？**

<details><summary>参考答案</summary>

回退恢复模型，导入清单负责避免同盘重复计数，两种记录用途不同。

</details>

**选版时赢了五局，能保证下一组也赢吗？**

<details><summary>参考答案</summary>

开局分布和对手都会影响结果，需要在未用于选择的对局上再检验。

</details>

## 参考资料

- [第 23 章 · 从你的棋谱更新](./online-learning.md#record)
- [第 28 章 · 评测曲线](./beyond-imitation.md#curves)
- [第 32 章 · 恢复训练](./browser-training.md#resume)

[第 34 章 · 从一手棋到下一个词 →](./post-training.md)
