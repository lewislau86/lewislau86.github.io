---
title: "3.3 · 主成分分析"
description: "用六个二维样本手算协方差、主轴与解释方差，旋转投影线验证重建误差，再把主成分白化。"
pageClass: math-book
outline: 2
---

# 3.3 · 主成分分析

[全书目录](./index.md) · [上一节](./svd.md) · [术语表](./glossary.md) · [下一节](./linear-transformations.md)

::: tip 本章学习目标
能从样本算出第一主轴，解释最大方差与最小重建误差的关系，区分中心化、标准化和白化。

**前置：** [2.1 正交投影](./vectors.md#projection) · [3.2 奇异值分解](./svd.md)。

**实践方式：** [pca.ipynb](/math-for-llms/notebooks/pca)（预览代码和输出） · <a href="/math-for-llms/code/pca.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="2" />

上一节约束的是仪器，这一节约束的是数据。给定六次二维输入，每次只能保存一个实数。允许另外保存一份所有样本共用的均值和一根单位轴。怎样选这根轴，才能让六个重建点尽量靠近原始位置？

## 1. 先把直线移到数据中间

把六个样本按行写下来：

$$
(4,2),\ (2,0),\ (4,1),\ (2,1),\ (3,2),\ (3,0).
$$

第一列平均是 3，第二列平均是 1。记均值向量为 $\mu=(3,1)^\top$，原样本为 $x_i$，中心化（centering）后的向量为 $r_i=x_i-\mu$。把 $r_i^\top$ 叠成矩阵 $X$。

为什么可以把直线固定在均值上？设候选直线通过 $b$，方向为单位向量 $w$。垂直残差由 $P=I-ww^\top$ 提取。把 $x_i-b$ 拆为 $r_i+(\mu-b)$，展开平方和：

$$
\sum_i\lVert P(x_i-b)\rVert^2
=\sum_i\lVert Pr_i\rVert^2+n\lVert P(\mu-b)\rVert^2.
$$

交叉项为零，因为 $\sum_i r_i=0$。让 $b=\mu$，第二项就降到了零。接下来只需转动直线。

![六个样本在穿过均值的斜线上留下四个不同投影位置，四条虚线表示重建残差。](/math-for-llms/figures/pca.svg)

顺着虚线读，$(4,1)$ 和 $(3,2)$ 被压到同一个点 $(3.5,1.5)$。右上和左下的两个样本原本就在主轴上，重建时没有移动。

## 2. 一根轴保留多少变化？ {#variance}

主成分分析（principal component analysis，PCA）把第一根轴选在投影方差最大的方向。样本沿 $w$ 的得分（score）是 $t_i=w^\top r_i$。得分均值为零，按样本方差的口径，

$$
s_w^2=\frac{\sum_i t_i^2}{n-1}
=w^\top Cw,\qquad C=\frac{X^\top X}{n-1}.
$$

$C$ 叫样本协方差矩阵（sample covariance matrix）。本例两列的平方和各为 4，点积为 2，分母为 5，所以 $C$ 恰好是上一节 $A^\top A$ 的 $2/5$ 倍。这是我们刻意选取的数据，真实样本的主轴通常与权重的奇异向量不同。

::: info 动手核对
本节片段来自<a href="/math-for-llms/code/pca.py" download>完整实验脚本</a>。运行 `python pca.py`，或在 [Notebook](./notebooks/pca.md) 中逐格对照。
:::

<<< @/public/math-for-llms/code/pca.py#covariance

```text
协方差 [[0.8, 0.4], [0.4, 0.8]]
解释方差比 [0.75, 0.25]
```

两条单位主轴为 $v_1=(1,1)^\top/\sqrt2$、$v_2=(1,-1)^\top/\sqrt2$，特征值为 1.2、0.4。把任意单位方向写成 $w=av_1+bv_2$，有 $a^2+b^2=1$，于是

$$
w^\top Cw=1.2a^2+0.4b^2=1.2-0.8b^2.
$$

最大值出现在 $b=0$。在更高维中，要求下一根轴与已选的轴正交，再做同样的最大化，就会按特征值降序依次选出其余主轴。若用拉格朗日乘子，对 $w^\top Cw-\lambda(w^\top w-1)$ 求驻点也会得到 $Cw=\lambda w$。

## 3. 方差最大时，误差去了哪里？

重建公式是 $\hat x_i=\mu+t_iw$。由直角三角形的勾股关系，每个样本的长度平方分成投影和残差两部分。六个样本总共是 8，所以

$$
\sum_i\lVert x_i-\hat x_i\rVert^2=8-5s_w^2.
$$

这给出另一个选择主轴的办法。只看最小的残差平方和，也会选到同一条线。

<<< @/public/math-for-llms/code/pca.py#scan

<MathSteps lesson="pca" title="把投影线从水平转到竖直">停在 45°，对照方差和残差。再比较 30° 和 60° 两帧。</MathSteps>

在 45°，残差平方和是 $8-5\times1.2=2$。如果报告每个样本的平均平方距离，分母用 6，结果是 $1/3$。如果报告每个标量的平均平方误差，分母用 12，得到 $1/6$。这三个值描述同一批重建，口径各有用途。

## 4. 用 SVD 直接读出结果 {#scores}

对中心化矩阵写出 $X=U\Sigma V^\top$，代入协方差的定义，得到

$$
C=V\frac{\Sigma^2}{n-1}V^\top,\qquad XV=U\Sigma.
$$

这里使用薄 SVD，右轴是原始特征坐标系里的主轴，得分矩阵的每一行对应一个样本。奇异值平方为 6、2，对应解释方差比（explained variance ratio）为 $6/8$ 和 $2/8$。若阈值为 90%，本例必须保留两维。

想象六行来自六个词元的隐藏状态。画二维散点图前，可以先报告前两维保留了多少变化。若想比较两批词元，应用同一个参考均值和同一组轴。两批分别拟合时，主轴可能翻转或交换，相同坐标未必指向相同方向。用训练集拟合的均值和轴也应原样用于验证集。

## 5. 白化会改变点间距离

把非零方差主轴上的得分除以各自的标准差，得到 PCA 白化（whitening）坐标 $z_j=t_j/\sqrt{\lambda_j}$。主成分之间协方差已经为零，除法再把对角元变为 1。Notebook 末格算出

```text
白化协方差 [[1.0, 0.0], [0.0, 1.0]]
```

标准化通常在原坐标上逐列除以标准差，仍可能保留相关性。全维且满秩时，沿主轴白化后再乘 $V$ 旋回原坐标，得到 ZCA 白化。小特征值方向会被放大，可以舍弃它或在分母中加入正则项，后者会改变单位方差的结论。

若样本围成圆环，单条直线可能折叠不同位置。核 PCA（kernel PCA）可以在非线性特征空间中求主轴，计算对象变成中心化的样本间核矩阵。若关心观测噪声，可用概率 PCA，让低维高斯变量经线性映射生成观测，再加入各方向方差相同的独立高斯噪声。这两种扩展的假设不同，本节实验只验证普通线性 PCA。

::: warning 常见误区
- 跳过中心化得到的是关于原点的二阶矩，较大均值可能主导第一根轴。
- 主轴是特征空间中的方向，得分是每个样本在这个方向上的坐标。
- 高方差反映样本变化大小。一个低方差方向也可能正好区分两个类别。
:::

## 本章结论

本例只存和方向的得分就能保留 75% 的中心化能量。重建先沿轴放回投影，再加回均值。方差、误差平方和和平均误差之间的换算，关键是分清分母。

## 检查理解

<details><summary>1 · 所有样本同时向右平移 10，协方差会变吗？</summary>

均值向右平移 10，中心化矩阵逐项不变，因此协方差不变。

</details>

<details><summary>2 · 第一列平方和为 4，为什么方差是 0.8？</summary>

本例使用样本方差，分母为 $6-1=5$，结果为 $4/5$。

</details>

<details><summary>3 · 样本 (4, 1) 的第一主成分得分是多少？</summary>

减均值得 $(1,0)$，沿选定的正向主轴投影，得 $1/\sqrt2$。

</details>

<details><summary>4 · 只留第一根轴，该样本重建到哪里？</summary>

投影向量为 $(1/2,1/2)$，加回 $(3,1)$ 得 $(3.5,1.5)$。

</details>

<details><summary>5 · 把第一根轴整体反向，重建会变吗？</summary>

得分也反向，两者乘积保持不变。

</details>

<details><summary>6 · 为什么两根轴互相垂直却有不同的方差？</summary>

正交只约束两个方向之间的夹角，数据沿每个方向的分散程度由对应特征值决定。

</details>

<details><summary>7 · 若改用分母 n，解释方差比是多少？</summary>

两个特征值都乘以 $5/6$，比例仍为 75% 和 25%。

</details>

<details><summary>8 · 样本数少于特征数时，能对所有特征做精确白化吗？</summary>

中心化后的秩至多为 $n-1$。零方差方向无法通过缩放得到单位方差，需限制在非零子空间中。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/03-Principal-Component-Analysis/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/03-Principal-Component-Analysis/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/03-Advanced-Linear-Algebra/03-Principal-Component-Analysis/exercises.ipynb)。
- 对照 [3.1 瑞利商](./eigenvalues.md#power) · [3.2 截断误差](./svd.md#truncate)。

把同一批向量换一组坐标，矩阵也要跟着变。[3.4 线性变换 →](./linear-transformations.md)
