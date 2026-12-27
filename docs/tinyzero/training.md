---
title: "第 9 章：第一次完整训练"
description: "完成两轮自我对弈训练，追踪样本池淘汰、参数保存和新一轮采样。"
pageClass: tinyzero-course
---

# 第 9 章：第一次完整训练

[全书目录](./index.md) · [上一章 · 自己给自己出题](./self-play.md) · [第 10 章 · 它到底学会了什么](./diagnosis.md)

::: tip 本章学习目标
- 把搜索、采样、训练和重新加载连成两轮完整流程。
- 用样本数、参数逐项检查和同局面预测确认新权重生效。

**前置**　[第 8 章 · 自己给自己出题](./self-play.md)

**实践方式**　[training.ipynb](./notebooks/training.md) 用 PyTorch 在本地或 Colab 运行，站内可编辑和下载。
:::

把一盘棋下完，得到了数据。把这批数据交给优化器，得到了一份新参数。要证明训练循环接上了，还差最后一步，下一盘棋究竟用的是谁？

<TinyZeroMap active="training" />

::: info 实验代码
<a href="/tinyzero/standalone/training.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/training.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/training.py`（使用虚拟环境里的 Python）。本章记录来自 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 把一次训练缩到桌面电脑上

先写下我们的实验配方。每轮从空盘下 3 局，每手用 12 次搜索。等三盘全部下完，再更新 16 次，每次抽 32 条样本。重复两轮。第 6 章的手工题和规则玩家都不参加训练。

<<< @/public/tinyzero/code/training.py#run

```text
轮 1 手数 [42, 49, 51] 池 142 末批损失 4.0748 0.1402
轮 2 手数 [53, 40, 43] 池 256 末批损失 3.9363 0.0701
```

[![第一轮得到 142 条样本，第二轮新增 136 条，容量为 256 的样本池会淘汰最早的 22 条。](/tinyzero/figures/training.svg)](/tinyzero/figures/training.svg)

第一盘 42 手，正是上一章走过的棋谱。第一轮合计 42 + 49 + 51 = 142。第二轮又下了 136 手，合起来应该有 278 条，为什么池中只剩 256 条？打开实验包的 `tinyzero/training.py`，找带有 `maxlen` 的那一行。

## 2. 把 22 条旧样本送出队列

<<< @/public/tinyzero/tinyzero/training.py#plan

<<< @/public/tinyzero/tinyzero/training.py#train

把 `deque` 想成一叠按时间排好的棋谱卡。每加入一张，若已经放满，就从最早的一端拿走一张。第二轮结束后，第一盘前 22 手离开了队列，第一盘后 20 手还在。这样既能留下旧经验，也给新对局留位置。

[![278 条样本中最早的 22 条出队，留下第一轮 120 条和第二轮 136 条。](/tinyzero/figures/pool.svg)](/tinyzero/figures/pool.svg)

先找右边那条虚线，它把两轮样本分开。再看左边那条，只有它左侧的旧记录被挤出去。这两条线之间的 120 条记录来自第一轮。

每轮训练要用 16 × 32 = 512 个样本位置，第一轮池中只有 142 条，所以这里有放回地抽。`plan` 在开局前就由独立的 `torch.Generator` 生成。例如抽到 0.5，池长 142 时取下标 71，池长 256 时取 128。固定的是抽样比例和顺序，不同模型自己走出来的棋谱仍可能不同。

接着把一批样本按列拆开。`x` 叠成 `[32, 2, 9, 9]`，策略目标变成 `[32, 81]`，价值目标是 `[32]`。先清空旧梯度，反向计算两项损失之和，再让 Adam 更新参数。这里每轮重建一次优化器，读回的是棋手权重。

在本机预热后，用种子 7 连跑五次 `train(7)`，两轮总耗时中位数约 387 毫秒，范围约 382–388 毫秒。计时包括对局、更新和内存中的权重读回，未计 Python 启动和安装。这个小配方适合检查程序是否接通。

### 抽了 512 次，142 条样本都见过了吗？ {#coverage}

[深度 Q 学习的经验回放](../deep-rl/dqn-deep-q-algorithm.md)也会把经验存起来再抽取。本书池里存的是落子前的局面、搜索分布和最终得分。取出来就能计算两项损失，无需从下一状态找最大的 Q 值。

设池中有 $K$ 条记录。盯住第一条，一次均匀抽取时落空的概率是 $1-1/K$。独立有放回抽 $m$ 次，始终落空的概率是 $(1-1/K)^m$。用 1 减去它，就是这条记录至少出现一次的概率。把每条记录是否出现记成 0 或 1，它们的和就是见过的记录条数 $D$。利用[期望的线性性](../math-for-llms/expectation-and-moments.md#expectation)得到

$$
\mathbb E[D]=K\left[1-(1-1/K)^m\right].
$$

<<< @/public/tinyzero/code/training.py#coverage

```text
池 142 抽取 512 期望 138.19 实际 140
池 256 抽取 512 期望 221.49 实际 223
```

第一轮实际漏了 2 张卡。第二轮单独看漏了 33 张，其中一些可能在第一轮就读过。这里数的是池中下标，三盘的空盘虽然相同，仍算三条记录。

再看优化器。每一步先对 [32 条样本的损失取平均](../math-for-llms/stochastic-optimization.md#batch)，再反向传播。[Adam](../math-for-llms/adaptive-learning-rates.md#adam)会累积梯度和梯度平方的移动平均。每轮重建它，就会清空这两份历史，网络学到的权重仍然保留。

## 3. 留一份能带走的棋手

<<< @/public/tinyzero/tinyzero/training.py#checkpoint

[![一次训练先预测，随后清梯度、反向传播，最后由优化器写回参数。](/tinyzero/figures/optimizer.svg)](/tinyzero/figures/optimizer.svg)

假如程序在 `backward()` 后中断，梯度已经算完，模型文件里能读到更新吗？顺着最右一列往下看，只有执行完 `step()`，再保存权重，下一局才能用上这次更新。

每轮末尾都把 `state_dict` 写入一个内存文件，再新建一个网络读回。返回值赋给下一轮实际传入 `self_play` 的 `model`。逐参数相等是一道检查，换个角度，还可以问读回的模型“现在怎么看 F5”。

<<< @/public/tinyzero/code/training.py#save

```text
F5 更新前 0.011946 更新后 0.011792
读回一致 True
新局搜索首选 H3
```

运行会在当前工作目录写出 `tinyzero-7.pt`，再次运行会更新该文件。最后一行来自 Notebook 的最后一格，读回的网络从空盘重新搜索。F5 的概率变化说明同一个局面得到了不同回答，这次变动的方向甚至不利于防守。

## 动手实验 · 做一次零更新对照

要区分采样和参数更新的作用，可以保持采样和训练步数不变，只在 `train` 中把学习率 `lr=0.003` 改为 `lr=0.0`。重跑函数定义和实验。

预测两个结果。对局仍然会产生样本，第二轮也会重新加载。此时 F5 更新前后应完全相同。再改回原学习率，另存一份文件，留给第 12 章使用。

::: warning 常见误区
两行末批损失来自不同样本，无法用这两个数判断棋力。若要中断后从同一训练步精确续跑，还要保存优化器状态、样本池、轮次和随机数状态。这里的文件只用于恢复棋手。
:::

## 本章结论

六盘棋、32 次更新、两次读回，已经把数据和参数接成了一个循环。能证明新权重参与了下一轮采样，至于它有没有学会下棋，需要换一把尺子。

## 检查理解

**样本池改成 128，第一轮结束会丢掉哪些样本？**

<details><summary>参考答案</summary>

仍按本次第一轮棋谱，142 − 128 = 14，最早那盘的前 14 手被淘汰。更新参数变化后，第二轮棋谱未必与书中一致。

</details>

**为什么固定初始化种子还要单独固定抽样和对局随机数？**

<details><summary>参考答案</summary>

初始化负责参数，抽样负责选择训练记录，自我对弈负责实际走法。把三个来源分开，改动网络时就不会仅因初始化多消耗了随机数而改变抽样计划。

</details>

## 参考资料

- [PyTorch · 保存与加载模型](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html)
- [Nagi-ovo · 自我对弈、经验池与训练](https://github.com/Nagi-ovo/alphazero-gomoku/blob/main/alphazero.py)
- [下载本书三组训练记录与对局棋谱](/tinyzero/models/history.json)

把训练前后的模型放回第一道题。先关搜索，再一点一点加回去。 [第 10 章 · 它到底学会了什么 →](./diagnosis.md)
