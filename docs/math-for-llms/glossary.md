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

## 第 5 章的多元微积分

第 5 章默认把梯度写成列向量。对 $F:\mathbb R^n\to\mathbb R^m$，雅可比矩阵有 $m$ 行、$n$ 列。符号上方的点表示沿给定输入方向的变化率，横线表示标量目标对该变量的梯度。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| partial derivative / gradient | 偏导数 $\partial_i f$ / 梯度 $\nabla f$ | 固定其他坐标求导，再按输入顺序排成一列 |
| directional derivative | 方向导数 $D_v f$ | 可微时等于 $\nabla f^\top v$，比较单位距离的变化时取单位向量 |
| Jacobian / Hessian | 雅可比矩阵 $J_F$ / 海森矩阵 $H_f$ | 分别对向量输出和标量函数的梯度求导 |
| JVP / VJP | 雅可比向量积 / 向量雅可比积 | 输入方向向前传 $Jv$，输出权重向后传 $J^\top u$ |
| Hessian-vector product | 海森向量积（HVP） | $H_f v$ 是梯度沿 $v$ 的变化率 |
| backpropagation | 反向传播 | 沿每条边乘局部导数，在共享节点累加 |
| stationary point / saddle point | 驻点 / 鞍点 | 梯度为零只说明驻点，鞍点附近既有更高值又有更低值 |
| Lagrange multiplier | 拉格朗日乘子 | 等式乘子不限符号，不等式乘子配合约束方向确定符号 |
| complementary slackness | 互补松弛 | 不等式有严格余量时，对应乘子为零 |
| automatic differentiation / dual number | 自动微分 / 双数 | 按基础运算组合导数，双数把函数值和一个切向量放在一起 |

## 第 6 章的概率论

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| sample space / event | 样本空间 $\Omega$ / 事件 | 完整结果的集合 / 其中可赋予概率的子集 |
| conditional probability | 条件概率 $P(A\mid B)$ | 已知 $B$ 后重新计算 $A$ 的概率 |
| prior / likelihood / posterior | 先验 / 似然 / 后验 | 更新前的分布、给定参数时观测数据的可能性、更新后的分布 |
| PMF / PDF / CDF | 概率质量函数 / 概率密度函数 / 累计分布函数 | 分别读单点质量、单位区间长度上的密度和不超过阈值的概率 |
| joint / marginal | 联合分布 / 边缘分布 | 保留多个变量的组合 / 消去其他变量 |
| expectation / moment | 期望 / 矩 | 按概率加权，原点矩和中心矩的参照点不同 |
| covariance | 协方差 | 两个变量偏离各自均值的乘积的期望 |
| concentration inequality | 集中不等式 | 在指定假设下给偏差超过阈值的概率定上界 |
| filtration / martingale | 滤过 / 鞅 | 逐步积累的信息 / 下一步条件期望等于当前值的可积适应过程 |
| stopping time | 停时 | 只靠截至目前的信息就能判断是否已经停止 |
| transition matrix | 转移矩阵 $P$ | 本章用行分布右乘，每行和为 1 |
| stationary distribution | 平稳分布 $\pi$ | 满足 $\pi P=\pi$ 的概率分布 |
| total variation distance | 总变差距离 | 有限状态下为两分布各项绝对差之和的一半 |

## 第 7 章的统计学

在重采样实验中，$p$ 表示重置前缀后首位为甲的概率，$K$ 表示随机计数，$k$ 表示已经观测到的次数。检验中的 p 值和参数 $p$ 分开书写。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| empirical CDF / quantile | 经验累积分布函数 / 分位数 | 先数不超过阈值的比例，反过来查阈值时注明插值规则 |
| interquartile range / MAD | 四分位距 / 绝对中位差 | 描述样本中央一半的跨度，或到中位数的典型距离 |
| estimator / estimate | 估计量 / 估计值 | 前者是抽样规则下的随机变量，后者是本次代入的数值 |
| bias / mean squared error | 偏差 / 均方误差（MSE） | 估计量的均方误差等于方差加偏差平方 |
| likelihood / score | 似然 / 得分函数 | 固定数据比较参数，对数似然的参数导数称为得分 |
| confidence interval / credible interval | 置信区间 / 可信区间 | 前者查重复抽样覆盖率，后者查后验概率质量 |
| rejection region / power | 拒绝域 / 功效 | 先确定拒绝规则，再计算给定备择下的拒绝概率 |
| prior / posterior / evidence | 先验 / 后验 / 证据 | 用似然更新先验，按先验平均似然得到证据 |
| posterior predictive | 后验预测 | 对给定参数的未来分布按参数后验取平均 |
| ACF / PACF | 自相关函数 / 偏自相关函数 | 后者先去除中间滞后项的线性解释 |
| rolling origin | 滚动预测起点 | 每次只用预测时已经可见的数据拟合 |
| ordinary least squares | 普通最小二乘（OLS） | 以残差平方和最小为目标，本章残差取观测减拟合 |
| leverage / Cook's distance | 杠杆值 / Cook 距离 | 前者看输入位置，后者看删去一点对整组拟合值的影响 |

## 第 8 章的优化方法

本章用 $k$ 记录已完成的更新次数。学习率写作 $\eta$，曲率上界写作 $L$。正则化系数与约束乘子都常写作 $\lambda$，需要结合目标函数判断它是预先选择的量，还是求解时得到的量。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| strong convexity / smoothness | 强凸性 / 光滑性 | 前者给出相对切平面的二次下界，后者给出二次上界 |
| gradient descent / line search | 梯度下降 / 线搜索 | 先定方向，再沿该方向选步长 |
| Newton decrement | 牛顿减量 $\delta$ | 正定二次模型中，完整牛顿步的预测下降为 $\delta^2/2$ |
| Hessian-vector product | 海森矩阵向量积（HVP） | 计算 $Hv$，可以避免显式构造整个矩阵 |
| complementary slackness | 互补松弛 | 最优性条件中，不等式乘子与对应约束的松弛量乘积为零 |
| excess risk | 超额风险 | 当前风险减去同一目标下可达到的最小风险 |
| loss landscape / saddle point | 损失景观 / 鞍点 | 在鞍点的任意邻域内都能找到更高与更低的函数值 |
| bias correction | 偏差修正 | Adam 中补偿从零初始化产生的权重和不足 |
| soft thresholding | 软阈值 | 将绝对值减去阈值，最低降到零，再恢复原符号 |
| decoupled weight decay | 解耦权重衰减 | 将参数衰减与自适应梯度缩放分开处理 |
| hyperparameter / search space | 超参数 / 搜索空间 | 用验证成绩比较训练配置，保留独立测试集 |
| warmup / cosine decay | 预热 / 余弦衰减 | 按约定的训练进度先提高学习率，再沿半个余弦周期降低 |

## 第 9 章的信息论

第 9.1–9.3 节讨论编码时主要用 $\log_2$，第 9.4–9.5 节训练损失与求导用 $\ln$。一比特等于 $\ln 2$ 奈特。比较数值时，同时核对对数底、抽样来源和平均时的分母。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| self-information / entropy | 自信息 / 熵 $H(X)$ | 前者给一次结果计分，后者按该分布平均 |
| conditional entropy | 条件熵 $H(Y\mid X)$ | 按上文出现概率加权各行的熵 |
| entropy rate | 熵率 | 长序列的联合熵除以长度后取极限 |
| KL divergence | KL 散度 $D(P\Vert Q)$ | 从 $P$ 抽样，用 $Q$ 预测时的平均额外代价 |
| pointwise mutual information | 逐点互信息（PMI） | 单次共现概率与独立基准之比的对数 |
| mutual information | 互信息 $I(X;Y)$ | 知道一个变量后，另一个变量的熵平均减少多少 |
| cross-entropy | 交叉熵 $H(P,Q)$ | 按目标分布平均模型的负对数概率 |
| perplexity | 困惑度（PPL） | 有效目标概率几何平均的倒数 |
| score function | 得分函数 $s_\theta$ | 对数似然对参数的梯度，注意与对输入求导区分 |
| Fisher information | 费舍尔信息 $F$ | 当前模型下得分外积的期望，刻画局部 KL 的曲率 |
| natural gradient | 自然梯度 | 根据分布的局部变化尺度调整参数方向 |

## 第 10 章的数值方法

看误差前先问参照是什么。[浮点运算](./floating-point-arithmetic.md#bits)比较精确值和存储值，[线性方程组](./numerical-linear-algebra.md#error)区分输入和解的偏差，[自适应积分](./numerical-integration.md#adaptive)还要区分算法的误差估计与事后测得的真实误差。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| unit roundoff | 单位舍入误差 $u$ | 二进制舍入到最近值时，取 1 与其后继数间距的一半 |
| compensated summation | 补偿求和 | 把本次加法中丢失的低位信息带到下一次 |
| condition number | 条件数 $\kappa$ | 衡量输入的相对扰动能把输出的相对变化放大多少 |
| forward / backward error | 前向误差 / 后向误差 | 前者看解偏了多少，后者问最少改动多少输入才能使这个解精确成立 |
| QR factorization | QR 分解 | 用列正交归一的 $Q$ 和上三角的 $R$ 解满列秩最小二乘问题 |
| finite difference | 有限差分 | 用邻近点的函数值估算导数，间距过小会放大舍入误差 |
| Wolfe conditions | 沃尔夫条件 | 线搜索时同时检查函数值下降幅度和沿搜索方向的斜率 |
| barycentric formula | 重心插值公式 | 预先计算节点权重，在多个位置求同一插值多项式的值 |
| natural cubic spline | 自然三次样条 | 分段使用三次多项式，内部接点处一、二阶导数连续，两端二阶导数为零 |
| extrapolation | 外推 | 利用不同步长下的结果，消去误差展开中的首项 |
| quadrature | 数值求积 | 用有限组节点和权重近似定积分 |

## 第 11 章的图论

本章用 $n$ 表示顶点数，$m$ 表示边数。涉及消息传递时，邻接矩阵的行对应接收者，列对应发送者。无向边只统计一次，双向传递消息时要记录两个方向。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| vertex / edge | 顶点 / 边 | 文档是顶点，文档之间的关系是边 |
| neighborhood / degree | 邻域 $N(v)$ / 度 $d_v$ | 简单无向图里，度就是邻居个数 |
| bridge / articulation point | 桥 / 割点 | 分别检查删边或删点后分量数是否增加 |
| adjacency / incidence matrix | 邻接矩阵 $A$ / 关联矩阵 $B$ | 前者记录点与点，后者记录点与边 |
| compressed sparse row | 压缩稀疏行（CSR） | 用两个相邻的行指针切出一行的记录 |
| relaxation | 松弛 | 沿边检查能否降低终点的当前距离报价 |
| minimum spanning tree | 最小生成树 | 以最低总边权连接全部顶点 |
| graph Laplacian | 图拉普拉斯矩阵 $L=D-A$ | 用二次型求每条边两端的差异平方和 |
| Fiedler vector | 菲德勒向量 | 拉普拉斯第二小特征值对应的向量 |
| message passing | 消息传递 | 沿边发出消息，再按接收顶点合并 |
| permutation equivariance | 置换等变性 | 重新编号后，节点输出按同一规则重排 |
| oversmoothing / over-squashing | 过平滑 / 过度挤压 | 区分节点表示趋同与大量远端信息难以通过有限维消息传递 |
| stochastic block model | 随机块模型（SBM） | 用两个顶点所属的组决定它们连边的概率 |

## 第 12 章的泛函分析

小写 $\ell^2$ 用于平方可和序列，大写 $L^2$ 用于平方可积函数类。本章采用第一变量线性的内积约定。核岭回归的训练损失按样本求和，截距也参与正则化。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| norm / seminorm | 范数 / 半范数 | 半范数允许非零向量的长度为零 |
| Cauchy sequence | 柯西列 | 任意两项在足够靠后时都足够接近 |
| Banach space | 巴拿赫空间 | 每个柯西列都能在这个赋范空间内收敛 |
| dual norm | 对偶范数 | 衡量线性读数在单位球上的最大绝对变化，必要时取上确界 |
| contraction | 压缩映射 | 用同一个小于一的系数控制每对点的距离 |
| Hilbert space | 希尔伯特空间 | 内积诱导的范数使整个空间完备 |
| orthogonal projection | 正交投影 $P_M$ | 向闭子空间投影，剩下的误差与整个子空间正交 |
| Riesz representation | 里斯表示 | 用一个向量的内积表示有界线性泛函 |
| adjoint | 伴随 $A^*$ | 将内积一侧的算子移到另一侧 |
| Gram matrix | 格拉姆矩阵 $K$ | 记录每对特征的内积 |
| reproducing kernel Hilbert space | 再生核希尔伯特空间（RKHS） | 用核函数的内积读出点值 |
| representer theorem | 表示定理 | 在相应的正则化条件下，把最优函数写成训练点核函数的线性组合 |
| kernel ridge regression | 核岭回归 | 用函数范数惩罚约束平方误差拟合 |

## 第 13 章的机器学习数学

[13.1](./loss-functions.md#contrast) 和 [13.4](./sampling-methods.md#gumbel) 都用了温度。前者把原始分数除以温度来改变候选概率，后者把加过噪声的分数整体除以温度来调节连续松弛的尖锐程度。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| empirical risk | 经验风险 | 在观测数据上平均逐点损失，先说明平均的单位 |
| reduction | 归约 | 把一组损失合成一个标量，例如按有效位置求均值 |
| logit | 原始分数 | 二分类中是正类概率的对数几率，多分类中指 softmax 之前的分数 |
| proper scoring rule | 适当评分规则 | 按真实分布报告概率可以使期望损失最小 |
| saturation | 饱和 | 输入继续变化，输出几乎不动，局部导数很小 |
| gated linear unit | 门控线性单元（GLU） | 用一条投影支路产生的门逐项调节另一条支路 |
| running statistics | 运行统计量 | 跨批次积累的统计值，推理时可固定使用 |
| root mean square | 均方根（RMS） | 平方的均值再开根，保留原始偏移的影响 |
| proposal distribution | 提议分布 $q$ | 指定实际从哪里抽，检查它是否覆盖目标贡献 |
| importance weight | 重要性权重 $p/q$ | 让来自提议分布的样本代表目标分布 |
| effective sample size | 有效样本量（ESS） | 需区分权重集中程度的诊断和链自相关的诊断 |
| reparameterization | 重参数化 | 把随机变量写成参数和独立噪声的函数，便于沿计算路径求导 |

## 第 14 章的模型

| 英文 | 中文 | 在实验中怎样辨认 |
| --- | --- | --- |
| residual | 残差 | [14.1](./linear-models.md) 用预测减观测，正值代表高估 |
| activation | 激活函数 | [14.2](./neural-networks.md) 的第二个 ReLU 决定从哪里开始扣分 |
| responsibility | 责任度 | [14.3](./probabilistic-models.md) 中一篇文档属于某个来源的后验概率 |
| forget gate | 遗忘门 | [14.4](./rnn-and-lstm.md) 中旧细胞状态逐步乘上的系数 |
| causal mask | 因果掩码 | [14.5](./transformer-architecture.md) 在归一化前排除未来位置 |
| return | 回报 | [14.6](./reinforcement-learning.md) 从当前时刻开始累加的折扣奖励 |
| autoregressive model | 自回归模型 | [14.7](./generative-models.md) 用已有前缀决定下一个字符的分布 |
| receptive field | 感受野 | [14.8](./convolutional-networks.md) 一个输出位置可能依赖的输入区域 |

## 第 15 章的语言模型与推理服务

| 英文 | 中文 | 在实验中怎样辨认 |
| --- | --- | --- |
| BPE | 字节对编码 | [15.1](./tokenization.md) 按优先级合并相邻符号 |
| embedding | 嵌入 | [15.2](./embedding-space.md) 用编号查出一行向量 |
| causal mask | 因果掩码 | [15.3](./attention.md) 让每行只归一化可见位置 |
| RoPE | 旋转位置编码 | [15.4](./positional-encoding.md) 通过查询和键的相位差体现位移 |
| perplexity | 困惑度 | [15.5](./language-model-probability.md) 正确词元概率几何平均数的倒数 |
| gradient accumulation | 梯度累积 | [15.6](./training-at-scale.md) 多个微批共用一次参数更新 |
| LoRA | 低秩适配 | [15.7](./fine-tuning.md) 用两个小矩阵表示权重增量 |
| scaling law | 规模定律 | [15.8](./scaling-laws.md) 拟合损失随规模和数据量的变化 |
| GQA | 分组查询注意力 | [15.9](./efficient-inference.md) 多个查询头共享键和值 |
| capacity factor | 容量因子 | [15.10](./expert-routing.md) 由平均分配量计算每个专家的接收上限 |
| distillation | 蒸馏 | [15.11](./quantization-and-distillation.md) 用教师输出监督学生 |
| RAG | 检索增强生成 | [15.12](./retrieval-and-rag.md) 让生成模型读取检索并装入的证据 |
| TTFT | 首词元延迟 | [15.13](./serving-tradeoffs.md) 从发出请求到收到第一个词元的时间 |

## 第 16 章的训练数据流水线

本章用虚构的渡口资料做独立算例。统计配比时区分来源库存、实际训练词元和评价权重。示意分词器让每个汉字和特殊标记各占一格。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| record / schema | 记录 / 结构约定 | 规定一条样本的字段、类型和跨字段关系 |
| loss mask | 损失掩码 $m_t$ | 标明哪些目标参与平均损失 |
| shard / manifest | 分片 / 清单 | 分片保存内容，清单列出版本、顺序与核对信息 |
| quarantine | 隔离 | 暂停使用可疑记录，保留原因与可追查的位置 |
| precision / recall | 精确率 / 召回率 | 分母分别为被保留的记录数与人工认可的适用记录数 |
| sequence packing | 序列装箱 | 把多篇文档放入定长块，同时维护文档边界 |
| shingle | 连续词片 | 对切好的词序列使用滑动窗口 |
| Jaccard similarity | 雅卡尔相似度 | 交集大小除以并集大小 |
| contamination | 评测污染 | 追查训练材料与评测题面、答案或解析的重叠 |
| lineage / data card | 数据血缘 / 数据卡 | 前者记录依赖，后者说明用途和局限 |
| mixture weights | 混合权重 $w_i$ | 给域 $i$ 分配总训练词元预算的 $w_i$ 份额 |
| excess loss | 超额损失 | 相对参考模型衡量某个域的损失差距 |

## 第 17 章的评估与可靠性

读 [17.2](./calibration-and-uncertainty.md#coverage) 时先核对「覆盖」的对象。自动回答覆盖率数接了多少题，保形预测覆盖率数有多少次把真值包含在候选集合里。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| evaluation protocol | 评测协议 | 规定输入、生成预算、判分规则和汇总方式 |
| paired comparison | 配对比较 | 让两个系统答同一道题，保留每题的分数差 |
| macro average | 宏平均 | 先在各组内求指标，再对组等权平均 |
| pass@k | 至少一次通过的概率 | 给定每题的尝试次数，检查是否至少一个候选通过 |
| calibration | 校准 | 核对报告概率相同的一批回答中有多少实际合格 |
| expected calibration error | 期望校准误差（ECE） | 按箱内人数加权平均各箱的绝对偏差 |
| selective risk | 选择风险 | 只在系统接下的任务上平均损失 |
| distribution shift | 分布偏移 | 对照源环境和目标环境，区分构成变化与组内变化 |
| conditional value at risk | 条件风险价值（CVaR） | 用指定尾部质量内的平均损失衡量严重程度 |
| ablation | 消融实验 | 固定其余配置，移除或替换一个组件并记录效果 |
| interaction | 交互效应 | 在同一度量尺度上比较两个条件效应的差 |
| intention to treat | 意向处理（ITT） | 按最初随机分配的组别分析，保留发生回退的用户 |
| sample ratio mismatch | 样本比例失配（SRM） | 检查观测分组人数与分流设计是否相容 |
| guardrail metric | 护栏指标 | 提前限定允许的损害，结合区间判断能否排除超限 |

## 第 18 章的对齐与安全

| 英文 | 中文 | 本章用法 |
| --- | --- | --- |
| supervised fine-tuning | 监督微调 | [18.1](./instruction-tuning.md) 用示范回答的有效目标训练模型 |
| loss mask | 损失掩码 | [18.1](./instruction-tuning.md) 指明哪些目标参与损失计算 |
| reference policy | 参考策略 | [18.2](./preference-optimization.md) 比较偏好变化时固定的概率基线 |
| DPO | 直接偏好优化 | [18.2](./preference-optimization.md) 用同题回答的相对对数几率构造损失 |
| over-refusal | 过度拒绝 | [18.3](./safety-evaluations.md) 本可正常回答却拒绝帮助 |
| one-sided upper confidence bound | 单侧置信上限 | [18.3](./safety-evaluations.md) 根据预设置信水平和样本量约束失败概率 |
| false positive | 误拦 | [18.4](./policy-and-guardrails.md) 将可放行的草稿判为应拦截 |
| false negative | 漏放 | [18.4](./policy-and-guardrails.md) 将应拦截的草稿判为可放行 |
| stratified sampling | 分层抽样 | [18.5](./human-review-and-monitoring.md) 分别抽检各层，再按总体占比加权 |
| inter-rater agreement | 审核者一致性 | [18.5](./human-review-and-monitoring.md) 衡量独立审核人对同一批案例的判断是否一致 |

## 第 19 章的生产环境与 MLOps

[19.1](./data-versioning-and-lineage.md#lineage) 的血缘图回答「这套服务由哪些版本构成」，[19.6](./llm-evaluation-and-observability.md#trace) 的追踪记录回答「这次请求实际走过哪些步骤」。通过服务版本和运行编号把两边连起来，才能定位旧证据从哪里进入了新回答。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| snapshot | 数据快照 | 固定一个时点的数据内容和读取方式 |
| lineage | 血缘 | 从产物反查来源，从变更正查影响 |
| run | 运行 | 一次具体执行，保留实际参数、指标曲线和产物 |
| model registry | 模型注册表 | 将候选文件、验收依据和发布状态联系起来 |
| data contract | 数据契约 | 约定实体、类型、业务语义、时效和兼容规则 |
| point-in-time join | 时点关联 | 为历史请求取当时已经可见的特征 |
| materialization | 物化 | 预先写入变换结果，便于在线低延迟读取 |
| training-serving skew | 训练与服务偏差 | 对照同一实体、同一时刻在线和离线计算的值 |
| tail latency | 尾延迟 | 用高分位数检查等待较久的那批请求 |
| service level objective | 服务水平目标（SLO） | 给指定窗口中的服务指标设定目标 |
| population stability index | 群体稳定性指数（PSI） | 在同一分箱上计算两个方向的 KL 散度之和 |
| retraining | 再训练 | 用更新的数据拟合候选，再与线上版本独立比较 |
| trace / span | 链路追踪 / 操作区间 | 还原单个请求的执行关系和起止时刻 |
| critical path | 关键路径 | 沿依赖关系查找决定总历时的操作序列 |
| guardrail | 防护措施 | 在接入、检索、操作或交付时执行约束并记录处置 |

## 第 20 章的傅里叶分析与信号处理

| 英文 | 译名 | 约定 |
| --- | --- | --- |
| fundamental frequency / harmonic | 基频 / 谐波 | 周期为 $T$ 秒，第 $k$ 次谐波的频率为 $k/T$ Hz |
| Fourier coefficient | 傅里叶系数 | 周期投影除以周期长度，零频项是均值 |
| magnitude / phase | 幅度 / 相位 | 复数的模与辐角。零幅度处相位未定义 |
| Gibbs phenomenon | 吉布斯现象 | 截断重建在跳点附近呈现持续过冲 |
| normalized sinc | 归一化 sinc 函数 | $\sin(\pi u)/(\pi u)$，在零点取 1 |
| Parseval identity / Plancherel theorem | 帕塞瓦尔等式 / 普朗歇尔定理 | 对照所用变换的归一化，核对时域与频域的平方和或平方积分 |
| DFT / FFT | 离散傅里叶变换 / 快速傅里叶变换 | 前者定义有限序列的变换，后者是一类快速计算算法 |
| frequency bin | 频率格 | 采样率 $f_s$，变换长度 $L$，相邻格间隔 $f_s/L$ |
| aliasing / spectral leakage | 混叠 / 频谱泄漏 | 不同频率采样后不可区分 / 有限观测把单频响应分散到多格 |
| zero-padding | 补零 | 可加密频率网格，也可避免循环卷积的尾部折回 |
| STFT | 短时傅里叶变换 | 沿时间移动分析窗，对每帧做傅里叶变换 |
| impulse response | 冲激响应 | 线性时不变系统对单位冲激的输出 |
| linear / circular convolution | 线性卷积 / 循环卷积 | 本章有限记录分别采用零延拓与周期延拓 |
| overlap-add / overlap-save | 重叠相加 / 重叠保留 | 前者叠加输出重叠区，后者重叠输入并舍弃受折回影响的输出 |
| CWT / DWT | 连续 / 离散小波变换 | 连续调节尺度与位置，或沿离散尺度与位置分解 |
| approximation / detail | 近似 / 细节 | Haar 分解用归一化的和与差，细节取左减右 |
| vanishing moment | 消失矩 | 前 $p$ 阶矩从零阶起为零时，消去次数低于 $p$ 的多项式 |

## 第 21 章的统计学习理论

| 英文 | 中文 | 本章用法 |
| --- | --- | --- |
| empirical risk / population risk | 经验风险 / 总体风险 | [21.1](./pac-learning.md#risk) 在已观察样本上求平均损失，或对独立新记录求期望 |
| empirical risk minimization | 经验风险最小化 | 在给定的候选类中选出训练平均损失最小的规则，简称 ERM |
| PAC learning | 以高概率近似正确的学习 | [21.1](./pac-learning.md#pac) 用容许误差和失败概率分别描述预测目标与抽样保证 |
| excess risk | 超额风险 | [21.1](./pac-learning.md#agnostic) 当前规则的总体风险减去指定类内最优风险 |
| shattering | 打散 | [21.2](./vc-dimension.md#shatter) 在固定点集上能实现全部二元标记 |
| VC dimension | VC 维 | 能打散的点集大小的上确界 |
| growth function | 增长函数 | [21.2](./vc-dimension.md#growth) 在给定点数下最多有多少种不同预测向量 |
| bias / variance | 偏差 / 方差 | [21.3](./bias-variance-tradeoff.md#decomposition) 固定输入，考察平均预测的偏离与重新训练产生的波动 |
| shrinkage | 收缩 | [21.3](./bias-variance-tradeoff.md#records) 把分档估计向共同中心拉近 |
| generalization bound | 泛化界 | [21.4](./generalization-bounds.md#selection) 在指定抽样和选择条件下，控制总体风险或泛化差距 |
| margin | 间隔 | [21.4](./generalization-bounds.md#complexity) 用带标签符号的得分衡量分类的余量 |
| empirical Rademacher complexity | 经验拉德马赫复杂度 | [21.5](./rademacher-complexity.md#exact) 固定样本，先对函数取最高分，再对独立随机符号求平均 |
| symmetrization | 对称化 | [21.5](./rademacher-complexity.md#symmetrize) 用独立影子样本和成对随机交换控制最大泛化差距 |

## 第 22 章的因果推断

[观察与干预](./structural-causal-models.md#surgery)的区别在于筛选请求还是替换机制。[反事实](./counterfactuals.md#abduction)还会先用已知事实缩小可能的背景范围。

| 英文 | 译名与记号 | 怎么用 |
| --- | --- | --- |
| structural causal model | 结构因果模型（SCM） | 指定背景分布和各变量的生成机制 |
| intervention | 干预 $\operatorname{do}(A=a)$ | 替换生成动作的规则，让下游重新计算 |
| confounder | 混杂因素 | 寻找同时影响动作和结果的原因 |
| collider | 碰撞点 | 路径上的两条箭头汇入该点，给定它可能打开路径 |
| d-separation | d-分离 | 检查给定条件后两端之间的每条路径是否都被阻断 |
| identification | 识别 | 判断给定假设与分布能否唯一确定目标量 |
| backdoor adjustment | 后门调整 | [按总体构成混合层内均值](./do-calculus.md#backdoor) |
| frontdoor criterion | 前门准则 | 检查中介是否截住全部作用，以及两段各自的后门 |
| positivity | 正值性 | 确认要比较的动作在目标各层都有支持 |
| potential outcome | 潜在结果 $Y_a$ | 同一单位在指定动作下的结果 |
| average treatment effect | 平均处理效应（ATE） | 对目标总体求 $Y_1-Y_0$ 的期望 |
| abduction | 溯因 | 从已观察的事实反推背景分布 |
| faithfulness | 忠实性 | 要求分布中的条件独立可由图上的分离解释 |
| Markov equivalence | 马尔可夫等价 | [比较骨架与无屏蔽碰撞](./causal-discovery.md#equivalence)，保留未定方向 |

## 第 23 章的博弈论

| 英文 | 中文 | 本章用法 |
| --- | --- | --- |
| best response | 最佳回应 | [23.1](./nash-equilibria.md) 给定其他人的策略，自己能取得最高期望收益的选择 |
| Nash equilibrium | 纳什均衡 | [23.1](./nash-equilibria.md) 任何一方都无法靠单独改选提高期望收益 |
| saddle point | 鞍点 | [23.2](./minimax-theorem.md) 对行方最大化、列方最小化的收益表，同时为行最小和列最大的格子 |
| duality gap | 对偶间隙 | [23.2](./minimax-theorem.md) 列方给出的收益上界减去行方保证的下界 |
| Markov game | 马尔可夫博弈 | [23.3](./multi-agent-systems.md) 联合动作决定即时收益和下一状态的分布 |
| credit assignment | 信用分配 | [23.3](./multi-agent-systems.md) 区分各智能体对团队结果的贡献 |
| Stackelberg game | 斯塔克尔伯格博弈 | [23.4](./adversarial-game-theory.md) 先行方承诺策略，后行方观察后作出回应 |
| robust risk | 稳健风险 | [23.4](./adversarial-game-theory.md) 在指定变化范围内按最坏情形衡量的损失 |

## 第 24 章的测度论

| 英文 | 中文 | 本章用法 |
| --- | --- | --- |
| σ-algebra | σ 代数 | [24.1](./sigma-algebras.md#closure) 包含全集，并对补集和可数并封闭的集合族 |
| generated σ-algebra | 生成的 σ 代数 | [24.1](./sigma-algebras.md#generated) 包含给定集合族的最小 σ 代数 |
| preimage | 原像 | 给定输出条件，找出所有能产生相应输出的输入 |
| measurable map | 可测映射 | [24.1](./sigma-algebras.md#measurable) 目标空间中每个可测集的原像都可测 |
| filtration | 滤过 | [24.1](./sigma-algebras.md#sequence) 按时间递增的 σ 代数族，表示截至各步可利用的信息 |
| measure | 测度 | [24.2](./lebesgue-integration.md#measure) 赋给可测集的非负质量，对不交事件可数可加，空集质量为零 |
| simple function | 简单函数 | [24.2](./lebesgue-integration.md#simple) 只取有限多个值的可测函数 |
| dominated convergence | 支配收敛 | [24.2](./lebesgue-integration.md#convergence) 共同可积上界支配绝对值时，可将几乎处处收敛传到积分 |
| pushforward measure | 推前测度 | [24.3](./probability-measure-spaces.md#pushforward) 输出事件的质量等于原像的质量 |
| conditional expectation | 条件期望 | [24.3](./probability-measure-spaces.md#condition) 用可见信息作预测，在每个可见事件上保持原积分 |
| almost surely | 几乎必然 | 除一个概率为零的例外集合外成立 |
| absolute continuity | 绝对连续 | [24.4](./radon-nikodym-theorem.md#absolute) 若旧测度的所有零测集在新测度下也为零，新测度就相对于旧测度绝对连续 |
| Radon–Nikodym derivative | 拉东–尼科迪姆导数 | [24.4](./radon-nikodym-theorem.md#theorem) 对参考测度积分即可恢复目标测度的非负密度 |
| importance sampling | 重要性采样 | [24.4](./radon-nikodym-theorem.md#importance) 在供样分布下按目标与供样的密度比修正期望 |

## 第 25 章的微分几何

| 英文 | 中文 | 本章用法 |
| --- | --- | --- |
| chart | 坐标图 | [25.1](./manifolds.md) 把流形上的开邻域映到欧氏空间开集 |
| tangent space | 切空间 | [25.1](./manifolds.md) 通过给定点的光滑曲线在该点的所有速度 |
| Riemannian metric | 黎曼度量 | [25.2](./riemannian-geometry.md) 在各点光滑变化的切空间内积 |
| natural gradient | 自然梯度 | [25.2](./riemannian-geometry.md) 以 Fisher 信息作为度量求得的梯度 |
| geodesic | 测地线 | [25.3](./geodesics.md) 沿自身运动时协变加速度为零的曲线 |
| parallel transport | 平行移动 | [25.3](./geodesics.md) 沿指定曲线传递向量并保持协变导数为零 |
| retraction | 回缩 | [25.4](./optimization-on-manifolds.md) 把切向步送回流形并在零点保留一阶速度 |
| Grassmann manifold | 格拉斯曼流形 | [25.4](./optimization-on-manifolds.md) 把同一维数的线性子空间各视为一个点 |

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
