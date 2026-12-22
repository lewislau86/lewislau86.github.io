---
title: "8.7 · 自适应学习率"
description: "给不同算法输入同一串梯度，追踪 AdaGrad 与 RMSProp 怎样处理尖峰，再从一次方向翻转推导 Adam 的动量和偏差修正。"
pageClass: math-book
outline: 2
---

# 8.7 · 自适应学习率

[全书目录](./index.md) · [上一节](./optimization-landscape.md) · [术语表](./glossary.md) · [下一节](./regularization.md)

::: tip 本章学习目标
能逐坐标计算有效系数，区分二阶原点矩与曲率，解释 Adam 的状态、偏差修正和恢复训练所需的信息。

**前置：** [8.2 梯度下降](./gradient-descent.md) · [6.4 期望与矩](./expectation-and-moments.md)。

**实践方式：** [adaptive-learning-rates.ipynb](/math-for-llms/notebooks/adaptive-learning-rates)（打开实验室可逐格运行） · <a href="/math-for-llms/code/adaptive-learning-rates.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

训练日志里某个参数的梯度刚从 $+2$ 变成 $-2$，参数却还在变小。先别急着改符号。优化器保存了过去的梯度，今天看到的位移同时受到历史方向和历史尺度的影响。

回到两个读数的起点 $g=(-2,-9)$。用学习率 0.1 直接乘负梯度，再试试把每个分量先除以自己的绝对值加上 $\epsilon=10^{-8}$。

```text
梯度 -2  普通位移 0.200000  归一化位移 0.100000
梯度 -9  普通位移 0.900000  归一化位移 0.100000
```

归一化让第一步的大小几乎相同。接下来若某一项梯度突然放大八倍，应该让这次尖峰影响后面多少步？

## 1. 把每个坐标的历史记在分母里 {#scale}

先只写一个坐标。AdaGrad 从 $S_0=0$ 开始累加平方梯度，

$$
S_t=S_{t-1}+g_t^2,\qquad
\Delta x_t=-\frac{\eta}{\sqrt{S_t}+\epsilon}g_t.
$$

当基础学习率固定时，分母只会增大或保持不变。同样是第 1000 步，经常收到梯度的坐标可能已经积累很大分母，偶尔才出现非零梯度的坐标仍能保留较大的系数。对于恒为 1 的梯度，系数近似按 $1/\sqrt t$ 缩小。

RMSProp 改用指数移动平均 $v_t=\rho v_{t-1}+(1-\rho)g_t^2$，把上式的 $S_t$ 换成 $v_t$。展开递推，距今 $j$ 步的平方梯度权重为 $(1-\rho)\rho^j$。取 $\rho=0.5$ 便于手算，每多走一步，旧尖峰的贡献就减半。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/adaptive-learning-rates.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/adaptive-learning-rates.py" download>下载完整脚本</a>后运行 `python adaptive-learning-rates.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/adaptive-learning-rates.py)。
:::

<<< @/public/math-for-llms/code/adaptive-learning-rates.py#scale

给两个算法输入同一串 $1,1,1,8,1,1,1,1$，保持 $\eta=0.1$。这里特意固定输入，避免不同算法更新出不同参数后又改变下一步梯度。

```text
步 3  AdaGrad 系数 0.057735  RMSProp 系数 0.106904
步 4  AdaGrad 系数 0.012217  RMSProp 系数 0.017558
步 5  AdaGrad 系数 0.012127  RMSProp 系数 0.024457
步 6  AdaGrad 系数 0.012039  RMSProp 系数 0.033597
步 7  AdaGrad 系数 0.011952  RMSProp 系数 0.045039
步 8  AdaGrad 系数 0.011868  RMSProp 系数 0.058076
```

![第四步的尖峰压低了两个系数，后续的小梯度让 RMSProp 的系数逐渐恢复。](/math-for-llms/figures/adaptive-learning-rates.svg)

先看第四步两条线同时下探，再看之后四步的斜率。纵轴画的是乘在梯度前面的正系数。第四步要把读数乘以 8 才是位移的绝对值，所以系数变小和实际走得更远可以同时发生。

## 2. Adam 分别记住方向和尺度 {#adam}

Adam 维护两个状态，一阶矩 $m_t$ 累积带符号的梯度，二阶原点矩 $v_t$ 累积平方梯度。对向量参数，下面的平方、开根和除法都按分量计算。

$$
\begin{aligned}
m_t&=\beta_1m_{t-1}+(1-\beta_1)g_t,\\
v_t&=\beta_2v_{t-1}+(1-\beta_2)g_t^2,\\
\hat m_t&=m_t/(1-\beta_1^t),\qquad
\hat v_t=v_t/(1-\beta_2^t),\\
\Delta x_t&=-\eta\,\hat m_t/(\sqrt{\hat v_t}+\epsilon).
\end{aligned}
$$

平方梯度没有减去均值，因而不能直接当作方差。它也没有对梯度再求导，无法像[牛顿法](./second-order-methods.md#model)那样识别负曲率。若梯度一直等于 2，方差为零，二阶原点矩却是 4。

<<< @/public/math-for-llms/code/adaptive-learning-rates.py#adam

本例选 $\beta_1=0.8,\beta_2=0.9$，把记忆缩短到几步就能看见变化。梯度先连续三次为 2，然后连续四次为 $-2$，绝对值始终相等。这样分母经修正后保持不变，可以单独观察分子的影响。

```text
步 3  梯度  2  一阶矩 0.97600  位移 -0.100000
步 4  梯度 -2  一阶矩 0.38080  位移 -0.032249
步 5  梯度 -2  一阶矩 -0.09536  位移 +0.007092
```

第四步，$0.8\times0.976+0.2\times(-2)=0.3808$，分子仍为正。第五步，旧方向再衰减一次，新的负梯度终于占上风。参数反向的时刻由一阶矩过零决定。

<MathSteps lesson="adaptive-learning-rates" title="梯度换向后，参数还要走多久？">把进度停在第 3 步，然后一次前进一步。分别记下梯度变号、一阶矩变号和位移变号的步号。</MathSteps>

## 3. 偏差修正究竟修了什么？ {#bias}

初始状态为零时，展开一阶矩有

$$
m_t=(1-\beta_1)\sum_{j=1}^t \beta_1^{t-j}g_j.
$$

权重和为 $1-\beta_1^t$。若所有梯度有相同的期望，未经修正的期望就被这个数缩小了。除以权重和，可以把已经观察到的项重新归一化。二阶原点矩的修正理由相同。

```text
第八步  原始一阶矩 1.664456  修正后 2.000000
```

这一格把梯度重新固定为 2。第一步 $m_1=0.4$、$v_1=0.4$，修正后分别为 2 和 4，因此位移约为 $-0.1$。换成不断变化的梯度，修正后的结果仍是历史加权平均，不能消除方向滞后，也不能推出两个估计量的比值无偏。

$\epsilon$ 避免分母为零。当平方根比它小得多时，它还决定了实际缩放。把它挪到根号里面会改变小梯度下的结果，复现实验时要把公式和数值一起对照。

## 4. 回到真正反馈的梯度 {#feedback}

现在让两个坐标根据自己当前的位置重新计算梯度，分别为 $x-2$ 和 $9(y-1)$。两边从零开始，各自维护一对状态。使用和上面一致的 Adam 参数做 16 次确定性更新。

```text
目标 2  第十六步坐标 1.486326  末次位移 +0.078925
目标 1  第十六步坐标 1.152611  末次位移 +0.011491
```

第二个坐标已经越过 1，末次位移仍为正。可以在实验最后一格中打印每一步更新前的梯度和 $m$，找出两者首次异号的位置。这个现象说明了动量的滞后，无法由此比较不同优化器的总体优劣。

## 5. 大模型的状态放在哪里？ {#state}

设有 $P$ 个可训练参数，若一阶和二阶状态均以 32 位浮点数存储，这两项合计 $8P$ 字节。十亿个参数对应约 8 GB，尚未包括模型权重、梯度、主权重副本和激活。若分片保存，单设备负担还取决于状态如何分布。

恢复训练时除了模型参数，还要恢复 $m,v$、参与偏差修正的步号和学习率进度。只保留权重会让分母重新从零起算。另一个容易改变历史统计的选择是权重衰减放在何处，下一节会用同一对参数比较。

**动手检查。** 把第三格的一阶矩系数改为 0，保持二阶矩和输入序列不动。只重跑这一格，比较梯度与位移换向的步号。后面的常量检查使用了原系数，运行全部前先恢复原值。

::: warning 常见误区
- 自适应缩放仍需选择基础学习率。放大 $\eta$ 仍会直接放大当步位移。
- RMSProp 在这里未做偏差修正，早期系数甚至可以高于基础学习率。
- 只用当前梯度的符号检查 Adam 更新，可能把正常的动量滞后误判为程序错误。
:::

## 本章结论

把实际更新拆成基础学习率、历史方向和按坐标估计的尺度，便能分别解释尖峰恢复、方向滞后和初始偏差。调试时至少同时记录梯度、状态和位移。

## 检查理解

<details><summary>1 · AdaGrad 第四步累积的平方和是多少？</summary>

前三次各贡献 1，第四次贡献 64，共 67。系数约为 $0.1/\sqrt{67}$。

</details>

<details><summary>2 · 尖峰过后四步，RMSProp 中那一项还剩多少？</summary>

取 $\rho=0.5$，第四步刚计入时贡献 32，到第八步只剩 $32/16=2$。

</details>

<details><summary>3 · 为什么 RMSProp 第一步的系数会大于 0.1？</summary>

状态从零开始，第一步的平方平均为 0.5，开根后小于 1。

</details>

<details><summary>4 · Adam 第四步为什么还在向负方向移动？</summary>

一阶矩仍为正，偏差修正的分母也为正，负号使位移为负。

</details>

<details><summary>5 · 若一阶动量系数取零，方向还会滞后吗？</summary>

此时一阶矩就是当前梯度，只要分母为正，方向立即跟随负梯度。尺度仍可保留历史。

</details>

<details><summary>6 · 二阶原点矩与方差差在哪里？</summary>

方差为 $\mathbb E[g^2]-(\mathbb E[g])^2$，前者没有扣除均值的平方。

</details>

<details><summary>7 · 把所有历史梯度乘同一个正数会怎样？</summary>

一阶矩同比放大，二阶矩的平方根也同比放大。忽略 $\epsilon$ 时比例不变。

</details>

<details><summary>8 · 为什么恢复时不能只加载两个矩？</summary>

修正还依赖步号，基础学习率也可能随训练时间变化。恢复错误会改变下一次更新。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/07-Adaptive-Learning-Rate/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/07-Adaptive-Learning-Rate/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/07-Adaptive-Learning-Rate/exercises.ipynb)。
- 站内延伸：[8.3 二阶方法](./second-order-methods.md) · [8.10 学习率调度](./learning-rate-schedules.md)。

下一节：[8.8 正则化方法](./regularization.md)，比较把参数加入梯度和单独缩小参数的效果。
