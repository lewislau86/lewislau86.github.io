---
title: "8.10 · 学习率调度"
description: "按十二次更新手算线性预热和余弦衰减，再用倒序实验、断点恢复与变化目标检查学习率顺序何时影响终点。"
pageClass: math-book
outline: 2
---

# 8.10 · 学习率调度

[全书目录](./index.md) · [上一节](./hyperparameter-optimization.md) · [术语表](./glossary.md) · [下一节](./entropy.md)

::: tip 本章学习目标
能按实际更新编号实现预热与余弦衰减，推导误差乘积，解释顺序无关的前提，并检查恢复训练是否错位。

**前置：** [8.2 梯度下降](./gradient-descent.md) · [8.9 超参数优化](./hyperparameter-optimization.md)。

**实践方式：** [learning-rate-schedules.ipynb](/math-for-llms/notebooks/learning-rate-schedules)（打开实验室可逐格运行） · <a href="/math-for-llms/code/learning-rate-schedules.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

第 5 步结束时保存了参数。第二天恢复训练，剩下 7 步。有人从第 6 个学习率接着用，有人重新预热。后者恰好得到更低的训练损失，能说它正确恢复了昨天的训练吗？

先把完整的十二步计划列出来。每一个学习率都对应一次实际参数更新，这样就能逐步比较两条运行记录。

## 1. 先约定编号，再画曲线 {#schedule}

记总更新数为 $T$，预热长度为 $W$，满足 $1\le W<T$。用 $\eta_{\max}$ 表示峰值，$\eta_{\min}$ 表示衰减终点。第 $k$ 次更新从 1 开始编号。前 $W$ 次线性预热（warmup），之后用半个余弦周期下降。

$$
\eta_k=\begin{cases}
\eta_{\max}k/W,&1\le k\le W,\\
\eta_{\min}+\dfrac{\eta_{\max}-\eta_{\min}}{2}
\left[1+\cos\!\left(\pi\dfrac{k-W}{T-W}\right)\right],&W<k\le T.
\end{cases}
$$

把 $k=W$ 代入，预热末次刚好到峰值。把 $k=T$ 代入，余弦为 $-1$，只剩下限。第一个学习率为 $\eta_{\max}/W$。如果实现采用从 0 开始的数组索引，第 $k$ 次更新对应下标 $k-1$。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/learning-rate-schedules.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/learning-rate-schedules.py" download>下载完整脚本</a>后运行 `python learning-rate-schedules.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/learning-rate-schedules.py)。
:::

<<< @/public/math-for-llms/code/learning-rate-schedules.py#schedule

```text
逐步学习率 0.0667 0.1333 0.2000 0.1946 0.1789 0.1550 0.1256 0.0944 0.0650 0.0411 0.0254 0.0200
```

![十二次更新里，第三次到达 0.2 的峰值，随后沿余弦曲线下降到 0.02。](/math-for-llms/figures/learning-rate-schedules.svg)

从第一个点开始数。预热包含到达峰值的那一步，后面还有九次更新。余弦在两端较平，中间下降得快。若误把总步数 $T$ 放在进度的分母上，最后一点就到不了下限。

预热给训练初期较小的位移预算，便于在参数、梯度统计快速变化时限制单步影响。后段降低学习率可以减小[随机梯度注入的噪声](./stochastic-optimization.md#noise)。两者都有代价，过长预热会消耗有限更新次数，过早衰减会削弱后续学习。

## 2. 曲线落到两个参数上会怎样？ {#product}

回到第八章开头的读数目标 $f(x,y)=[(x-2)^2+9(y-1)^2]/2$，从原点出发。每次把当前学习率分别乘上两个方向的梯度。

<<< @/public/math-for-llms/code/learning-rate-schedules.py#train

对于曲率为 $h$ 的方向，误差满足 $e_k=(1-h\eta_k)e_{k-1}$。把递推展开，

$$
e_T=e_0\prod_{k=1}^T(1-h\eta_k).
$$

纵向 $h=9$。当学习率超过 $1/9$ 时，因子变负，参数会跨过目标。超过 $2/9$ 才会让这个方向的误差绝对值放大。我们的峰值为 0.2，落在两个阈值之间。

```text
步  6  学习率 0.15500  纵向因子 -0.39500  损失 0.262122
步  7  学习率 0.12563  纵向因子 -0.13066  损失 0.199947
步  8  学习率 0.09437  纵向因子 +0.15066  损失 0.163981
```

<MathSteps lesson="learning-rate-schedules" title="逐步核对学习率和纵向误差的符号">先检查第 1、3、12 步的学习率，再从第 7 步走到第 8 步。纵向因子变正以后，参数还会继续换边吗？</MathSteps>

若某一步恰好取 $\eta_k=1/h$，乘积中会出现零。在这个固定目标、无动量、无噪声的例子里，该方向此后将一直停留在最优位置。一般神经网络里不同方向会相互影响，不能指望一次命中后永久不动。

## 3. 把整条计划倒过来 {#reverse}

乘法可以交换顺序。若同一组学习率倒序使用，上面的误差乘积就不会变。保持起点、目标和总步数相同，只颠倒学习率序列。

```text
原顺序  第三步 0.855938  终点 0.120249
倒顺序  第三步 2.392925  终点 0.120249
```

第三步相差很远，第十二步却得到相同终点。对更一般的固定二次型，误差更新由矩阵 $I-\eta_k H$ 给出。它们都是同一个 $H$ 的多项式，彼此可交换，所以结论仍成立。

这也解释了为何只看终点会遗漏差异。若三步时就按验证成绩[提前淘汰候选](./hyperparameter-optimization.md#budget)，即使两个计划原本会走到同一点，也可能只保留其中一个。

现在只改一件事。让标量目标在前六步为 1，后六步为 3，两次运行保持目标顺序相同。更新变为 $x_k=(1-\eta_k)x_{k-1}+\eta_k a_k$。展开可见

$$
x_T=x_0\prod_{j=1}^T(1-\eta_j)+
\sum_{k=1}^T a_k\eta_k\prod_{j=k+1}^T(1-\eta_j).
$$

每次读数的权重取决于它当时和之后的学习率。调换学习率会把不同权重分配给不同目标。

```text
变化目标  原顺序参数 1.398605  倒顺序参数 2.031586
```

倒序计划在后半段给新目标留了更多调整空间。这个反例已经不需要引入非凸性。训练中的批次变化、动量和自适应状态也都会让更新顺序变得重要。

## 4. 恢复训练要怎样验收？ {#resume}

取原计划第 5 次更新后的参数作为断点。第一条分支从数组下标 5 开始，用完剩余七个学习率。第二条从下标 0 开始，重新使用前七个学习率。两条分支都走满十二步。

```text
恢复进度 0.120249  重启预热 0.036614
```

重启预热在这道题上恰好使训练损失更低。它重复用了一段较大的学习率，整个序列已经变了。验收恢复逻辑时，基准应是同一计划连续运行的参数和状态。脚本逐项检查了正确分支与连续运行的终点。

在实际训练里，先明确调度器的时间单位。若每四个微批累积出一次参数更新，按更新次数定义的预热只应在这次真正更新时前进一步。若计划按 token 计数，则要累积约定的有效 token 数。恢复时至少核对以下信息。

| 保存的状态 | 丢失后的直接影响 |
| --- | --- |
| 模型与优化器状态 | 参数起点或下一步的动量、尺度变化 |
| 已完成更新数与计划参数 | 下一次学习率错位 |
| 数据位置和随机状态 | 看到不同批次或不同随机掩码 |
| 未完成的累积梯度 | 从微批中途恢复时改变整批更新 |

## 5. 训练终点还没定时 {#wsd}

余弦衰减从一开始就使用总步数。若训练到一半才决定延长预算，直接增大 $T$ 会改变当前进度，下一步学习率可能向上跳。可以先记录当前值，再明确如何接入新的衰减段。

另一种安排是预热、稳定、衰减（warmup–stable–decay，WSD）。预热后保持一段稳定学习率，在计划结束前单独进入衰减阶段。这样可以从同一个稳定阶段的检查点分别接出不同长度的收尾训练。比较成本时，公共前缀和各个分支消耗的 token 都要说清楚。

**动手检查。** 保持总步数和峰值不变，把预热改为 4 次，并将峰值断言的数组下标改成 3。运行前先预测第一次更新的学习率和最后一次的学习率哪一个会改变。

::: warning 常见误区
- 调度器打印的下一步学习率可能与刚刚用过的值不同。日志要标明记录时机。
- 相同平均学习率不能保证误差乘积相同，即使在本节的固定二次型上也是如此。
- 重启预热改变了训练方案。偶然得到更低损失无法证明恢复逻辑正确。
:::

## 本章结论

第八章从曲率允许走多远开始，最后把步长放回时间轴。面对一条训练曲线，可以依次追问目标和约束是什么、梯度怎样抽样、优化器保留了哪些状态、每次更新实际用了多少学习率。下一章将转向语言模型损失本身的数学含义。

## 检查理解

<details><summary>1 · 为什么第一步学习率不等于零？</summary>

本节从更新编号 1 开始，第一步取峰值的三分之一。若从零开始必须明确零是否真的用于一次更新。

</details>

<details><summary>2 · 余弦进度的分母为什么是 9？</summary>

预热结束于第 3 步，从该点到第 12 步还剩 $12-3=9$ 个更新间隔。

</details>

<details><summary>3 · 纵向误差在哪些步反号？</summary>

第 2 到第 7 步的学习率都超过 $1/9$，其余各步低于这个阈值。

</details>

<details><summary>4 · 为什么倒序在固定目标上不改变终点？</summary>

各方向的误差都是一组标量因子的乘积，调换乘法顺序不会改变结果。

</details>

<details><summary>5 · 平均学习率相同就会到同一点吗？</summary>

不会。两步乘积还含 $h^2\eta_1\eta_2$，仅固定两者之和并不能确定它们的积。

</details>

<details><summary>6 · 从第五步结束的断点恢复，下一步学习率是多少？</summary>

下一次是第 6 步，数组下标为 5，对应 0.155。

</details>

<details><summary>7 · 每次更新累积四个微批，十二次更新要几个完整微批？</summary>

在没有跳过更新且每次都累积满的条件下，需要 48 个微批。

</details>

<details><summary>8 · 变化目标实验中，为什么后面的学习率会影响早期读数？</summary>

早期读数的贡献在每次后续更新时都要乘上 $1-\eta_j$，所以保留比例由后续序列决定。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/10-Learning-Rate-Schedules/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/10-Learning-Rate-Schedules/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/10-Learning-Rate-Schedules/exercises.ipynb)。
- 站内延伸：[8.5 随机优化](./stochastic-optimization.md) · [8.7 自适应学习率](./adaptive-learning-rates.md)。

下一节读 [9.1 熵](./entropy.md)，用甲乙词元的概率算出一段文字平均可以压缩到多短。
