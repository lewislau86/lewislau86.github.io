---
title: "第 2 章：向量空间、距离与相似度"
description: "用可手算的近邻实验比较内积、欧氏距离与余弦，并实现训练集标准化和零向量检查。"
pageClass: representation-learning-course
prev:
  text: 第 1 章 · 从原始数据到可用表征
  link: /representation-learning/what-is-a-representation
next:
  text: 第 3 章 · 低维结构与 PCA
  link: /representation-learning/low-dimensional-structure
---

# 第 2 章：向量空间、距离与相似度

<a href="/representation-learning/notebooks/geometry-and-similarity.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/geometry-and-similarity.md)

[全书目录](./index.md#book-contents) · [上一章](./what-is-a-representation.md) · [下一章](./low-dimensional-structure.md)

::: tip 本章学习目标
- 根据查询和候选矩阵的形状，写出批量相似度计算。
- 解释长度、方向和坐标尺度怎样影响近邻排序。
- 验证单位向量的距离恒等式，处理零向量并隔离训练统计量。

**前置：** [第 1 章](./what-is-a-representation.md)的输入—表征—读出链。

**实践方式：** [notebook 与已执行输出](./notebooks/geometry-and-similarity.md)。本章是确定性算例，没有模型训练，不需要用初始化种子重复同一组算术。
:::

上一章把输入变成了两个数。现在你想检索最接近某个向量的样本，遇到一个选择：方向更接近，但长度差很多的向量，应该排在前面吗？

查询是 $q=(1,0)$，三个候选是 $A=(0.9,0.1)$、$B=(10,4)$、$C=(0.6,0.8)$。先不要运行代码：按“点积最大”“直线距离最小”和“方向最接近”，各写一个排序。它们会一样吗？

<RepresentationLearningMap active="geometry-and-similarity" />

## 入门例子：把两个查询排成一张表

令两个查询为 $(1,0)$、$(0,1)$，候选为 $(1,2)$、$(3,4)$、$(-1,0)$。查询矩阵有两行两列，候选矩阵有三行两列。把候选转置后，每一列就对应一个候选：

$$
\begin{bmatrix}1&0\\0&1\end{bmatrix}
\begin{bmatrix}1&3&-1\\2&4&0\end{bmatrix}
=\begin{bmatrix}1&3&-1\\2&4&0\end{bmatrix}.
$$

结果的第一行是第一个查询对三个候选的点积，第二行是第二个查询的结果。矩阵乘法的一个格子，就是左边一行与右边一列对应相乘后相加。`dim=1` 表示沿列方向处理每一行内部的特征，`dim=0` 则把不同样本的同一列放在一起处理。

先在 notebook 的入门单元核对这张表，再把第二个查询改为 $(1,1)$；预期第二行变成 $(3,7,-1)$。后面的长度、距离和余弦都是在这套行列约定上计算。

## 1. 先分清长度、方向和距离

欧氏长度为 $\|z\|_2=\sqrt{\sum_j z_j^2}$。两个向量的内积可写成：

$$
q^\top z=\|q\|_2\|z\|_2\cos\theta.
$$

它同时受长度与夹角影响。$B$ 的第一维很大，虽然方向偏离查询，点积仍可能最大。欧氏距离 $\|q-z\|_2$ 直接比较坐标差，长度相差很大的候选会受到惩罚。

余弦相似度把长度除掉：

$$
s_{\cos}(q,z)=\frac{q^\top z}{\|q\|_2\|z\|_2}.
$$

这是一种选择：希望正比例缩放不改变相似性。它是否合适，要由长度携带的信息决定。

![三个候选向量在内积、欧氏距离和余弦相似度下具有不同的数值与排序。](/representation-learning/figures/geometry-and-similarity-experiment.svg)

**怎么读这张图：** 内积和余弦取较大值优先，距离取较小值优先；三个面板纵轴单位不同，不能跨面板比较柱高。数值来自固定的四个向量，没有拟合过程。

## 2. 用形状约束批量计算

把 $B_q$ 个查询排列成 $Q\in\mathbb R^{B_q\times D}$，把 $B_i$ 个候选排列成 $Z\in\mathbb R^{B_i\times D}$。$QZ^\top$ 的形状是 $[B_q,B_i]$，每一行对应一个查询对所有候选的分数。

| 张量 | 本次形状 | 每个轴的含义 |
| --- | --- | --- |
| `query` | `[1, 2]` | 查询数、特征维数 |
| `items` | `[3, 2]` | 候选数、特征维数 |
| 内积或距离矩阵 | `[1, 3]` | 查询、候选 |
| `normalize(..., dim=1)` | 保持原形状 | 分别规范每一行样本 |

如果对 `dim=0` 规范化，就是跨样本缩放每一列，含义已经变了。接口不会因为选错轴就一定报错，所以形状检查也是语义检查。

::: info 代码只有一个来源
片段导入自<a href="/representation-learning/code/geometry-and-similarity.py" download>完整脚本</a>。完整 imports、交互图与输出见 [notebook 预览](./notebooks/geometry-and-similarity.md)。
:::

<<< @/public/representation-learning/code/geometry-and-similarity.py#metrics

本章使用 `float64`，减少恒等式验证中的单精度舍入干扰。实际编码器仍需按部署精度重新检查排序和近似检索误差。

## 3. 单位球面上，两个排序为什么一致

对非零向量定义 $\bar q=q/\|q\|_2$ 和 $\bar z=z/\|z\|_2$。展开平方距离：

$$
\begin{aligned}
\|\bar q-\bar z\|_2^2
&=\|\bar q\|_2^2+\|\bar z\|_2^2-2\bar q^\top\bar z\\
&=2-2s_{\cos}(q,z).
\end{aligned}
$$

因此，在查询和候选都为单位长度的条件下，按余弦降序与按欧氏距离升序得到相同排序，除去并列和浮点误差。本章用断言检查这个关系。

<<< @/public/representation-learning/code/geometry-and-similarity.py#checks

`F.normalize` 使用 $\max(\|z\|,\epsilon)$ 保护分母。零向量经过接口可以保持零值，但没有方向，不能自动赋予“与任何东西都不相似”的业务含义。本章在入口拒绝零向量；实际系统也可以选择单独回退，前提是明确定义并记录。

代码还检查正数倍缩放不改变余弦。负数倍缩放会翻转方向，不属于这一不变性。

## 4. 单位化与标准化解决不同问题

单位化对每行向量除以它自己的长度；标准化对每列特征减去训练均值，再除以训练标准差：

$$
\tilde x_j=\frac{x_j-\mu_j^{\mathrm{train}}}{\max(\sigma_j^{\mathrm{train}},\epsilon)}.
$$

单位化强调方向，标准化改变不同字段的相对尺度。例如欧氏距离中，一个单位为元、另一个单位为手的字段，数值尺度可能差很多；是否让它们有相同权重，是建模决定。

<<< @/public/representation-learning/code/geometry-and-similarity.py#standardize

测试值比训练值大很多。经训练统计量转换后，它也应该得到很大的值；不要为了拉回漂亮的范围，合并测试集重新计算均值。部署时，已经冻结的预处理参数应保持相同。

训练集常数列的标准差接近零。本章用下界保护计算；实际使用时还应记录字段的业务定义，决定删除、保留为零或另作编码，避免把数值保护误认为特征处理已经完成。

## 5. 核对手算与程序输出

<<< @/public/representation-learning/outputs/geometry-and-similarity.txt

点积把 $B$ 放在最前，欧氏距离依次选择 $A,C,B$，余弦则为 $A,B,C$。差异完全来自度量方式，无须训练任何网络。

如果长度代表文本出现强度、成交量或模型的不确定性，单位化会让后续读出无法仅从方向找回它。可以把单位方向和原长度分开输入，再在固定任务上比较。这里提供的是设计选项，还没有实际行情实验。

## 6. 从这个算例走向真实检索

向量接口至少需要固定维数、dtype、归一化规则和模型版本。查询与候选若使用不同预处理，即使矩阵乘法能执行，排序也可能失去定义。

样本距离近，只说明它们在当前编码和度量下接近。语义相关性需要任务标签或人工相关性标注来验证。二维图能帮助理解度量，不能证明高维近邻符合业务意义；[第 4 章](./evaluating-representations.md)会把几何与任务指标放在一起检查。

::: warning 常见误区
- 点积排序和余弦排序只有在相应长度条件下才一致。
- 对测试集重新拟合标准化会改变协议，也让编码依赖同批其他测试样本。
- 数值没有 NaN，不代表零向量、常数列或错误轴已经具有正确含义。
:::

## 本章结论

度量定义了后续系统怎样使用表征。先明确长度是否应保留、字段怎样缩放，再选相似度。单位球面的恒等式可以用公式和断言核对，预处理统计量需要像模型参数一样固定和版本化。

## 检查理解

1. 候选已经单位化，查询长度为 3，点积与余弦排序是否相同？

   <details><summary>参考答案</summary>

   对这个非零查询相同，因为分数只差公共正因子 3；不同查询之间的分数尺度仍可能不同。欧氏距离公式的常数也随查询长度变化，但对同一查询仍保持相同候选排序。

   </details>

2. 给每个向量乘不同正数，欧氏排序是否一定保持？

   <details><summary>参考答案</summary>

   不保持。欧氏距离直接比较新坐标；正比例缩放不改变的是余弦。脚本中的正缩放断言仅检查余弦。

   </details>

3. 只保存编码器权重，没有保存标准化参数，会怎样？

   <details><summary>参考答案</summary>

   无法完整复现原输入到向量的映射。预处理与编码器共同定义表征，重新计算统计量可能改变距离、预测结果和索引兼容性。

   </details>

## 参考资料

- [PyTorch：normalize](https://docs.pytorch.org/docs/2.11/generated/torch.nn.functional.normalize.html)：维度、范数与 epsilon。
- [PyTorch：cdist](https://docs.pytorch.org/docs/2.11/generated/torch.cdist.html)：批量成对距离。
- [PyTorch：matmul](https://docs.pytorch.org/docs/2.11/generated/torch.matmul.html)：矩阵乘法及批次维度。

下一章：[低维结构与 PCA →](./low-dimensional-structure.md)。度量固定之后，我们开始研究哪些方向值得保留。
