---
title: 第 28 章：可复现的表征学习实验
description: 从数据清单、独立随机源到完整检查点，验证同环境下的训练重放与失败分支。
pageClass: representation-learning-course
prev:
  text: 第 27 章 · 状态与动态表征：表示变化的系统
  link: /representation-learning/state-and-dynamics
next:
  text: 第 29 章 · 训练性能、显存与计算成本
  link: /representation-learning/performance-and-cost
---

# 第 28 章：可复现的表征学习实验

[全书目录](./index.md#book-contents) · [上一章](./state-and-dynamics.md) · [实验环境](./setup.md#engineering-labs)

<a href="/representation-learning/notebooks/reproducible-experiments.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/reproducible-experiments.md) · <a href="/representation-learning/code/reproducible-experiments.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 为一次实验记录输入、预处理、配置和批次的摘要。
- 保存并恢复模型、优化器、步号与随机状态。
- 区分逐位重放、独立重跑和统计结论。

**前置：** [评估协议](./evaluating-representations.md)，以及前面至少一个完整表征实验。

**实践方式：** CPU 小实验，安装基础依赖即可。完整脚本带中文注释，notebook 由同一脚本生成并实际执行；不依赖外部数据或模型。
:::

上一次训练有不错的验证结果，第二天却跑不出来。你保存了随机种子，但数据顺序、Dropout 状态和 Adam 的动量都可能变了。可复现首先要求我们说清楚：这一次究竟在复核什么？

<RepresentationLearningMap active="reproducible-experiments" />

## 入门例子：种子是起点，随机状态是读到哪里

把伪随机数想成一条很长但由种子确定的序列。重新设同一种子会回到开头；保存 RNG 状态则记录已经走到的位置。模型初始化和 Dropout 都可能消耗这条序列，所以中断恢复不能只从开头再来。

先在 notebook 取两次数、保存位置、再取一个数；恢复位置后下一次应重复刚才那个数。然后改变一份小配置中的字段，观察 SHA-256 内容指纹变化。摘要用于判断字节内容是否相同，不能从它还原数据，也不是模型权重。

连续训练 → 第 80 步保存 → 重新构造模型 → 加载模型和优化器 → 最后恢复 RNG → 第 81 步继续。Adam 还保留过去梯度的移动统计；少了它，下一步可能不同。下面的磁盘往返会真正检查这条恢复顺序。

## 1. “复现”有三个不同承诺

| 层次 | 要回答的问题 | 本章怎样检查 |
| --- | --- | --- |
| 同环境重放 | 中断前后是否沿同一条数值路径继续？ | 相同 CPU/PyTorch 下，逐参数相等、逐步损失相等 |
| 独立重跑 | 脚本离开仓库后，是否仍能重建数据和输出？ | 脚本自带数据，构建器在临时工作目录执行脚本与 notebook |
| 统计稳定 | 换初始化或数据切分，结论还能否成立？ | 三个初始化分别重放；不把单条精确轨迹当作泛化证据 |

同一个种子不能让不同 PyTorch 版本、BLAS 或 CPU/GPU 自动逐位一致。`use_deterministic_algorithms` 能帮助发现或避免部分非确定性路径，但无法把所有环境变成相同环境。实验证据应同时记录版本、设备、线程数和适用边界。

对 L1／L2 数据，还需记录实际数据片段、交易日、资产、字段单位、时区、接收时间口径、去重规则以及标签支持范围。记录一个文件名，不能证明第二天读到的文件内容相同。

## 2. 给一次实验建立清单

本例生成 1,024 个 12 维样本，前 768 个训练，后 256 个测试。标签来自前两个字段的乘积与第三个字段的组合。各字段尺度不同；均值与标准差只在训练集拟合，然后原样用于测试。

批次计划由独立的 `torch.Generator` 一次生成：160 个逻辑批次，每批 64 条。三种初始化共享这份计划。数据、标签、归一化统计和批次都按实际张量的类型、形状与字节计算 SHA-256；配置清单再生成自己的摘要。

<<< @/public/representation-learning/code/reproducible-experiments.py#data

摘要用于判断“输入是否相同”，不替代数据本身。真实项目还要保留可访问的数据快照或版本、读取代码版本和使用权限。本书的脚本是唯一代码来源；notebook 保存脚本摘要，整包保存源码、输出、环境及实验 JSON。

![训练数据在标准化前后的协方差，以及完整恢复前后的损失曲线。](/representation-learning/figures/reproducible-experiments-before-after.svg)

[打开原图](/representation-learning/figures/reproducible-experiments-before-after.svg)

前两幅图来自同一批训练数据。标准化使各字段方差处于相近尺度，协方差的非对角项仍可存在，它不是白化。下排均使用初始化 11：左图完整恢复曲线与连续训练重合，右图显示只恢复权重后的轨迹变化。重合看不清时，以程序中的逐项相等断言为准。

## 3. 检查点要保存训练状态

设一次更新写为：

$$
(\theta_{t+1}, o_{t+1}, r_{t+1})
=U(\theta_t,o_t,r_t,b_t),
$$

其中 $\theta_t$ 是参数，$o_t$ 是优化器状态，$r_t$ 是随机状态，$b_t$ 是批次。只恢复参数，通常不足以恢复同一次更新。

本章的网络为 12→24→4→2，包含 Tanh 和 Dropout；使用 Adam，学习率 0.003。在第 80 次更新后，实际写入一个临时磁盘文件，保存模型、优化器、CPU RNG、下一步步号与清单摘要。恢复顺序也有意义：先构造模型，再加载权重与优化器，最后恢复 RNG，因为构造模型本身会消耗随机数。

<<< @/public/representation-learning/code/reproducible-experiments.py#checkpoint

本例不含学习率调度器、AMP scaler、CUDA RNG、随机数据增强或有内部游标的数据加载器；使用它们时要逐项纳入恢复状态。多工作进程采样、分布式训练与跨设备恢复，需要另外设计和验收。

## 4. 用失败分支证明恢复条件

每个初始化运行三条分支：完整连续训练 160 步；训练 80 步后完整恢复；训练 80 步后仅恢复权重与步号，遗漏优化器和 RNG。第三条同时遗漏两项，用于证明“仅权重不足”，不用于区分两项各自的贡献。

<<< @/public/representation-learning/code/reproducible-experiments.py#experiment

<<< @/public/representation-learning/outputs/reproducible-experiments.txt

三个初始化的完整恢复均与连续训练逐位相等，测试准确率分别为 0.851562、0.843750 和 0.832031。不完整分支的最大参数差异分别约为 0.086490、0.068931 和 0.118127。参数不同并不保证测试准确率一定降低；同一测试分数也不能证明恢复了同一模型。

脚本还实际加载一份被篡改的清单，要求恢复入口抛出异常。数据或配置变了，即使权重尺寸还能加载，也应开始一项新实验，而不是继续声称是原实验的恢复。

![连续训练、完整恢复与不完整恢复的测试指标，以及参数差异。](/representation-learning/figures/reproducible-experiments-experiment.svg)

## 5. 从一次运行交付到一次可复核比较

交付时沿一条链保存：数据版本与切分 → 预处理统计 → 模型及读出配置 → 批次计划 → 检查点 → 评估输出 → 作图数据。模型初始化种子与批次种子分别命名；用验证集作选择，把测试集留给确定方案后的评价。

本书的构建器先在临时目录执行独立脚本，再在另一目录执行 notebook。除第 29 章的真实耗时外，JSON 与 stdout 在验证环境中严格核对；静态图和交互图使用同一份记录。代码改变后重新生成，避免正文、notebook 和图片各自保留旧结果。

::: warning 常见误区
只保存 `state_dict` 不等于可恢复训练。逐位相同是环境内的重放承诺，不是跨平台保证；测试准确率相同也不能替代参数与轨迹检查。
:::

## 本章结论

复现是一条完整的状态与证据链。先明确要重放的环境和协议，再用正常与失败分支检查；随后用多个初始化与留出数据研究结论的稳定性。

## 检查理解

1. 恢复时为什么最后再设置 RNG？

   <details><summary>参考答案</summary>

   模型构造会消耗随机数；若先恢复 RNG 再构造模型，Dropout 后续看到的随机状态就偏移了。

   </details>

2. 为什么模型和数据分别设置种子？

   <details><summary>参考答案</summary>

   使样本与批次不随模型初始化变化，从而把比较中的随机来源分开。真实数据内容还需要版本或摘要。

   </details>

3. 完整重放成功，是否证明模型能泛化？

   <details><summary>参考答案</summary>

   没有。它只证明这套环境和状态下的重放；泛化仍需未参与训练与选择的留出数据及相应统计。

   </details>

## 参考资料

- [PyTorch 2.11：Reproducibility](https://docs.pytorch.org/docs/2.11/notes/randomness.html)。
- [PyTorch：Saving and Loading a General Checkpoint](https://docs.pytorch.org/tutorials/recipes/recipes/saving_and_loading_a_general_checkpoint.html)。

资料核对日期：2026-12-10。正文与实验独立编写；参考文档中的完整系统不属于本章验收范围。

继续阅读：[第 29 章：训练性能、显存与计算成本 →](./performance-and-cost.md)。
