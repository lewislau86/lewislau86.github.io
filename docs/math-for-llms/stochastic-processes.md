---
title: "6.6 · 随机过程"
description: "逐步揭开六次采样，枚举所有前缀检验鞅与停止规则，再用条件中心化连接相关生成和连续时间模型。"
pageClass: math-book
outline: 2
---

# 6.6 · 随机过程

[全书目录](./index.md) · [上一节](./concentration-inequalities.md) · [术语表](./glossary.md) · [下一节](./markov-chains.md)

::: tip 本章学习目标
能区分过程与样本路径，按当前信息构造条件预测，检验有界停时，并说明随机游走、泊松过程与布朗运动的区别。

**前置：** [6.4 期望与矩](./expectation-and-moments.md) · [6.5 集中不等式](./concentration-inequalities.md)。

**实践方式：** [stochastic-processes.ipynb](/math-for-llms/notebooks/stochastic-processes)（打开实验室可逐格运行） · <a href="/math-for-llms/code/stochastic-processes.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

桌上扣着六张写有甲或乙的纸条，每张独立生成，甲的概率为 0.6。你要预测六张里一共有多少个甲。每翻一张，允许更新一次预测。你可以选择在第一次见到甲时锁定预测，也可以一直等到第六张。

如果有人总挑预测最高的时刻停下，他的平均预测会更高吗？这个问题的关键在于，他在决定停下的那一刻，手里能看见哪些信息。

## 1. 一条记录和一整个过程 {#process}

将第 $i$ 张是否为甲记成 $X_i$，已看到的甲数为 $S_t=\sum_{i=1}^t X_i$，从 $S_0=0$ 开始。随机过程（stochastic process）是同一概率空间上一族按时间排列的随机变量。固定时刻 $t$，$S_t$ 有自己的分布。固定完整结果 $\omega$，$t\mapsto S_t(\omega)$ 就是一条样本路径。

这里时间取 $0,1,\ldots,6$，状态取非负整数。换两个维度就能分清几类常见过程。

| 时间 | 状态 | 例子 |
| --- | --- | --- |
| 离散 | 离散 | 逐步累计甲的次数 |
| 离散 | 连续 | 每次训练更新后的实值参数 |
| 连续 | 离散 | 截止某一时刻到达的请求数 |
| 连续 | 连续 | 用布朗运动描述的连续扰动 |

实验把全部 $2^6$ 条路径列出来。恰有 $k$ 个甲的一条指定路径权重为 $0.6^k0.4^{6-k}$。枚举已经区分顺序，每一行无需再乘排列数。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/stochastic-processes.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/stochastic-processes.py" download>下载完整脚本</a>后运行 `python stochastic-processes.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/stochastic-processes.py)。
:::

```text
路径数 64  总概率 1
```

## 2. 已经看过的前缀能告诉我们什么？ {#filtration}

翻开两张看到甲乙，还剩四张未揭开。与这个前缀相容的有 16 条路径。凡是只靠前两张就能判定真假的事件，例如“前两张里有一个甲”，都属于此刻的信息集 $\mathcal F_2$。事件“最后一张是甲”仍不在其中。

每多翻一张，已有的信息都保留下来，

$$
\mathcal F_0\subseteq\mathcal F_1\subseteq\cdots\subseteq\mathcal F_6.
$$

这样一列递增的 σ 代数称为滤过（filtration）。若过程在时刻 $t$ 的值只用 $\mathcal F_t$ 中的信息就能确定，称它适应这个滤过。已经出现的甲数 $S_t$ 适应它，完整六张里的最大连续甲数通常要等到以后才知道。

现在构造对最终总数 $S_6$ 的条件预测。已看过的部分直接计数，未知部分按每张 0.6 加上去。

$$
M_t=E[S_6\mid\mathcal F_t]=S_t+(6-t)p.
$$

<<< @/public/math-for-llms/code/stochastic-processes.py#forecast

```text
核对前缀 127 个  甲乙之后 3.40
```

对甲乙这个前缀，预测是 $1+4\times0.6=3.4$。脚本还从另一条路验算，把每条相容路径的最终总数乘路径权重，加总后除以这个前缀的概率。空前缀到长度 6 一共 $1+2+4+8+16+32+64=127$ 个前缀，全部用分数精确比较。

## 3. 为什么预测会上下动，平均却不偏？ {#martingale}

再翻一张，若是甲，已见计数加 1，未揭开部分的期望少了 0.6，净增加 0.4。若是乙，计数不动，预测减少 0.6。已知当前全部信息，下一次变化的条件期望正好是零，

$$
E[M_{t+1}-M_t\mid\mathcal F_t]
=0.6\times0.4+0.4\times(-0.6)=0.
$$

一个适应当前滤过、各时刻可积且满足 $E[M_{t+1}\mid\mathcal F_t]=M_t$ 的过程称为鞅（martingale）。这个条件比“每个时刻均值都相等”更强。它要求对每段已知历史，下一步的平均预测都等于当前预测。

![揭开甲乙甲甲乙甲时，已见甲数只升不降，终点预测会随新信息上升或下降，最后两个读数重合。](/math-for-llms/figures/stochastic-processes.svg)

看第二步，已见甲数仍为 1，但终点预测从 4 降到 3.4，因为一个原本有机会出现甲的位置已经确定为乙。两条线最后相遇，意味着此时已经没有未知位置。

<MathSteps lesson="stochastic-processes" title="一张一张翻开，更新对终点的预测">先只看前缀，心算下一步可能的两个值，再点下一步。这里固定展示一条路径。</MathSteps>

```text
步 0  已见 0  预测 3.6
步 1  已见 1  预测 4.0
步 2  已见 1  预测 3.4
步 3  已见 2  预测 3.8
步 4  已见 3  预测 4.2
步 5  已见 3  预测 3.6
步 6  已见 4  预测 4.0
```

这条构造可以推广。给定任一可积终点量 $Y$，令 $M_t=E[Y\mid\mathcal F_t]$，由全期望的塔式性质，再向前一层取条件期望就回到 $M_{t-1}$。这叫作 Doob 鞅。若 $Y$ 是独立输入的函数，每次揭开一个输入造成的条件预测范围可以由替换该输入的影响控制，这就是[有界差分方法](./concentration-inequalities.md#budget)的出发点。

## 4. 第一次看到甲就停，能提高预测吗？ {#stopping}

令 $\tau$ 为首次见甲的时刻，六张都没见到就取 6。只看前 $t$ 张就知道是否已经停下，即 $\{\tau\le t\}\in\mathcal F_t$。满足这个信息条件的随机时刻叫停时（stopping time）。

有界停时下的可选停止定理给出 $E[M_\tau]=E[M_0]$。在本例里，证明只用把停止前走过的增量写出来。

$$
M_\tau=M_0+\sum_{t=1}^6
\mathbf1_{\{\tau\ge t\}}(M_t-M_{t-1}).
$$

是否会走到第 $t$ 步，在前一步结束时已经确定。对 $\mathcal F_{t-1}$ 取条件期望时，指示变量可以提到外面，后面的鞅增量平均为零。六项逐项求和，就得到结论。

<<< @/public/math-for-llms/code/stochastic-processes.py#stopping

```text
起点 3.600000  停止时 3.600000  事后最高 4.368768
```

最后一个数字怎么算出来的？先看完整条路径，再回头挑出这条路径上的最高预测。若只看到第一张甲，未来还可能出现更高值，当下无法知道此刻是否为全程最高。这种选择用了未来信息。若停时没有统一上界，也需要额外的可积性或一致可积性等条件才能交换极限与期望。

## 5. 恢复上下文后，怎样消除漂移？ {#drift}

独立情形里 $S_t-tp$ 是一个中心化随机游走（random walk），每步增量为 $X_t-p$。恢复 [6.3 的条件表](./joint-distributions.md#joint) 后，若上一位为甲，下一位甲的概率升到 0.8，若上一位为乙，则降到 0.3。继续每次减 0.6 会发生什么？

```text
前缀 空  固定中心漂移 +0.00  条件中心漂移 0.00
前缀 甲  固定中心漂移 +0.20  条件中心漂移 0.00
前缀 乙  固定中心漂移 -0.30  条件中心漂移 0.00
```

令 $p_t=P(X_t=1\mid\mathcal F_{t-1})$。只要使用正确的条件概率，就能把累计计数拆成两部分，

$$
S_t=\sum_{i=1}^t p_i+\sum_{i=1}^t(X_i-p_i).
$$

第一部分在每步揭开前已经能算出该步贡献，第二部分是鞅。这里并未要求各步独立。若用模型估计的概率代替真实条件概率，残差是否仍有系统偏差就成了一个可以检验的模型问题。

## 6. 把离散时钟换成连续时钟 {#time}

若观察的是请求到达次数 $N(t)$，一个常用基准是速率 $\lambda>0$ 的齐次泊松过程。它从零开始，不相交时间段的增量独立，长度为 $h$ 的区间内到达次数服从 $\operatorname{Poisson}(\lambda h)$。所以等待首次到达超过 $h$ 的概率，就是在这段时间内一次也没有到达的概率 $e^{-\lambda h}$。独立地按概率 $r$ 保留每个到达，保留过程的速率变为 $r\lambda$。

若状态是连续值，标准布朗运动 $B_t$ 从零出发，有连续样本路径和独立增量，$B_{t+h}-B_t$ 服从均值为零、方差为 $h$ 的正态分布。将总长度 $T$ 切成 $n$ 段，每段时间缩为 $T/n$，典型变化的尺度却是 $\sqrt{T/n}$。所有增量平方之和的期望为 $T$，方差为 $2T^2/n$，于是随划分加细在均方意义下趋近 $T$。

最后再区分两个常被混用的概念。严格平稳要求任意有限组时刻的联合分布在整体平移后不变。遍历性关心能否沿一条足够长的路径恢复总体统计量。例如开头抽一次甲或乙，此后永远重复它，这个过程平稳，但一条路径上的甲频率只能为 0 或 1，无法恢复总体概率 0.6。

::: warning 常见误区
- 单条样本路径会明显上升或下降。判断鞅要按每段已知历史检查下一步条件期望。
- 在所有路径上取平均要按路径概率加权。只有等可能时才可以直接除以路径数。
- 事后报告最佳检查点和预先规定停止规则使用的信息不同，解释结果时要说明选择方式。
:::

## 本章结论

随机过程把每一步的可用信息和未来变化分开。用当前信息预测固定的终点量会得到鞅。合法的有界停止规则保留它的平均值，事后选择则可能改变结果。对于依赖上下文的序列，条件概率决定了每一步应减掉的可预测部分。

## 检查理解

<details><summary>1 · 为什么有 64 条完整路径，却有 127 个前缀？</summary>

完整路径全长为 6，前缀还包括长度 0 到 5 的各层。总数为 $\sum_{i=0}^6 2^i=127$。

</details>

<details><summary>2 · 看到甲乙以后再见甲，终点预测变成多少？</summary>

已有两个甲，剩余三次的期望为 1.8，合计 3.8。

</details>

<details><summary>3 · 已见计数本身是鞅吗？</summary>

在独立试验中，每步计数条件期望增加 0.6。减去 $0.6t$ 后才得到鞅。

</details>

<details><summary>4 · 从开头到第六步都没看到甲，按本节规则何时停？</summary>

在第六步停，终点预测为零。这条路径也按自己的概率进入平均。

</details>

<details><summary>5 · 为什么事后挑最高点不满足这里的停时要求？</summary>

判断当前是否已经见到全程最高预测往往要看尚未揭开的结果，不能只靠当前信息决定。

</details>

<details><summary>6 · 上一位是乙，仍减 0.6 时平均会漂移多少？</summary>

条件成功概率为 0.3，所以增量均值为 $0.3-0.6=-0.3$。

</details>

<details><summary>7 · 每分钟平均到达两个请求，按齐次泊松过程一分钟没有请求的概率是多少？</summary>

参数为 2，零次概率为 $e^{-2}\approx0.135335$。

</details>

<details><summary>8 · 平稳是否足以保证时间平均恢复总体均值？</summary>

不够。先随机选一个状态再永久保持的过程平稳，一条路径只会看到那个固定状态。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/06-Stochastic-Processes/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/06-Stochastic-Processes/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/06-Stochastic-Processes/exercises.ipynb)。
- 回看 [全方差与条件均值](./expectation-and-moments.md#total) · [常见分布](./common-distributions.md)。

下一节保留上一位词元，把所有后续预测写成同一张转移矩阵的幂。[6.7 马尔可夫链 →](./markov-chains.md)
