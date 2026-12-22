---
title: "8.4 · 约束优化"
description: "两个权重只能分配一份预算。用消元、投影梯度和 KKT 条件找到相同的解，解释为什么最优点的梯度仍然很大。"
pageClass: math-book
outline: 2
---

# 8.4 · 约束优化

[全书目录](./index.md) · [上一节](./second-order-methods.md) · [术语表](./glossary.md) · [下一节](./stochastic-optimization.md)

::: tip 本章学习目标
能写出可行域，推导两维概率单纯形的欧氏投影，用互补松弛检查边界，并选择合适的停止条件。

**前置：** [8.1 凸优化](./convex-optimization.md) · [8.2 梯度下降](./gradient-descent.md)。

**实践方式：** [constrained-optimization.ipynb](/math-for-llms/notebooks/constrained-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/constrained-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

现在让 $x,y$ 表示两个通道分到的权重。总共只有一份预算，要求 $x+y=1$ 且两者非负。原先可以把两个读数同时调准的 $(2,1)$ 用掉了三份预算。把它按比例缩回一份，还是直接投到最近的可行点？

先给出一个判断标准。所有候选都得遵守预算，在这些点上比较的仍是原来的损失

$$
f(x,y)=\tfrac12[(x-2)^2+9(y-1)^2].
$$

## 1. 把预算写进变量 {#eliminate}

由 $y=1-x$ 得 $0\le x\le1$。代入后，第二个通道的误差就成了 $-x$。于是

$$
h(x)=\tfrac12[(x-2)^2+9x^2]
=5(x-0.2)^2+1.8.
$$

配方直接给出 $x_*=0.2$、$y_*=0.8$，最小值 1.8。若配方得到的顶点落在线段外，还要检查端点。这里纵向误差更贵，所以最优分配把八成留给了第二个通道。

```text
权重 (0, 1)  损失 2.0000
权重 (0.2, 0.8)  损失 1.8000
权重 (0.5, 0.5)  损失 2.2500
权重 (1, 0)  损失 5.0000
```

此时原空间梯度为 $(-1.8,-1.8)^\top$。负梯度希望同时增加两项，但每给第一项多分一点，第二项就得少分同样多。所有可行位移都是 $(t,-t)$，与该梯度的内积恰好为零。由[凸函数的切平面下界](./convex-optimization.md#support)，这足以保证全局最优。

## 2. 先学会回到可行域 {#projection}

若一次训练更新产生了任意一对数 $a,b$，欧氏投影 $\Pi_C$ 要找的是距离它最近的可行点。对非空闭凸集，这个点存在且唯一。这里仅需最小化

$$
q(x)=\tfrac12[(x-a)^2+(1-x-b)^2],\qquad 0\le x\le1.
$$

由 $q'(x)=2x-1-a+b$，先求到无限长直线的垂足，再把横坐标截到区间内，最后利用预算补回纵坐标。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/constrained-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/constrained-optimization.py" download>下载完整脚本</a>后运行 `python constrained-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/constrained-optimization.py)。
:::

<<< @/public/math-for-llms/code/constrained-optimization.py#project

```text
输入 (2, 1)  投影 (1, 0)
输入 (-1, 2)  投影 (0, 1)
输入 (0.25, 0.45)  投影 (0.4, 0.6)
```

第三行缺少 0.3 的总量，两项各加 0.15 就能使平方位移最小。若改成除以总和，得到 $(5/14,9/14)$，这保留了比值。两种修复满足同样的预算，最小化的量却不同。

再看第一行。直接把无约束最优点 $(2,1)$ 投影一次，只得到损失 5。原损失衡量到 $(2,1)$ 的距离时给纵向平方误差乘了 9，欧氏投影却对两个方向一视同仁。若改用 $H=\operatorname{diag}(1,9)$ 定义的平方距离，才与这道题的目标吻合。

## 3. 每次只走一小步再投影 {#iteration}

在闭凸集 $C$ 上，投影梯度法（projected gradient descent）交替使用目标和约束

$$
z_{k+1}=\Pi_C(z_k-\eta\nabla f(z_k)).
$$

把投影前的 $a=x-\eta(x-2)$ 和 $b=1-x+9\eta x$ 放入前面的垂足公式。尚未截断时，

$$
x_{k+1}=x_k-\tfrac{\eta}{2}(10x_k-2).
$$

为什么多了一个 $1/2$？沿线段移动 $t$ 要同时改变两个坐标，位移的平方长度为 $2t^2$。如果直接在标量函数 $h$ 上做梯度下降，学习率应取原来的一半才能重现这条轨迹。

<<< @/public/math-for-llms/code/constrained-optimization.py#iterate

```text
步 0  x=1.0000  y=0.0000  损失 5.000000
步 1  x=0.6000  y=0.4000  损失 2.600000
步 2  x=0.4000  y=0.6000  损失 2.000000
步 3  x=0.3000  y=0.7000  损失 1.850000
```

![沿预算线从右端点向最优分配移动，横向误差每步减半，损失逐渐逼近 1.8。](/math-for-llms/figures/constrained-optimization.svg)

从图的右边读起，横轴是第一项权重。沿着标记向左走，点之间越来越密。代入 $\eta=0.1$ 可得 $x_{k+1}-0.2=0.5(x_k-0.2)$，所以高出最低点的那部分损失每次只剩四分之一。

<MathSteps lesson="constrained-optimization" title="从右端点把预算一点点分回来">退到第 0 步，观察前两次分配。最后一帧检查权重之和，再用横向误差的平方估算剩余损失。</MathSteps>

## 4. 乘子怎样解释留下来的梯度？ {#kkt}

更高维时不一定容易消元。将不等式统一写成 $\le0$，对等式配一个自由乘子 $\lambda$，对 $-x,-y$ 分别配非负乘子 $u,v$，得到拉格朗日函数

$$
\mathcal L=f+\lambda(x+y-1)-ux-vy.
$$

检查 Karush–Kuhn–Tucker 条件（KKT）时，可以按下面四行逐一核对。

| 条件 | 在本例中的内容 |
| --- | --- |
| 原始可行 | $x+y=1$ 且 $x,y\ge0$ |
| 对偶可行 | $u,v\ge0$ |
| 驻点 | $x-2+\lambda-u=0$，$9(y-1)+\lambda-v=0$ |
| 互补松弛 | $ux=vy=0$ |

解的两项都严格为正，所以 $u=v=0$。两条驻点方程同时给出 $\lambda=1.8$。若有一项等于零，对应乘子可能为正，也可能为零。这就是保留不等式条件的意义。

从对偶角度看，固定乘子并对所有 $x,y$ 取 $\mathcal L$ 的下确界，得到原最优值的下界，因为在任意可行点上额外项都不大于零。这里选刚才的乘子，拉格朗日函数在 $(0.2,0.8)$ 取得最小值，给出的下界正好等于 1.8。这也提供了另一份最优性证明。一般非凸问题即使满足 KKT，也要另行判断。

## 5. 停止时该打印哪个量？ {#stop}

可以把一次可行更新的位移还原成梯度的单位，得到投影梯度映射

$$
G_\eta(z)=\frac{z-\Pi_C(z-\eta\nabla f(z))}{\eta}.
$$

对可微凸目标和非空闭凸域，$\eta>0$ 时，$G_\eta(z)=0$ 等价于最优性条件。理由是投影点与输入之间的差向量在可行集的外法向上，代入后正好给出所有可行方向上的一阶不等式。

```text
乘子 1.80  梯度范数 2.545584  投影残差 0.000000
投影一次 5.0000  约束最优 1.8000
```

在模型里混合多个专家输出时，也可能要求系数非负且和为 1。用 softmax 从有限分数生成权重会得到严格正的分量，精确为零的边界解要用其他方式表示。直接投影可以到达边界，更新的几何也随之改变。

**动手检查。** 在第三格把学习率改成 0.2，单独运行到这一格，预测从右端点到最优点要走几步。原实验下一格写死了误差减半的断言，继续运行前按新递推修改断言。

::: warning 常见误区
- 每项都截到零以上，未必能让总和等于 1。
- 一次投影只解决最近点问题。投影梯度法在每轮都重新利用目标的梯度。
- 只检查乘子方程可能遗漏负权重，也可能遗漏互补松弛。
:::

## 本章结论

预算改变了允许移动的方向。消元、乘子和投影残差分别从坐标、法向与实际更新解释了同一个答案。即使原梯度很大，可行域内也可能已经没有下降空间。

## 检查理解

<details><summary>1 · 为什么纵向权重获得更多预算？</summary>

同样的参数偏差在第二项产生九倍损失。最优点让可行方向上的两项边际变化恰好抵消。

</details>

<details><summary>2 · 从右端点出发的第一步，投影前在哪里？</summary>

原梯度为 $(-1,-9)$，学习率 0.1 给出 $(1.1,0.9)$，投影后才是 $(0.6,0.4)$。

</details>

<details><summary>3 · 把两个分量都加上相同常数再投影，答案会变吗？</summary>

不会。垂足只依赖 $a-b$，截断结果也相同。

</details>

<details><summary>4 · 为什么直接把无约束解投影一次会失败？</summary>

投影按欧氏距离找最近点，而损失对两个坐标的平方偏差赋了不同权重。

</details>

<details><summary>5 · 在消元的一元目标上应用多大学习率可重现轨迹？</summary>

取 $0.05$，即原空间学习率的一半。

</details>

<details><summary>6 · 若第一项恰好为零，它的乘子必须为正吗？</summary>

无需严格为正。互补松弛允许该乘子为任何非负数，还要结合驻点方程求值。

</details>

<details><summary>7 · 这里的等式乘子能取负数吗？</summary>

等式乘子无符号约束。把等式改写成 $1-x-y=0$，同一个解的乘子会翻号。

</details>

<details><summary>8 · 到第六步时损失比最优值多多少？</summary>

横向误差为 $0.8/64=0.0125$，超额损失为 $5(0.0125)^2=0.00078125$。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/04-Constrained-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/04-Constrained-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/04-Constrained-Optimization/exercises.ipynb)。
- 站内延伸：[5.4 最优性条件](./optimality-conditions.md) · [8.8 正则化方法](./regularization.md)。

下一节：[8.5 随机优化](./stochastic-optimization.md)，把完整梯度换成只看一次读数的估计。
