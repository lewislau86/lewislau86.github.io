---
title: 实验约定：让表征学习的结果可以复核
description: 统一数据切分、对照、随机性、输出、代码与实验状态的记录方式。
pageClass: representation-learning-course
prev:
  text: 阅读指南
  link: /representation-learning/reading-guide
next:
  text: 参考资料与来源
  link: /representation-learning/references
---

# 实验约定：让表征学习的结果可以复核

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [课程写作规范](../guide/course-conventions.md)

本页规定本书实验怎样实现和报告。全书 31 章已完成独立脚本、已执行 notebook、真实输出与配图；运行和验证范围见[实验环境](./setup.md)。第 29 章保存可变化的真实计时，第 31 章是机制诊断，不代替论文模型复现。

## 1. 一个实验先写清楚五件事

| 项目 | 必须记录的内容 |
| --- | --- |
| 数据 | 来源、许可、样本单位、字段、预处理与数据摘要 |
| 目标 | 训练目标、下游任务、标签定义和评价指标 |
| 切分 | 训练、验证、测试范围；自监督预训练能够看到什么 |
| 对照 | 原始输入、人工特征或其他模型；固定什么、改变什么 |
| 预算 | 数据用量、更新步数、批次、参数量、运行时间和设备 |

表征的几何指标、预测指标和运行成本分别报告。讨论迁移时，明确目标数据是否在任何阶段被使用。

### 入门手算与正式实验分别看

每章 `reader_walkthrough` 是缩小到几个数的机制检查，用来核对形状、手算及单参数修改；结果保存在同一 JSON 的 `reader_walkthrough` 字段中。它不构成新的模型基准，不替代后面的留出指标。小例子使用确定性张量或局部随机数生成器，运行时断言全局 RNG 状态不变，避免改变完整实验的初始化和批次。

新手概念图由 `scripts/generate-representation-learning-reader-figures.py` 生成；图中手算数字与对应章的小例子核对，不充当实测性能数据。正文和 notebook 继续共用唯一脚本。

## 2. 对照保持同一口径

比较模型使用同一组预先生成的 batch；单独的随机数生成器负责数据与批次计划，模型种子只决定初始化。结论性比较至少使用 3 个初始化种子，报告平均与范围；只跑一次时标明单种子，不解读微小差异。

明确固定的是训练步数、已见样本还是总计算时间。一个方法多出预训练阶段时，把这部分成本列出来。调整两项设计时，补充独立对照，或仅对组合效果下结论。

## 3. 时间序列额外记录时间边界

对 L1／L2，每个样本至少记录输入截止时刻、窗口范围与标签期限。按时间切分，检查标签跨界与窗口重叠；归一化等统计量只使用允许的训练数据。自监督预训练也遵守数据边界。

快照与事件数据分别解释，实际可计算的特征由字段决定。先报告未来日期的预测效果；交易费用、执行假设与可成交性明确以后，再报告相应的交易实验。

## 4. 代码与结果只有一个来源

| 产物 | 本书约定 |
| --- | --- |
| 正文 | `docs/representation-learning/<主题>.md` |
| 完整脚本 | `docs/public/representation-learning/code/<主题>.py`，全书 31 章已实现 |
| 代码片段 | 从完整脚本的 region 导入，正文不另抄可运行代码 |
| notebook | `scripts/build-representation-learning-code.py` 从完整脚本生成并执行，预览页位于 `docs/representation-learning/notebooks/` |
| 配图 | `generate-representation-learning-experiment-figures.py` 读取 `scripts/data/representation-learning/` 的真实记录；前沿概念图由原生成脚本维护 |
| 环境 | `docs/public/representation-learning/outputs/environment.json` 记录实际验证版本与设备 |

全书的完整下载包、依赖与复核命令见[实验环境](./setup.md)。各章均提供实际生成的下载文件。正文片段与保存输出均由唯一脚本生成，修改后重新执行独立脚本和 notebook，再刷新数据图。

第 28～31 章还检查完整检查点恢复、实际计时证据、版本拒绝与回滚、几何/置换/干预诊断。性能计时按实际重复分布报告，不作逐字节相等承诺；训练结果、测量协议、字节账本以及图与记录的一致性仍严格检查。

## 5. 每章分别报告正文与实验状态

- **规划提纲：** 已定义问题和设计，正文与代码待完成。
- **论文导读已成文：** 有完整讲解和来源，模型复现另行记录。
- **实验已验证：** 列出实际执行的脚本、环境、数据与核对结果。

复现小型教学现象、使用作者预训练模型和复现论文训练配方，是三种不同的工作，分别标注。

## 6. 目录与提纲维护

章节顺序、主题、学习目标与状态统一保存在课程清单 `docs/.vitepress/representation-learning-course.json`。首页和课程地图读取同一清单；运行以下命令同步侧栏与规划提纲：

```sh
python3 scripts/sync-representation-learning-course.py
python3 scripts/sync-representation-learning-course.py --check
npm run docs:build
```

同步脚本只生成带标记的规划页，不覆盖已成文章节。开始正式写作时，从提纲转为独立正文，完成验证后在清单中更新状态，并同步章间导航。尚未成文的章节集中在侧栏末尾，避免连续翻页误入提纲。

继续阅读：[参考资料与来源 →](./references.md)