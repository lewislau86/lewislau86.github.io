---
title: "第 17 章：为什么搜索还在教它走 B7"
description: "B7 的搜索票数超过模型原先给它的权重，搜索目标就会鼓励它。终局负分直接监督的是价值头。"
pageClass: tinyzero-course
---

# 第 17 章：为什么搜索还在教它走 B7

[全书目录](./index.md) · [第 16 章 · 和棋也值得鼓励吗](./advantage.md) · [第 18 章 · 给四连加分会怎样](./reward-shaping.md)

::: tip 本章学习目标
- 从同一份权重生成示范、采样和搜索三类训练信号。
- 对照分数偏导与参数更新后的真实概率。

**前置**　[第 16 章 · 和棋也值得鼓励吗](./advantage.md)

**实践方式**　[learning-signals.ipynb](./notebooks/learning-signals.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

黑棋走 B7 输了，训练时这一步的概率却上升。先把优化器放在一边，找到送进策略头的那张答题卡。

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/learning-signals.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/learning-signals.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/learning-signals.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 把老师的答案拆开

<<< @/public/tinyzero/code/learning-signals.py#step1

```text
B7 分数 -0.06737 票数 1
H6 分数 -0.27398 票数 0
```

第 8 章用了 12 次模拟。B7 分到 $1/12$，H6 分到 0。价值头收到黑方的 −1，策略头收到这份票数。先在纸上把两个目标分两列写开。

## 2. 给策略一次自己选择的机会

本章给示范组的答案是裁判确认的 H6。采样组直接从合法策略抽 32 次，后续由规则玩家完成。搜索组完整保留原来的票数。三种目标各自回答什么问题？

<<< @/public/tinyzero/code/learning-signals.py#step2

```text
首个样本 C1 -1 批内黑胜 0
```

| 信号 | 对第 $j$ 个分数的偏导 | 分母 |
| --- | --- | --- |
| 示范 | $p_j-\mathbf 1[j=H6]$ | 合法点 |
| 策略采样 | $G(p_j-\mathbf 1[j=a])$ | 合法点 |
| 搜索 | $q_j-\pi_j$ | 全部 81 格 |

$q$ 沿用[第 6 章](./two-heads.md#gradient)训练时的归一化。B7 的偏导约为 $0.01184-0.08333=-0.07149$。梯度下降会沿着相反方向走。

[![示范压低 B7、鼓励 H6，搜索票数给出的局部分数更新方向恰好相反。](/tinyzero/figures/signals.svg)](/tinyzero/figures/signals.svg)

先竖看 H6。示范给它满分，搜索没给它一票。再横看单次采样，黑方抽到 C1 后输棋，另外两格都受到间接鼓励。接下来要检查这些局部方向怎样影响整个网络。

## 3. 再看写回参数后的概率

::: details 展开代码 · 复制四个学生，只改变损失

<<< @/public/tinyzero/code/learning-signals.py#step3

:::

```text
示范 B7 梯度 +0.02586 概率 0.02586 → 0.02503
示范 H6 梯度 -0.97897 概率 0.02103 → 0.02408
单次采样 B7 梯度 -0.02586 概率 0.02586 → 0.02637
单次采样 H6 梯度 -0.02103 概率 0.02103 → 0.02199
批量采样 B7 梯度 -0.02586 概率 0.02586 → 0.02598
批量采样 H6 梯度 -0.02103 概率 0.02103 → 0.02119
搜索 B7 梯度 -0.07149 概率 0.02586 → 0.02776
搜索 H6 梯度 +0.00964 概率 0.02103 → 0.02107
```

[![从相同起点更新，示范使 H6 的概率增加约 0.00304，搜索使它增加约 0.00004。](/tinyzero/figures/learning-signals.svg)](/tinyzero/figures/learning-signals.svg)

搜索组 H6 的分数偏导为正，合法概率却从 0.02103 略升到 0.02107。看起来矛盾，是因为一次更新同时改变了共享层、其他分数和归一化分母，价值损失也经过共享层。偏导描述的是固定其他分数时的局部变化。

单次采样组抽中 C1 并输掉，未选中的 B7 和 H6 都得到了负的分数偏导。这条反馈没有单独点名真正的胜点。

## 动手实验

把搜索组损失里的价值项暂时去掉，其他条件保持不变。比较策略分数偏导和更新后的合法概率，找出哪一列会随共享层的梯度改变。

::: warning 常见误区
32 次抽样里没有胜局只能说明这批数据缺少正样本。把示范动作硬塞进这批样本，会改变对策略梯度的解释。
:::

## 本章结论

B7 的搜索票数超过模型原先给它的权重，搜索目标就会鼓励它。终局负分直接监督的是价值头。

## 检查理解

**如果搜索给 H6 全部票，策略目标会怎样？**

<details><summary>参考答案</summary>

目标变成 H6 的独热分布。与示范组比较时还要统一合法掩码和价值项。

</details>

**为什么同时打印初始分数和更新后概率？**

<details><summary>参考答案</summary>

前者用于解释偏导，后者才体现本次参数更新对落子行为的实际影响。

</details>

## 参考资料

- [第 8 章 · 两列标签](./self-play.md#targets)
- [数学底座 · 交叉熵的梯度](../math-for-llms/cross-entropy.md#gradient)

[第 18 章 · 给四连加分会怎样 →](./reward-shaping.md)
