---
title: 术语、符号与译例
description: 数值计算、线性代数、概率与注意力的中英术语对照，以及中文版的符号和校订约定。
pageClass: math-book
---

# 术语、符号与译例

[全书目录](./index.md) · [数系与数值表示](./number-systems.md) · [注意力机制](./attention.md)

读到 $QK^\top$ 时，先问哪一维是位置，哪一维是特征。看清维度后，转置、缩放和掩码就各有了理由。

## 符号表

| 符号 | 约定 |
| --- | --- |
| $x_i$、$X_{ij}$ | 向量的第 $i$ 个分量、矩阵第 $i$ 行第 $j$ 列 |
| $X^\top$、$I$ | 转置、单位矩阵 |
| $\lVert x\rVert_2$ | 欧几里得范数，即平方和开根号 |
| $\mathbb E[X]$、$\operatorname{Var}(X)$ | 期望、方差 |
| $\ln x$、$\log_2 x$ | 自然对数、以 2 为底的对数；熵分别以奈特、比特计 |
| $B,T,d$ | 批大小、序列长度、模型隐藏维度 |
| $h_q,h_{kv}$ | 查询头数、键值头数 |
| $d_k,d_v$ | 单头查询与键的维度、值的维度 |
| $Q,K,V$ | 查询、键、值矩阵；每行对应一个位置 |
| $S,M,A,Y$ | 缩放后的分数、加性掩码、注意力权重、单头输出 |

数学推导按 1 起算位置，Python 下标从 0 开始。矩阵形状按行、列排列。单头公式通常省略批和头两维，恢复维度时会明确标出顺序。

## 第 1 章的数学语言

| 英文 | 译名与记号 | 怎么读 |
| --- | --- | --- |
| intersection / union | 交集 $A\cap B$ / 并集 $A\cup B$ | 两条规则都满足 / 至少满足一条 |
| relation | 关系 $M\subseteq U\times U$ | 允许哪些有序对 |
| universal / existential quantifier | 全称量词 $\forall$ / 存在量词 $\exists$ | 对每个 / 至少有一个 |
| domain / codomain | 定义域 / 陪域 | 输入集合 / 约定的输出空间 |
| image / preimage | 像 $f(S)$ / 原像 $f^{-1}(T)$ | 从输入找输出 / 从输出条件筛输入 |
| composition | 复合 $g\circ f$ | 先做 $f$，再做 $g$ |
| sum / product | 求和 $\sum$ / 连乘 $\prod$ | 空和为 0，空积为 1 |
| perplexity | 困惑度（PPL） | 真实词元条件概率倒数的几何平均 |
| free / dummy index | 自由指标 / 哑指标 | 指定输出位置 / 在求和内部遍历 |
| contraction | 收缩 | 对指定的轴求和，消去这些轴 |
| invariant | 不变量 | 各步都成立的性质，不要求变量数值不变 |
| induction / counterexample | 归纳法 / 反例 | 从起点证明每一步 / 找到一个不成立的情形 |

## 第 2 章的线性代数

本章单个输入默认写成列向量。若 $A$ 有 $m$ 行、$n$ 列，则 $Ax$ 把 $n$ 个输入分量变成 $m$ 个读数。批量样本按行排列时，同一计算写成 $XA^\top$。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| norm | 范数 $\lVert x\rVert$ | 度量向量长度，比较前说明采用哪一种 |
| orthogonal projection | 正交投影 | 找子空间中离目标最近的点 |
| Gram matrix | 格拉姆矩阵 $A^\top A$ | 逐对记录列向量的点积 |
| pivot | 主元 | 消元时用来消去其他项的非零元素 |
| residual | 残差 $b-Ax$ | 第 2 章统一按观测减预测计算 |
| least squares | 最小二乘 | 让残差的平方和最小 |
| determinant | 行列式 $\det A$ | 方阵的有向体积缩放倍数 |
| condition number | 条件数 $\kappa_2(A)$ | 可逆方阵的最大、最小奇异值之比 |
| rank | 秩 | 线性变换的独立输出方向数 |
| span / basis | 张成空间 / 基 | 全部线性组合 / 张成该空间的线性无关组 |
| null space | 零空间 $\ker A$ | 输出完全不变时，输入可以改变的方向 |
| orthogonal complement | 正交补 $U^\perp$ | 与 $U$ 内所有向量都正交的向量组成的空间 |
| pseudoinverse | 伪逆 $A^+$ | 取最小二乘解中欧氏长度最小的一个 |

## 线性代数与优化

| 英文 | 译名 | 在哪里用 |
| --- | --- | --- |
| dot product | 点积 | 比较查询与键 |
| eigenvalue / eigenvector | 特征值 / 特征向量 | 描述线性变换的不变方向和缩放 |
| singular value decomposition | 奇异值分解（SVD） | 分析低秩近似误差 |
| Gram matrix | 格拉姆矩阵 | 列向量两两点积得到的矩阵 $A^\top A$ |
| Rayleigh quotient | 瑞利商 | 用二次型与长度平方之比度量一个方向 |
| principal component analysis | 主成分分析（PCA） | 在中心化样本上寻找方差最大的正交方向 |
| loading / score | 载荷 / 得分 | 本书分别指主轴的分量和样本沿该轴的投影坐标 |
| whitening | 白化 | 在保留的非零方差方向上将协方差化为单位阵 |
| change of basis | 换基 | 同一向量改用另一组基表示 |
| orthonormal | 标准正交 | 两两垂直且每个向量长度为 1 |
| spectral / nuclear norm | 谱范数 / 核范数 | 最大奇异值 / 全部奇异值之和 |
| positive definite / semidefinite | 正定 / 半正定 | 实对称矩阵在非零方向的二次型恒正 / 非负 |
| Schur complement | 舒尔补 | 消去一组变量后余下的系数矩阵 |
| pivoting | 选主元 | 通过换行或换列选择消元的基准元素 |
| Cholesky factorization | 乔列斯基分解 | 将实对称正定矩阵写成下三角因子乘其转置 |
| gradient | 梯度 | 给出标量函数局部上升最快的方向（欧氏度量、非零梯度） |
| Jacobian matrix | 雅可比矩阵 | 多输出函数的一阶偏导 |
| Hessian matrix | 海森矩阵 | 标量函数的二阶偏导 |
| backpropagation | 反向传播 | 逆序应用链式法则 |
| regularization | 正则化 | 约束模型复杂度，不与归一化混用 |

## 第 4 章的微积分

| 英文 | 译名 | 本书约定 |
| --- | --- | --- |
| limit / continuity | 极限 / 连续性 | 先看附近的值趋向哪里，再与该点的函数值比较 |
| one-sided limit | 单侧极限 | $T\to0^+$ 表示温度从正数一侧趋向零 |
| derivative / differential | 导数 / 微分 | $f'(x)$ 是斜率，$df=f'(x)\,dx$ 是线性预测的变化量 |
| chain rule | 链式法则 | 沿每条依赖路径相乘，各条路径的贡献相加 |
| finite difference | 有限差分 | 用有限步长的函数值估计导数，注意截断和舍入误差 |
| Riemann sum | 黎曼和 | 抽样高度乘区间宽度后求和 |
| antiderivative | 原函数 | 若 $F'=f$，则 $F$ 是 $f$ 的一个原函数 |
| sequence / series | 数列 / 级数 | 分别考察项的极限和部分和的极限 |
| radius of convergence | 收敛半径 | 距展开中心小于该半径时幂级数绝对收敛，端点另判 |
| Taylor polynomial / remainder | 泰勒多项式 / 余项 | $n$ 阶保留到 $n$ 次项，余项是函数值减去多项式值 |

## 数值表示

| 英文 | 译名 | 容易混淆的地方 |
| --- | --- | --- |
| exponent / bias | 指数 / 指数偏置 | 字段值减去偏置才是正规数的实际指数 |
| significand / fraction | 有效数 / 小数字段 | 正规数的有效数包含未存储的前导 1 |
| unit in the last place | 末位单位（ULP） | 随数值所在区间而变 |
| subnormal | 次正规数 | 指数字段全零，小数字段非零 |
| overflow / underflow | 上溢 / 下溢 | 关注可表示范围，不同于一般舍入误差 |
| quantization / dequantization | 量化 / 反量化 | 反量化还原近似值，不能找回丢失的信息 |
| scale / zero point | 尺度 / 零点 | 一个码距代表的值 / 代表实数零的码值 |
| accumulator | 累加器 | 保存中间和，可以比输入更宽 |

## 概率与语言模型

| 英文 | 译名 | 约定 |
| --- | --- | --- |
| entropy | 熵 | 衡量分布的分散程度 |
| cross-entropy | 交叉熵 | 在目标分布下计算负对数预测概率的期望 |
| KL divergence | KL 散度 | 有方向，通常不对称 |
| token / embedding | 词元 / 嵌入 | 词元可以只是词的一部分；嵌入是向量表示 |
| logit | 未归一化得分 | 进入 softmax 之前的实数 |
| softmax | softmax 归一化 | 在指定维度把分数转为非负且和为 1 的权重 |
| causal mask / padding mask | 因果掩码 / 填充掩码 | 分别控制时间顺序和补齐位置 |
| prefill / decode | 预填充 / 解码 | 整段处理提示词 / 逐步生成 |
| KV cache | 键值缓存 | 保存历史位置的键和值 |

## 中文版怎么处理原文

1. **保留可追溯的编号。** 每篇给出固定版本的讲义、理论和练习 Notebook 链接。待译内容只列题名，原书编号与中文网址分开维护。
2. **区分翻译与译编。** 各节按原书主题重新组织，合并重复表格，补足算例前提和推导；不把选译或新增实验标为逐段全译。
3. **符号先定义，公式再使用。** 首次出现的术语给出中英对照。保留代码标识符及通用缩写；量纲、对数底、矩阵方向、舍入方式和内存单位要写清。
4. **实验独立复核。** 本站给出的脚本和中文 Notebook 使用相同源码。原版 Notebook 另列为英文参考，中文版复算范围以各节实测为准。

例如原书 1.1 对机器精度的描述容易让人误以为“小于一个刻度的增量都会消失”。采用就近舍入时，增量超过半个刻度就可能进位。中文版在[舍入实验](./number-systems.md#rounding)里用实际相邻值说明边界。
