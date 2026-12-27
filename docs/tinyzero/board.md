---
title: "第 1 章：轮到你了"
description: "从第九手落错开始，亲手实现落子、判胜和撤回，用五份短棋谱检查边界。"
pageClass: tinyzero-course
---

# 第 1 章：轮到你了

[全书目录](./index.md) · [上一章 · 环境准备](./setup.md) · [第 2 章 · 为什么它不堵四](./players.md)

::: tip 本章学习目标
- 把棋谱恢复成可继续下的棋盘，区分空位与合法动作。
- 沿四个方向检查连线，验证一次悔棋恢复了哪些状态。

**前置**　[第 0 章 · 环境准备](./setup.md)

**实践方式**　[board.ipynb](./notebooks/board.md) 可在浏览器里逐格运行。
:::

在[棋盘](./play.md)上落 D4，白棋回 F5。此时还有 71 个空点。假如你写的程序说黑棋有 71 种走法，这盘棋就出了问题。先从这一个错误开始写棋盘。

<TinyZeroMap active="board" />

::: info 实验代码
<a href="/tinyzero/standalone/board.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/board.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/board.py`（使用虚拟环境里的 Python）。本章只用标准库，输出来自 Python 3.13.5。
:::

## 1. 把八个坐标读成一盘棋

打开实验里的 `Board`，先看三个成员。`_cells` 是 81 个格子的当前颜色，`_moves` 按顺序收集动作编号，`_result` 记裁判的判决。颜色用黑 1、白 −1、空 0。试试只保留颜色，关掉窗口再打开。你能指出棋盘上最后落下的是哪一颗吗？

两颗黑子交换落下的次序，最后的颜色可以完全相同。我们需要回放和悔棋，所以还要记顺序。黑先，双方从不跳过回合，已经下了偶数手就轮到黑棋。这让 `turn` 成了一个随棋谱长度计算的属性。

<<< @/public/tinyzero/code/board.py#restore

```text
轮到 黑
空位 73
换手后 白
```

试着在纸上做一次。D4 的动作编号是 3 × 9 + 3 = 30。把第 30 号位置写成 1，再把 30 追加到棋谱末尾。棋谱长度从 8 变成 9，下一次读取 `turn` 就得到 −1。

### 只给一张照片，够不够继续下？ {#state}

把棋谱里的 C3 和 E3 对调。它们都是黑子。走完第八手，给两份棋谱各补上 D4，你会得到相同的棋子分布、相同的下一方，也都没有分出胜负。可如果要倒放到第一手，两份回放就不同了。

这正好能解释[马尔可夫性质](../deep-rl/basics-rl-framework.md#马尔可夫性质)。对本书的自由五子棋，用棋子分布和行动方表示 $s$，给定合法动作 $a$，下一局面和判决就确定了。若把这次落子的规则写成 $f$，就有

$$
P(S_{t+1}=f(s,a)\mid S_t=s,A_t=a)=1.
$$

随机玩家的下一步依然可能难猜。上式已经把动作告诉了裁判，玩家**挑哪一手**的随机性留给下一章。只截第五行则连判决都未必能算，别处的连五可能恰好在照片外。

## 2. 裁判应该先看哪里

[![左图白棋只差 F5，右图白棋下在 F5 后从 B5 到 F5 连成五子。](/tinyzero/figures/board.svg)](/tinyzero/figures/board.svg)

左图红圈内尚无棋子，右图标出了整条获胜连线。下 D4 之前没有人赢，黑棋下 D4 也没有赢。白棋下 F5 后，其他位置都没变，所以新出现的白棋连线必定经过 F5。

把 F5 算作第一颗。沿水平方向向左看，遇到 E5、D5、C5、B5，再往左碰到黑子，停下。向右第一格 G5 就是空的。合计 1 + 4 + 0 = 5。把水平换成竖直和两条斜线，就得到了完整判胜。

[![最后一手是四条线的共同起点，沿同一方向向两侧计数。](/tinyzero/figures/line-scan.svg)](/tinyzero/figures/line-scan.svg)

用手指沿一对箭头走，遇到空位、异色子或边界就停。换到下一幅小图时，重新从中心这一颗数起。

<<< @/public/tinyzero/tinyzero/board.py#line

这里用行列分别检查边界。若只在动作编号上加 1，I1 的下一个编号会是 A2，看似相邻的两个数字却在棋盘两侧。`_line` 还有个用途，传入空点和假定的颜色，就能回答“在这里落子会不会赢”。

## 3. 写操作要能退回去

<<< @/public/tinyzero/tinyzero/board.py#move

从上往下跟一遍 `play`。坐标合法、对局仍在进行、落点为空，这三件事都成立后才改棋盘。先保存落子的颜色，因为一旦动作进入棋谱，`turn` 就变了。最后一手恰好填满棋盘又连五时，先判胜。

撤回只需删去棋谱末尾，清掉对应格子，恢复进行中。为什么能直接把结果改回 `None`？因为 `play` 禁止终局后继续走，合法棋谱删掉最后一手，剩下的一定是未完局面。

<<< @/public/tinyzero/code/board.py#rewind

```text
结果 -1 可走 0
连线 B5 C5 D5 E5 F5
撤回 F5
撤回 D4
E5 已经有棋子
```

这里撤回两次才回到开头。网页「悔棋」把人和电脑的两手一起撤掉，底层一次 `undo()` 只负责一颗子。

## 动手实验 · 从中间补一颗

<<< @/public/tinyzero/code/board.py#cases

```text
横 1 5
竖 -1 5
主斜线 1 5
副斜线 1 5
长连 1 6
```

把最后一题的 D9 改成 G9，运行这一格。A9 到 C9 有三颗，E9 到 G9 也有三颗，中间缺一个点。预期输出变成 `长连 None 0`。再改回 D9，确认左右能接起来。你刚刚写出了一个能区分“总数够了”和“连续够了”的测试。

::: warning 常见误区
`None` 表示继续，`0` 表示和棋。两者在 `if result` 中都算假。对局循环用 `result is None`，否则下到和棋还会要求玩家走下一手。
:::

## 本章结论

一份可回放的动作序列，加上只能合法推进的棋盘，就足以支撑后面的试棋。以后每做完一次模拟，都可以用原棋谱检查棋盘有没有被改坏。

## 检查理解

**黑棋下在已有白子的 E5，能先把动作加入棋谱，再抛错吗？**

<details><summary>参考答案</summary>

不能。棋谱长度已经改变，轮到谁走也跟着变了。实验同时检查异常和原棋谱是否相同，能抓住这种只改了一半的错误。

</details>

**目前棋盘有六颗黑子连成一线，是否判胜？**

<details><summary>参考答案</summary>

本书使用自由规则，连续五颗及以上都赢。若要改成恰好五颗才赢，判胜和预测胜点必须一起使用新规则。

</details>

## 参考资料

- [AlphaGo-Zero-Gobang 的棋盘设计](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/Board.md)
- [TinyZero 棋盘测试](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/tests/test_board.py)

裁判已经能回答“这一步能不能赢”。下一步，把这个问题交给两个不同的玩家。 [第 2 章 · 为什么它不堵四 →](./players.md)
