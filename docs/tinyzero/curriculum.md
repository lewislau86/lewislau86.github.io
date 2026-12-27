---
title: "第 24 章：让 AI 给自己出题"
description: "出题、验题和选题承担不同工作。练习顺序改变了原题表现，这个实验还没有看到向斜线题的迁移。"
pageClass: tinyzero-course
---

# 第 24 章：让 AI 给自己出题

[全书目录](./index.md) · [第 23 章 · 跟你下一盘，学到哪一手](./online-learning.md) · [第 25 章 · 换个方向还认得吗](./continual-learning.md)

::: tip 本章学习目标
- 让裁判自动生成并验收攻防题。
- 在相同练习次数下比较随机、顺序和按弱项选题。

**前置**　[第 23 章 · 跟你下一盘，学到哪一手](./online-learning.md)

**实践方式**　[curriculum.ipynb](./notebooks/curriculum.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

昨天把一盘棋讲了十遍，今天换个角落，学生又不会了。如果只能再出 768 道题，你会让它随机练习，还是盯着错得最多的一类？

<TinyZeroMap active="continual" />

::: info 实验代码
<a href="/tinyzero/standalone/curriculum.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/curriculum.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/curriculum.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 对照用初始化种子 7、17、27，方括号前为均值，括号内为最小值和最大值。
:::

## 1. 先让出题人交出答案 {#bank}

在棋盘上选一条长度为五的线，随机空出一格，交替摆入两方棋子。不要把挖掉的位置直接当答案。另一端也可能能赢，对手甚至可能先有胜点。让[裁判](./board.md)再查一次。

::: details 三类棋题的生成和验收

<<< @/public/tinyzero/tinyzero/tactics.py

:::

<<< @/public/tinyzero/code/curriculum.py#step1

```text
训练 / 开发 / 考试 48 24 36
```

进攻题需要唯一胜点，防守题要求自己不能立刻获胜且对手只有一个胜点。冲突题双方都有机会，先赢的动作优先。所有题按整盘的八种对称表示去重。横竖题分训练和开发两组，斜线题封存到最后。

## 2. 一步判不完的题怎么办？

黑方有 C5、D5、E5。若再走 F5，白方能同时拿走 B5 和 G5 吗？让程序给每一种白方应对找一条黑方取胜回复。

<<< @/public/tinyzero/code/curriculum.py#step2

```text
白方应手 74 黑方威胁点 2
```

[![黑棋在第五行形成两头空的四连，白棋封住 B5 或 G5，黑棋就在另一端连五。](/tinyzero/figures/proof.svg)](/tinyzero/figures/proof.svg)

先看白棋封左端的情况，再把它移到右端。剩下的应手都没有碰到两个缺口，还得用裁判排除白棋能在别处直接取胜的可能。

这给出了一个小证明。存在一个黑方动作，对所有白方应手，都存在一手黑方立即赢。写成量词就是 $\exists a\,\forall b\,\exists c$。只试一个白方回复就宣布必胜，会漏掉对方可能的反击。更深的冲四题也可以这样递归，超过搜索限额就标为未知。

## 3. 用开发集决定下一课

::: details 展开代码 · 只让开发集决定下一课

<<< @/public/tinyzero/code/curriculum.py#step3

:::

```text
总抽题次数 768
```

每轮只练一类，16 题重复四遍，共 12 轮，每轮重建优化器。随机组与顺序组用同样的批次集合。弱项组根据 24 道开发题的正确率选最低的一类，并列就按固定顺序取第一类。这里的由易到难是一种待检验的课程假设。

## 4. 最后才发考试卷

<<< @/public/tinyzero/code/curriculum.py#step4

```text
随机 斜线 0.000 [0.000, 0.000] 混合对手 0.333 [0.250, 0.500]
种子 7 用题 [256, 256, 256] 进攻曲线 [0.0625, 0.4375, 0.1875]
顺序 斜线 0.000 [0.000, 0.000] 混合对手 0.417 [0.000, 0.750]
种子 7 用题 [256, 256, 256] 进攻曲线 [0.625, 0.1875, 0.0625]
弱项 斜线 0.000 [0.000, 0.000] 混合对手 0.417 [0.250, 0.500]
种子 7 用题 [448, 256, 64] 进攻曲线 [0.5, 0.5625, 0.5625]
```

[![相同抽题次数下，随机组对混合对手得分率为 33.3%，顺序组与弱项组都是 41.7%。](/tinyzero/figures/curriculum.svg)](/tinyzero/figures/curriculum.svg)

种子 7 的顺序组在三个阶段的进攻原题正确率从 62.5% 降到 18.75%，最后只剩 6.25%。弱项组给进攻分了 448 次练习。可是换到 36 道斜线题，三组都没有答对。对随机与规则玩家从空盘各换色两局，得分也有明显波动。

## 动手实验

把弱项并列时的选择顺序反过来。先检查总抽题次数是否仍为 768，再看三个类别的分配。不要拿期末成绩决定下一轮练哪个类别。

::: warning 常见误区
一道通过验证的多步题这里只用来演示证明。三组实际训练用的是一步题，完整对局留给评测。
:::

## 本章结论

出题、验题和选题承担不同工作。练习顺序改变了原题表现，这个实验还没有看到向斜线题的迁移。

## 检查理解

**黑方能连五，同时白方有四连，该把它分到哪组？**

<details><summary>参考答案</summary>

归入冲突，正确答案是立即获胜。

</details>

**为什么要单留开发题？**

<details><summary>参考答案</summary>

弱项选题需要反复查看成绩。若反复查看最终考试题，考试内容就间接参与了训练。

</details>

## 参考资料

- [第 13 章 · 分支复盘](./credit-assignment.md#branches)
- [深度强化学习 · 探索与利用](../deep-rl/basics-exp-exp-tradeoff.md)

[第 25 章 · 换个方向还认得吗 →](./continual-learning.md)
