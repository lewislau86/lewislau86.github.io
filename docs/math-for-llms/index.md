---
title: 大模型的数学底座
description: 从线性代数到 Transformer 的数学原理与实践。RiazML《Math for LLMs》中文译编、学习路线与配套 Python 实验。
pageClass: math-book
outline: 2
---

# 大模型的数学底座

**从线性代数到 Transformer 的数学原理与实践**

把 0.001 加到 1 上，重复一千次，结果为什么可能还是 1？注意力已经算出了每个位置的分数，为什么还要除以一个平方根？

这两个问题都可以先用纸笔算，再用十几行 Python 验证。选一个起点：

- [1.1 数系与数值表示](./number-systems.md)　从一个小数的二进制展开，追到训练时消失的梯度更新。
- [15.3 注意力机制的数学原理](./attention.md)　手算一行注意力，改动温度和掩码，再估算长上下文的显存开销。

## 按问题选读

<details class="math-chapter">
<summary>第 1 章导读：读懂一行注意力</summary>

第 1 章共六节，均配有图解、分步实验和带运行输出的中文 Notebook。可以按顺序读，也可以从一个具体问题切入：

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 加了 1,000 次，为什么数还停在 1？ | [1.1 数系与数值表示](./number-systems.md#rounding) |
| 两篇文档拼在一起，怎样防止第二篇读到第一篇？ | [1.2 集合与逻辑](./sets-and-logic.md#mask) |
| 给定嵌入向量，能找回原来的词元吗？ | [1.3 函数与映射](./functions-and-mappings.md#inverse) |
| 同一批词元，为什么有两种平均损失？ | [1.4 求和与连乘记号](./sums-and-products.md) |
| 两个查询、四个键、三个特征，分数表多大？ | [1.5 爱因斯坦求和约定与指标记号](./index-notation.md#dot) |
| 不保存整行分数，怎样证明结果不变？ | [1.6 证明方法](./proof-techniques.md#induction) |

</details>

<details class="math-chapter">
<summary>第 2 章导读：从输出找回输入</summary>

一个线性层读入两个数，依次写出第一个数、第二个数和它们的和。如果日志里记的是 3、1、7，你会改哪一个？六节课沿着这个问题，从向量的长度走到最小二乘和子空间。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 点积更大，方向就更接近吗？ | [2.1 向量与空间](./vectors.md#similarity) |
| 为什么两个输入可以产生三个输出？ | [2.2 矩阵运算](./matrix-operations.md#columns) |
| 三条记录互相矛盾，怎样找最合适的输入？ | [2.3 线性方程组](./linear-systems.md#fit) |
| 面积没变，为何误差仍会放大？ | [2.4 行列式](./determinants.md#conditioning) |
| 增加一列，为什么没有增加独立方向？ | [2.5 矩阵的秩](./matrix-rank.md#factor) |
| 哪些输入变化对输出完全不可见？ | [2.6 向量空间与子空间](./subspaces.md#null) |

</details>

<details class="math-chapter">
<summary>第 3 章导读：同一个线性层，八种问法</summary>

沿用上一章的仪器。它接收两个数，输出这两个数和它们的和。这次把输入转一圈，看看仪器在哪个方向最敏感。最后再用两种分解，独立复算那组三条互相矛盾的读数。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 矩阵乘很多次，什么方向会留下来？ | [3.1 特征值与特征向量](./eigenvalues.md#power) |
| 保留了 75% 的能量，怎么还会漏掉整个输入方向？ | [3.2 奇异值分解](./svd.md#truncate) |
| 只能给每个样本存一个数，选哪条轴？ | [3.3 主成分分析](./pca.md#variance) |
| 两个矩阵长得不同，能否描述同一台仪器？ | [3.4 线性变换](./linear-transformations.md#basis) |
| 沿两根斜轴做点积，为什么读不回坐标？ | [3.5 正交与标准正交](./orthogonality.md#qr) |
| 输入误差最多会被放大多少倍？ | [3.6 矩阵范数](./matrix-norms.md#gain) |
| 对角元都大于零，为什么还会出现负方向？ | [3.7 正定矩阵](./positive-definite.md#boundary) |
| 同一组冲突读数，用 QR 和乔列斯基算出的解一样吗？ | [3.8 矩阵分解](./matrix-decompositions.md#solve) |

</details>

<details class="math-chapter">
<summary>第 4 章导读：一个分差，四个问题</summary>

甲比乙多得 1 分。先改变温度，再把分差写成权重的函数，沿着同一条损失曲线求斜率、算降幅，最后用有限项估算甲的概率。四份中文 Notebook 都可以在浏览器中运行。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 温度趋近零时，并列第一怎么办？ | [4.1 极限与连续性](./limits-and-continuity.md#temperature) |
| 手算的梯度对不对，怎样用两次前向计算检查？ | [4.2 导数与微分](./derivatives.md#check) |
| 只知道一路上的下降速率，能找回总降幅吗？ | [4.3 积分](./integration.md#rectangles) |
| 用多项式代替指数函数，概率会偏多少？ | [4.4 级数与数列](./series-and-sequences.md#softmax) |

</details>

## 怎样读这本书

**按基础读。** 先学第 1–3 章的数学记号和线性代数，再用第 4–5 章的微积分读懂反向传播。第 6–9 章回答三个问题：怎样描述不确定性、如何从样本估计参数、用什么目标更新参数。

**带着模型问题读。** 找不到数值误差的来源时，对照第 1、10 章和 [TinyLLM 的混合精度](/tinyllm/precision)。读 Transformer 时，串起第 2 章的矩阵运算、第 9 章的熵与第 15 章的注意力，再回到[论文原理与实现](/thinking-and-acting/transformer)。

**查符号或对照英文。** [术语、符号与译例](./glossary.md)说明每个符号的含义、翻译约定和校订方式。原书按 [RiazML / Math for LLMs · 1fd3d13](https://github.com/RiazML/math-for-llms/tree/1fd3d13a099df97532bcfcb356535c1cc57afdba) 编排，九部分是本站增加的阅读分组，章、节编号与该版本一致。

<!-- contents:start -->

原书共 25 章、145 节。当前可读 21 篇中文译编，目录中没有链接的条目均为待译。

<MathMap />

## 第一部分 · 数学语言与基础 {#part-1}

### 第 1 章 · 数学基础 {#chapter-1}

- [1.1　数系与数值表示](./number-systems.md) · 中文译编 · [number-systems.ipynb](./notebooks/number-systems.md)
- [1.2　集合与逻辑](./sets-and-logic.md) · 中文译编 · [sets-and-logic.ipynb](./notebooks/sets-and-logic.md)
- [1.3　函数与映射](./functions-and-mappings.md) · 中文译编 · [functions-and-mappings.ipynb](./notebooks/functions-and-mappings.md)
- [1.4　求和与连乘记号](./sums-and-products.md) · 中文译编 · [sums-and-products.ipynb](./notebooks/sums-and-products.md)
- [1.5　爱因斯坦求和约定与指标记号](./index-notation.md) · 中文译编 · [index-notation.ipynb](./notebooks/index-notation.md)
- [1.6　证明方法](./proof-techniques.md) · 中文译编 · [proof-techniques.ipynb](./notebooks/proof-techniques.md)

## 第二部分 · 线性代数与矩阵分析 {#part-2}

### 第 2 章 · 线性代数基础 {#chapter-2}

- [2.1　向量与空间](./vectors.md) · 中文译编 · [vectors.ipynb](./notebooks/vectors.md)
- [2.2　矩阵运算](./matrix-operations.md) · 中文译编 · [matrix-operations.ipynb](./notebooks/matrix-operations.md)
- [2.3　线性方程组](./linear-systems.md) · 中文译编 · [linear-systems.ipynb](./notebooks/linear-systems.md)
- [2.4　行列式](./determinants.md) · 中文译编 · [determinants.ipynb](./notebooks/determinants.md)
- [2.5　矩阵的秩](./matrix-rank.md) · 中文译编 · [matrix-rank.ipynb](./notebooks/matrix-rank.md)
- [2.6　向量空间与子空间](./subspaces.md) · 中文译编 · [subspaces.ipynb](./notebooks/subspaces.md)

### 第 3 章 · 高等线性代数 {#chapter-3}

- [3.1　特征值与特征向量](./eigenvalues.md) · 中文译编 · [eigenvalues.ipynb](./notebooks/eigenvalues.md)
- [3.2　奇异值分解](./svd.md) · 中文译编 · [svd.ipynb](./notebooks/svd.md)
- [3.3　主成分分析](./pca.md) · 中文译编 · [pca.ipynb](./notebooks/pca.md)
- [3.4　线性变换](./linear-transformations.md) · 中文译编 · [linear-transformations.ipynb](./notebooks/linear-transformations.md)
- [3.5　正交与标准正交](./orthogonality.md) · 中文译编 · [orthogonality.ipynb](./notebooks/orthogonality.md)
- [3.6　矩阵范数](./matrix-norms.md) · 中文译编 · [matrix-norms.ipynb](./notebooks/matrix-norms.md)
- [3.7　正定矩阵](./positive-definite.md) · 中文译编 · [positive-definite.ipynb](./notebooks/positive-definite.md)
- [3.8　矩阵分解](./matrix-decompositions.md) · 中文译编 · [matrix-decompositions.ipynb](./notebooks/matrix-decompositions.md)

## 第三部分 · 微积分与多元微积分 {#part-3}

### 第 4 章 · 微积分基础 {#chapter-4}

- 4.1　极限与连续性
- 4.2　导数与微分
- 4.3　积分
- 4.4　级数与数列

### 第 5 章 · 多元微积分 {#chapter-5}

- 5.1　偏导数与梯度
- 5.2　雅可比矩阵与海森矩阵
- 5.3　链式法则与反向传播
- 5.4　最优性条件
- 5.5　自动微分

## 第四部分 · 概率论与统计学 {#part-4}

### 第 6 章 · 概率论 {#chapter-6}

- 6.1　随机变量入门
- 6.2　常见分布
- 6.3　联合分布
- 6.4　期望与矩
- 6.5　集中不等式
- 6.6　随机过程
- 6.7　马尔可夫链

### 第 7 章 · 统计学 {#chapter-7}

- 7.1　描述统计
- 7.2　估计理论
- 7.3　假设检验
- 7.4　贝叶斯推断
- 7.5　时间序列
- 7.6　回归分析

## 第五部分 · 优化理论与信息论 {#part-5}

### 第 8 章 · 优化方法 {#chapter-8}

- 8.1　凸优化
- 8.2　梯度下降
- 8.3　二阶方法
- 8.4　约束优化
- 8.5　随机优化
- 8.6　优化景观
- 8.7　自适应学习率
- 8.8　正则化方法
- 8.9　超参数优化
- 8.10　学习率调度

### 第 9 章 · 信息论 {#chapter-9}

- 9.1　熵
- 9.2　KL 散度
- 9.3　互信息
- 9.4　交叉熵
- 9.5　费舍尔信息

## 第六部分 · 数值计算与数学工具 {#part-6}

### 第 10 章 · 数值方法 {#chapter-10}

- 10.1　浮点运算
- 10.2　数值线性代数
- 10.3　数值优化
- 10.4　插值与逼近
- 10.5　数值积分

### 第 11 章 · 图论 {#chapter-11}

- 11.1　图的基本概念
- 11.2　图的表示
- 11.3　图算法
- 11.4　谱图理论
- 11.5　图神经网络
- 11.6　随机图

### 第 12 章 · 泛函分析 {#chapter-12}

- 12.1　赋范空间
- 12.2　希尔伯特空间
- 12.3　核方法

## 第七部分 · 机器学习与深度学习 {#part-7}

### 第 13 章 · 机器学习中的数学 {#chapter-13}

- 13.1　损失函数
- 13.2　激活函数
- 13.3　归一化方法
- 13.4　采样方法

### 第 14 章 · 模型背后的数学 {#chapter-14}

- 14.1　线性模型
- 14.2　神经网络
- 14.3　概率模型
- 14.4　RNN 与 LSTM
- 14.5　Transformer 架构
- 14.6　强化学习
- 14.7　生成模型
- 14.8　卷积与卷积神经网络

## 第八部分 · 大模型原理与工程 {#part-8}

### 第 15 章 · 大语言模型中的数学 {#chapter-15}

- 15.1　分词原理
- 15.2　嵌入空间
- [15.3　注意力机制的数学原理](./attention.md) · 中文译编 · [attention.ipynb](./notebooks/attention.md)
- 15.4　位置编码
- 15.5　语言模型的概率基础
- 15.6　大规模训练
- 15.7　微调原理
- 15.8　规模定律
- 15.9　高效注意力与推理
- 15.10　混合专家与路由
- 15.11　量化与蒸馏
- 15.12　检索与 RAG
- 15.13　推理服务与系统权衡

### 第 16 章 · 大模型训练数据流水线 {#chapter-16}

- 16.1　数据格式标准
- 16.2　生成 JSONL
- 16.3　质量检查
- 16.4　数据集组装
- 16.5　污染与去重审计
- 16.6　文档与治理
- 16.7　数据混合比例优化

### 第 17 章 · 评估与可靠性 {#chapter-17}

- 17.1　能力基准
- 17.2　校准与不确定性
- 17.3　鲁棒性与分布偏移
- 17.4　误差分析与消融实验
- 17.5　在线实验与 A/B 测试

### 第 18 章 · 对齐与安全 {#chapter-18}

- 18.1　指令微调与监督微调
- 18.2　偏好优化、RLHF 与 DPO
- 18.3　红队测试与安全评估
- 18.4　策略与防护机制
- 18.5　人工参与与监控

### 第 19 章 · 生产环境的机器学习与 MLOps {#chapter-19}

- 19.1　数据版本与血缘
- 19.2　实验追踪与可复现性
- 19.3　特征库与数据契约
- 19.4　模型服务与推理优化
- 19.5　监控、漂移与再训练
- 19.6　大模型评估、可观测性与防护

## 第九部分 · 进阶理论与前沿研究 {#part-9}

### 第 20 章 · 傅里叶分析与信号处理 {#chapter-20}

- 20.1　傅里叶级数
- 20.2　傅里叶变换
- 20.3　离散傅里叶变换与 FFT
- 20.4　卷积定理
- 20.5　小波

### 第 21 章 · 统计学习理论 {#chapter-21}

- 21.1　PAC 学习
- 21.2　VC 维
- 21.3　偏差与方差的权衡
- 21.4　泛化界
- 21.5　拉德马赫复杂度

### 第 22 章 · 因果推断 {#chapter-22}

- 22.1　结构因果模型
- 22.2　干预演算
- 22.3　反事实
- 22.4　因果发现

### 第 23 章 · 博弈论 {#chapter-23}

- 23.1　纳什均衡
- 23.2　极小极大定理
- 23.3　多智能体系统
- 23.4　对抗博弈论

### 第 24 章 · 测度论 {#chapter-24}

- 24.1　σ 代数
- 24.2　勒贝格积分
- 24.3　概率测度空间
- 24.4　拉东–尼科迪姆定理

### 第 25 章 · 微分几何 {#chapter-25}

- 25.1　流形
- 25.2　黎曼几何
- 25.3　测地线
- 25.4　流形上的优化

<!-- contents:end -->
