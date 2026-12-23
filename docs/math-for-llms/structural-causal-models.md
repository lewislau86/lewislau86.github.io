---
title: "22.1 · 结构因果模型"
description: "从一份检索日志出发，写出生成难度、路由和答案的结构方程，比较筛选、干预与策略替换。"
pageClass: math-book
outline: 2
---

# 22.1 · 结构因果模型

[全书目录](./index.md) · [上一节](./rademacher-complexity.md) · [术语表](./glossary.md) · [下一节](./do-calculus.md)

::: tip 本章学习目标
能把一次请求写成按顺序执行的结构赋值，指出干预改动的那一行，按路径判断哪些变量值得分层，并区分全量开关与更换路由的效果。

**前置：** [6.1 随机变量入门](./random-variables.md) · [17.5 在线实验与 A/B 测试](./online-experimentation-and-ab-testing.md)。

**实践方式：** [structural-causal-models.ipynb](/math-for-llms/notebooks/structural-causal-models)（打开实验室可逐格运行） · <a href="/math-for-llms/code/structural-causal-models.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

## 1. 要不要关掉检索？ {#reversal}

一位读者问「普通图书能续借几次」，另一位问「跨馆借来的书已经有人预约，今天还能续借吗」。助手往往直接回答第一问，第二问才会去翻馆规。如果查过馆规的回答更容易出错，能据此决定关闭检索吗？

先看一份可以逐条复算的**合成日志**。每格写成答对数除以请求数。难度在路由之前给定，答题之后按固定规则判分。检索开关记作 $A$，答对记作 $Y=1$。

| 题目 | 不查 $A=0$ | 查 $A=1$ | 层内正确率之差 |
| --- | --- | --- | --- |
| 易题 | 64/80 = 80% | 18/20 = 90% | +10 个百分点 |
| 难题 | 4/20 = 20% | 40/80 = 50% | +30 个百分点 |
| 合计 | 68/100 = 68% | 58/100 = 58% | −10 个百分点 |

两个难度里，查资料的那一组都表现更好。合并后方向却翻转了。这类现象叫**辛普森反转**。先别急着选信哪一行，试着给两列分别写出加权平均。

$$
\begin{aligned}
P(Y=1\mid A=0)&=0.8\times0.8+0.2\times0.2=0.68,\\
P(Y=1\mid A=1)&=0.2\times0.9+0.8\times0.5=0.58.
\end{aligned}
$$

第一行给易题八成权重，第二行只给两成。若今天的决定是「对明天收到的每一道题都查资料」，需要知道的是这批题在两种策略下各能答对多少。即使一张表没有出现反转，这个问题依然存在。

## 2. 把一次回答写成三条赋值 {#assignments}

结构因果模型（structural causal model，SCM）把系统拆成一组机制。用 $U$ 表示模型之外给定的背景，$V$ 表示模型之内生成的变量，$F$ 是一组赋值规则，$P_U$ 指定背景的联合分布。常写成

$$
\mathcal M=(U,V,F,P_U),\qquad V_i\gets f_i(\operatorname{pa}_i,U_i).
$$

箭头左边是要生成的量，右边是用来生成它的父节点和背景。知道答案倒推出题目可能很难，属于推断。改掉正确率统计表上的一个数，并不会让昨天的题目变简单。赋值方向记录了这种不对称。

给每次请求发三张卡。第一张 $U_D$ 等概率取 0 或 1，表示易或难。另两张 $U_A,U_Y$ 独立均匀取整数 0 到 9，分别控制是否检索和能否答对。三张卡彼此独立。下面的方括号在条件为真时取 1。

$$
\begin{aligned}
D&\gets U_D,\\
A&\gets [U_A<r_D],\qquad r=(2,8),\\
Y&\gets [U_Y<t_{D,A}],\qquad
t=\begin{pmatrix}8&9\\2&5\end{pmatrix}.
\end{aligned}
$$

例如背景 $(1,9,3)$ 给出一道难题。路由卡 9 没有小于 8，于是关检索。作答卡 3 没有小于 2，回答错误。只改开关，作答卡仍是 3，这次小于 5，回答正确。这个逐题推论依赖我们写下的共享卡片规则，光看开头的表还无法知道它。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/structural-causal-models.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/structural-causal-models.py" download>下载完整脚本</a>后运行 `python structural-causal-models.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/structural-causal-models.py)。
:::

<<< @/public/math-for-llms/code/structural-causal-models.py#model

```text
总请求 200 难题检索 80
```

一共 $2\times10\times10=200$ 种背景。每种各取一次，算出的频率就是这个有限总体的概率。它没有抽样误差，也不能当作某个真实模型的测评结果。

## 3. 图上为什么要删掉一条边？ {#surgery}

把出现在右侧的内生变量连到左边，得到 $D\to A$、$D\to Y$、$A\to Y$。从难度到答案有两条有向路，一条直达，另一条经过路由。这里只有先后关系明确的有向无环图（DAG），可以按拓扑序依次求值。

独立背景使这张图对应的观察分布分解为

$$
p(d,a,y)=p(d)\,p(a\mid d)\,p(y\mid d,a).
$$

指定所有请求都查资料，记作 $\operatorname{do}(A=1)$。把第二条赋值整体换成常数 1，路由卡和难度都失去对开关的控制。图上删去指向 $A$ 的箭头，保留从 $A$ 出发的箭头。于是

$$
p^{\operatorname{do}(A=1)}(d,a,y)
=p(d)\,[a=1]\,p(y\mid d,1).
$$

这叫**截断分解**。其中藏着一个可被质疑的假设，改路由时，题目来源与下游作答机制保持不变。若全量开启检索会挤满队列，令更多请求超时，就要把负载、等待、超时或批次间的相互影响写进模型。原来的三行不再描述新系统。

对比下面两段调用。观察从 `log` 中删行，干预对 `units` 中的每个背景重新运行。

<<< @/public/math-for-llms/code/structural-causal-models.py#observe

```text
观察 A=0 难题 20/100  答对 68  正确率 68%
观察 A=1 难题 80/100  答对 58  正确率 58%
```

<<< @/public/math-for-llms/code/structural-causal-models.py#intervene

```text
指定 A=0 难题 100/200  答对 100  正确率 50%
指定 A=1 难题 100/200  答对 140  正确率 70%
观察差 -10 个百分点
干预差 +20 个百分点
```

![指定开关切断难度到检索的箭头，两种干预下难题均占一半](/math-for-llms/figures/structural-causal-models.svg)

<MathSteps lesson="structural-causal-models" title="从筛选请求到重放请求">先看前两步的题数和难题占比，再看后两步。只有后两步始终使用同一批题。</MathSteps>

两边各一半易题、一半难题，因而关闭时 $(0.8+0.2)/2=0.5$，开启时 $(0.9+0.5)/2=0.7$。二者之差是这个总体的平均因果效应。我们能直接重放，是因为手里有生成器。只有日志时，下一节会说明何时仍能算出这个数。

## 4. 顺着路径挑变量 {#paths}

从 $A$ 到 $Y$ 有一条从箭头尾端出发的因果路径 $A\to Y$，还有一条以箭头尖端开始的后门路径 $A\leftarrow D\to Y$。难度同时左右路由和正确率，是混杂因素。按难度分层，可以阻断后一条路径，又保留想考察的前一条。

路径可以逆着箭头走。判断某个中间点的作用时，只看**这条路径上紧邻它的两条边**。

| 局部形状 | 不加条件 | 给定中间点 |
| --- | --- | --- |
| 链 $A\to M\to Y$ | 通过 | 阻断这条中介路径 |
| 叉 $A\leftarrow D\to Y$ | 通过 | 阻断这条共同原因路径 |
| 碰撞 $A\to S\leftarrow R$ | 若也没给定后代，则阻断 | 打开这条路径 |

一般地，一条路径要畅通，沿途的非碰撞点都不能在条件集里，每个碰撞点自身或它的某个后代必须在条件集里。若两端之间的**每一条**路径都被阻断，就叫 d-分离。因果马尔可夫条件把图上的 d-分离转成概率上的条件独立。反方向需要额外的忠实性假设，第 22.4 节再用到它。

做一个单独的小实验。检索 $A$ 和风险标记 $R$ 由两枚独立公平硬币决定。只要有一个为 1，系统就把回答送去复核，记为 $S=1$。

<<< @/public/math-for-llms/code/structural-causal-models.py#collider

```text
全部 未查风险率 50%  已查风险率 50%
复核 未查风险率 100%  已查风险率 50%
```

在复核队列里看见一个没查资料的请求，已经能断定它有风险标记。若查过资料，两种标记都有可能。这个负关联由入队规则造成。即使没有保存 `S` 这一列，只要分析表只收录复核过的回答，就已经做了条件化。

## 5. 路由换了，答题能力也变了吗？ {#policy}

把原先易题两成、难题八成的检索概率都换成五成。两套策略平均都查一半请求，使用同样的题、作答卡和阈值。这是对路由机制的随机替换，可以写成新策略 $\pi(a\mid d)$。在上面的图和稳定性假设下，新策略的期望正确率是

$$
V(\pi)=\sum_d p(d)\sum_a\pi(a\mid d)\,P(Y=1\mid d,a).
$$

<<< @/public/math-for-llms/code/structural-causal-models.py#policy

```text
旧路由 组间差 -10 个百分点 整体 63%
新路由 组间差 +20 个百分点 整体 60%
```

新策略让两个动作组的难度构成相同，组间差恢复为正。整体正确率却下降了。原来的分配把更多次数留给收益高的难题，新策略把其中 30 次换给了易题。用层内增益复算，预期少答对 $30\times(0.3-0.1)=6$ 道，占全部请求的三个百分点。

**动手检查。** 把第四格的 `new_route` 改成 `(7, 7)`。两组仍各含一半难题，组间差仍是 20 个百分点，整体应为 $0.3\times0.5+0.7\times0.7=0.64$。比旧策略多答对两题，但检索次数也由 100 增至 140。若要比较固定预算下的分配，不能漏掉这四十次。

## 6. 哪些假设藏在图外？ {#logging}

在一个线性模型里可以写 $Y\gets bA+cD+U_Y$。若改变 $A$ 不会改变 $D$，且 $A$ 没有其他有向路径通往 $Y$，单位变化造成的总效应就是 $b$。若再加上 $M\gets kA+U_M$，让 $Y$ 同时接收 $hM$，代入可得总效应 $b+hk$。固定 $M$ 再比较，得到的将只是直达部分。二元阈值模型则直接对各层概率求差，没必要硬套常数斜率。

还要问谁能看到路由读到的全部信息。如果内部置信分同时影响是否检索与正确率，却没有落日志，条件在粗难度上仍可能留下一条后门。显式画出隐藏共同原因，或在潜变量投影中以 $A\leftrightarrow Y$ 提醒自己有未观测混杂。双向边不表示两者在同一时刻互相赋值。

实际记录时，把决策前可见的特征、候选动作与分配概率、真正执行的动作、返回的证据、评分时点和缺失原因分开保存。尤其要区分「请求了检索」和「证据成功返回」。后者还受服务状态影响，拿它代替策略开关，会悄悄改掉问题。

::: warning 常见误区
- 看到辛普森反转就自动采用分层结果。先看分层变量在图中是共同原因、中介还是碰撞点。
- 在日志里把开关列改成 1，仍然沿用原答案。结构干预需要让下游机制重新计算。
- 把调完路由后的组间差当成整套策略的改进量。比较部署策略要计算各自覆盖的全部请求。
:::

## 本章结论

一份日志可以回答「谁查了资料、后来答得怎样」。要预测开关改变后的结果，先写明被替换的机制、保持不变的机制和要平均的总体。分母、路径和策略预算分别核对，就能解释负的组间差、正的干预效应和旧路由的分配优势为何可以同时出现。

## 检查理解

<details><summary>1 · 为什么开头两列各一百题仍不可直接比较？</summary>

组的大小相同，但一组只有两成难题，另一组有八成。大小相等没有平衡难度。

</details>

<details><summary>2 · 背景 (1, 9, 3) 在观察和强制开启时各答得怎样？</summary>

观察时不查，3 不小于 2，答错。强制开启后 3 小于 5，答对。

</details>

<details><summary>3 · 强制开启时要删掉哪条可见边？</summary>

删 $D\to A$。$A\to Y$ 与 $D\to Y$ 仍参与结果生成。

</details>

<details><summary>4 · 两百个背景为什么无需设置随机种子？</summary>

程序把每个等概率组合恰好走一遍，直接求出了有限总体的均值。

</details>

<details><summary>5 · 给定碰撞点的后代会怎样？</summary>

若后代进入条件集，碰撞点这一处可以通过。整条路径是否打开还要检查其他中间点。

</details>

<details><summary>6 · 新路由的两组差更大，为何整体反而下降？</summary>

把部分检索预算从增益 30 个百分点的难题转给了只增益 10 个百分点的易题。

</details>

<details><summary>7 · 只看检索成功返回的请求会丢失什么？</summary>

会丢失已分配检索但超时或失败的请求。若这些请求的结果不同，成功子集无法代表整个开启策略。

</details>

<details><summary>8 · 若难题只占四分之一，全开相对全关的增益是多少？</summary>

保持层内机制不变，$0.75\times0.1+0.25\times0.3=0.15$，即 15 个百分点。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/22-Causal-Inference/01-Structural-Causal-Models/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/22-Causal-Inference/01-Structural-Causal-Models/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/22-Causal-Inference/01-Structural-Causal-Models/exercises.ipynb)。
- Judea Pearl，[Causal inference in statistics: An overview](https://ftp.cs.ucla.edu/pub/stat_ser/r350.pdf)，第 3 节讨论结构模型、图和干预。

下一节：[22.2 干预演算](./do-calculus.md)。
