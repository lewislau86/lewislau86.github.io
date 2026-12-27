---
title: "TinyZero：从零训练一个会下五子棋的 AI"
description: "从第九手该下在哪里开始，亲手实现棋盘、蒙特卡洛树搜索、策略价值网络和自我对弈训练。"
pageClass: tinyzero-course
---

# TinyZero：从零训练一个会下五子棋的 AI

[知识库首页](../index.md) · [第 0 章 · 环境准备](./setup.md) · [先下一手](./play.md) · [打开 Notebook](./notebooks/setup.md)

白棋刚下完第八手。你执黑，桌上有 73 个空位，只有一个能让你撑过下一轮。先去[五子棋实验室](./play.md)落一子。输了就悔棋，再试一次。

<details><summary>我下完了，为什么只有一个落点？</summary>

从左往右读第五行。A5 有一颗黑子，B5 到 E5 是四颗白子。白棋只能向右延伸，下一手落在 F5 就赢。黑棋眼下没有能直接连五的点，只能先抢 F5。

</details>

你大概只看了几秒钟。要让电脑也找到这一步，可以把“先赢，赢不了就挡”写进程序。可要是双方都还差两手，程序该看哪里？

我们会带着这盘棋走完全书。先让程序把几种走法试到终局，再让神经网络学着判断哪些落点值得多试。等它和自己下过六局，再拿掉搜索，看它还会不会选中第九手。

<TinyZeroMap />

## 全书目录

全书五部分，共 13 章。每章都有独立脚本、带输出的 Notebook 和改动练习。第 0–4 章可以直接在浏览器运行。第 5 章起用 PyTorch，在本地或 Colab 运行。

### 第一部分 · 棋盘与对手 {#board}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 0 章 · 环境准备](./setup.md) | 跑通 Notebook 和终端，在第九手改一个坐标 | 网页和本地的第五行一致，能保存并回放棋谱 |
| [第 1 章 · 轮到你了](./board.md) | 写出落子、换手、判胜和悔棋 | 四个方向都能判胜，重复落子会被拒绝 |
| [第 2 章 · 为什么它不堵四](./players.md) | 写随机玩家和规则玩家 | 第一题会挡，第二题双方都能赢时会先赢 |

### 第二部分 · 模拟与搜索 {#search}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 3 章 · 把一盘棋下到最后](./rollout.md) | 从不同的第九手出发，模拟到终局 | 回放一局，分别从黑白两方核对得分 |
| [第 4 章 · 把时间花在哪一手](./mcts.md) | 搭一棵蒙特卡洛搜索树（MCTS） | 手算一条分支，核对每个节点的访问次数和得分正负 |

### 第三部分 · 策略与价值 {#network}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 5 章 · 让网络看懂局面](./encoding.md) | 用 PyTorch 把棋子分成己方和对方两层，屏蔽非法落点 | 换手后两层交换，已占位置的概率为零 |
| [第 6 章 · 同时猜落点和胜负](./two-heads.md) | 写策略头和价值头，拟合一小批固定样本 | 对照样本标签检查两路预测，确认参数得到更新 |
| [第 7 章 · 让搜索用上网络](./puct.md) | 用网络预测引导搜索（PUCT） | 对照同一局面的初始概率、访问次数和最终落点 |

### 第四部分 · 自我对弈 {#training}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 8 章 · 自己给自己出题](./self-play.md) | 把一盘自我对弈拆成逐手的训练样本 | 取相邻两手，核对行动方、搜索分布和胜负标签 |
| [第 9 章 · 第一次完整训练](./training.md) | 收集棋谱、抽样训练、保存模型，再开一局 | 重新加载检查点，核对下一局用到的权重 |

### 第五部分 · 评测与对局 {#evaluation}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 10 章 · 它到底学会了什么](./diagnosis.md) | 关掉搜索，再逐步增加搜索次数 | 比较同一局面的落点和耗时，找出一盘败局的转折点 |
| [第 11 章 · 新版本真的更强吗](./arena.md) | 让不同版本交换先后手，和固定对手比赛 | 在留出的开局上统计胜和负，报告多个训练种子的平均与范围 |
| [第 12 章 · 把自己的 AI 放进浏览器](./export.md) | 在网页棋盘上装入自己训练的模型 | 核对 Python 与网页的合法动作和预测，再亲自下一局 |

## 把实验带走

<a href="/tinyzero/tinyzero.zip" download>下载完整实验包</a> · [安装步骤](./setup.md#install) · [查看三组训练棋谱与损失](/tinyzero/models/history.json) · [把模型放到棋盘上](./export.md)

如果只有一刻钟，试试下面三步。

1. 在[规则玩家实验](./notebooks/players.md)里故意让黑棋先防守，看看它错过了什么。
2. 回到开篇的防守题，在[诊断实验](./diagnosis.md#ties)里查查新模型为什么挑了 C1。
3. 到[网页棋盘](./play.md)选择「训练后」，执黑走 D4。悔棋后切回「规则玩家」，走同样的一手。留意两个白方怎样处理自己的胜点。

这本书记录了一次很小的训练。训练后的棋手会走完一盘棋，也会漏掉一步就能赢的机会。第 11 章保留了它与初始版本、规则玩家的全部 48 局比赛结果。

## 和《深度强化学习》一起读

先跑实验。遇到某个数说不清来历，就从左边的问题跳回推导。中间一列对应 [Hugging Face 深度强化学习](../deep-rl/index.md)，右边一列可以对照[大模型的数学底座](../math-for-llms/index.md)。

| 带着棋盘上的问题读 | 强化学习基础 | 数学与验算 |
| --- | --- | --- |
| [0–1 · 网页点了一次，棋谱为什么多了两步？](./setup.md#episode) | [状态、动作与奖励](../deep-rl/basics-rl-framework.md) | [马尔可夫链](../math-for-llms/markov-chains.md) |
| [2–3 · D4 当下没输，为什么均分是负的？](./rollout.md#return) | [状态价值和动作价值](../deep-rl/tabular-two-types-value-based-methods.md) | [期望与加权平均](../math-for-llms/expectation-and-moments.md#expectation) |
| [4 · 回传时为什么每层取反？](./mcts.md#bellman) | [贝尔曼方程](../deep-rl/tabular-bellman-equation.md) | [折扣回报](../math-for-llms/reinforcement-learning.md) |
| [5–6 · 两点各占一半，损失为什么还有 0.693？](./two-heads.md#gradient) | [策略与价值](../deep-rl/basics-two-methods.md) | [交叉熵的梯度](../math-for-llms/cross-entropy.md#gradient) |
| [7–8 · 十二票怎样变成下一手？](./self-play.md#temperature) | [探索与利用](../deep-rl/basics-exp-exp-tradeoff.md) | [按概率抽样](../math-for-llms/sampling-methods.md#cdf) |
| [9 · 抽 512 次还会漏掉样本吗？](./training.md#coverage) | [经验回放](../deep-rl/dqn-deep-q-algorithm.md) | [小批量与梯度](../math-for-llms/stochastic-optimization.md#batch) |
| [10–11 · 如何看待一次首选和一组胜负？](./arena.md#paired) | [自我对弈与评估](../deep-rl/marl-self-play.md) | [配对比较](../math-for-llms/hypothesis-testing.md#paired) |
| [12 · 网页为什么敢减掉最高分？](./export.md#stable) | [策略如何选点](../deep-rl/policy-what-are-policy-based-methods.md) | [浮点数与概率](../math-for-llms/floating-point-arithmetic.md#logits) |

## 对照阅读的开源项目

| 项目 | 带着哪一个问题去读 |
| --- | --- |
| [YoujiaZhang / AlphaGo-Zero-Gobang](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang) | 从 [Board](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/Board.md) 读到 [MCTS](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/MCTS.md)，搜索每试下一手，棋盘要提供哪些信息？ |
| [junxiaosong / AlphaZero_Gomoku](https://github.com/junxiaosong/AlphaZero_Gomoku) | 对照 [纯搜索](https://github.com/junxiaosong/AlphaZero_Gomoku/blob/master/mcts_pure.py) 和 [网络引导的搜索](https://github.com/junxiaosong/AlphaZero_Gomoku/blob/master/mcts_alphaZero.py)，到达树的末端时，它们怎样估计胜负？ |
| [Nagi-ovo / alphazero-gomoku](https://github.com/Nagi-ovo/alphazero-gomoku) · [配套教程](https://blog.nagi.fun/alphazero) | 顺着 [alphazero.py](https://github.com/Nagi-ovo/alphazero-gomoku/blob/main/alphazero.py) 找一盘棋怎样进入样本池、新旧模型怎样对赛。 |

本书用自己的 9×9 棋盘和 Python 实验包。只需下载一份，后面逐步给它加上搜索和学习能力。

[开始第 0 章 · 环境准备 →](./setup.md)
