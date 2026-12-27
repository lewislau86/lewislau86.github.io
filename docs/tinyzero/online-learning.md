---
title: "第 23 章：跟你下一盘，学到哪一手"
description: "保存棋谱提供了数据。选取哪一方的局面、怎样产生目标、何时写回权重，决定下一局能从上一局学到什么。"
pageClass: tinyzero-course
---

# 第 23 章：跟你下一盘，学到哪一手

[全书目录](./index.md) · [第 22 章 · 时间花在训练还是落子上](./compute-budget.md) · [第 24 章 · 让 AI 给自己出题](./curriculum.md)

::: tip 本章学习目标
- 把一盘真实网页棋谱变成可供更新的局面。
- 比较只存档、模仿对手和重新搜索，核对读回的候选模型。

**前置**　[第 12 章 · 把自己的 AI 放进浏览器](./export.md) · [第 20 章 · 重新分析](./policy-iteration.md#reanalyse)

**实践方式**　[online-learning.ipynb](./notebooks/online-learning.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

黑棋沿第一行从 A1 一路走到 E1。白棋明明已经输过一次，再开一局，它就会堵了吗？先检查上局结束时到底保存了什么。

<TinyZeroMap active="continual" />

::: info 实验代码
<a href="/tinyzero/standalone/online-learning.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/online-learning.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/online-learning.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 亲手给它留一份作业 {#record}

打开[五子棋实验室](./play.md)，选「自由对局」和「训练前」。执黑依次下 A1、B1、C1、D1、E1。参考运行里白方依次走 F9、H7、I5、C6。点「保存棋谱」，用文本编辑器查看文件。

<<< @/public/tinyzero/code/online-learning.py#step1

```text
手数 9 黑方结果 1
```

保存下来的九个坐标足够恢复棋盘和胜负。若想知道白方当时怎么想，还得记下版本、策略概率、是否做过搜索和搜索票数。默认文件里没有这些字段。

[![九手人机棋谱只提取黑方五个落子前缀，最后一条示范输入已有八手。](/tinyzero/figures/prefix.svg)](/tinyzero/figures/prefix.svg)

沿 E1 的箭头往下读，目标是第九手，输入只到第八手。白棋走过的 C6 在输入里，程序没有要求模型预测 C6。

## 2. 从对手身上学什么？

我们只取黑方走之前的五个局面。第一种老师把黑方落子作为独热目标，第二种老师从原来的网络重新搜索 64 次。这两种老师看到相同的前缀，区别在标签。

<<< @/public/tinyzero/code/online-learning.py#step2

```text
黑方示范 5 末手示范 E1 重搜首选 E1
```

[![白棋第八手可在 E1 防守，白走 C6 后轮到黑棋在 E1 取胜，只有后者进入示范。](/tinyzero/figures/whose-turn.svg)](/tinyzero/figures/whose-turn.svg)

对照两图的 C6。多了这颗白子，E1 就从白方的防守点变成黑方的胜点。只学右图这道题，模型没有练到左图的防守。

最后一手意见一致，两份分布仍可能差得很远。模仿目标把全部质量给 E1，搜索可能分票。脚本也支持读到一半的棋，因此这里只更新策略，不给未完局猜一个胜负。

## 3. 从磁盘格式读回下一位棋手

::: details 展开代码 · 读回下一局真正使用的参数

<<< @/public/tinyzero/code/online-learning.py#step3

:::

```text
存档 原题概率 0.0132 下一局空盘首选 E4
模仿 原题概率 0.1136 下一局空盘首选 C1
重搜 原题概率 0.0526 下一局空盘首选 E4
```

[![同一盘示范，末手概率在只存档、模仿和重搜三组依次约为 1.3%、11.4%、5.3%。](/tinyzero/figures/online-learning.svg)](/tinyzero/figures/online-learning.svg)

三个分支都从相同的种子 7 权重开始。两个更新分支用同一张抽样表，训练 24 批。把参数转成 JSON 再读回，确认同一局面的预测一致。重搜分支会写入或覆盖 `tinyzero-review.json`，可在[第 12 章的棋盘](./play.md)载入。

回到开头的问题。训练题问的是黑棋怎么赢。白棋在黑方 D1 后面临的防守题没有直接进入这五条样本。要教它堵四，可以截取白棋行动前的快照，用裁判或更大的搜索预算重新标注。

## 动手实验

把 `path` 改成自己的棋谱路径。另存一份少了最后一手的文件。观察胜负如何变为 `None`，再数一数黑方剩几条示范。最后试试[个人训练场](./play.md#studio)的「学习本局黑棋」。

::: warning 常见误区
原题概率只能检验是否发生更新。把人类赢棋的每一步都当成唯一正确答案，也会把对手的失误一起带进判断。
:::

## 本章结论

保存棋谱提供了数据。选取哪一方的局面、怎样产生目标、何时写回权重，决定下一局能从上一局学到什么。

## 检查理解

**为什么只存档也要跑一遍？**

<details><summary>参考答案</summary>

它提供相同输入下的原始概率，能排除仅仅换了棋盘就让输出变化的影响。

</details>

**白方的历史搜索票能从坐标还原吗？**

<details><summary>参考答案</summary>

一般不能。用新模型复盘得到的是新目标，要单独保存。

</details>

## 参考资料

- [第 12 章 · 网页模型](./export.md)
- [深度强化学习 · 经验回放](../deep-rl/dqn-deep-q-algorithm.md)
- [第 20 章 · 重新分析](./policy-iteration.md#reanalyse)

[第 24 章 · 让 AI 给自己出题 →](./curriculum.md)
