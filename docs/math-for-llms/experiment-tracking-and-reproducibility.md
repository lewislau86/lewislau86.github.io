---
title: "19.2 · 实验追踪与可复现性"
description: "用六对相同初值、相同训练批次的实验比较两种学习率，检查运行配置、验证曲线、差值标准误和候选版本的发布条件。"
pageClass: math-book
outline: 2
---

# 19.2 · 实验追踪与可复现性

[全书目录](./index.md) · [上一节](./data-versioning-and-lineage.md) · [术语表](./glossary.md) · [下一节](./feature-stores-and-data-contracts.md)

::: tip 本章学习目标
能从一条验证结果追到完整的运行记录，区分原样重放与受控比较，算出跨初值的配对差，并指出一份实验报告还缺哪些上线证据。

**前置：** [梯度下降](./gradient-descent.md)、[估计理论](./estimation-theory.md) 和 [数据版本与血缘](./data-versioning-and-lineage.md)。

**实践方式：** [experiment-tracking-and-reproducibility.ipynb](/math-for-llms/notebooks/experiment-tracking-and-reproducibility)（打开实验室可逐格运行） · <a href="/math-for-llms/code/experiment-tracking-and-reproducibility.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

## 1. 只写「验证误差 0.1171」够不够 {#record}

短借规则修好后，团队想给助手增加一个检查步骤。检索到的证据是否足以支持这次回答？一位同事训练了一个打分器，在群里发来一行结果，「验证误差 0.1171，可以替换旧版了。」

你打开昨晚的记录，发现还有一条更低的 0.1160。该用哪一个？如果两条记录来自不同题表、不同裁判，数字没法直接比较。即便所有条件相同，差异也可能只来自初始化。

把一次运行拆成五部分，可以先还原成绩产生的条件。

$$
r=(\mathrm{id},\lambda,\mathcal D,\mathbf m,\mathcal A).
$$

$\lambda$ 包含生效的参数，$\mathcal D$ 指向数据及切分，$\mathbf m$ 保存随步骤变化的指标，$\mathcal A$ 收纳模型、预测文件和报告等产物。运行编号让两次完全相同的配置也能分开追溯。代码和环境版本可放进配置或关联清单，关键是能由这次运行唯一找回。

| 对象 | 这次要记录的字段 | 少了会怎样 |
| --- | --- | --- |
| 输入 | 规则快照、索引、题号、训练与验证切分 | 换题后仍可能沿用同一个指标名 |
| 运行条件 | 实际步长、初始参数、批次顺序、停止位置 | 默认配置覆盖了命令行设置也很难看出 |
| 环境 | 代码提交、未提交改动、依赖锁、设备与数值精度 | 同一个脚本在另一台机器上可能走不同计算路径 |
| 过程 | 每步验证误差、异常、耗时与终止原因 | 只看末次数字会漏掉中途退化 |
| 产物 | 选中的参数文件、逐题输出、裁判版本与报告 | 无法确认将要发布的文件是否对应那次评测 |

实验追踪系统可以把同一研究问题下的运行归在一个实验里。扫描两个步长和六个初值时，可以把十二次运行挂在同一个父任务下。标签方便搜索，正式比较仍要回到实际生效的配置值。

## 2. 把训练过程缩到一个参数 {#fit}

取合成特征 $x$ 表示匹配分，$y=1$ 表示人工确认依据充分。为看清初始化的作用，暂时固定斜率为一，只训练截距 $b$，输出 $f_b(x)=x+b$。这个分数可能超出零到一的范围，不能直接作为合格概率。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/experiment-tracking-and-reproducibility.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/experiment-tracking-and-reproducibility.py" download>下载完整脚本</a>后运行 `python experiment-tracking-and-reproducibility.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/experiment-tracking-and-reproducibility.py)。
:::

<<< @/public/math-for-llms/code/experiment-tracking-and-reproducibility.py#protocol

```text
4 个固定批次，6 道验证题，6 个初值
```

四个训练批次事先写好，每批两条，六道验证题独立列出，整个过程不对验证题求梯度。随机种子只决定初始截距。两个方案共享题目、顺序、更新次数和每一个初值。

在批次 $B_t$ 上优化二分之一均方误差。对 $b$ 求导时，平方带下来的二与前面的二分之一相消。

$$
\begin{aligned}
L_t(b)&=\frac{1}{2|B_t|}\sum_{i\in B_t}(x_i+b-y_i)^2,\\
g_t&=b+\overline{x-y}_t,\\
b_{t+1}&=(1-\eta)b_t-\eta\overline{x-y}_t.
\end{aligned}
$$

第一批的两个残差在 $b=0$ 时分别是 $0.2$ 和 $-0.4$，均值为 $-0.1$。如果从零出发，步长 0.1 会把截距推到 0.01，步长 0.5 则推到 0.05。下面使用六个实际生成的初值，每一步都在同一份验证题上计算**没有乘二分之一的均方误差**。

<<< @/public/math-for-llms/code/experiment-tracking-and-reproducibility.py#run

```text
学习率 0.1，验证曲线 0.1668 0.1613 0.1508 0.1458
学习率 0.5，验证曲线 0.1224 0.1240 0.1162 0.1171
```

先只看第二条曲线。第二步比第一步高，第四步也比第三步高。每次只朝当前训练批次的最优点移动，验证误差不保证同步下降。本例预先规定比较第四步。如果事后从每条曲线里挑最低点，就换了一套模型选择规则，应该把停止位置和选择过程都登记下来。

## 3. 同一初值究竟控制了什么 {#replay}

固定学习率和批次序列，另一次训练的截距记作 $b'_t$。两条递推式相减，当前批次的平均残差项完全消掉。

$$
b_t-b'_t=(1-\eta)^t(b_0-b'_0).
$$

四步以后，步长 0.1 还保留初始差异的 $0.9^4=65.61\%$，步长 0.5 只剩 $0.5^4=6.25\%$。这是个能用解析式预测的现象。它只说明这个一维模型的参数对初值有多敏感，验证误差还取决于最终位置与验证最优点之间的距离。

重放时，数据、代码、随机输入和步长都要一致。比较步长时，则需要允许一个字段变化。下面再故意改动裁判编号，看看审计能否发现第二处差异。

<<< @/public/math-for-llms/code/experiment-tracking-and-reproducibility.py#replay

```text
重放一致 True
正常对比 ['lr']
混入新裁判 ['judge', 'lr']
```

这里的相等是同一个解释器内、这个纯 Python 小程序的精确相等。把重放要求搬到真实训练，可以分三层写清楚。

- **字节一致。** 固定运行环境，要求指定产物的字节序列相同。带时间戳的打包文件可单独比较内部参数和元数据。
- **数值接近。** 对照参考量 $a$，接受 $|x-a|\le\epsilon_{\rm abs}+\epsilon_{\rm rel}|a|$。接近零的参考值需要绝对误差项。
- **结论稳定。** 在预先规定的设备、种子和数据范围内，重复实验仍支持同一个有限结论。需要报告差异分布和允许的退化上限。

浮点加法顺序、设备并行归约和数据加载顺序都可能改变末位。固定一个种子不会自动固定这些条件。对外部模型接口，还应保存当时的输入输出和可获得的服务版本，分别说明哪些步骤能重新计算，哪些只能回放已有记录。

## 4. 为什么先逐对相减 {#paired}

对种子 $s$，令 $A_s,B_s$ 分别是小步长和大步长的末次验证损失，定义 $D_s=A_s-B_s$。这样正值表示步长 0.5 更好。若不同初值可以当作独立重复，配对均值的标准误可用下式估计。

$$
\bar D=\frac1m\sum_{s=1}^mD_s,\qquad
\widehat{\mathrm{SE}}(\bar D)=
\sqrt{\frac{\sum_s(D_s-\bar D)^2}{m(m-1)}}.
$$

<<< @/public/math-for-llms/code/experiment-tracking-and-reproducibility.py#paired

```text
0.1 均值 0.13630，范围 [0.11601, 0.19281]
0.5 均值 0.11637，范围 [0.11589, 0.11707]
差值 均值 0.01993，范围 [-0.00013, 0.07691]
配对标准误 0.01228
```

![六个种子各对应两种步长的验证误差，步长零点五的点聚集在相近高度，步长零点一的波动更大。](/math-for-llms/figures/experiment-tracking-and-reproducibility.svg)

图中每个种子左右各一个点，纵向距离表示这对运行的差。横轴只是初值编号，种子 29 不表示比种子 3 训练得更久。先找到间距最大的一对，再试着找出两个点几乎一样高的那一对。

<MathSteps lesson="experiment-tracking-and-reproducibility" title="把六对运行逐一纳入平均">每一步都加入同一初值的两个结果。观察最初一对的差异能否代表最终平均值。</MathSteps>

为什么保留配对关系？直接对随机变量求方差就能看见原因。

$$
\operatorname{Var}(A-B)=
\operatorname{Var}(A)+\operatorname{Var}(B)-2\operatorname{Cov}(A,B).
$$

若某些初值使两个方案都很难优化，正协方差会抵消共同波动。即便协方差很小，配对也保留了「同一个起点换步长会怎样」的解释。打乱两列再相减，均值不变，配对标准误却可能改变。

本例差值均值约为 0.01993，范围从负的 0.00013 到正的 0.07691。按差值近似独立正态的额外假设，用五个自由度的 $t$ 临界值约 2.57，粗略区间为 $0.01993\pm2.57\times0.01228$，跨过零。只有六个初值，而且有一对差距特别大，这个近似应谨慎看待。更重要的是，六次重复复用了同六道验证题，区间没有反映换一批题的波动。

## 5. 从实验记录走到可发布的候选 {#promotion}

设演练规则为平均损失下降，最差一对的损失增加不超过 0.002，并附上独立验收记录。这些门槛是本例预先给定的选择条件，实际项目要按指标尺度和失败成本设定。

<<< @/public/math-for-llms/code/experiment-tracking-and-reproducibility.py#promotion

```text
候选胜出 5/6
独立验收未完成，允许发布 False
```

前两项都满足，最后一项缺失。可以登记一个候选训练方案，暂不替换线上版本。若继续试几十种学习率、提示模板和裁判，再从同一份验证结果里挑冠军，最优分数会混入选择带来的乐观偏差。锁定方案和最终模型文件以后，才轮到独立验收题。

一个可供值班同事使用的版本登记项应能回答以下问题。

1. 正在评审的是哪个模型文件？沿运行编号能否找到配置、输入和逐题预测？
2. 哪些场景测过？短借、普通和特藏各有多少题？哪些读者或语言没有覆盖？
3. 模型、检索索引和提示模板组合是否与验收时一致？开放回答裁判是否更换过？
4. 每个成功回答需要多少词元、多少钱、等多久？比较时是否包含重试和人工接管？
5. 谁在什么条件下批准部署？出现回退信号时，能恢复哪套仍然有效的组合？

保存时间序列而非只存一个最佳值，还能追查成本。比如某次实验前两步误差下降很快，后两步几乎不变，应把节省的计算预算与可能损失的质量一起交给下一轮实验验证。

**动手检查。** 保持批次不动，把两个步长临时设成一样。两条曲线应完全重合，配置审计此时应期望空差异列表。再把第二个方案换回 0.5，只改变裁判编号，确认代码在比较损失前就能发现口径不同。

::: warning 常见误区
跨初值的稳定性、跨题目的泛化和跨环境的可重放性需要不同证据。六次训练共用六道验证题，验证题数仍是六。不要把全部运行次数乘上题数，当作新的独立样本数。
:::

## 本章结论

同批次、同初值的十二次运行给出了六个可解释的差值。候选在五对里取得更低误差，仍有一对略微退化。把曲线、差值和缺少的独立验收一起写进记录，下一位接手的人才能继续判断。

## 检查理解

<details><summary>1 · 两个运行的配置完全相同，为什么仍要不同编号？</summary>

执行时间、运行状态、硬件和产物可能不同。编号定位一次具体执行，配置用于描述它。

</details>

<details><summary>2 · 初值相同，两个步长的第二次更新还从同一点开始吗？</summary>

通常不会。第一次更新已经让参数分开，配对控制的是初始条件和批次路径。

</details>

<details><summary>3 · 训练目标为什么除以二，验证数值却没有？</summary>

训练时二分之一使导数简洁，验证时用标准均方误差。两者的尺度要分别标注。

</details>

<details><summary>4 · 步长 0.5 的曲线更集中，能推出大步长总是更好吗？</summary>

不能。这里的收缩因子来自一维二次目标，其他曲率与步长组合可能振荡甚至发散。

</details>

<details><summary>5 · 打乱两列配对后，平均差为什么没变？</summary>

差值的平均等于两列平均之差，但协方差和标准误依赖对应关系。

</details>

<details><summary>6 · 验证损失差的区间反映了哪些随机性？</summary>

在给定数据、批次和实现下，主要反映初始化变化。题目抽样和环境变化未被纳入。

</details>

<details><summary>7 · 改了提示模板又改裁判，怎样定位哪项造成变化？</summary>

先对同一批固定回答交叉评分，再固定一个裁判比较两种模板生成的结果，保留逐题分歧。

</details>

<details><summary>8 · 为何候选赢了五次仍未上线？</summary>

预先约定的独立验收还没有完成。验证集结果可以筛选候选，不能代替未参与选择的数据。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/02-Experiment-Tracking-and-Reproducibility/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/02-Experiment-Tracking-and-Reproducibility/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/19-Production-ML-and-MLOps/02-Experiment-Tracking-and-Reproducibility/exercises.ipynb)。
- MLflow：[MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/)，对照一次运行、实验分组与模型产物。
- 本站延伸：[17.4 误差分析与消融实验](./error-analysis-and-ablations.md#factorial) · [17.5 在线实验与 A/B 测试](./online-experimentation-and-ab-testing.md)。

下一节：[19.3 特征库与数据契约](./feature-stores-and-data-contracts.md)。
