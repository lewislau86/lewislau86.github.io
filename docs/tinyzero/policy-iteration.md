---
title: "第 20 章：和自己下棋，谁在教谁"
description: "重新下棋改变了访问的局面，重新分析可以固定局面单独观察老师的变化。两者都没有保证新标签更好。"
pageClass: tinyzero-course
---

# 第 20 章：和自己下棋，谁在教谁

[全书目录](./index.md) · [第 19 章 · 多想几步能发现 H6 吗](./exploration.md) · [第 21 章 · 关掉搜索，还能下对吗](./search-distillation.md)

::: tip 本章学习目标
- 冻结每代模型并保留原始对局与标签。
- 在相同旧局面上重搜，分清目标变化和局面变化。

**前置**　[第 19 章 · 多想几步能发现 H6 吗](./exploration.md)

**实践方式**　[policy-iteration.ipynb](./notebooks/policy-iteration.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

把一份旧考卷交给昨天和今天的自己。假如今天给出的答案变了，如何判断原因是棋手变了，还是今天出的题更简单？

<TinyZeroMap active="search-budget" />

::: info 实验代码
<a href="/tinyzero/standalone/policy-iteration.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/policy-iteration.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/policy-iteration.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 先封存原来的 42 手

<<< @/public/tinyzero/code/policy-iteration.py#step1

```text
旧棋谱 42 手，原标签 -1
```

一轮近似策略迭代可以写成两步。先让搜索根据当前模型产生分布 $\pi_k=\mathrm{Search}(s,\theta_k)$，再拟合这些分布和终局结果，得到下一代 $\theta_{k+1}$。老师是当前网络配上搜索，学生是更新后的网络。有限搜索和有限拟合都可能出错。

[![同一个新版网络可以重新自弈生成新棋谱，也可以回到旧局面重新搜索。](/tinyzero/figures/reanalyse.svg)](/tinyzero/figures/reanalyse.svg)

如果要问“同一道题，新老师改答案了吗”，沿右路走。左边从空盘开局，连会遇到哪道题都可能改变。下面分别跑一遍。

## 2. 每代从空盘重下

<<< @/public/tinyzero/code/policy-iteration.py#step2

```text
0 长度 42 覆盖点 63 平均熵 2.474
1 长度 59 覆盖点 67 平均熵 1.446
2 长度 40 覆盖点 50 平均熵 1.239
```

每一代独立保存权重副本，固定对局随机数、每手 12 次模拟，一盘后抽 16 批训练。这里用种子 7 追踪一个实例。覆盖点数指整盘里曾经分到票的动作编号数量。目标熵按每手 $H(\pi)=-\sum_{\pi_a>0}\pi_a\log\pi_a$ 求平均。

第 0 代用了 42 手，下一代用了 59 手。两盘的第 41 手即使编号相同，网络看到的棋盘也很可能不同。票更集中了，可能是棋形简单了，也可能是网络偏爱少数点。

## 3. 把新网络带回旧局面 {#reanalyse}

<<< @/public/tinyzero/code/policy-iteration.py#step3

```text
0 H6 票数 0 距离 0.000
1 H6 票数 0 距离 0.083
2 H6 票数 0 距离 0.250
```

[![固定前 40 手，三次搜索相对原搜索的总变差距离依次为 0、0.0833、0.25。](/tinyzero/figures/policy-iteration.svg)](/tinyzero/figures/policy-iteration.svg)

重新分析（Reanalyse）时保留原来的前 40 手、随机数和搜索预算，只更换评估网络。用总变差距离衡量要挪动多少概率质量才能让两份分布一致。

$$
D_{\mathrm{TV}}(p,q)=\tfrac12\sum_a|p_a-q_a|.
$$

移动一票会使一个格子减一票、另一个加一票，所以要除以二。第二代和原分布相差四分之一，相当于 12 票里的 3 票换了位置。H6 仍然没有得到一票。旧盘黑负的事实当然也还在。

## 动手实验

把第三格的重搜预算改为 64。把第 0 代复现断言留给原预算，另存高预算结果。先比较同一代的两种预算，再比较同一预算的不同代。

::: warning 常见误区
把重搜目标直接覆盖到原始记录上，会失去当时做出决策的依据。保留来源版本、预算和实际终局三个字段。
:::

## 本章结论

重新下棋改变了访问的局面，重新分析可以固定局面单独观察老师的变化。两者都没有保证新标签更好。

## 检查理解

**熵降低意味着答案更准确吗？**

<details><summary>参考答案</summary>

即使全票投给错误落点，熵也能降到零。还需裁判或独立对局。

</details>

**为什么深复制再更新？**

<details><summary>参考答案</summary>

同一对象更新后，所谓的旧版也会一起变化，无法再现原始分布。

</details>

## 参考资料

- [第 9 章 · 训练循环](./training.md)
- [深度强化学习 · 自我对弈](../deep-rl/marl-self-play.md)
- [MuZero Unplugged · Reanalyse](https://arxiv.org/abs/2104.06294)

[第 21 章 · 关掉搜索，还能下对吗 →](./search-distillation.md)
