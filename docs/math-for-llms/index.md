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

## 用数学学习助手边算边学

页面上方的「选择目标与摸底」可以按基础、Attention、训练、数值问题或评估选择路线。每条路线先检查需要的前置，再进入一步计算、推导练习和数值验证。全书按 25 章设置知识点检查，保留下面 145 节的完整阅读入口。

推导图旁的「让 AI 解释当前这一步」会准备当前参数和读数。你可以先查原文，再决定是否发送。开放推导题提供评分要点和 AI 评阅，原有 Notebook 继续支持逐格修改运行。操作与证据口径见[智能学习指南](./ai-learning.md)。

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

<details class="math-chapter">
<summary>第 5 章导读：两条记录怎样决定一次更新？</summary>

把第 4 章固定的偏置也交给模型学习，再让同一段上下文分别接上甲和乙。先手算梯度与曲率，再用五份中文 Notebook 检查每个推导，最后自己写一个小型自动微分程序。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 同样长的一步，全给权重还是留一点给偏置？ | [5.1 偏导数与梯度](./partial-derivatives.md#direction) |
| 为什么两个概率的导数总能抵消？ | [5.2 雅可比矩阵与海森矩阵](./jacobian-and-hessian.md#jacobian) |
| 两条记录各占一半，梯度也会抵消吗？ | [5.3 链式法则与反向传播](./backpropagation.md#branches) |
| 已经找到最优解，为什么梯度还没有归零？ | [5.4 最优性条件](./optimality-conditions.md#kkt) |
| 同一个权重用两次，程序应该访问几次？ | [5.5 自动微分](./automatic-differentiation.md#reverse) |

</details>

<details class="math-chapter">
<summary>第 6 章导读：同一前缀，重采样还是接着写？</summary>

先从四条可能的两词元续写出发。每次重置前缀时，可以精确计算独立抽样的波动。接着上一位往下写时，条件概率会改变计数、预测误差和重复率。七份中文 Notebook 均可在浏览器中逐格运行。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 只看到末尾，开头是甲的概率会改变吗？ | [6.1 随机变量入门](./random-variables.md#bayes) |
| 独立抽四次，为什么两次甲和三次甲一样常见？ | [6.2 常见分布](./common-distributions.md#binomial) |
| 每个位置的概率相同，重复率怎么能差 24 个百分点？ | [6.3 联合分布](./joint-distributions.md#coupling) |
| 看到首位以后，预测总次数能少犯多少错？ | [6.4 期望与矩](./expectation-and-moments.md#total) |
| 要同时检查 100 个前缀，每个要抽多少次？ | [6.5 集中不等式](./concentration-inequalities.md#budget) |
| 第一次看到甲就停，和事后挑最高点有什么区别？ | [6.6 随机过程](./stochastic-processes.md#stopping) |
| 从甲和乙分别出发，多久才能接近平稳分布？ | [6.7 马尔可夫链](./markov-chains.md#mixing) |

</details>

<details class="math-chapter">
<summary>第 7 章导读：十条延迟记录和二十次抽样</summary>

同一张报表里，两个 p95 能相差三十多毫秒。二十次重采样里，十六次甲既能给出 0.8 的样本比例，又可能未达到检验门槛。六份中文 Notebook 带你从原始记录走到统计推断，再按时间和输入长度做预测。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 同一批请求，为什么算出了两个 p95？ | [7.1 描述统计](./descriptive-statistics.md#quantiles) |
| 给甲乙各加一票，什么时候反而估得更准？ | [7.2 估计理论](./estimation-theory.md#risk) |
| 样本比例从基准 0.6 升到 0.8，证据够强吗？ | [7.3 假设检验](./hypothesis-testing.md#tail) |
| 看到十六次甲以后，真实概率超过 0.6 的可能性有多大？ | [7.4 贝叶斯推断](./bayesian-inference.md#credible) |
| 预测下一个窗口，怎样保证没有提前看到答案？ | [7.5 时间序列](./time-series.md#rolling) |
| 同样位于两个端点，哪一条请求对直线影响更大？ | [7.6 回归分析](./regression-analysis.md#influence) |

</details>

<details class="math-chapter">
<summary>第 8 章导读：从第一次更新到断点恢复</summary>

两个通道同时校准，一个通道对误差敏感九倍。沿着这个例子，先用曲率确定步长，再加入预算、抽样和历史梯度，最后用验证集选择配置，复现一段十二步的训练计划。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 两组参数各取一半，损失能超过两端的平均值吗？ | [8.1 凸优化](./convex-optimization.md#chord) |
| 第一步下降最快的学习率，八步以后还领先吗？ | [8.2 梯度下降](./gradient-descent.md#stability) |
| 海森矩阵放不下，怎样求牛顿步？ | [8.3 二阶方法](./second-order-methods.md#cg) |
| 梯度仍然很大，为什么已经不能继续改进？ | [8.4 约束优化](./constrained-optimization.md#stop) |
| 平均参数越来越准，为什么平均损失不再趋向最优值？ | [8.5 随机优化](./stochastic-optimization.md#noise) |
| 顺着两个坐标轴都看不到变化，怎样找到下降方向？ | [8.6 优化景观](./optimization-landscape.md#slices) |
| 梯度刚变号，为什么参数还在往原来的方向走？ | [8.7 自适应学习率](./adaptive-learning-rates.md#adam) |
| 惩罚加到多大，权重才会精确归零？ | [8.8 正则化方法](./regularization.md#threshold) |
| 只看前三步，会淘汰哪个最终胜出的配置？ | [8.9 超参数优化](./hyperparameter-optimization.md#budget) |
| 从断点重新预热，损失更低就算恢复成功了吗？ | [8.10 学习率调度](./learning-rate-schedules.md#resume) |

</details>

<details class="math-chapter">
<summary>第 9 章导读：看见上一个词元，能省多少比特？</summary>

甲占六成，模型却报八成。沿用第六章的甲乙序列，先造一棵前缀码树，再拆开两笔开销，分别算出估错词频和丢掉上文的代价。最后把同一份预测写成训练损失，看看参数只动一个百分点会怎样。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 两个词元合起来编码，为什么还能继续压缩？ | [9.1 熵](./entropy.md#code) |
| 模型完全排除乙，交换 KL 的方向会怎样？ | [9.2 KL 散度](./kl-divergence.md#support) |
| 两枚独立硬币，为什么测出的互信息大于零？ | [9.3 互信息](./mutual-information.md#bias) |
| 两条序列占了六格，算困惑度时应该除以几？ | [9.4 交叉熵](./cross-entropy.md#mask) |
| 同一个参数点，三种信息量为什么会有不同数值？ | [9.5 费舍尔信息](./fisher-information.md#compare) |

</details>

<details class="math-chapter">
<summary>第 10 章导读：程序给出了答案，怎样知道它有多准？</summary>

给权重连续加十六次，每次更新都能单独存下，最后权重却纹丝不动。先从一次舍入查起，再把同样的检查方法用到解方程、验梯度、查表和算积分上。每节都留一份独立的参照，看看程序报告的误差能告诉你什么。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 每次只加半个刻度，怎样才能让权重动起来？ | [10.1 浮点运算](./floating-point-arithmetic.md#carry) |
| 代回方程只差一点，解怎么会差 16？ | [10.2 数值线性代数](./numerical-linear-algebra.md#condition) |
| 损失加上一个常数，为什么差分算出的导数变成了零？ | [10.3 数值优化](./numerical-optimization.md#scale) |
| 十一处读数全对，两点之间怎么多出了一座峰？ | [10.4 插值与逼近](./interpolation-and-approximation.md#runge) |
| 容差设为 0.001，实际误差为什么超过了 0.02？ | [10.5 数值积分](./numerical-integration.md#adaptive) |

</details>

<details class="math-chapter">
<summary>第 11 章导读：六篇文档之间，哪条链接最重要？</summary>

六篇文章分属两个主题，七条链接里只有一条跨组。沿着这张图，先看删边后谁还能找到谁，再把边装进数组、计算路线成本。最后追踪一个关键词怎样传到三跳之外，并用所有六点七边图检查分组有多罕见。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 拿走一条链接，哪一次会让文库断成两半？ | [11.1 图的基本概念](./graph-basics.md#bridge) |
| 为什么七条链接需要十四个列下标？ | [11.2 图的表示](./graph-representations.md#csr) |
| 走三步比走四步更贵，哪一次报价才能作准？ | [11.3 图算法](./graph-algorithms.md#dijkstra) |
| 不看主题名，怎样用特征向量找出两个主题？ | [11.4 谱图理论](./spectral-graph-theory.md#fiedler) |
| A 的信号传到 F，为什么只剩四十八分之一？ | [11.5 图神经网络](./graph-neural-networks.md#depth) |
| 看完图再挑分组，为什么概率相差十倍？ | [11.6 随机图](./random-graphs.md#selection) |

</details>

<details class="math-chapter">
<summary>第 12 章导读：三个点，该用一条什么样的线？</summary>

左端和右端都测到一，中间测到零。只存一个数时，先选衡量误差的办法。允许存一条直线时，看看斜率能解决什么。最后补上平方项，追踪正则化怎样改变一个没测过的位置。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 一个常数为什么有三个最优答案？ | [12.1 赋范空间](./normed-spaces.md#constant) |
| 多给一个斜率，平方误差为什么没降？ | [12.2 希尔伯特空间](./hilbert-spaces.md#pythagoras) |
| 横坐标为二分之一时，预测的八分之三怎么算？ | [12.3 核方法](./kernel-methods.md#ridge) |

</details>

<details class="math-chapter">
<summary>第 13 章导读：检索器怎样从三篇文档里选一篇？</summary>

检索器给甲、乙、丙分配了六成、三成和一成的概率，标注却选了乙。先算损失如何推动三个分数，再沿网络往回找，检查各条支路收到了多少梯度、哪些文档共用统计量。最后固定这三个概率，试着用一百次抽查估计链接失效率。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 同一批标签，换一种平均方式为什么会让梯度反向？ | [13.1 损失函数](./loss-functions.md#reduction) |
| 门的输出已经为零，哪条支路还能学？ | [13.2 激活函数](./activation-functions.md#gate) |
| 只换掉丙，甲的特征怎么从负变正了？ | [13.3 归一化方法](./normalization-techniques.md#axes) |
| 有效样本量占比下降，为什么还能把失效率估得更准？ | [13.4 采样方法](./sampling-methods.md#importance) |

</details>

<details class="math-chapter">
<summary>第 14 章导读：八个小实验看懂模型怎样计算</summary>

先用直线和异或比较表达能力，再沿着概率、记忆和注意力追踪信息。最后三节分别讨论决策、生成和局部特征。

| 先猜结果 | 对照推导与实验 |
| --- | --- |
| 为什么把直线压平，训练误差反而上升？ | [14.1 线性模型](./linear-models.md) |
| 两层线性映射为什么仍解不了异或？ | [14.2 神经网络](./neural-networks.md) |
| 命中率高四倍，来源就一定更可能吗？ | [14.3 概率模型](./probabilistic-models.md) |
| 六步之后，最初的信号还能留下多少？ | [14.4 RNN 与 LSTM](./rnn-and-lstm.md) |
| 改动未来的词，为什么前面的输出必须不变？ | [14.5 Transformer 架构](./transformer-architecture.md) |
| 等两步拿三分，还是立即拿两分？ | [14.6 强化学习](./reinforcement-learning.md) |
| 每一步都归一化，整条序列的概率和是多少？ | [14.7 生成模型](./generative-models.md) |
| 同一个卷积核滑过台阶，为什么会连续响两次？ | [14.8 卷积与卷积神经网络](./convolutional-networks.md) |

</details>

<details class="math-chapter">
<summary>第 15 章导读：一段文字怎样变成模型的一次回答？</summary>

先跟踪文本怎样变成向量和条件概率（15.1–15.5），再计算训练与微调怎样分配预算（15.6–15.8）。最后从缓存、专家路由、压缩和检索走到用户实际等了多久（15.9–15.13）。

| 带着问题读 | 对照推导与实验 |
| --- | --- |
| 把 12 个字符压成 4 个词元，需要学几条规则？ | [15.1 分词原理](./tokenization.md) |
| 把候选向量放大，检索排名会不会改变？ | [15.2 嵌入空间](./embedding-space.md) |
| 遮住未来的位置后，注意力还会泄漏吗？ | [15.3 注意力机制的数学原理](./attention.md) |
| 把整段文字向后移五格，注意力分数会变吗？ | [15.4 位置编码](./positional-encoding.md) |
| 连续猜四个词元，为什么要用几何平均？ | [15.5 语言模型的概率基础](./language-model-probability.md) |
| 副本数翻倍，每次更新真的会快一倍吗？ | [15.6 大规模训练](./training-at-scale.md) |
| 冻结大矩阵，怎样用两个小矩阵改变输出？ | [15.7 微调原理](./fine-tuning.md) |
| 算力固定时，参数和训练数据应该怎样分？ | [15.8 规模定律](./scaling-laws.md) |
| 八个并发请求会占掉多少 KV 缓存？ | [15.9 高效注意力与推理](./efficient-inference.md) |
| 总容量明明够用，为什么还有三个词元溢出？ | [15.10 混合专家与路由](./expert-routing.md) |
| 保住一个离群值，为什么会丢掉两个小权重？ | [15.11 量化与蒸馏](./quantization-and-distillation.md) |
| 检索已经找齐证据，为什么模型只读到一半？ | [15.12 检索与 RAG](./retrieval-and-rag.md) |
| 只需计算 20 毫秒的请求，为什么等了 100 毫秒？ | [15.13 推理服务与系统权衡](./serving-tradeoffs.md) |

</details>

<details class="math-chapter">
<summary>第 16 章导读：一句“末班几点”怎样进入训练集？</summary>

一条渡口问答要经过多少次检查，才能成为模型的训练目标？用手册、乘客问答和临时公告做七个独立实验，沿着记录追到分片、模型和下一轮采样预算。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 九个位置为什么只给三个目标打分？ | [16.1 数据格式标准](./data-formats.md#mask) |
| 正文里有换行，怎样保证一条记录仍占一行？ | [16.2 生成 JSONL](./jsonl-generation.md#line) |
| 精确率达到百分之百，为什么仍会漏掉好问答？ | [16.3 质量检查](./data-quality.md#groups) |
| 同样二十七格，怎样从四块压到三块？ | [16.4 数据集组装](./dataset-assembly.md#packing) |
| 题面完整出现，为什么相似度只有一半？ | [16.5 污染与去重审计](./contamination-audit.md#coverage) |
| 末班改成九点，哪些产物需要复核？ | [16.6 文档与治理](./data-governance.md#lineage) |
| 公告越来越重要，训练份额为何停在三成？ | [16.7 数据混合比例优化](./data-mixtures.md#path) |

</details>

<details class="math-chapter">
<summary>第 17 章导读：多答对四题，就值得上线吗？</summary>

文库问答助手新增了重排和引用核验。拿同一百道题比较，旧版答对八十道，新版答对八十四道。先找出退步的题型，再看助手给出的把握有多准。最后换成按用户分流的合成实验，决定多等一次核验是否值得。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 为什么换个平均方法，领先的版本就换了？ | [17.1 能力基准](./capability-benchmarks.md#weights) |
| 人工只能复核四分之一，剩下的回答还会错多少？ | [17.2 校准与不确定性](./calibration-and-uncertainty.md#coverage) |
| 换入口后多出的错误，有多少来自题型比例？ | [17.3 鲁棒性与分布偏移](./robustness-and-distribution-shift.md#decomposition) |
| 拆掉两个组件分别损失三分和六分，合起来为什么只差四分？ | [17.4 误差分析与消融实验](./error-analysis-and-ablations.md#interaction) |
| 完成率提高了，为什么还要暂缓上线？ | [17.5 在线实验与 A/B 测试](./online-experimentation-and-ab-testing.md#guardrail) |

</details>

<details class="math-chapter">
<summary>第 18 章导读：图书馆助手能确认续借成功吗？</summary>

从一张只有提交提示的申请单开始。先比较示范和偏好提供的训练信号，再检查错误承诺、误拦和复核队列的抽样偏差。五节都用可复算的教学数据。

| 先判断 | 对照推导与实验 |
| --- | --- |
| 同一批示范回答，为什么能算出两个平均损失？ | [18.1 指令微调与监督微调](./instruction-tuning.md) |
| 策略已经更喜欢胜答，为什么 DPO 仍可能判它退步？ | [18.2 偏好优化、RLHF 与 DPO](./preference-optimization.md) |
| 连续一百次都没出错，能排除百分之一的失败率吗？ | [18.3 红队测试与安全评估](./safety-evaluations.md) |
| 拦截线从 0.5 移到 0.3，多拦一次值得吗？ | [18.4 策略与防护机制](./policy-and-guardrails.md) |
| 复核队列里的错误率是 11%，全站也是吗？ | [18.5 人工参与与监控](./human-review-and-monitoring.md) |

</details>

<details class="math-chapter">
<summary>第 19 章导读：助手说已续借，为什么到期日没变？</summary>

短借规则刚从七天改成三天，助手还引用旧期限。核对数据版本之后，又发现有的回答给对了期限，却把尚未确认的操作说成已经完成。沿着一条续借咨询，检查系统读到了什么、读者等了多久、最后凭什么说成功。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 改动一行规则，哪些产物需要重新检查？ | [19.1 数据版本与血缘](./data-versioning-and-lineage.md#closure) |
| 同一份验证题，为什么要成对比较六个初值？ | [19.2 实验追踪与可复现性](./experiment-tracking-and-reproducibility.md#paired) |
| 第四分钟发生的续借，第五分钟能看到吗？ | [19.3 特征库与数据契约](./feature-stores-and-data-contracts.md#asof) |
| 每批计算只用十六毫秒，第一位读者为何等了三十四毫秒？ | [19.4 模型服务与推理优化](./model-serving-and-inference-optimization.md#queue) |
| 三次连续越界，为什么只发一次新告警？ | [19.5 监控、漂移与再训练](./monitoring-drift-and-retraining.md#alert) |
| 一句「已续借三天」需要哪两类证据？ | [19.6 大模型评估、可观测性与防护](./llm-evaluation-and-observability.md#guard) |

</details>

<details class="math-chapter">
<summary>第 20 章导读：从灯塔的明暗记录里能读出什么？</summary>

把灯光传感器的读数先看成连续波形，再看成采样序列。五个实验都能在浏览器里重跑。图下方的播放器可以逐步改变谐波数、闪光时长、频率、变换长度或重建层数。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 灯的亮度只有 0 和 1，重建曲线为什么会冲到 1.09？ | [20.1 傅里叶级数](./fourier-series.md#gibbs) |
| 两盏灯先后闪光，幅度谱为什么完全重合？ | [20.2 傅里叶变换](./fourier-transform.md#delay) |
| 补 48 个零和多采 48 个样本，频谱哪里不同？ | [20.3 离散傅里叶变换与 FFT](./dft-and-fft.md#padding) |
| 改动最后一次闪光，开头的读数为什么跟着变了？ | [20.4 卷积定理](./convolution-theorem.md#wrap) |
| 八格里只有一格特别亮，哪一层细节能告诉我们它的位置？ | [20.5 小波](./wavelets.md#rebuild) |

</details>

<details class="math-chapter">
<summary>第 21 章导读：昨天全对的报警器，明天会错多少次？</summary>

沿用灯塔的光强记录，先选报警阈值，再校准仪器，最后给验收报告加上风险上限。五个实验都可以逐格运行。最后一节遮住真实答案，改用四枚硬币检验同一批规则有多灵活。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 四条记录全对，为什么新记录仍有四分之一的机会被判错？ | [21.1 PAC 学习](./pac-learning.md#risk) |
| 阈值可以取无穷多个实数，在三张卡上有几种区别？ | [21.2 VC 维](./vc-dimension.md#patterns) |
| 为什么保留三分之二的档位差异，反而能更准地预测明天的读数？ | [21.3 偏差与方差的权衡](./bias-variance-tradeoff.md#optimum) |
| 同样是百条错五次，挑过版本的报告能信到什么程度？ | [21.4 泛化界](./generalization-bounds.md#selection) |
| 四张卡有相同的读数时，为什么连任意函数也未必拿到满分？ | [21.5 拉德马赫复杂度](./rademacher-complexity.md#duplicates) |

</details>

<details class="math-chapter">
<summary>第 22 章导读：查过馆规的助手为什么更容易答错？</summary>

助手把难题优先送去检索。先检查两组题目怎样分配，再试着只用日志估算开关的影响。接着回到一条答错的请求，看看改查资料能否挽回。最后把箭头藏起来，设计一次能分辨候选图的实验。

| 想弄清的问题 | 从这里开始 |
| --- | --- |
| 易题、难题都受益，合计正确率为什么反而更低？ | [22.1 结构因果模型](./structural-causal-models.md#reversal) |
| 没有记录难度，何时能通过证据到达率估算效果？ | [22.2 干预演算](./do-calculus.md#frontdoor) |
| 平均多答对三题，能断定只有三题改变了吗？ | [22.3 反事实](./counterfactuals.md#pairing) |
| 三张图的拟合一样好，怎样用实验区分它们？ | [22.4 因果发现](./causal-discovery.md#intervention) |

</details>

<details class="math-chapter">
<summary>第 23 章导读：两位助手怎样分工，才不会重复劳动？</summary>

沿着图书馆公告的日期与来源两项核对任务，先问谁愿意独自改选，再求零和盲测的保底分。最后让两位助手同时更新，并比较评测员能否看见抽签结果时的最优复核计划。

| 先猜结果 | 对照推导与实验 |
| --- | --- |
| 两位助手都能换任务，哪种分工能保持下去？ | [23.1 纳什均衡](./nash-equilibria.md) |
| 行方怎样保证两分，列方又怎样把它压在两分？ | [23.2 极小极大定理](./minimax-theorem.md) |
| 每个人都做最佳回应，为什么两人还会一直撞车？ | [23.3 多智能体系统](./multi-agent-systems.md) |
| 只有一次复核机会，按常见错误安排还是防最坏情况？ | [23.4 对抗博弈论](./adversarial-game-theory.md) |

</details>

<details class="math-chapter">
<summary>第 24 章导读：只靠旧日志，能算出新策略的成本吗？</summary>

把一次问答记成三位数字，依次表示是否检索、是否引用、是否出错。从八条可能路径出发，先看哪些问题能回答，再算每次请求的平均成本。最后换一套检索策略，检查旧记录还够不够用。

| 先从日志里找答案 | 再看推导与实验 |
| --- | --- |
| 两个开关能显示四种状态，为什么能判断十六个事件？ | [24.1 σ 代数](./sigma-algebras.md#partition) |
| 每个点上的损失都趋近于零，平均损失为什么还能保持为 1？ | [24.2 勒贝格积分](./lebesgue-integration.md#convergence) |
| 把八条路径合并成四行账单，保留了什么，又丢掉了什么？ | [24.3 概率测度空间](./probability-measure-spaces.md#pushforward) |
| 旧策略很少检索和从不检索，估计新成本时有何区别？ | [24.4 拉东–尼科迪姆定理](./radon-nikodym-theorem.md#coverage) |

</details>

<details class="math-chapter">
<summary>第 25 章导读：一个单位向量，怎样转向目标？</summary>

从归一化的检索向量出发，先找出允许移动的方向，再用球面度量计算路程。比较两种插值的转速后，亲手算出第一次梯度更新，最后把单位长度约束推广到一组正交列。

| 先猜结果 | 对照推导与实验 |
| --- | --- |
| 单位向量有三个分量，为什么只能独立调两个？ | [25.1 流形](./manifolds.md) |
| 经度同样改变 60°，在北纬 60° 能走多远？ | [25.2 黎曼几何](./riemannian-geometry.md) |
| 把两条单位向量线性混合再归一化，转速恒定吗？ | [25.3 测地线](./geodesics.md) |
| 每一步都保持单位长度，怎样让向量朝目标转动？ | [25.4 流形上的优化](./optimization-on-manifolds.md) |

</details>

## 怎样读这本书

**按基础读。** 先学第 1–3 章的数学记号和线性代数，再用第 4–5 章的微积分读懂反向传播。第 6–9 章回答三个问题：怎样描述不确定性、如何从样本估计参数、用什么目标更新参数。

**带着模型问题读。** 找不到数值误差的来源时，对照第 1、10 章和 [TinyLLM 的混合精度](/tinyllm/precision)。读 Transformer 时，串起第 2 章的矩阵运算、第 9 章的熵与第 15 章的注意力，再回到[论文原理与实现](/thinking-and-acting/transformer)。

**查符号或对照英文。** [术语、符号与译例](./glossary.md)说明每个符号的含义、翻译约定和校订方式。原书按 [RiazML / Math for LLMs · 1fd3d13](https://github.com/RiazML/math-for-llms/tree/1fd3d13a099df97532bcfcb356535c1cc57afdba) 编排，九部分是本站增加的阅读分组，章、节编号与该版本一致。

<!-- contents:start -->

原书共 25 章、145 节。全书中文译编已完成，每节均配有可在线运行的中文 Notebook。

<MathMap />

## 第一部分 · 数学语言与基础 {#part-1}

<details class="math-chapter" id="chapter-1">
<summary>第 1 章 · 数学基础 <small>6/6 节可读</small></summary>

- [1.1　数系与数值表示](./number-systems.md) · 中文译编 · [number-systems.ipynb](./notebooks/number-systems.md)
- [1.2　集合与逻辑](./sets-and-logic.md) · 中文译编 · [sets-and-logic.ipynb](./notebooks/sets-and-logic.md)
- [1.3　函数与映射](./functions-and-mappings.md) · 中文译编 · [functions-and-mappings.ipynb](./notebooks/functions-and-mappings.md)
- [1.4　求和与连乘记号](./sums-and-products.md) · 中文译编 · [sums-and-products.ipynb](./notebooks/sums-and-products.md)
- [1.5　爱因斯坦求和约定与指标记号](./index-notation.md) · 中文译编 · [index-notation.ipynb](./notebooks/index-notation.md)
- [1.6　证明方法](./proof-techniques.md) · 中文译编 · [proof-techniques.ipynb](./notebooks/proof-techniques.md)

</details>

## 第二部分 · 线性代数与矩阵分析 {#part-2}

<details class="math-chapter" id="chapter-2">
<summary>第 2 章 · 线性代数基础 <small>6/6 节可读</small></summary>

- [2.1　向量与空间](./vectors.md) · 中文译编 · [vectors.ipynb](./notebooks/vectors.md)
- [2.2　矩阵运算](./matrix-operations.md) · 中文译编 · [matrix-operations.ipynb](./notebooks/matrix-operations.md)
- [2.3　线性方程组](./linear-systems.md) · 中文译编 · [linear-systems.ipynb](./notebooks/linear-systems.md)
- [2.4　行列式](./determinants.md) · 中文译编 · [determinants.ipynb](./notebooks/determinants.md)
- [2.5　矩阵的秩](./matrix-rank.md) · 中文译编 · [matrix-rank.ipynb](./notebooks/matrix-rank.md)
- [2.6　向量空间与子空间](./subspaces.md) · 中文译编 · [subspaces.ipynb](./notebooks/subspaces.md)

</details>

<details class="math-chapter" id="chapter-3">
<summary>第 3 章 · 高等线性代数 <small>8/8 节可读</small></summary>

- [3.1　特征值与特征向量](./eigenvalues.md) · 中文译编 · [eigenvalues.ipynb](./notebooks/eigenvalues.md)
- [3.2　奇异值分解](./svd.md) · 中文译编 · [svd.ipynb](./notebooks/svd.md)
- [3.3　主成分分析](./pca.md) · 中文译编 · [pca.ipynb](./notebooks/pca.md)
- [3.4　线性变换](./linear-transformations.md) · 中文译编 · [linear-transformations.ipynb](./notebooks/linear-transformations.md)
- [3.5　正交与标准正交](./orthogonality.md) · 中文译编 · [orthogonality.ipynb](./notebooks/orthogonality.md)
- [3.6　矩阵范数](./matrix-norms.md) · 中文译编 · [matrix-norms.ipynb](./notebooks/matrix-norms.md)
- [3.7　正定矩阵](./positive-definite.md) · 中文译编 · [positive-definite.ipynb](./notebooks/positive-definite.md)
- [3.8　矩阵分解](./matrix-decompositions.md) · 中文译编 · [matrix-decompositions.ipynb](./notebooks/matrix-decompositions.md)

</details>

## 第三部分 · 微积分与多元微积分 {#part-3}

<details class="math-chapter" id="chapter-4">
<summary>第 4 章 · 微积分基础 <small>4/4 节可读</small></summary>

- [4.1　极限与连续性](./limits-and-continuity.md) · 中文译编 · [limits-and-continuity.ipynb](./notebooks/limits-and-continuity.md)
- [4.2　导数与微分](./derivatives.md) · 中文译编 · [derivatives.ipynb](./notebooks/derivatives.md)
- [4.3　积分](./integration.md) · 中文译编 · [integration.ipynb](./notebooks/integration.md)
- [4.4　级数与数列](./series-and-sequences.md) · 中文译编 · [series-and-sequences.ipynb](./notebooks/series-and-sequences.md)

</details>

<details class="math-chapter" id="chapter-5">
<summary>第 5 章 · 多元微积分 <small>5/5 节可读</small></summary>

- [5.1　偏导数与梯度](./partial-derivatives.md) · 中文译编 · [partial-derivatives.ipynb](./notebooks/partial-derivatives.md)
- [5.2　雅可比矩阵与海森矩阵](./jacobian-and-hessian.md) · 中文译编 · [jacobian-and-hessian.ipynb](./notebooks/jacobian-and-hessian.md)
- [5.3　链式法则与反向传播](./backpropagation.md) · 中文译编 · [backpropagation.ipynb](./notebooks/backpropagation.md)
- [5.4　最优性条件](./optimality-conditions.md) · 中文译编 · [optimality-conditions.ipynb](./notebooks/optimality-conditions.md)
- [5.5　自动微分](./automatic-differentiation.md) · 中文译编 · [automatic-differentiation.ipynb](./notebooks/automatic-differentiation.md)

</details>

## 第四部分 · 概率论与统计学 {#part-4}

<details class="math-chapter" id="chapter-6">
<summary>第 6 章 · 概率论 <small>7/7 节可读</small></summary>

- [6.1　随机变量入门](./random-variables.md) · 中文译编 · [random-variables.ipynb](./notebooks/random-variables.md)
- [6.2　常见分布](./common-distributions.md) · 中文译编 · [common-distributions.ipynb](./notebooks/common-distributions.md)
- [6.3　联合分布](./joint-distributions.md) · 中文译编 · [joint-distributions.ipynb](./notebooks/joint-distributions.md)
- [6.4　期望与矩](./expectation-and-moments.md) · 中文译编 · [expectation-and-moments.ipynb](./notebooks/expectation-and-moments.md)
- [6.5　集中不等式](./concentration-inequalities.md) · 中文译编 · [concentration-inequalities.ipynb](./notebooks/concentration-inequalities.md)
- [6.6　随机过程](./stochastic-processes.md) · 中文译编 · [stochastic-processes.ipynb](./notebooks/stochastic-processes.md)
- [6.7　马尔可夫链](./markov-chains.md) · 中文译编 · [markov-chains.ipynb](./notebooks/markov-chains.md)

</details>

<details class="math-chapter" id="chapter-7">
<summary>第 7 章 · 统计学 <small>6/6 节可读</small></summary>

- [7.1　描述统计](./descriptive-statistics.md) · 中文译编 · [descriptive-statistics.ipynb](./notebooks/descriptive-statistics.md)
- [7.2　估计理论](./estimation-theory.md) · 中文译编 · [estimation-theory.ipynb](./notebooks/estimation-theory.md)
- [7.3　假设检验](./hypothesis-testing.md) · 中文译编 · [hypothesis-testing.ipynb](./notebooks/hypothesis-testing.md)
- [7.4　贝叶斯推断](./bayesian-inference.md) · 中文译编 · [bayesian-inference.ipynb](./notebooks/bayesian-inference.md)
- [7.5　时间序列](./time-series.md) · 中文译编 · [time-series.ipynb](./notebooks/time-series.md)
- [7.6　回归分析](./regression-analysis.md) · 中文译编 · [regression-analysis.ipynb](./notebooks/regression-analysis.md)

</details>

## 第五部分 · 优化理论与信息论 {#part-5}

<details class="math-chapter" id="chapter-8">
<summary>第 8 章 · 优化方法 <small>10/10 节可读</small></summary>

- [8.1　凸优化](./convex-optimization.md) · 中文译编 · [convex-optimization.ipynb](./notebooks/convex-optimization.md)
- [8.2　梯度下降](./gradient-descent.md) · 中文译编 · [gradient-descent.ipynb](./notebooks/gradient-descent.md)
- [8.3　二阶方法](./second-order-methods.md) · 中文译编 · [second-order-methods.ipynb](./notebooks/second-order-methods.md)
- [8.4　约束优化](./constrained-optimization.md) · 中文译编 · [constrained-optimization.ipynb](./notebooks/constrained-optimization.md)
- [8.5　随机优化](./stochastic-optimization.md) · 中文译编 · [stochastic-optimization.ipynb](./notebooks/stochastic-optimization.md)
- [8.6　优化景观](./optimization-landscape.md) · 中文译编 · [optimization-landscape.ipynb](./notebooks/optimization-landscape.md)
- [8.7　自适应学习率](./adaptive-learning-rates.md) · 中文译编 · [adaptive-learning-rates.ipynb](./notebooks/adaptive-learning-rates.md)
- [8.8　正则化方法](./regularization.md) · 中文译编 · [regularization.ipynb](./notebooks/regularization.md)
- [8.9　超参数优化](./hyperparameter-optimization.md) · 中文译编 · [hyperparameter-optimization.ipynb](./notebooks/hyperparameter-optimization.md)
- [8.10　学习率调度](./learning-rate-schedules.md) · 中文译编 · [learning-rate-schedules.ipynb](./notebooks/learning-rate-schedules.md)

</details>

<details class="math-chapter" id="chapter-9">
<summary>第 9 章 · 信息论 <small>5/5 节可读</small></summary>

- [9.1　熵](./entropy.md) · 中文译编 · [entropy.ipynb](./notebooks/entropy.md)
- [9.2　KL 散度](./kl-divergence.md) · 中文译编 · [kl-divergence.ipynb](./notebooks/kl-divergence.md)
- [9.3　互信息](./mutual-information.md) · 中文译编 · [mutual-information.ipynb](./notebooks/mutual-information.md)
- [9.4　交叉熵](./cross-entropy.md) · 中文译编 · [cross-entropy.ipynb](./notebooks/cross-entropy.md)
- [9.5　费舍尔信息](./fisher-information.md) · 中文译编 · [fisher-information.ipynb](./notebooks/fisher-information.md)

</details>

## 第六部分 · 数值计算与数学工具 {#part-6}

<details class="math-chapter" id="chapter-10">
<summary>第 10 章 · 数值方法 <small>5/5 节可读</small></summary>

- [10.1　浮点运算](./floating-point-arithmetic.md) · 中文译编 · [floating-point-arithmetic.ipynb](./notebooks/floating-point-arithmetic.md)
- [10.2　数值线性代数](./numerical-linear-algebra.md) · 中文译编 · [numerical-linear-algebra.ipynb](./notebooks/numerical-linear-algebra.md)
- [10.3　数值优化](./numerical-optimization.md) · 中文译编 · [numerical-optimization.ipynb](./notebooks/numerical-optimization.md)
- [10.4　插值与逼近](./interpolation-and-approximation.md) · 中文译编 · [interpolation-and-approximation.ipynb](./notebooks/interpolation-and-approximation.md)
- [10.5　数值积分](./numerical-integration.md) · 中文译编 · [numerical-integration.ipynb](./notebooks/numerical-integration.md)

</details>

<details class="math-chapter" id="chapter-11">
<summary>第 11 章 · 图论 <small>6/6 节可读</small></summary>

- [11.1　图的基本概念](./graph-basics.md) · 中文译编 · [graph-basics.ipynb](./notebooks/graph-basics.md)
- [11.2　图的表示](./graph-representations.md) · 中文译编 · [graph-representations.ipynb](./notebooks/graph-representations.md)
- [11.3　图算法](./graph-algorithms.md) · 中文译编 · [graph-algorithms.ipynb](./notebooks/graph-algorithms.md)
- [11.4　谱图理论](./spectral-graph-theory.md) · 中文译编 · [spectral-graph-theory.ipynb](./notebooks/spectral-graph-theory.md)
- [11.5　图神经网络](./graph-neural-networks.md) · 中文译编 · [graph-neural-networks.ipynb](./notebooks/graph-neural-networks.md)
- [11.6　随机图](./random-graphs.md) · 中文译编 · [random-graphs.ipynb](./notebooks/random-graphs.md)

</details>

<details class="math-chapter" id="chapter-12">
<summary>第 12 章 · 泛函分析 <small>3/3 节可读</small></summary>

- [12.1　赋范空间](./normed-spaces.md) · 中文译编 · [normed-spaces.ipynb](./notebooks/normed-spaces.md)
- [12.2　希尔伯特空间](./hilbert-spaces.md) · 中文译编 · [hilbert-spaces.ipynb](./notebooks/hilbert-spaces.md)
- [12.3　核方法](./kernel-methods.md) · 中文译编 · [kernel-methods.ipynb](./notebooks/kernel-methods.md)

</details>

## 第七部分 · 机器学习与深度学习 {#part-7}

<details class="math-chapter" id="chapter-13">
<summary>第 13 章 · 机器学习中的数学 <small>4/4 节可读</small></summary>

- [13.1　损失函数](./loss-functions.md) · 中文译编 · [loss-functions.ipynb](./notebooks/loss-functions.md)
- [13.2　激活函数](./activation-functions.md) · 中文译编 · [activation-functions.ipynb](./notebooks/activation-functions.md)
- [13.3　归一化方法](./normalization-techniques.md) · 中文译编 · [normalization-techniques.ipynb](./notebooks/normalization-techniques.md)
- [13.4　采样方法](./sampling-methods.md) · 中文译编 · [sampling-methods.ipynb](./notebooks/sampling-methods.md)

</details>

<details class="math-chapter" id="chapter-14">
<summary>第 14 章 · 模型背后的数学 <small>8/8 节可读</small></summary>

- [14.1　线性模型](./linear-models.md) · 中文译编 · [linear-models.ipynb](./notebooks/linear-models.md)
- [14.2　神经网络](./neural-networks.md) · 中文译编 · [neural-networks.ipynb](./notebooks/neural-networks.md)
- [14.3　概率模型](./probabilistic-models.md) · 中文译编 · [probabilistic-models.ipynb](./notebooks/probabilistic-models.md)
- [14.4　RNN 与 LSTM](./rnn-and-lstm.md) · 中文译编 · [rnn-and-lstm.ipynb](./notebooks/rnn-and-lstm.md)
- [14.5　Transformer 架构](./transformer-architecture.md) · 中文译编 · [transformer-architecture.ipynb](./notebooks/transformer-architecture.md)
- [14.6　强化学习](./reinforcement-learning.md) · 中文译编 · [reinforcement-learning.ipynb](./notebooks/reinforcement-learning.md)
- [14.7　生成模型](./generative-models.md) · 中文译编 · [generative-models.ipynb](./notebooks/generative-models.md)
- [14.8　卷积与卷积神经网络](./convolutional-networks.md) · 中文译编 · [convolutional-networks.ipynb](./notebooks/convolutional-networks.md)

</details>

## 第八部分 · 大模型原理与工程 {#part-8}

<details class="math-chapter" id="chapter-15">
<summary>第 15 章 · 大语言模型中的数学 <small>13/13 节可读</small></summary>

- [15.1　分词原理](./tokenization.md) · 中文译编 · [tokenization.ipynb](./notebooks/tokenization.md)
- [15.2　嵌入空间](./embedding-space.md) · 中文译编 · [embedding-space.ipynb](./notebooks/embedding-space.md)
- [15.3　注意力机制的数学原理](./attention.md) · 中文译编 · [attention.ipynb](./notebooks/attention.md)
- [15.4　位置编码](./positional-encoding.md) · 中文译编 · [positional-encoding.ipynb](./notebooks/positional-encoding.md)
- [15.5　语言模型的概率基础](./language-model-probability.md) · 中文译编 · [language-model-probability.ipynb](./notebooks/language-model-probability.md)
- [15.6　大规模训练](./training-at-scale.md) · 中文译编 · [training-at-scale.ipynb](./notebooks/training-at-scale.md)
- [15.7　微调原理](./fine-tuning.md) · 中文译编 · [fine-tuning.ipynb](./notebooks/fine-tuning.md)
- [15.8　规模定律](./scaling-laws.md) · 中文译编 · [scaling-laws.ipynb](./notebooks/scaling-laws.md)
- [15.9　高效注意力与推理](./efficient-inference.md) · 中文译编 · [efficient-inference.ipynb](./notebooks/efficient-inference.md)
- [15.10　混合专家与路由](./expert-routing.md) · 中文译编 · [expert-routing.ipynb](./notebooks/expert-routing.md)
- [15.11　量化与蒸馏](./quantization-and-distillation.md) · 中文译编 · [quantization-and-distillation.ipynb](./notebooks/quantization-and-distillation.md)
- [15.12　检索与 RAG](./retrieval-and-rag.md) · 中文译编 · [retrieval-and-rag.ipynb](./notebooks/retrieval-and-rag.md)
- [15.13　推理服务与系统权衡](./serving-tradeoffs.md) · 中文译编 · [serving-tradeoffs.ipynb](./notebooks/serving-tradeoffs.md)

</details>

<details class="math-chapter" id="chapter-16">
<summary>第 16 章 · 大模型训练数据流水线 <small>7/7 节可读</small></summary>

- [16.1　数据格式标准](./data-formats.md) · 中文译编 · [data-formats.ipynb](./notebooks/data-formats.md)
- [16.2　生成 JSONL](./jsonl-generation.md) · 中文译编 · [jsonl-generation.ipynb](./notebooks/jsonl-generation.md)
- [16.3　质量检查](./data-quality.md) · 中文译编 · [data-quality.ipynb](./notebooks/data-quality.md)
- [16.4　数据集组装](./dataset-assembly.md) · 中文译编 · [dataset-assembly.ipynb](./notebooks/dataset-assembly.md)
- [16.5　污染与去重审计](./contamination-audit.md) · 中文译编 · [contamination-audit.ipynb](./notebooks/contamination-audit.md)
- [16.6　文档与治理](./data-governance.md) · 中文译编 · [data-governance.ipynb](./notebooks/data-governance.md)
- [16.7　数据混合比例优化](./data-mixtures.md) · 中文译编 · [data-mixtures.ipynb](./notebooks/data-mixtures.md)

</details>

<details class="math-chapter" id="chapter-17">
<summary>第 17 章 · 评估与可靠性 <small>5/5 节可读</small></summary>

- [17.1　能力基准](./capability-benchmarks.md) · 中文译编 · [capability-benchmarks.ipynb](./notebooks/capability-benchmarks.md)
- [17.2　校准与不确定性](./calibration-and-uncertainty.md) · 中文译编 · [calibration-and-uncertainty.ipynb](./notebooks/calibration-and-uncertainty.md)
- [17.3　鲁棒性与分布偏移](./robustness-and-distribution-shift.md) · 中文译编 · [robustness-and-distribution-shift.ipynb](./notebooks/robustness-and-distribution-shift.md)
- [17.4　误差分析与消融实验](./error-analysis-and-ablations.md) · 中文译编 · [error-analysis-and-ablations.ipynb](./notebooks/error-analysis-and-ablations.md)
- [17.5　在线实验与 A/B 测试](./online-experimentation-and-ab-testing.md) · 中文译编 · [online-experimentation-and-ab-testing.ipynb](./notebooks/online-experimentation-and-ab-testing.md)

</details>

<details class="math-chapter" id="chapter-18">
<summary>第 18 章 · 对齐与安全 <small>5/5 节可读</small></summary>

- [18.1　指令微调与监督微调](./instruction-tuning.md) · 中文译编 · [instruction-tuning.ipynb](./notebooks/instruction-tuning.md)
- [18.2　偏好优化、RLHF 与 DPO](./preference-optimization.md) · 中文译编 · [preference-optimization.ipynb](./notebooks/preference-optimization.md)
- [18.3　红队测试与安全评估](./safety-evaluations.md) · 中文译编 · [safety-evaluations.ipynb](./notebooks/safety-evaluations.md)
- [18.4　策略与防护机制](./policy-and-guardrails.md) · 中文译编 · [policy-and-guardrails.ipynb](./notebooks/policy-and-guardrails.md)
- [18.5　人工参与与监控](./human-review-and-monitoring.md) · 中文译编 · [human-review-and-monitoring.ipynb](./notebooks/human-review-and-monitoring.md)

</details>

<details class="math-chapter" id="chapter-19">
<summary>第 19 章 · 生产环境的机器学习与 MLOps <small>6/6 节可读</small></summary>

- [19.1　数据版本与血缘](./data-versioning-and-lineage.md) · 中文译编 · [data-versioning-and-lineage.ipynb](./notebooks/data-versioning-and-lineage.md)
- [19.2　实验追踪与可复现性](./experiment-tracking-and-reproducibility.md) · 中文译编 · [experiment-tracking-and-reproducibility.ipynb](./notebooks/experiment-tracking-and-reproducibility.md)
- [19.3　特征库与数据契约](./feature-stores-and-data-contracts.md) · 中文译编 · [feature-stores-and-data-contracts.ipynb](./notebooks/feature-stores-and-data-contracts.md)
- [19.4　模型服务与推理优化](./model-serving-and-inference-optimization.md) · 中文译编 · [model-serving-and-inference-optimization.ipynb](./notebooks/model-serving-and-inference-optimization.md)
- [19.5　监控、漂移与再训练](./monitoring-drift-and-retraining.md) · 中文译编 · [monitoring-drift-and-retraining.ipynb](./notebooks/monitoring-drift-and-retraining.md)
- [19.6　大模型评估、可观测性与防护](./llm-evaluation-and-observability.md) · 中文译编 · [llm-evaluation-and-observability.ipynb](./notebooks/llm-evaluation-and-observability.md)

</details>

## 第九部分 · 进阶理论与前沿研究 {#part-9}

<details class="math-chapter" id="chapter-20">
<summary>第 20 章 · 傅里叶分析与信号处理 <small>5/5 节可读</small></summary>

- [20.1　傅里叶级数](./fourier-series.md) · 中文译编 · [fourier-series.ipynb](./notebooks/fourier-series.md)
- [20.2　傅里叶变换](./fourier-transform.md) · 中文译编 · [fourier-transform.ipynb](./notebooks/fourier-transform.md)
- [20.3　离散傅里叶变换与 FFT](./dft-and-fft.md) · 中文译编 · [dft-and-fft.ipynb](./notebooks/dft-and-fft.md)
- [20.4　卷积定理](./convolution-theorem.md) · 中文译编 · [convolution-theorem.ipynb](./notebooks/convolution-theorem.md)
- [20.5　小波](./wavelets.md) · 中文译编 · [wavelets.ipynb](./notebooks/wavelets.md)

</details>

<details class="math-chapter" id="chapter-21">
<summary>第 21 章 · 统计学习理论 <small>5/5 节可读</small></summary>

- [21.1　PAC 学习](./pac-learning.md) · 中文译编 · [pac-learning.ipynb](./notebooks/pac-learning.md)
- [21.2　VC 维](./vc-dimension.md) · 中文译编 · [vc-dimension.ipynb](./notebooks/vc-dimension.md)
- [21.3　偏差与方差的权衡](./bias-variance-tradeoff.md) · 中文译编 · [bias-variance-tradeoff.ipynb](./notebooks/bias-variance-tradeoff.md)
- [21.4　泛化界](./generalization-bounds.md) · 中文译编 · [generalization-bounds.ipynb](./notebooks/generalization-bounds.md)
- [21.5　拉德马赫复杂度](./rademacher-complexity.md) · 中文译编 · [rademacher-complexity.ipynb](./notebooks/rademacher-complexity.md)

</details>

<details class="math-chapter" id="chapter-22">
<summary>第 22 章 · 因果推断 <small>4/4 节可读</small></summary>

- [22.1　结构因果模型](./structural-causal-models.md) · 中文译编 · [structural-causal-models.ipynb](./notebooks/structural-causal-models.md)
- [22.2　干预演算](./do-calculus.md) · 中文译编 · [do-calculus.ipynb](./notebooks/do-calculus.md)
- [22.3　反事实](./counterfactuals.md) · 中文译编 · [counterfactuals.ipynb](./notebooks/counterfactuals.md)
- [22.4　因果发现](./causal-discovery.md) · 中文译编 · [causal-discovery.ipynb](./notebooks/causal-discovery.md)

</details>

<details class="math-chapter" id="chapter-23">
<summary>第 23 章 · 博弈论 <small>4/4 节可读</small></summary>

- [23.1　纳什均衡](./nash-equilibria.md) · 中文译编 · [nash-equilibria.ipynb](./notebooks/nash-equilibria.md)
- [23.2　极小极大定理](./minimax-theorem.md) · 中文译编 · [minimax-theorem.ipynb](./notebooks/minimax-theorem.md)
- [23.3　多智能体系统](./multi-agent-systems.md) · 中文译编 · [multi-agent-systems.ipynb](./notebooks/multi-agent-systems.md)
- [23.4　对抗博弈论](./adversarial-game-theory.md) · 中文译编 · [adversarial-game-theory.ipynb](./notebooks/adversarial-game-theory.md)

</details>

<details class="math-chapter" id="chapter-24">
<summary>第 24 章 · 测度论 <small>4/4 节可读</small></summary>

- [24.1　σ 代数](./sigma-algebras.md) · 中文译编 · [sigma-algebras.ipynb](./notebooks/sigma-algebras.md)
- [24.2　勒贝格积分](./lebesgue-integration.md) · 中文译编 · [lebesgue-integration.ipynb](./notebooks/lebesgue-integration.md)
- [24.3　概率测度空间](./probability-measure-spaces.md) · 中文译编 · [probability-measure-spaces.ipynb](./notebooks/probability-measure-spaces.md)
- [24.4　拉东–尼科迪姆定理](./radon-nikodym-theorem.md) · 中文译编 · [radon-nikodym-theorem.ipynb](./notebooks/radon-nikodym-theorem.md)

</details>

<details class="math-chapter" id="chapter-25">
<summary>第 25 章 · 微分几何 <small>4/4 节可读</small></summary>

- [25.1　流形](./manifolds.md) · 中文译编 · [manifolds.ipynb](./notebooks/manifolds.md)
- [25.2　黎曼几何](./riemannian-geometry.md) · 中文译编 · [riemannian-geometry.ipynb](./notebooks/riemannian-geometry.md)
- [25.3　测地线](./geodesics.md) · 中文译编 · [geodesics.ipynb](./notebooks/geodesics.md)
- [25.4　流形上的优化](./optimization-on-manifolds.md) · 中文译编 · [optimization-on-manifolds.ipynb](./notebooks/optimization-on-manifolds.md)

</details>

<!-- contents:end -->
