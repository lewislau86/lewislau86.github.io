---
title: "第 13 章：输棋该怪哪一步"
description: "这盘棋有 39 手让白方立即取胜，H6 能抢先赢，F5 留待续弈。相同的终局标签不足以给每一手定责。"
pageClass: tinyzero-course
---

# 第 13 章：输棋该怪哪一步

[全书目录](./index.md) · [第 12 章 · 把自己的 AI 放进浏览器](./export.md) · [第 14 章 · 明明能赢，为什么越练越悲观](./policy-value.md)

::: tip 本章学习目标
- 从第 8 章的棋谱找回第 41 手，分清回报和落子的责任。
- 穷举一步分支，算出选错 B7 的代价。

**前置**　[第 8 章 · 自己给自己出题](./self-play.md)

**实践方式**　[credit-assignment.ipynb](./notebooks/credit-assignment.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

把[第 8 章的第一盘棋](./self-play.md#targets)交给两个人批改。一个人看终局，给黑方所有落子写上 −1。另一个人只看倒数第二手，圈出了 B7。谁能告诉我们下次该改哪里？

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/credit-assignment.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/credit-assignment.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/credit-assignment.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 第一手也有罪吗？

把回报固定为黑胜 $+1$、白胜 $-1$、和棋 $0$。中途没有奖励，折扣因子取 1。第 $t$ 手的回报 $G_t=\sum_{k=t}^{T-1}r_{k+1}$ 只剩最后一项。先猜黑棋第一手和最后一手的标签会不会不同。

<<< @/public/tinyzero/code/credit-assignment.py#step1

```text
1 C5 空位 81 标签 -1
41 B7 空位 41 标签 -1
黑方胜点 H6
白方胜点 F5
```

C5 下完还有整盘棋可以改变。B7 下完，白方落在 F5 就能结束比赛。**终局给了相同的标签，两步棋留下的机会却不同。** 把最终得失追溯到具体决策，叫信用分配。

## 2. 把第 41 手拿回来 {#branches}

先别看胜负。黑棋斜线有 E3、F4、G5、I7，空在 H6。白方下一手能走 F5。轮到黑方，先救火还是抢先赢？

[![黑棋 H6 能接通斜线，F5 能封住白方，实战 B7 两者都错过了。](/tinyzero/figures/fork.svg)](/tinyzero/figures/fork.svg)

沿绿线从 E3 读到 I7，缺口在 H6。再沿蓝线从 E4 读到 I8，白方等的是 F5。橙色的 B7 落在两条线之外。

只替换这一步，保留前 40 手不变，这样的比较叫反事实复盘。试过一个点务必撤回，否则下一次测试会换成白棋。

::: details 展开代码 · 从同一个局面试遍所有走法

<<< @/public/tinyzero/code/credit-assignment.py#step2

:::

```text
B7 对方可胜 F5
F5 待续弈
H6 立即胜
```

看 `replies` 的含义。如果白方有胜点，说明它有能力惩罚黑棋。白方实际会不会选中它，要另问。F5 阻断眼前的威胁，裁判到此为止。

## 3. 一步走错到底损失多少？

<<< @/public/tinyzero/code/credit-assignment.py#step3

```text
分类 {'对方可胜': 39, '待续弈': 1, '立即胜': 1}
B7 遗憾 2
```

[![41 个落点中，39 个让白方有机会立即取胜，1 个需要续弈，1 个让黑方立即获胜。](/tinyzero/figures/credit-assignment.svg)](/tinyzero/figures/credit-assignment.svg)

用 $Q^*(s,a)$ 表示先走 $a$，随后双方都尽力争胜时黑方的回报。H6 当场拿到上界 $+1$。走 B7 后白棋能把结果压到下界 $-1$。因此这一步的遗憾是

$$
\max_a Q^*(s,a)-Q^*(s,\mathrm{B7})=1-(-1)=2.
$$

[![实战白方从 E4 到 I8 连五，改下 H6 后黑方从 E3 到 I7 连五。](/tinyzero/figures/endings.svg)](/tinyzero/figures/endings.svg)

对照两张终局图。左边要等白棋走完第 42 手才能判负，右边黑棋第 41 手就结束了比赛。

算这一个差值不必解完整盘棋。挡在 F5 的分支还没分出胜负，留给下一章续弈。

## 动手实验

在第二格的循环里保存每个落点对应的白方回复。统计能被 F5 直接击败的黑方落点。若统计到 41，检查是否在黑方落子前就查询了白方胜点。

::: warning 常见误区
空的回复列表有两种来历。黑棋已经赢了，或者双方都还需要再走。先检查终局，再判断下一手。
:::

## 本章结论

这盘棋有 39 手让白方立即取胜，H6 能抢先赢，F5 留待续弈。相同的终局标签不足以给每一手定责。

## 检查理解

**能给 C5 也记两分遗憾吗？**

<details><summary>参考答案</summary>

还缺其他首手的对照和最优续弈结果。原局输掉只提供了一条轨迹。

</details>

**把未知的 F5 填成零会怎样？**

<details><summary>参考答案</summary>

零在这套回报里表示确定和棋或均值为零。填零会凭空增加一条判断。

</details>

## 参考资料

- [第 1 章 · 判胜与撤回](./board.md)
- [深度强化学习 · 奖励和回报](../deep-rl/basics-rl-framework.md)
- [第 8 章 · 搜索目标与终局标签](./self-play.md#targets)

[第 14 章 · 明明能赢，为什么越练越悲观 →](./policy-value.md)
