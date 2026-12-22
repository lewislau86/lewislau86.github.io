---
title: "8.8 · 正则化方法"
description: "从两个方向的解析解比较 L2 收缩与 L1 归零，算清梯度惩罚和解耦衰减的差异，再看早停怎样偏向某些方向。"
pageClass: math-book
outline: 2
---

# 8.8 · 正则化方法

[全书目录](./index.md) · [上一节](./adaptive-learning-rates.md) · [术语表](./glossary.md) · [下一节](./hyperparameter-optimization.md)

::: tip 本章学习目标
能写出带惩罚的训练目标，推导软阈值，比较普通梯度法和自适应更新中的权重衰减，并解释早停的方向差异。

**前置：** [8.4 约束优化](./constrained-optimization.md) · [8.7 自适应学习率](./adaptive-learning-rates.md)。

**实践方式：** [regularization.ipynb](/math-for-llms/notebooks/regularization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/regularization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

校准两个通道时，参数 $(2,1)$ 能把训练误差降到零。现在希望模型少依赖过大的权重，允许读数差一点。若同样惩罚两个参数，二者会按相同比例缩小吗？想让一个参数精确归零，又该怎么做？

## 1. 给训练目标多加一笔代价 {#objective}

沿用 $z=(x,y)^\top$ 与 $f(z)=[(x-2)^2+9(y-1)^2]/2$。正则化（regularization）把对解的偏好写进训练目标

$$
J_\lambda(z)=f(z)+\lambda R(z),\qquad \lambda\ge0.
$$

$R$ 描述偏好，$\lambda$ 决定它与拟合误差的相对权重。另一种写法要求 $R(z)\le c$，在允许的范围里最小化 $f$。若 $z_\lambda$ 最小化上式，取 $c=R(z_\lambda)$，它也解相应的约束问题。否则就存在惩罚不增、拟合更好的解，与原假设矛盾。

反过来从预算找乘子则要检查[约束条件和对偶性](./constrained-optimization.md#kkt)。还要看数据项如何归一化。将平均损失换成 $n$ 条样本的总损失，要保留原解，就得把惩罚系数也放大 $n$ 倍。

## 2. L2 为什么更愿意牺牲平缓方向？ {#ridge}

取 $R(z)=\lVert z\rVert_2^2/2$。先看任一坐标，曲率为 $h>0$，无惩罚最优值为 $t$。对

$$
\tfrac h2(w-t)^2+\tfrac\lambda2 w^2
$$

求导得到 $h(w-t)+\lambda w=0$，所以 $w_\lambda=ht/(h+\lambda)$。同一个 $\lambda$ 作用在曲率不同的坐标上，保留比例 $h/(h+\lambda)$ 不同。曲率小意味着离开原解付出的拟合代价小。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/regularization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/regularization.py" download>下载完整脚本</a>后运行 `python regularization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/regularization.py)。
:::

<<< @/public/math-for-llms/code/regularization.py#ridge

```text
系数 0  L2 解 (2.0000, 1.0000)  训练 0.0000  总目标 0.0000
系数 0.5  L2 解 (1.3333, 0.9474)  训练 0.2347  总目标 0.9035
系数 1  L2 解 (1.0000, 0.9000)  训练 0.5450  总目标 1.4500
```

系数为 1 时，第一个坐标只保留一半，第二个保留九成。训练损失 0.545 与惩罚 0.905 相加，得到总目标 1.45。比较不同系数的预测效果时，应在同一批留出数据上使用相同评分函数，不能把不同定义的总目标直接拿来排名。

这与[二阶方法的阻尼](./second-order-methods.md#damping)给出的数值相同，因为那一节从原点出发，位移刚好等于新参数。从其他位置起步，阻尼惩罚的是位移，L2 惩罚的是新参数本身。

## 3. L1 为什么会把参数推到精确的零？ {#threshold}

把惩罚换成 $\lambda\lvert w\rvert$。正半轴上的导数多了 $\lambda$，负半轴上少了 $\lambda$。在零点，绝对值函数没有唯一导数，但所有斜率在 $[-1,1]$ 内的过原点直线都是下界，这组斜率构成次梯度集合。

零成为最优解的条件是 $0\in-ht+\lambda[-1,1]$，即 $h\lvert t\rvert\le\lambda$。合并三种情况得到软阈值（soft thresholding）

$$
w_\lambda=\operatorname{sign}(t)\max(\lvert t\rvert-\lambda/h,0).
$$

<<< @/public/math-for-llms/code/regularization.py#soft

```text
系数 2  L1 解 (0.0000, 0.7778)
系数 3  L1 解 (0.0000, 0.6667)
系数 6  L1 解 (0.0000, 0.3333)
系数 9  L1 解 (0.0000, 0.0000)
```

![第一项权重随惩罚增强而缩小，L1 在系数为 2 时归零，L2 仍保留非零值。](/math-for-llms/figures/regularization.svg)

从同一个起点往右读。图里只画第一个坐标，L1 每增加一单位惩罚就从横向参数减去一单位，直到碰到零。第二个坐标每次只减去九分之一，可以在播放器里核对它何时归零。

<MathSteps lesson="regularization" title="沿正则化路径寻找第一个零坐标">先停在系数为 1 的位置，两种惩罚给出相同的横坐标。继续到 2 和 9，分别检查有几个坐标归零。</MathSteps>

这里的目标按坐标可分，所以能一次写出解。一般光滑损失加 L1 惩罚时，可以先沿光滑部分做梯度步，再对结果应用阈值为 $\eta\lambda$ 的软阈值。这是近端梯度法的一步，通常需要反复迭代。

## 4. 权重衰减也要跟着梯度一起缩放吗？ {#decay}

普通无动量梯度下降中，把 $\lambda w$ 加进梯度得到 $w-\eta(g+\lambda w)=(1-\eta\lambda)w-\eta g$。若数据梯度还要经过坐标缩放 $p$，两种实现就分开了

$$
\begin{aligned}
w_{\rm coupled}&=w-\eta p(g+\lambda w),\\
w_{\rm separate}&=(1-\eta\lambda)w-\eta pg.
\end{aligned}
$$

固定 $w=2$、$g=0.5$、$\eta=0.1$、$\lambda=0.2$，只改变 $p$，隔离缩放对衰减项的影响。

```text
缩放 1  耦合 1.9100  解耦 1.9100
缩放 0.25  耦合 1.9775  解耦 1.9475
```

第二行分别扣掉了 0.01 和 0.04 的衰减量。AdamW 的关键做法是让权重衰减独立于自适应梯度更新。在真实 Adam 中，如果把惩罚混入梯度，后续两个矩估计也会改变。上面的冻结系数实验只隔离了当步的差别。

## 5. 提前停止能否换成一个固定的 L2 系数？ {#early}

从零出发，不加惩罚做 $k$ 步梯度下降。根据[误差递推](./gradient-descent.md#stability)，最终保留比例是 $r_h=1-(1-\eta h)^k$。当 $0<r_h<1$，令它等于 $h/(h+\lambda)$，就能反解该方向的等效系数。

```text
曲率 1  保留比例 0.2710  等效 L2 系数 2.690037
曲率 9  保留比例 0.9990  等效 L2 系数 0.009009
```

两边都用 0.1 的步长走三步。陡的方向已经几乎拟合完，慢的方向还保留着接近初值的偏好。没有一个统一的 L2 系数能同时复现这两项。实际早停通常要在独立验证集上选停止时刻，这也把停止时刻变成了一个超参数。

另一个常见选择是训练时随机屏蔽部分激活。若保留概率为 $q>0$，用伯努利变量 $M$ 构造 $\tilde a=Ma/q$，则条件期望仍为 $a$，方差为 $a^2(1-q)/q$。这种 dropout 直接扰动中间表示，评估时应按相应约定关闭随机屏蔽。

**动手检查。** 把第一格的目标改为 $(-2,1)$，重新运行前三格。核对两种路径的第一项符号是否翻转、归零阈值是否改变。

::: warning 常见误区
- 增大正则化可能增加欠拟合，训练误差升高本身无法说明泛化改善。
- L1 有产生稀疏解的机制，逐步使用普通梯度更新未必恰好停在零点。
- 比较权重衰减时应同时核对学习率、参数分组和总更新次数。
:::

## 本章结论

L2 按方向收缩，L1 通过零点的次梯度区间产生阈值。把偏好写进目标、单独衰减权重和提前停止，在不同更新规则下可能得到不同结果。

## 检查理解

<details><summary>1 · 为什么平方范数前常写二分之一？</summary>

求导后系数正好为 $\lambda$。若省略它，梯度项会变成 $2\lambda w$。

</details>

<details><summary>2 · 系数为 2 时，横向 L2 解是多少？</summary>

代入 $h=1,t=2$，得到 $2/(1+2)=2/3$。

</details>

<details><summary>3 · 第二项无惩罚目标更小，为什么更晚归零？</summary>

阈值看的是 $h\lvert t\rvert$。两项分别是 2 和 9，后者的曲率更高。

</details>

<details><summary>4 · 把横向目标换成负 2，L1 解怎样变化？</summary>

归零阈值仍为 2，非零时符号翻转。系数为 0.5 时得到 $-1.5$。

</details>

<details><summary>5 · 冻结缩放时，耦合结果减解耦结果是多少？</summary>

相减得 $\eta\lambda w(1-p)$，第二行等于 0.03。

</details>

<details><summary>6 · 数据梯度为零时，连续解耦衰减会怎样？</summary>

若无其他更新且系数恒定，经过 $k$ 步得到 $(1-\eta\lambda)^k w_0$。

</details>

<details><summary>7 · 什么时候早停的等效正则化公式失去意义？</summary>

若迭代越过目标使保留比例大于 1，反解会给出负系数，无法解释成非负 L2 惩罚。

</details>

<details><summary>8 · 训练损失为零能证明无需正则化吗？</summary>

不能。训练样本可能含噪声，是否需要额外约束要用留出的数据和任务标准判断。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/08-Regularization-Methods/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/08-Regularization-Methods/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/08-Regularization-Methods/exercises.ipynb)。
- 站内延伸：[7.6 回归分析](./regression-analysis.md) · [8.5 随机优化](./stochastic-optimization.md)。

下一节：[8.9 超参数优化](./hyperparameter-optimization.md)，把正则化系数交给验证集来选择。
