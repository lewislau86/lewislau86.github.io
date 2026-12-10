---
title: "第 27 章：状态与动态表征：表示变化的系统"
description: "区分观测、隐状态与可供预测的历史。"
pageClass: representation-learning-course
prev:
  text: 第 26 章 · 多模态表征：连接不同的数据世界
  link: /representation-learning/multimodal-representations
next:
  text: 第 28 章 · 可复现的表征学习实验
  link: /representation-learning/reproducible-experiments
---

# 第 27 章：状态与动态表征：表示变化的系统

[全书目录](./index.md#book-contents) · [上一章](./multimodal-representations.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/state-and-dynamics.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/state-and-dynamics.md) · <a href="/representation-learning/code/state-and-dynamics.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 区分观测、隐状态与可供预测的历史。
- 学习压缩状态并与当前观测、完整历史线性基线比较。
- 按完整轨迹留出，检查动力学变化后的失效。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

一张快照中的位置相同，下一步却可能完全不同：物体可能正在向左，也可能正在向右。状态表征要用过去的观测概括未来预测需要的信息。这与盘口历史编码相通，但在模拟器里，我们还可以核对被隐藏的真实状态。

<RepresentationLearningMap active="state-and-dynamics" />

## 入门例子：相同位置，下一步也可能不同

把当前位置都设为 $q=0$，一个对象的隐藏坐标为 $v=1$，另一个为 $v=-1$。在本章衰减旋转系统里，下一步位置分别为 $\pm0.99\sin(0.18)\approx\pm0.177239$。一张只给出 q=0 的快照无法区分它们，短历史则可能提供运动方向。

这里的 v 是模拟器定义的耦合坐标，没有额外规定物理速度单位。学习出的三个状态维度可以混合 q、v；即使还能预测未来，也不自动逐维对应真实因素。这和第 8 章的预测目标、第 20 章的历史编码相连。

先在 notebook 保持 q 不变、交换 v 的符号，观察两段无噪声轨迹分开。实际实验加噪声、按完整轨迹留出，再用读出检查隐藏状态信息，不能把一次恢复诊断叫作唯一因果状态识别。

## 1. 状态是对未来有用的历史摘要

一般动态系统写为 $s_{t+1}=f(s_t,a_t,\epsilon_t)$，观测 $o_t=g(s_t,\eta_t)$。单个观测不一定包含完整状态；编码器可用历史 $z_t=e(o_{t-W+1:t})$，再预测未来或选择动作。

本章不含动作，使用二维衰减旋转：

$$
\begin{bmatrix}q_{t+1}\\v_{t+1}\end{bmatrix}
=0.99\begin{bmatrix}\cos\theta&\sin\theta\\-\sin\theta&\cos\theta\end{bmatrix}
\begin{bmatrix}q_t\\v_t\end{bmatrix}+\epsilon_t,
\qquad o_t=q_t+\eta_t.
$$

$v$ 是与位置耦合的隐藏状态坐标，并非额外标注的物理速度单位。仅看 $q_t$ 难区分变化方向，短历史则能估计隐藏分量。模拟器真值只用于生成数据和额外诊断，不作为编码器输入。

## 2. 可预测不等于恢复了唯一真状态

编码器输出 $z$ 可以经过可逆变换而保持同样预测能力；坐标不自动具有物理意义。预测未来的一个变量，也不保证保留控制或其他任务所需的一切信息。

世界模型通常还需要动作条件、长期滚动、随机性与规划评估。本章只直接预测未来四步位置，不把短期读出叫作完整世界模型。线性系统本来就有强线性历史基线，必须保留它。

## 3. 动手：先划分，再构造输入

独立生成 48／12／16 条训练、验证、测试轨迹，另有 16 条改变旋转角度的压力轨迹，每条 72 步。每个窗口含过去 8 个观测，目标为未来 4 个真实位置；先分轨迹再切窗，得到 2,928／732／976／976 个窗口。同一集合内部窗口相关，不能把它们当作独立轨迹数量。

<<< @/public/representation-learning/code/state-and-dynamics.py#data

## 4. 编码器与对照怎样训练

当前观测 1 维、历史 8 维、学习状态 3 维；学习编码器为 8→24→3、Tanh，配四步预测头，用训练范围目标训练 300 次、batch 64、Adam 0.003，三初始化共享批次。训练完冻结，三组统一岭回归预测未来四步位置，另拟合训练真值上的隐藏坐标诊断探针。归一化和读出均只拟合训练轨迹。

<<< @/public/representation-learning/code/state-and-dynamics.py#model

<<< @/public/representation-learning/code/state-and-dynamics.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/state-and-dynamics-before-after.svg)

[打开前后对照原图](/representation-learning/figures/state-and-dynamics-before-after.svg)

第一排左图展示第一条完整测试轨迹：可见位置与隐藏状态，隐藏线仅供读者诊断；右图为种子 11 的冻结状态探针对同一轨迹有效窗口的恢复。第二排用隐藏坐标的正负着色，比较完整历史 PCA 与三维学习状态 PCA；着色真值没有进入编码器训练。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/state-and-dynamics.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/state-and-dynamics-experiment.svg)

同分布测试未来 MSE：当前观测 0.112942，线性历史 0.001685，学习状态均值 0.002874、范围 0.002700～0.003203。历史显著帮助预测，但压缩模型未超过强线性基线。旋转角由 0.18 改到 0.42 后，线性历史 MSE 达 1.268077、学习状态约 1.076898，都明显失效；原训练关系不能保证迁移。

## 6. 接到真实任务时替换什么

交易、设备和机器人数据先明确观测、动作、状态和预测期限；以独立连续片段、设备或时间段留出。模拟真值适合诊断可观测性，真实系统中则需利用可验证的多任务或未来读出。只有进一步评价长期滚动、动作干预与控制，才能讨论世界模型的使用价值。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
隐状态可被线性探针读出，不代表编码器恢复了唯一因果状态。窗口很多不等于独立轨迹很多；动力学改变后，原来的状态与预测头都可能失效。
:::

前后图最后一幅补上入门例子的两条未来轨迹：当前观测均为 q=0，隐藏坐标取相反值，所以后续位置分开。它直接来自 `reader_walkthrough` 的旋转递推；这些坐标是教学系统定义的状态，不作物理速度解释。

## 本章结论

历史能补足单次观测缺失的动态信息。压缩状态需要和强历史基线比较，并在动力学变化时重新验证，不能只看训练分布上的预测。

## 检查理解

1. 为什么当前位置不足以预测下一段？

   <details><summary>参考答案</summary>

   同一位置可以配不同隐藏状态；旋转系统的下一位置同时依赖两者，历史提供变化方向信息。

   </details>

2. 学习状态超过当前值，却输给历史线性模型说明什么？

   <details><summary>参考答案</summary>

   说明历史信息有用，但当前非线性压缩与训练预算没有超越线性系统的强基线，不能只与弱基线比较。

   </details>

3. 状态能恢复隐藏坐标，是否就能控制系统？

   <details><summary>参考答案</summary>

   还缺动作条件、长期误差、干预和策略评价。短期监督与诊断探针不足以证明控制能力。

   </details>

## 参考资料

- [World Models](https://arxiv.org/abs/1803.10122)：学习环境表示与动态模型的研究入口。
- [Learning Latent Dynamics for Planning from Pixels](https://arxiv.org/abs/1811.04551)：潜在动态与规划；本章未实现控制或论文模型。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 28 章：可复现的表征学习实验 →](./reproducible-experiments.md)。
