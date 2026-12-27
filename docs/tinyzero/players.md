---
title: "第 2 章：为什么它不堵四"
description: "用一对攻防相反的棋题和一个故意写错的玩家，分清动作选择、落子与测试。"
pageClass: tinyzero-course
---

# 第 2 章：为什么它不堵四

[全书目录](./index.md) · [上一章 · 轮到你了](./board.md) · [第 3 章 · 把一盘棋下到最后](./rollout.md)

::: tip 本章学习目标
- 给随机玩家和规则玩家实现同一个选点接口。
- 设计一对棋题，查出进攻与防守的顺序错误。

**前置**　[第 1 章 · 轮到你了](./board.md)

**实践方式**　[players.ipynb](./notebooks/players.md) 可在浏览器里逐格运行。
:::

你写了一个会挡四的程序。第一题它成功挡住 F5，第二题它也成功挡住了。你却应该在第二题给它打个叉。打开[进攻练习](./play.md)，看一眼第一行，再看第二行。

<TinyZeroMap active="board" />

::: info 实验代码
<a href="/tinyzero/standalone/players.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/players.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/players.py`（使用虚拟环境里的 Python）。本章只用标准库，输出来自 Python 3.13.5。
:::

## 1. 先找一个最简单的对手

棋盘负责判断什么动作合法，玩家只做一件事，接过棋盘，交回一个编号。让 `choose(board)` 只提议走法，才能让几个玩家在同一局面各说一次答案。等裁判调用 `board.play(move)` 时才真的落子。

<<< @/public/tinyzero/code/players.py#random

```text
随机选择 F2
挡住的概率 1.37%
```

想象把 73 个空位写在等大的纸片上，闭眼抽一张。只有 F5 能挡住，所以一次成功的概率是 1/73。这里的 1.37% 是按合法动作数算出来的。即使连续看见十次失败，也不能据此说随机玩家永远不挡。

## 2. 让棋盘提供两张清单

[![防守题中黑棋应抢 F5，进攻题中黑棋走 E1 就能取胜。](/tinyzero/figures/players.svg)](/tinyzero/figures/players.svg)

注意右图两行的区别。黑棋占了 A1 到 D1，白棋占了 A2 到 D2。黑棋如果能把 E1 变成自己的棋子，对局就结束了。白棋在 E2 的机会随之消失。

`winning_moves(side)` 会试遍空位，把假设放上该颜色就连五的点收起来。先用当前行动方问一次，再把颜色取反问一次。

<<< @/public/tinyzero/code/players.py#compare

```text
我方 []
对手 ['F5']
规则选择 F5 终局结果 None
我方 ['E1']
对手 ['E2']
规则选择 E1 终局结果 1
```

第一题的 `None` 很重要。挡住只换来继续下的机会。第二题的结果为 1，表示黑棋已经获胜。

## 3. 把优先级写成循环顺序

<<< @/public/tinyzero/tinyzero/players.py#rule

[![规则玩家先查己方胜点，再查对方胜点，两份清单都空时才随机选点。](/tinyzero/figures/rule-choice.svg)](/tinyzero/figures/rule-choice.svg)

先拿进攻题走一遍。第一行就能交出 E1，第二行的 E2 还有机会被选中吗？再让程序处理防守题，看它在哪一行返回。

读这段代码时把 `return` 圈起来。只要当前清单非空，函数就交出动作，根本不会再检查下一张清单。遇到多个胜点时，从中随机挑一个。如果两张清单都空，才把选择交还给父类的随机玩家。

用一颗棋子能堵住两处彼此独立的胜点吗？试着在第一题删去 A5 的黑子，同时把它移到 I9，保持黑白轮次。白棋的 A5 和 F5 都能赢，黑棋挡住一个，另一个仍然开放。这个规则擅长看眼前一手，无法挽救已经来不及的局面。

### 把 `choose` 写成概率 {#policy}

[策略](../deep-rl/policy-what-are-policy-based-methods.md)通常写成 $\pi(a\mid s)$。固定一张棋盘读一行，81 格的概率加起来是 1。随机玩家把这 1 平分给合法集合 $A(s)$，每个空位拿 $1/|A(s)|$，其余为 0。

防守题里，规则玩家把全部概率给 F5。换到刚才的双端威胁，A5、F5 各拿 $1/2$。同一个规则玩家在有些局面只给一个确定答案，在另一些局面需要抽签。固定种子方便回放这一次抽签。

再算一个容易上当的问题。每次都摆回防守题，独立均匀抽 73 次，平均会挡对一次。一次都没挡对的概率却有 $(72/73)^{73}\approx 36.5\%$。从“每次都没抽中”入手，比逐项相加“恰好中一次、中两次……”更容易。可以对照[重复抽样实验](../math-for-llms/sampling-methods.md#trials)试得更多一些。

## 动手实验 · 故意把顺序写反

先猜哪一道题能发现这个错误，再运行下面的格子。

<<< @/public/tinyzero/code/players.py#wrong

```text
改动后 E2 终局结果 None
```

试着交换括号里的两个表达式，重跑，预期选 E1 并得到 1。如果下载了实验包，也可以在 `tinyzero/players.py` 里改顺序，运行 `python -m pytest -q tests/test_players.py`，观察 `test_win_before_defending` 指向的那一行，然后恢复原代码。

为什么需要第二题？第一题自己的胜点清单是空的，两个检查顺序都能选到 F5。只有两张清单同时非空时，优先级才会影响答案。

::: warning 常见误区
练习题的答案写进了规则，重复答对不能当作模型学会了防守。以后评测会把规则玩家留作固定对手，并让学习型玩家独立作答。
:::

## 本章结论

两个玩家现在可以互换。第一题检验有没有发现威胁，第二题检验能否分清哪些机会必须先用。以后我们会反复问新棋手同样的问题。

## 检查理解

**用同一个随机玩家连续调用两次，为什么可能选出不同坐标？**

<details><summary>参考答案</summary>

玩家保存了一个随机数生成器。第一回抽签会推进它的状态。若想从同一串随机数的起点重来，要用相同种子新建玩家。

</details>

**棋盘已经满了，应该让随机玩家返回哪个编号？**

<details><summary>参考答案</summary>

没有合法编号。对局程序应在调用玩家之前判断终局。玩家遇到空的合法动作清单会抛出异常，方便定位调用方的问题。

</details>

## 参考资料

- [Hugging Face 深度强化学习 · 状态、动作与奖励](../deep-rl/basics-rl-framework.md)
- [Python random.Random](https://docs.python.org/zh-cn/3/library/random.html#random.Random)

如果两张清单都是空的，有没有办法提前看几手？先把一盘棋下到结束。 [第 3 章 · 把一盘棋下到最后 →](./rollout.md)
