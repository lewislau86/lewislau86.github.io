---
title: "第 18 章：给四连加分会怎样"
description: "普通加分能让输棋计划超过立即获胜。终局势为零时，势函数塑形给同一起点的所有完整回报加上相同常数。"
pageClass: tinyzero-course
---

# 第 18 章：给四连加分会怎样

[全书目录](./index.md) · [第 17 章 · 为什么搜索还在教它走 B7](./learning-signals.md) · [第 19 章 · 多想几步能发现 H6 吗](./exploration.md)

::: tip 本章学习目标
- 构造一条输棋也能拿高分的合法走法。
- 手算势函数塑形，验证不同奖励下学到的策略。

**前置**　[第 17 章 · 为什么搜索还在教它走 B7](./learning-signals.md)

**实践方式**　[reward-shaping.ipynb](./notebooks/reward-shaping.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

黑棋走 E1 立刻获胜。现在比赛增加一条规则，每次走完仍有两个胜点，奖励 1.2 分。你还愿意立刻结束吗？

<TinyZeroMap active="feedback" />

::: info 实验代码
<a href="/tinyzero/standalone/reward-shaping.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/reward-shaping.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/reward-shaping.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。 对照用初始化种子 7、17、27，方括号前为均值，括号内为最小值和最大值。
:::

## 1. 给同一盘棋开三张成绩单

第一行黑棋已有 A1 到 D1，第三行另有 A3 到 C3。白棋沿第四行推进。黑走 D3，就能同时威胁 E1 和 E3。我们约定白棋按脚本走 D4、E4，黑棋在开头就选一整条计划。

::: details 展开代码 · 一条长路和一条短路

<<< @/public/tinyzero/code/reward-shaping.py#step1

:::

```text
E1 1.0 1.0 0.9
D3 D4 E1 1.0 2.2 0.9
D3 D4 I2 E4 -1.0 1.4 -1.1
```

[![直接取胜拿一分，第三条计划两次领取四连奖后输棋，仍拿到一点四分。](/tinyzero/figures/plans.svg)](/tinyzero/figures/plans.svg)

沿最下面的棋谱数两个橙点。黑棋走 I2 时又领了一次奖，白棋却在下一手 E4 连五。比较右边三列，哪一种计分让这盘败局超过了立即胜？

每行依次打印胜负、加分后的总分、势函数塑形后的总分。最后一条路线在 D3 和 I2 后各得一次奖励，最后输掉，仍有 $-1+2\times1.2=1.4$ 分。直接赢只有 1 分。这条规则允许反复领取同一威胁的奖励。

## 2. 怎样给出中途反馈，又保持起点的排序？

固定黑方视角，本例的势 $\Phi$ 取双方胜点数之差乘 0.1，终局强制归零。加上 $F_t=\gamma\Phi(s_{t+1})-\Phi(s_t)$，展开求和。

$$
\sum_{t=0}^{T-1}\gamma^t F_t
=-\Phi(s_0)+\gamma^T\Phi(s_T)=-\Phi(s_0).
$$

本例取 $\gamma=1$，三条路线都减去 0.1。白方若按零和计分，要把整条回报一起换号。接下来给三条计划各一个可训练分数，对三种奖励分别最大化精确期望。

<<< @/public/tinyzero/code/reward-shaping.py#step2

```text
三条计划，训练 80 步
```

## 3. 看模型真的会不会拖延

<<< @/public/tinyzero/code/reward-shaping.py#step3

```text
胜负 训练分 0.976 [0.975, 0.977] 胜率 0.988 [0.988, 0.988]
胜负 漏胜 0.651 [0.056, 0.970] 胜局手数 2.293 [1.088, 2.940]
四连奖 训练分 2.157 [2.138, 2.168] 胜率 0.968 [0.954, 0.976]
四连奖 漏胜 0.985 [0.979, 0.989] 胜局手数 2.970 [2.956, 2.978]
势函数 训练分 0.876 [0.875, 0.877] 胜率 0.988 [0.988, 0.988]
势函数 漏胜 0.651 [0.056, 0.970] 胜局手数 2.293 [1.088, 2.940]
```

[![给四连加奖后，放弃立即取胜的概率从约 65% 上升到 99%，势函数组仍约为 65%。](/tinyzero/figures/reward-shaping.svg)](/tinyzero/figures/reward-shaping.svg)

漏胜指当场能赢却继续下的概率。胜局手数只在赢棋条件下统计，包含对手的回复。四连奖组几乎总会延迟结束。只计胜负时，两条赢棋路线同分，模型也没有理由一定选择最快的一条。

## 动手实验

把奖金从 1.2 改成 0.4。计算输棋路线的得分，再检查延迟获胜的计划是否仍比直接赢更合算。

::: warning 常见误区
本实验优化三条预先写好的计划，白方按固定脚本应对。它验证奖励如何改变选择，不能推出自由对局的胜率。
:::

## 本章结论

普通加分能让输棋计划超过立即获胜。终局势为零时，势函数塑形给同一起点的所有完整回报加上相同常数。

## 检查理解

**为什么 I2 也拿到奖励？**

<details><summary>参考答案</summary>

检查器只数落子后的威胁数量，没有检查威胁是否刚刚形成。

</details>

**期望胜率一样，手数一定一样吗？**

<details><summary>参考答案</summary>

不同长度的胜局可以有相同的终局分数。若关心速度，需要单独记录或明确改变目标。

</details>

## 参考资料

- [大模型后训练 · 过度优化](../post-training/rlhf/over-optimization.md)
- [数学底座 · 折扣回报](../math-for-llms/reinforcement-learning.md)

[第 19 章 · 多想几步能发现 H6 吗 →](./exploration.md)
