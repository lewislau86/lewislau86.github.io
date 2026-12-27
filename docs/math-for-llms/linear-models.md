---
title: "14.1 · 线性模型"
description: "从残差的正交性求出最小二乘解，比较岭回归的收缩和逻辑回归的概率输出。"
pageClass: math-book
outline: 2
---

# 14.1 · 线性模型

[全书目录](./index.md) · [上一节](./sampling-methods.md) · [术语表](./glossary.md) · [下一节](./neural-networks.md)

::: tip 本章学习目标
从残差的正交性求出最小二乘解，比较岭回归的收缩和逻辑回归的概率输出。

**前置：** [7.6 回归分析](./regression-analysis.md) · [8.8 正则化方法](./regularization.md)。

**实践方式：** [linear-models.ipynb](/math-for-llms/notebooks/linear-models)（打开实验室可逐格运行） · <a href="/math-for-llms/code/linear-models.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

一台机器连续三天的耗电量为 1、2、6 度。把中间一天记作零，三天的时间坐标就是 $-1,0,1$。如果明天仍沿着同一条趋势走，该报几度？只看最后两天会报 10 度，只连首尾会报 8.5 度。怎样让三个观测都有发言权？

## 1. 让两个方向的改动都无利可图

用 $wx+b$ 预测耗电量。残差取预测减观测，$r_i=wx_i+b-y_i$。沿截距方向平移会同时改变每个预测，改变斜率却会让首尾两天朝相反方向移动。平方和的一半对这两个方向的导数是

$$
\frac{\partial L}{\partial b}=\sum_i r_i,\qquad
\frac{\partial L}{\partial w}=\sum_i x_i r_i.
$$

因为时间坐标的和为零，第一个条件给出 $b=3$。第二个条件把首尾残差拉到相等，得到 $2w=5$。拟合值是 $0.5,3,5.5$，残差是 $-0.5,1,-0.5$。总和为零，和时间向量的内积也为零。明天对应 $x=2$，预测为 8。

[![先看黑色观测点，再看橙色残差。中间一天的正残差抵消两端的负残差，虚线延伸到明天给出 8。](/math-for-llms/figures/linear-models.svg)](/math-for-llms/figures/linear-models.svg)

先看黑色观测点，再看橙色残差。中间一天的正残差抵消两端的负残差，虚线延伸到明天给出 8。

## 2. 把一条直线推广到许多特征

把常数列并入设计矩阵 $X\in\mathbb R^{n\times d}$，参数列向量记为 $\theta$。拟合向量位于 $X$ 的列空间。最优残差垂直于每一列，故

$$
X^\top X\theta=X^\top y.
$$

若两列相同，给第一列权重加一、第二列减一，拟合值不动。这时预测向量仍由正交投影唯一确定，系数却有多种分配。数值实现优先用 QR 或 SVD 解最小二乘，显式形成正规方程会把满列秩矩阵的二范数条件数平方。

## 3. 为斜率付出代价

在平方和的一半上加 $\lambda w^2/2$，截距免罚。原来的斜率方程多出 $\lambda w$，于是

$$
w_\lambda=\frac{5}{2+\lambda},\qquad \widehat y(2)=3+2w_\lambda.
$$

当 $\lambda=3$ 时，明天的预测从 8 降到 5。模型现在更愿意靠近历史均值。若改用平均损失，保持相同解时也要把惩罚系数除以样本数。

## 动手实验 · 同一批观测下的岭回归 {#lab}

先猜哪一行训练均方误差最低。只改变惩罚强度，保留三个观测和外推位置。再把时间原点移一天，想想截距公式为什么要改。

<MathSteps lesson="linear-models" title="同一批观测下的岭回归">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/linear-models.md)。</MathSteps>

<<< @/public/math-for-llms/code/linear-models.py#model

下面是脚本的实际输出，前四列依次为惩罚系数、斜率、训练均方误差、新点预测。

```text
0  2.500  0.500  8.000
1  1.667  0.963  6.333
3  1.000  2.000  5.000
8  0.500  3.167  4.000
```

## 4. 从梯度更新到分类决策

批量梯度下降沿 $-X^\top r$ 更新。平方和损失的海森矩阵为 $X^\top X$，沿特征值为 $s$ 的方向，一次更新把参数误差乘以 $1-\eta s$。最大特征值很大时，学习率稍大就会振荡。对量纲不同的特征先用训练集统计量标准化，往往也更容易解释同一强度的惩罚。

若目标变成“明天是否超额”，可以让线性输出 $z$ 表示对数几率，令 $p=1/(1+e^{-z})$。单个二元标签的交叉熵对 $z$ 的导数是 $p-y$。预测概率为 0.8 而实际未超额时，梯度为正，下降一步会调低这个样本的分数。漏报和误报的代价决定阈值，0.5 只是代价对称时的常用选择。

## 5. 明天的误差在哪里

三天数据全部参加了拟合。要比较预测能力，应按时间留出后续日期，先用更早的数据选惩罚强度，再在未参与选择的日期报告误差。还要与“直接沿用昨天读数”这样的简单基线比较。到了语言模型，固定隐藏向量上接一个线性分类头，也可以用这个思路检查表征是否已经分开两类样本。

::: warning 常见误区
截距等于样本均值依赖输入已中心化。一般式是 $b=\bar y-w\bar x$。
:::

## 本章结论

这组数据的最小二乘斜率为 2.5，加入惩罚后斜率变小。训练误差衡量了拟合代价，外推是否改善仍需未来数据。

## 检查理解

<details><summary>1 · 为什么残差之和为零？</summary>

截距可自由变化，平方损失沿常数列的导数在最优点为零。

</details>

<details><summary>2 · 惩罚无限增大时明天预测多少？</summary>

斜率趋于零，截距保持为 3，预测趋于 3 度。

</details>

<details><summary>3 · 把时间单位改成小时还能沿用原惩罚吗？</summary>

同一趋势的每小时斜率缩小为原来的 1/24，平方惩罚缩小为原来的 1/576。若要等效，需要相应放大系数。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/01-Linear-Models/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/01-Linear-Models/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/01-Linear-Models/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/linear-models.md) · [打开静态图](/math-for-llms/figures/linear-models.svg)。

[下一节 · 14.2 神经网络 →](./neural-networks.md)
