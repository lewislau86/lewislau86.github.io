---
title: "第 5 章：让网络看懂局面"
description: "逐格核对换手前后的两张棋盘，用掩码让非法落点的概率严格为零。"
pageClass: tinyzero-course
---

# 第 5 章：让网络看懂局面

[全书目录](./index.md) · [上一章 · 把时间花在哪一手](./mcts.md) · [第 6 章 · 同时猜落点和胜负](./two-heads.md)

::: tip 本章学习目标
- 把棋谱编码成以当前行动方为第一层的张量。
- 用两个不同局面组成一个批次，验证每个局面独立归一化。

**前置**　[第 4 章 · 把时间花在哪一手](./mcts.md)

**实践方式**　[encoding.ipynb](./notebooks/encoding.md) 用 PyTorch 在本地或 Colab 运行，站内可编辑和下载。
:::

在第五行，四颗白子对黑棋是威胁，对白棋是机会。如果你要教同一个网络轮流执黑和执白，怎样让它每次都知道哪一排棋子是自己的？

<TinyZeroMap active="network" />

::: info 实验代码
<a href="/tinyzero/standalone/encoding.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/encoding.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/encoding.py`（使用虚拟环境里的 Python）。本章记录来自 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 把棋盘拆成两张透明纸

第一次用 PyTorch，先按[环境准备](./setup.md#install)装好训练依赖。这里仅用 CPU。把一张透明纸盖在棋盘上，描出所有己方棋子，再换一张描出对手的。每张纸上，有子标 1，空白标 0。两张都空的位置才可以落子。

[![黑方走 F5 后，原先的白棋四子移到己方通道，新下的黑子进入对方通道。](/tinyzero/figures/encoding.svg)](/tinyzero/figures/encoding.svg)

竖着读 A5 这一列。它在黑走前属于己方，白走前属于对方。再读 F5，起先两层都是 0，后来只在白棋的对方层出现。棋子没有移动，观察者换了。

<<< @/public/tinyzero/tinyzero/network.py#encode

先读 `encode`。单个局面的形状是 `[2, 9, 9]`，三个轴依次是阵营、行、列。`int(side != board.turn)` 的结果为 0 时写第一层，为 1 时写第二层。F5 是动作 41，除以 9 的商和余数分别为 4 与 5，恰好是从零开始的行列下标。

## 2. 用两份快照抓换手错误

<<< @/public/tinyzero/code/encoding.py#swap

```text
黑走前 己方 [1, 0, 0, 0, 0, 0, 0, 0, 0]
黑走前 对方 [0, 1, 1, 1, 1, 0, 0, 0, 0]
白走前 己方 [0, 1, 1, 1, 1, 0, 0, 0, 0]
白走前 对方 [1, 0, 0, 0, 0, 1, 0, 0, 0]
```

检查第二行和第三行，它们应该完全相同。黑棋刚走完，白棋的四颗子一颗也没变。第一行和第四行却差一个 F5。这对不对称的检查能发现两种错误，忘了换层，或者换了层却漏写新子。

现在把两份快照叠成一批。第一维变成样本编号。这里样本数和通道数碰巧都是 2，误把两个轴对调，打印形状也看不出来。可以额外加一份空棋盘，确认形状变成 `[3, 2, 9, 9]`。

## 3. 给非法位置一个极高分

网络最终给出 81 个原始分数，常叫作 logits。希望每行的合法位置概率之和等于 1。先试一个只有三格的例子，分数为 0、100、0，中间已经有子。若只把中间分数改成 0，三个指数都是 1，中间仍分到三分之一。把它改成负无穷，指数就是 0，剩下两格各得一半。

[![把非法位置的分数置零仍会分到三分之一，改成负无穷才会得到零概率。](/tinyzero/figures/mask.svg)](/tinyzero/figures/mask.svg)

只看中间一列。上面那次，指数运算把 0 变成了 1。下面那次，它的权重才消失，两边空位因此平分全部概率。

回头看 `masked`。它先把己方和对方相加，再压平行列，两层中任一层有子就会得到 `True`。最后沿每一行的 81 个位置做 softmax。

<<< @/public/tinyzero/code/encoding.py#mask

```text
形状 [2, 2, 9, 9] [2, 81]
E5 0.0000 F5 0.0137 总计 1.0000
E5 0.0000 F5 0.0000 总计 1.0000
```

E5 已被白棋占据，所以两行都是 0。第一行剩下 73 个点同分，F5 分到 1/73。第二行 F5 已经落子，概率也归零。

### 概率的分母里有谁？ {#mask}

[第 2 章的随机策略](./players.md#policy)给每个空位同样的机会。现在允许各点的原始分数 $\ell_a$ 不同，仍然只在合法动作集合 $A(s)$ 内分配概率。对合法的 $a$，用 [softmax](../math-for-llms/activation-functions.md#softmax) 得到

$$
P(a\mid s)=\frac{\exp(\ell_a)}{\sum_{b\in A(s)}\exp(\ell_b)}.
$$

集合外的概率直接定为 0。若 73 个合法点的分数都是 0，分母就是 73。现在只给 F5 加 $\ln 2$，它的权重变成 2，分母变成 $72+2=74$。预测它的新概率，再回到实验格，在调用 `masked` 前改第一行的第 41 号分数。第二个局面里的 F5 已被占用，即使给它同样的加分，概率也应保持为 0。

## 动手实验 · 改错一个轴

把 `masked` 最后一行的 `softmax(dim=1)` 临时改成 `dim=0`。先想想，这样 E5 会和谁比较？重跑函数定义和掩码实验。现在两盘棋的 E5 在相互竞争，偏偏两个分数都是负无穷，归一化会出现 `nan`。恢复原来的轴，确认所有断言重新通过。

Notebook 最后一格还会悔棋一次。看完 `撤回后棋盘 8 保存的快照 9`，再想想第 8 章要存一整盘样本时，为什么每一手都得留下自己那一刻的张量。

::: warning 常见误区
棋盘下满以后，所有位置都会被屏蔽。即使还有空位，已经连五的局面也无需选点。先问裁判是否终局，再调用网络。
:::

## 本章结论

一盘棋用两个通道表达相对阵营，动作编号仍从 A1 排到 I9。网络负责给分，棋盘负责约束能走的范围。

## 检查理解

**从样本中取 `x[0, 4, 5]`，1 一定表示黑子吗？**

<details><summary>参考答案</summary>

只有在黑方行动的单个局面里，它才表示黑子。白方行动时第一层代表白方。若 x 是批次，还要先选样本。

</details>

**为什么不用 `softmax` 之后再把占用点置零？**

<details><summary>参考答案</summary>

那样删掉的概率质量要重新分给合法点。若非法点独占高分，合法点还可能先发生下溢。提前屏蔽更直接。

</details>

## 参考资料

- [PyTorch · masked_fill](https://docs.pytorch.org/docs/stable/generated/torch.Tensor.masked_fill.html)
- [PyTorch · softmax](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.softmax.html)

现在网络有了输入，也有了合法的输出范围。下一步让它同时回答“走哪里”和“形势如何”。 [第 6 章 · 同时猜落点和胜负 →](./two-heads.md)
