---
title: "8.9 · 超参数优化"
description: "把训练、验证与测试拆成三份固定读数，手算网格搜索为何选中 0.5，再检查缩短训练预算如何改变排名。"
pageClass: math-book
outline: 2
---

# 8.9 · 超参数优化

[全书目录](./index.md) · [上一节](./regularization.md) · [术语表](./glossary.md) · [下一节](./learning-rate-schedules.md)

::: tip 本章学习目标
能区分模型参数和搜索配置，写出双层选择过程，设计对数搜索空间，并看出过早淘汰与重复使用测试集的风险。

**前置：** [8.8 正则化方法](./regularization.md) · [7.5 时间序列](./time-series.md)。

**实践方式：** [hyperparameter-optimization.ipynb](/math-for-llms/notebooks/hyperparameter-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/hyperparameter-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="5" />

把上一节的惩罚系数交给程序来挑。训练集给出的答案非常简单，取零即可，因为不加约束时可以把训练误差做到最低。真正想知道的是，哪套配置训练出来的模型能更好地预测另一组读数？

## 1. 两层优化，各用哪一份数据？ {#split}

这次只保留第一个通道。我们预先固定三组不同的合成读数，目标是展示选择过程。每一组的用途在搜索前就确定下来。

| 数据 | 读数 | 用途 |
| --- | --- | --- |
| 训练 | 1、3、2、2 | 给定惩罚系数，求模型参数 |
| 验证 | 0.8、1.2、1.6 | 比较训练好的候选 |
| 测试 | 0.9、1.4、1.6 | 锁定配置后做一次评价 |

把平均半平方误差记为 $S(x;D)=\sum_{a\in D}(x-a)^2/(2\lvert D\rvert)$。训练过程学习的 $x$ 是参数，控制训练过程的 $\lambda$ 是超参数。两层问题可以写成

$$
\begin{aligned}
x^*(\lambda)&=\arg\min_x\left[S(x;D_{\rm tr})+\tfrac\lambda2x^2\right],\\
\hat\lambda&\in\arg\min_{\lambda\in\Lambda}S(x^*(\lambda);D_{\rm val}).
\end{aligned}
$$

内层求导得到 $(1+\lambda)x-\bar a_{\rm tr}=0$，训练均值为 2，所以 $x^*(\lambda)=2/(1+\lambda)$。验证集只在外层评分时出场。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/hyperparameter-optimization.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/hyperparameter-optimization.py" download>下载完整脚本</a>后运行 `python hyperparameter-optimization.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/hyperparameter-optimization.py)。
:::

<<< @/public/math-for-llms/code/hyperparameter-optimization.py#fit

验证误差还能拆成两项

$$
S(x;D_{\rm val})=\tfrac12(x-1.2)^2+
\tfrac12\operatorname{Var}_{\rm val}(A).
$$

第二项与候选无关。若允许任选非负实数，令 $2/(1+\lambda)=1.2$ 就得到 $\lambda=2/3$。保留这个解析答案，接下来看看有限搜索能逼近到哪一步。

## 2. 八次机会能找到什么？ {#grid}

网格搜索（grid search）预先列出候选，逐个求解并记录相同口径的两列损失。每个候选都用一次解析求解，训练和验证列都只报告数据误差。

<<< @/public/math-for-llms/code/hyperparameter-optimization.py#grid

```text
系数 0  参数 2.0000  训练 0.25000  验证 0.37333
系数 0.1  参数 1.8182  训练 0.26653  验证 0.24441
系数 0.25  参数 1.6000  训练 0.33000  验证 0.13333
系数 0.5  参数 1.3333  训练 0.47222  验证 0.06222
系数 1  参数 1.0000  训练 0.75000  验证 0.07333
系数 2  参数 0.6667  训练 1.13889  验证 0.19556
系数 4  参数 0.4000  训练 1.53000  验证 0.37333
系数 8  参数 0.2222  训练 1.83025  验证 0.53136
```

![八个候选中，训练损失在零惩罚时最低，验证损失在系数为 0.5 时最低。](/math-for-llms/figures/hyperparameter-optimization.svg)

横轴等距放置八个候选，间隔只表示相邻试验。先比较 0.5 和 1，前者预测 $4/3$，离验证均值约 0.133，后者预测 1，离验证均值 0.2。两者之间虽有更好的连续解，却没有列进这次网格。

<MathSteps lesson="hyperparameter-optimization" title="逐个揭开候选，保留截至当前的最好结果">把进度停在第三次。再看第四次和第五次，区分本次尝试的系数与目前胜出的系数。</MathSteps>

如果看到结果后再往网格里补 $2/3$，那是一次新的、受验证数据引导的搜索。可以做，但要记录新增的试验次数，仍然保持测试集封闭。

## 3. 搜索空间怎样分配才合理？ {#space}

假设同时调学习率、衰减和批量，每项列八个取值，完整网格就有 $8^3=512$ 种组合。若主要影响来自学习率，那么在相同预算下，随机搜索有机会试到更多不同学习率。

对跨数量级的正数，可以先取 $U\sim\operatorname{Uniform}(-3,1)$，再令 $\lambda=10^U$。每一段十倍区间的概率都为四分之一。若在 $[0.001,10]$ 内做线性均匀抽样，落在 $[0.001,0.01]$ 的概率只有 $0.009/9.999$。

```text
对数抽样 0.5111 1.3793 0.1207 0.1112 0.0375 9.7111 0.0144 0.0039
```

这一格固定搜索种子 19，仅演示如何生成可重放的候选。零无法通过取对数表示，若想比较关闭惩罚的情形，应单列一组。条件参数也要按分支采样，例如选定 Adam 后再试两个矩系数，避免给普通无动量梯度法重复安排无效组合。

若单次训练很贵，可以用贝叶斯优化。用已经评估的配置和分数拟合代理模型，对未试点预测损失及不确定性。以最小化为例，期望改进量 $\mathbb E[\max(s_{\rm best}-S,0)]$ 同时考虑了可能改进多少、出现改进的概率，再据此选择下一次试验。预测分布是否可靠会直接影响这种选择。

## 4. 只训练三步就淘汰，可能淘汰谁？ {#budget}

把精确求解换成从零出发的梯度下降，所有配置使用相同的学习率 0.15。由[误差递推](./gradient-descent.md#stability)，训练 $k$ 步后

$$
x_k(\lambda)=\frac{2}{1+\lambda}
\left[1-\big(1-0.15(1+\lambda)\big)^k\right].
$$

增加惩罚同时改变了终点和到达终点的速度。三步后无惩罚的参数还只有 $2(1-0.85^3)=0.77175$，与验证均值仍有距离。此时继续收缩只会让这个候选更远离目标。

```text
训练步数 3  验证最优系数 0
训练步数 8  验证最优系数 0.5
训练步数 100  验证最优系数 0.5
```

逐次减半（successive halving）先给大量配置少量预算，再把更多资源留给表现靠前者。这里若第三步只保留第一名，就会错过完整预算下的网格最优配置。部署时若确实只能训练三步，那么三步成绩本身就值得优化。先确定最终预算，才知道早期名次需要预测什么。

## 5. 锁定以后只测一次 {#test}

本次以完整解析网格的验证成绩作决定。选定系数并冻结模型后，实验最后一格才对测试读数调用评分函数。

```text
锁定系数 0.5  验证 0.062222  测试 0.043889
```

测试分数碰巧低于验证分数，两组读数只有三项，无法据此推断未来表现一定更好。若看过测试结果再修改网格，测试数据就参与了选择。数据少时可以在开发集内部做交叉验证，外层留出独立评价。时序任务还需按时间切分，防止未来样本提前进入训练。

在大模型实验中，还应记录数据版本、有效 token 数、更新次数、初始化与批次顺序。做有随机性的最终比较时，让候选共享预先固定的批次计划，在多个初始化种子下报告均值和范围。这里的闭式网格是确定性计算。

**动手检查。** 只在第二格临时把候选改为原网格再加上 $2/3$。记录新增候选的验证分数，解释为什么还高于零。这个练习只比较验证结果，保留原来的测试记录。

::: warning 常见误区
- 验证最优只针对实际试过的候选和指定训练预算。
- 增加搜索次数也增加了适应验证集噪声的机会，尤其是反复围绕一个小验证集调参时。
- 将测试成绩加入候选排序后，这组数据就不能继续当作独立的最终评价。
:::

## 本章结论

超参数选择在外层评价一次完整的训练过程。数据切分、候选空间与预算共同决定“最好”的含义。报告结果时，应把这三项和最终评分放在一起。

## 检查理解

<details><summary>1 · 内层和外层分别选择哪个量？</summary>

内层给定惩罚系数学习 $x$，外层根据验证损失选择 $\lambda$。

</details>

<details><summary>2 · 为什么训练评分不加惩罚项？</summary>

各候选用不同惩罚训练，评分统一为平均半平方误差，便于直接比较预测误差。

</details>

<details><summary>3 · 连续空间的验证最优系数是多少？</summary>

令训练解等于验证均值，解 $2/(1+\lambda)=1.2$，得到 $2/3$。

</details>

<details><summary>4 · 网格为什么没有选到这个解析解？</summary>

候选集合没有包含它，八个已有候选中 0.5 的预测最接近 1.2。

</details>

<details><summary>5 · 对数均匀抽样落在 0.1 到 1 之间的概率是多少？</summary>

对应指数区间 $[-1,0]$，占完整指数区间长度的四分之一。

</details>

<details><summary>6 · 为什么要单列零惩罚？</summary>

以 10 为底、以任意有限实数为指数的幂都严格为正，无法表示关闭正则化的情况。

</details>

<details><summary>7 · 第三步只留第一名会错过哪组配置？</summary>

会只留下零惩罚，淘汰完整网格中验证最优的 0.5。

</details>

<details><summary>8 · 换一个随机种子再选测试分数最好的一次可以吗？</summary>

这等同于按测试集选择种子。应先锁定报告规则和种子集合，再按规则汇总。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/09-Hyperparameter-Optimization/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/09-Hyperparameter-Optimization/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/08-Optimization/09-Hyperparameter-Optimization/exercises.ipynb)。
- 站内延伸：[7.5 时间序列的滚动验证](./time-series.md#rolling) · [8.8 早停](./regularization.md#early)。

下一节：[8.10 学习率调度](./learning-rate-schedules.md)，把一次选定的学习率扩展成整段训练计划。
