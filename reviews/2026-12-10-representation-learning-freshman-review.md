# 《深度表征学习工程实践》大一新生视角审读

审读日期：2026-12-10  
对象：《深度表征学习工程实践：从原理到 PyTorch 系统》当前工作区的 31 章，以及阅读指南、实验环境、实验约定和配套 notebook。  
读者假设：掌握高中数学，能读简单 Python 的变量、循环和函数；尚未系统学习线性代数、概率统计、机器学习和 PyTorch。完全不会 Python 的读者，还需要额外的编程准备。  
方法：模拟上述读者逐章审读，核对正文解释、代码片段和实验任务；检查全部 31 个 notebook 的单元结构，抽查第 1、3、14 章等完整脚本。**这是教学审读判断，尚未做真实新生试读；本轮没有重新运行训练或核验外部论文。**

> 以下第 1～6 节保留修订前的审读快照，旧行号对应审读当时；本轮落实情况与验证记录见第 7 节。真实新生试读仍待进行。

## 1. 总体判断

**目前更适合有一点机器学习经验的 Python 读者。大一新生可以理解很多开场问题，但独立读懂公式、改动代码、解释实验，还缺几段必要的过渡。**

最大的困难集中在五处：

1. 第 1 章介绍表征的直觉很好，但很快要求读者理解训练循环、logit、交叉熵和 Adam。
2. 第 3 章从距离计算跃迁到正交投影、协方差、特征值、SVD 和岭回归；第 11～12 章又进入 log-det 与近端优化。
3. notebook 可以查看已执行结果，但部分章节仍像完整实验程序，尚未充分拆成“预测结果 → 执行一小步 → 观察 → 修改 → 解释”。
4. 各方法分别讲清了自己的目标，读者仍容易问：面对新数据，第一步到底选哪一种？
5. 工程和前沿内容值得保留，但先修知识和首遍阅读范围还需要更明确。

已有内容中，应继续保留：同一任务下的对照、训练与测试的隔离、表征前后图、没有胜过基线的真实结果，以及对合成实验和完整论文复现的区分。降低阅读门槛，不需要把这些严谨性删掉。

## 2. 优先级与问题性质

| 标记 | 含义 | 建议处理方式 |
| --- | --- | --- |
| P1 | 影响入门主线：可能在前几章或第一次动手时卡住 | 优先补齐 |
| P2 | 能继续读，但容易形成歧义，或只能照跑、无法解释 | 随对应章节补充 |
| P3 | 进阶难点：内容本身较难，首遍不必掌握 | 标明选读与回读条件 |

以下将“缺少学习台阶”“容易混淆的概念”“操作说明不足”和“明确的文字错误”分开。P1/P2 是教学优先级，不是程序故障等级。

## 3. 贯穿全书的 12 项问题

### R01 · P1 · 第一章的实际先修要求高于入口说明

**新生会问：**“我懂同号分类，也懂坐标。为什么后面突然出现 loss、backward、Adam？它们怎样让点变得可分？”

证据：[第 1 章前置说明与预测链](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/what-is-a-representation.md:24)、[训练设置](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/what-is-a-representation.md:68)、[完整训练函数](/Users/lewislau/MyResearch/lewislau86.github.io/docs/public/representation-learning/code/what-is-a-representation.py:76)。入口要求二维坐标和张量基本形状，实际代码还用到 `nn.Module`、参数、非线性激活、二元交叉熵、反向传播和优化器。正文已经解释了 logit 与概率的区别，但没有走完一次具体数值的训练更新。

**最小补充：**在进入三组完整对照前，用一个样本说明“两个输入 → 两个特征 → 一个分数 → 一个损失 → 参数更新”。先用一个简单权重演示梯度的方向，再说明完整实验采用 Adam。补一张训练前向与反向的图，明确编码器和预测头都在哪里更新。

**验收：**读者能说出 `zero_grad / backward / step` 各自做什么，并指出哪几个数是数据、哪几个数是参数。

### R02 · P1 · 数学定义有了，但手算与图形过渡不足

**新生会问：**“这些符号每个都能查到，可为什么把它们乘在一起就能找到主方向？”

证据：[第 3 章投影与 SVD](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/low-dimensional-structure.md:55)、[第 10 章有效秩](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/noncontrastive-learning.md:93)、[第 11 章编码率](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/compression-and-coding.md:68)、[第 12 章 ISTA](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/unrolled-white-box-models.md:38)。第 3 章集中使用矩阵乘法、正交、协方差、迹、特征值、SVD 和正则化求解；第 10 章的熵有效秩先于第 11 章的信息量讨论出现。

**最小补充：**第 3 章先用几个二维点算均值、投影和重构，再解释矩阵写法；协方差与特征值先画方向和伸展程度。第 10 章补“方差均匀分在两个方向”和“只沿一个方向”的有效秩小例子。第 11～12 章把完整推导标成第二遍阅读，保留第一遍能读懂的直觉、操作和结果。

**验收：**不调用 SVD，读者也能对给定方向手算一个点的投影与残差；读不懂推导时，仍知道代码的输入、输出和目的。

### R03 · P1 · 首次运行路径没有覆盖新手常见的操作断点

**新生会问：**“命令在哪里输入？我打开的是哪个目录？下载了 ipynb 后怎么运行？为什么终端能 import，notebook 却不能？”

证据：[实验环境安装段](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/setup.md:63)。当前有虚拟环境、依赖安装与执行命令；本地 notebook 的说明是自行安装 Jupyter、选择已装依赖的内核，没有给出具体操作。Windows 激活只列一个写法，也没有区分所用 shell。Colab 的未验收与推送条件已经明确，不应写成已验证的省事入口。

**最小补充：**给新手指定一条完整的默认路线：解压位置 → 进入目录 → 创建环境 → 安装 → 启动 Jupyter → 选内核 → 从上到下运行第 1 章。列出成功时应看到的三行指标和图的位置。故障对照只需覆盖 `python` 找不到、依赖未安装到当前内核、文件路径错误、语言模型下载失败。

**验收：**从一份解压包开始，读者无需猜目录和内核即可完成第一章，并知道命令行不会自动弹出交互图。

### R04 · P2 · 可运行 notebook 与分步教学实验之间还有距离

**新生会问：**“我全部运行后得到图了，可我不知道该改哪一行，也不知道改完什么变化才合理。”

结构检查结果：31 个 notebook 中，各 notebook 最长代码单元的行数中位数为 54；第 24 章有 6 个代码单元、2 个 Markdown 单元，最长代码单元 81 行；第 30 章有 6 个代码单元、2 个 Markdown 单元，最长代码单元 65 行。**行数不证明教学差；它提示这些章节需要进一步检查代码块中的教学重点是否足够显眼。**已有中文注释、理解题和部分改参提示，不能笼统说成没有讲解或没有练习。

证据：[第 24 章源脚本](/Users/lewislau/MyResearch/lewislau86.github.io/docs/public/representation-learning/code/graph-representations.py)、[第 30 章源脚本](/Users/lewislau/MyResearch/lewislau86.github.io/docs/public/representation-learning/code/representation-systems.py)。

**最小补充：**每章只增加一组有引导的动手任务：先看一条样本及 shape，预测一次输出，运行最小模型，改一个明确参数，比较一个指标与一张图，最后解释结果。生成或绘图工具函数可标为“本次先运行，稍后阅读”。继续在唯一 `.py` 源码中补 `# %%` 与 Markdown 注释，再生成 notebook，不另维护第二份教学代码。

**验收：**读者能独立完成一个小修改，提前写下预期，并解释实际结果为何一致或不一致。

### R05 · P2 · 方法之间缺少一张可用于选择的总图

**新生会问：**“PCA、自编码、去噪、掩码、预测、对比都见过了。我拿到一份新数据，先试哪个？”

证据：[阅读指南的基础路线](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/reading-guide.md:41)、第 5～12 章的独立实验。目录和课程地图说明了主题关系，但还缺少一份把“可用数据与目标”变成首个实验的简明选择说明。

**最小补充：**第二部分结束时，用同一张表比较：需要哪些观测或配对、训练目标是什么、推理交付哪个向量、最常见的失效是什么、先用哪个简单基线。路线从“任务与可用信号”开始，而不是给出某种算法永远更好的排名。

**验收：**给定无标签图片、带时间戳的行情或少量问答配对，读者能说明准备采用哪一种目标，以及用什么对照检验。

### R06 · P2 · “为什么评估时又训练一个模型”需要一次完整演示

**新生会问：**“我刚训练完编码器，为什么丢掉原来的头，又训练岭回归？这样测到的是谁的能力？验证集为什么一直只记录？”

证据：[第 3 章岭读出](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/low-dimensional-structure.md:93)、[第 4 章冻结与微调](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/evaluating-representations.md:73)、[第 21 章真正按验证集选步数](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/temporal-generalization.md:37)。有关区别已经定义，缺的是把“训练表征、冻结、拟合探针、选参、最终测试”连起来的一遍操作。

**最小补充：**在第 4 章画出各阶段的数据和梯度流；用两种训练长度示范一次验证选择，最后仅打开选中配置的测试结果。明确岭分类读出用平方损失拟合分数，不是逻辑回归，也不直接输出校准概率。区分 `eval()`、关闭梯度和不把参数交给优化器。

**验收：**读者可以指出每一步看到了哪些标签、更新了哪些参数，以及最后测试在回答哪个问题。

### R07 · P2 · 指标、误差线与看似矛盾的结果需要更具体的读法

**新生会问：**“95.7% 不是很好吗，为什么这组还叫接近坍塌？两条误差线重叠就不能比较？Recall、MRR、nDCG 分别在奖励什么？”

证据：[第 10 章小尺度但高读出](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/noncontrastive-learning.md:113)、[第 15 章指标](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/sentence-embeddings.md:83)、[第 17 章排名指标](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/semantic-retrieval.md:58)、[第 19 章方向与误差](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/order-book-features.md:98)。书中已经说明尺度、信息、有效秩不同，误差线也明确为初始化范围；对新手还需要一遍具体计算。

**最小补充：**用三个查询的具体排名手算 Recall、MRR 与 nDCG；保留第 17 章已有的解析检查，再展示名次表和每条贡献。用一个两类召回不同的例子手算平衡准确率。用 `0.001` 与 `0.002` 标准化后仍可区分的例子，说明近零变化不等于所有样本完全相同。解释三种子范围只覆盖本次初始化变化，不能单靠误差线是否重叠判定统计显著性。

**验收：**读者能用原始计数复算一个报告分数，并用一句话说明该误差线没有测量什么。

### R08 · P2 · 图已经很多，仍需教读者从图走到可检验判断

**新生会问：**“处理后点看起来聚在一起，是不是效果就好了？每张热图颜色一样，数值就一样吗？前后 PCA 轴不同，还能看什么？”

证据：[第 13 章前后热图](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/token-embeddings.md:110)、[第 20 章窗口与状态图](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/sequence-representations.md:114)、[第 22 章图示解释](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/visual-representations.md:65)。现有图注已经说明不同坐标、独立色阶和 PCA 的限制；问题是需要把这些限制转成可执行的读图动作。部分图表的轴和条件名使用英文，增加了第一次阅读的负担。

**最小补充：**在代表章节示范一次读图：确认样本相同 → 认清轴和色阶 → 描述实际看见的变化 → 找到对应高维指标 → 写出图本身不能支持的判断。给 `raw / engineered / frozen / full / shift_test` 等实验名提供就近中文对照。对多面板图标 A/B/C，并在正文按面板提问。只在需要比较数值时统一色阶，保留跨空间不可直接比较的说明。

**验收：**读者能从一张前后图提出具体假设，并指出应查看哪个指标来核验；不能只回答“处理后更清晰”。

### R09 · P2 · 合成机制到真实数据之间，还缺一个可照着替换的接口

**新生会问：**“合成器知道哪些是信号、哪些是噪声。换成我的 CSV，标签、干净目标、正负样本从哪里来？”

证据：[第 6 章干净目标](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/denoising-representations.md:38)、[第 8 章已知教师坐标](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/predictive-learning.md:60)、[第 18 章真实数据接入建议](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/market-data-and-targets.md:108)。这些边界已说明，没有把模拟真值当成真实业务中现成可用的输入；还缺最小的替换示例。

**最小补充：**选一条主线给出十几行示例文件、读取后的字段与 shape、一个窗口与一个标签的手工核对，以及替换合成器的准确函数入口。L1/L2 路线优先补一份小快照 CSV 适配示例。无需为了入门增加完整行情接入或策略系统。

**验收：**读者能够把一小份符合字段契约的数据送进现有窗口流程，并核对决策时刻与目标时刻。

### R10 · P2 · “大模型语义”和“多模态”的概念范围需要更早对齐

**新生会问：**“我想学大模型语义，为什么实际跑的是两层 BERT？把数字名称变成 ID，和自然语言理解有什么联系？”

证据：[第 14 章因果解码器的区别](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/contextual-representations.md:97)、[第 26 章名称原型范围](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/multimodal-representations.md:46)。正文已明确实际实验范围，**不存在把两层 BERT 写成已复现大参数生成模型、或把名称原型写成 CLIP 的问题**。教学疑点在于读者要到后文才能把这些替代关系串起来。

**最小补充：**第三部分开头画“文本 → 分词 → 输入嵌入 → 上下文状态 → 池化 → 句向量”的总图，并列出双向编码器与因果解码器的可见范围；标清本实验和后续扩展。第 26 章补一张从十类原型到真正文本编码器的差异表。生成式模型接口可以设置选做，先说明可迁移的是接口思路，哪些结论需要重新验证。

**验收：**读者能解释输入词向量、隐藏状态、词表 logits、句向量的不同用途；能说清名称原型不能处理哪些新文本。

### R11 · P2/P3 · 工程与前沿的入口要求偏简略

**新生会问：**“种子和随机状态为什么不同？SHA-256 是模型参数吗？CKA、特征函数、雅可比、可辨识性都要先学会吗？”

证据：[第 28 章实验清单与恢复](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/reproducible-experiments.md:45)、[第 29 章梯度累积](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/performance-and-cost.md:44)、[第 31 章前置说明](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/frontier-research.md:24)。第 31 章声明的前置只有编码器与损失基本概念，但正式诊断用到协方差谱、白化、岭回归、正交变换、CKA 和置换基线；因果导读还涉及雅可比与可辨识等价范围。元数据列出了更多前置，正文没有充分区分“能读导读”和“能读懂诊断”的要求。

**最小补充：**第 28 章用“随机数序列已取到第几个”的小例子解释 RNG 状态；把文件摘要称为内容指纹，并展示两份内容不同时摘要变化。第 29 章用逻辑批次 4、分成 2+2 的数值演示梯度累积。第 30 章先画一次查询和一次升级，再介绍文件与指针。第 31 章明确三层阅读：先看六个问题与案例；补齐前置后运行三个诊断；理论假设和论文证明作为研究选读。

**验收：**首遍读者知道哪些内容必须掌握、哪些可以跳过，以及遇到术语时具体回读哪章。

### R12 · P2 · 第 21 章下一章标题存在明确错误

证据：[第 21 章 frontmatter](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/temporal-generalization.md:8)：`next.text` 为“第 31 章 · 前沿研究”，`next.link` 实际指向第 22 章 `visual-representations`。正文末尾的继续阅读正确指向第 22 章。

**影响：**新生可能以为第四部分之后直接跳过了第五、六部分。这是明确的导航文字错误，不是知识难度。

**最小修正：**把下一章显示标题改为第 22 章视觉表征。本轮对照课程清单检查了相邻章节的前后导航标题编号与目标；发现这一处不一致。**本次只登记，未修改正文或导航。**

## 4. 逐章疑问与最小补充

以下覆盖全部 31 章。每一行是建议处理的主要教学断点，不代表该章全部内容有问题；与前面的 R 项存在交叉，不累计为独立缺陷数量。

### 第一部分 · 理解表征

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [1 · 从原始数据到可用表征 §2～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/what-is-a-representation.md:47) | “线性头为什么输出一个数？loss 怎样改变编码器？85 个参数怎么算出来？” | **P1**：一条样本的数值追踪，加训练步骤和参数数量的展开计算；保留现有同号分类开场。 |
| [2 · 向量空间、距离与相似度 §2](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/geometry-and-similarity.md:57) | “转置为什么让矩阵能相乘？`dim=1` 是沿哪边？增加第二个查询后怎么读分数表？” | **P2**：已有手算向量和 shape 表可用，补一个两个查询、三个候选的逐格矩阵乘法与轴示意。 |
| [3 · 低维结构与 PCA §2～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/low-dimensional-structure.md:55) | “正交、协方差、特征值、SVD 和岭回归之间是什么关系？” | **P1**：先走二维投影的手算与重构；把特征分解证明和岭解推导放入进阶层，给设计矩阵每一列命名。 |
| [4 · 怎样判断表征是否有用 §3～5](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/evaluating-representations.md:73) | “冻结后为什么还能训练探针？验证、普通测试、压力测试分别何时看？” | **P1**：一张阶段与标签可见性图，加一次验证选参；用单个样本说明模拟器用标签造数据和训练读取未来答案的区别。 |

### 第二部分 · 学习表征的核心方法

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [5 · 自编码器与重构表征 §3～6](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/autoencoders.md:63) | “输入拿来预测自己有什么用？重构更好、分类却更差，我到底学到了什么？” | **P2**：把一条输入经过瓶颈与重构逐步画出，明确训练输出与最终交付向量。保留未胜过 PCA 的结果，增加任务选择题或一个非线性结构选做实验。 |
| [6 · 去噪表征 §1～2](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/denoising-representations.md:38) | “没有干净数据怎么办？为什么最优结果是条件平均？什么叫信号方向的噪声？” | **P2**：先用两种可能真值的平均解释模糊，再画信号平面内外的扰动；列清模拟真值、重复测量和人为加噪各自能提供什么目标。 |
| [7 · 掩码建模 §1～3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/masked-modeling.md:38) | “遮住的值如何变成输入？mask 的 1 是遮住还是保留？部署时为什么不遮挡了？” | **P2**：四个数演示输入、掩码、目标、计分位置；组合概率放选读，并提示不同 API 的掩码约定需要单独核对。 |
| [8 · 预测式学习 §1～2、§5](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/predictive-learning.md:38) | “教师是谁训练出来的？`.detach()` 为何不等于 `eval()`？为什么预测一致还会坍塌？” | **P2**：标出本例固定教师的已知坐标来自模拟器，补教师/学生/预测器的梯度箭头；再对比固定教师、EMA 教师和直接观测目标。 |
| [9 · 对比学习 §1、§3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/contrastive-learning.md:38) | “一个 batch 两份视图怎么变成正负例？分母为什么还包括正例？温度到底改了什么？” | **P1**：用 B=2 的四个向量画 4×4 相似度、遮掉自身、圈出正例，手算一行损失；连接投影头和交付编码器的区别。 |
| [10 · 非对比学习与表征坍塌 §2～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/noncontrastive-learning.md:46) | “方差、协方差、有效秩都在测什么？尺度很小为什么准确率仍高？” | **P2**：用常数点、重复坐标、二维散点三图逐项对应；给近零表征经标准化仍可读取的数值例子，先解释谱再算有效秩。 |
| [11 · 压缩、信息与编码率 §1～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/compression-and-coding.md:38) | “熵、bits、nats、log-det 为什么同时出现？这个数和压缩文件多大有什么关系？” | **P3**：已有区别表和 log(5/3) 手算应保留；再用频数计算 1 bit，用对角矩阵补全 log-det 计算，明确首遍只需掌握压缩与任务取舍。 |
| [12 · 展开优化与白盒 Transformer §1～5](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/unrolled-white-box-models.md:38) | “近端、L1、谱范数、软阈值如何组成一层？这和 Transformer 到底哪里相同？” | **P3**：先演示一个数经过软阈值及一次更新，再讲五层展开；分别标出精确推导、可学习松弛与结构类比，首遍跳过矩阵微分。 |

### 第三部分 · 语言与大模型语义表征

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [13 · 词元与嵌入空间 §1～2](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/token-embeddings.md:38) | “ID 大小有意义吗？一行向量是谁学出来的？中文例子为何变成未知词？” | **P2**：用一句实际分词展示 token、ID、嵌入行、shape；分清模型下载/查表和本章没有重新训练嵌入。 |
| [14 · 大模型内部的上下文表征 §1～2、§6](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/contextual-representations.md:38) | “CLS、SEP、LayerNorm、hidden_states 是哪几个东西？注意力 mask 为何还不够？” | **P2**：画两个不同长度句子的补齐格子，展示一次内容均值；用双向与因果注意力图说明 BERT 实验和生成式模型的迁移边界。 |
| [15 · 句向量与语义对比学习 §1～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/sentence-embeddings.md:38) | “共享编码器是一个模型还是两份？正例为什么是矩阵对角线？为何只训练投影？” | **P2**：用两个意图展示共享参数的两条调用路径和双向损失；画一条问题的检索排名并计算 Recall 与 MRR。 |
| [16 · 领域语义与表征适配 §1、§3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/domain-adaptation.md:38) | “模型没有删旧权重为什么会忘？回放是不是重新训练整个 BERT？LoRA 和领域训练是什么关系？” | **P2**：画同一起点分成纯领域和回放两支，标出实际只更新投影；将‘训练目的’与‘更新参数的方法’作为不同轴，避免误读路线表为互斥分类。 |
| [17 · 用检索验证语义表征 §2～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/semantic-retrieval.md:46) | “chunk、父文档、召回、重排在一次搜索里先后怎么发生？指标的分母是谁？” | **P2**：一条查询贯穿切块、聚合、前五候选和重排；已有名次 1/2/6 的解析检查补成手工表格，并解释多相关时为何公式改变。 |

### 第四部分 · 时间序列与 L1／L2

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [18 · 从 L1／L2 数据到预测任务 §1～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/market-data-and-targets.md:37) | “买一卖一、档位、数量、tick 和 bps 是什么？四个事件为什么不是四毫秒？” | **P1（无交易背景）**：先画三档盘口，用具体报价算中间价和一笔 bps 收益；把已有时间线配上几行实际记录，再接字段表和完整支持区间。 |
| [19 · 盘口、订单流与人工表征 §2～3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/order-book-features.md:43) | “不平衡的正负代表什么？microprice 为什么那样加权？OFI 的四项符号怎么记？” | **P2**：同一份三档数字逐项算 12 维特征，按买卖两侧拆解一对前后快照的 OFI；强调本章训练尚未加入 OFI，正文已有这个边界。 |
| [20 · 序列编码与自监督预训练 §1～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/sequence-representations.md:37) | “GRU 状态怎样记住历史？为什么没有收益标签也能训练？五个分支到底在比较什么？” | **P2**：先用三步递推图解释状态而不推全部门公式；分开画预训练头和收益头，给五分支标颜色与可训练参数，补齐实际前置到第 8 章。 |
| [21 · 跨日期、跨资产与市场状态 §1～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/temporal-generalization.md:37) | “前一折测试怎么变成后一折验证？特征分布差不多为什么预测关系还能反转？” | **P2**：三条按时间推进的彩色折线，加同一输入对应不同未来关系的小例子；另修正下一章导航的错误标题（R12）。 |

### 第五部分 · 其他数据类型的表征

本部分原本定位就是每种类型一章概览，建议保留这个体量。补充最小例子，不要求每章扩成一门完整课程。

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [22 · 视觉表征 §1、§4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/visual-representations.md:33) | “通道、卷积、池化、patch 各指哪里？为什么 8×8 会变成 12×4×4？” | **P2**：用一个小卷积核演示局部加权和，再画 shape 变化；图中通道均值已有解释，补两个单独通道帮助理解为何平均图不是语义解释。 |
| [23 · 表格表征 §1、§4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/tabular-representations.md:33) | “缺失值填了为什么还要标记？one-hot 加线性层为何等于查表？未知桶里学到了什么？” | **P2**：一行带缺失与类别的表格依次变成 5/9/12 维，用一个类别的 one-hot 乘矩阵核对查表；保留未知类别未受训练的说明。 |
| [24 · 图表征 §1～2](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/graph-representations.md:33) | “邻接矩阵、度矩阵和 -1/2 次方是什么？测试节点参与传播为什么又不算违规？” | **P2**：用三节点图写出 A、度、自环和一次聚合，边与标签分别着色；先讲任务允许看到什么，再命名传导与归纳。 |
| [25 · 音频表征 §1、§4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/audio-representations.md:33) | “傅里叶、复数指数、相位是什么？128 点窗口怎样得到 65 个频点和 29 帧？” | **P2**：先看纯音和扫频的直观时频图，将复数公式标为进阶；补采样率/窗长/频率间隔与帧数的逐步换算，提供可听样例作为可选增强。 |
| [26 · 多模态表征 §1～3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/multimodal-representations.md:33) | “这里的文字只是类别 ID，那和普通分类有什么区别？为什么两个检索方向满分程度不同？” | **P2**：先说明原型分类与共享空间匹配的联系，再对照真实文本编码器；画出 497 图→10 名称与 10 名称→497 图的不同查询分母。 |
| [27 · 状态与动态表征 §1～2](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/state-and-dynamics.md:33) | “观测和状态有什么区别？v 为什么不是物理速度？压成三维后每维各代表什么？” | **P2**：画同一位置、不同隐藏状态的两段未来轨迹，标明本例旋转系统的坐标定义；连到第 8、20 章，解释学到坐标可以混合而预测仍有用。 |

### 第六部分 · 实验与工程实践

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [28 · 可复现的表征学习实验 §2～3](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/reproducible-experiments.md:45) | “同一种子为什么还不够？优化器还保存了什么？恢复 RNG 为什么有顺序？” | **P2**：随机数序列与读取位置的小例子，加连续训练/中断/恢复时间线；用小配置展示内容指纹，明确摘要不能还原数据。 |
| [29 · 训练性能、显存与计算成本 §2、§4～6](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/performance-and-cost.md:44) | “microbatch 与 batch 区别是什么？为什么每块都除以总批次？更快为什么不代表更便宜？” | **P2**：四样本的梯度累积手算；用假定且明确标注的单价算一次费用，单列吞吐、请求延迟和时间范围。GPU/AMP 保持选读，不把 CPU 账本称为显存实测。 |
| [30 · 从编码器到持续更新的表征系统 §1、§3～4](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/representation-systems.md:33) | “相同维度为什么不兼容？索引、契约、CURRENT 指针和回滚各是什么？” | **P2**：先用二维箭头演示两边取反保持相似度、只取反一边改变相似度；画一次请求与一次版本升级，随后展示最小落盘目录。 |

### 第七部分 · 前沿与开放问题

| 章节与定位 | 新生最可能提出的疑问 | 优先级与建议 |
| --- | --- | --- |
| [31 · 前沿研究 §3、§5～7、§9](/Users/lewislau/MyResearch/lewislau86.github.io/docs/representation-learning/frontier-research.md:80) | “读懂六个研究问题，是否必须先掌握特征函数、CKA、transcoder、雅可比和可辨识性？三个实验分别对应哪篇论文？” | **P3，前置说明 P2**：显式拆分导读、诊断、理论三条路线；用俗语解释新术语并指向前置。保留当前‘机制诊断不等于论文复现’的说明，再列一张六方向与三诊断的对应表：有的是证据原则关联，并非实现关联。 |

## 5. 不增加正文章数的改进顺序

建议先处理以下五组工作。它们主要是增加过渡、重排解释和完善练习，不需要扩写成更厚的书。

1. **入口与第一章。** 补先修自测和首个 notebook 操作；用一个具体样本打通输入、表征、头、损失和更新。先让新生完成第一次理解与运行。
2. **第 2～4 章。** 补矩阵乘法、PCA 手算与冻结评估流程。把线性代数证明放进可跳读区域，给验证集一次真正的选择示范。
3. **第二部分与分步实验。** 优先拆解第 9 章四向量对比损失；补方法选择表；选三种代表 notebook（基础、语言、行情）做完整的“预测—运行—修改—解释”练习模板，再逐章应用。
4. **专业分支的第一座桥。** 语言分支补向量层次总图；行情分支补盘口示意、单位手算和 CSV 接口；第五部分各补一个最小直观例子。
5. **工程与前沿的分层阅读。** 增加小例子与先修链接，标明第一遍必须理解的结论；同时修正第 21 章导航文字。

### 建议提供的一页先修自测

题目应同时给答案与具体补读入口，答不上不等于不能学：

- Python：能否读懂函数、索引、循环、简单类和导入？
- 张量：`[B,T,D]` 三个轴表示什么？`mean(dim=1)` 减掉哪一个轴？
- 数学：能否算一个二维内积、均值、平方误差和矩阵乘法？
- 训练：参数、样本、标签、损失、梯度分别是什么？
- 评估：训练集、验证集和测试集分别在何时使用？

前三章采用“缺什么补什么”的方式。协方差、特征值、条件期望、熵等知识可在首次真正需要时补，不必先要求读者学完完整数学课程。

### 建议的首遍范围

先跑通环境与第 1 章；第 2 章完成手算；第 3 章先理解投影、取舍和实验，推导回读；第 4 章掌握评估流程。再读第 5～10 章的目标与实验，根据兴趣进入语言、行情或其他模态。第 11～12 章作为第二遍的理论深化；第 31 章第一遍只需看六个问题、实例与结论，诊断实验在补齐对应前置后运行。

这不是要求删除第 11～12 章或前沿内容，而是避免读者把“暂时跳过推导”误认为“已经无法继续学”。

## 6. 后续验收：观察读者能否解释和修改

真实新生试读时，可用以下任务验证改进，不只问“看懂了吗”：

1. 从解压包完成第一个 notebook，找到正确内核、输出和图。
2. 手算一条样本从原始坐标到人工表征，再指出哪些信息丢失。
3. 给一个二维点投影到指定方向，解释重构误差小为何不保证标签保留。
4. 在 B=2 的对比矩阵上圈出正例、负例和禁止比较的自身项。
5. 画出冻结读出与微调的参数更新范围，正确说明测试何时使用。
6. 对一张表征前后图描述一个可观察变化，给出核验它的指标。
7. 面对一份小快照表，核对输入窗口、未来标签、bps 和接收时刻。
8. 修改一个明确实验条件，先预测结果，再解释实际结果；不要求每次修改都提高指标。

记录真实读者停在哪里、去查了什么、能否独立完成小修改后，再决定是否还要加内容。上述清单是本次审读建议；尚未实施这些改写或开展真实试读。


## 7. 修订落实与验证（2026-12-10）

本轮维持七部分、31 章。按照审读结果在现有章节、阅读指南和实验环境中增加学习台阶；原始对照的指标、诚实的负面结果和适用范围继续保留。

| 审读项 | 已落实的修订 | 主要入口 |
| --- | --- | --- |
| R01 | 单样本 logit、BCE、梯度与一次更新；参数 85 个逐层计算；训练链图与 `nn.Module`、优化器动作解释 | 第 1 章 `what-is-a-representation.md` |
| R02 | 三点投影、重构、协方差与主方向手算；有效秩 1／2 对照；量化、熵、log-det、软阈值例子；推导明确为回读层 | 第 3、10～12 章 |
| R03 | 解压目录、macOS／PowerShell／cmd 区分、环境诊断、命名内核、重启运行全部、预期输出、常见错误表 | `setup.md#first-notebook`、实验包 README |
| R04 | 31 个独立脚本均增加入门函数、指定参数修改与解释问题；长工具格按顶层函数边界拆开并增加引导；notebook 与预览继续由唯一脚本生成 | 全部 `code/*.py` 与对应 notebook |
| R05 | 按可用信号、训练目标、交付向量、首个基线与失效方式比较七类方法 | 第 10 章方法选择表 |
| R06 | 四阶段评价图；固定小表征上比较两个训练长度，用验证损失锁定配置后再读测试；解释冻结、`eval()` 与岭分类分数 | 第 3～4 章 |
| R07 | 具体排名逐条计算 Recall／MRR／nDCG；两类计数手算平衡准确率；小尺度标准化与初始化范围读法 | 第 4、10、15、17 章与读图指南 |
| R08 | 样本、轴、色阶、假设与指标的读图顺序；常用英文实验名对照；视觉 A～F 面板，两个单独通道共用色阶 | `reading-guide.md#reading-plots`、第 22 章 |
| R09 | 16 行教学 CSV 实际读写、17 列 schema、`read_book_csv` 接口、一个窗口和收益手算、五种坏文件拒绝；真实数据迁移边界分别说明 | 第 18 章、`market-data-and-targets.py --export-csv / --csv` |
| R10 | 分词到句向量的总图；双向／因果可见性及池化掩码图；十类原型与真正文本编码器差异表 | 第 13～14、26 章 |
| R11 | RNG 序列位置与内容指纹；四样本梯度累积；查询与升级链图；前沿导读／诊断／理论三层前置与六方向对应表 | 第 28～31 章 |
| R12 | 第 21 章 `next.text` 改为第 22 章视觉表征，与目标地址一致 | `temporal-generalization.md` frontmatter |

逐章补充覆盖：第 1 章参数更新；第 2 章两查询分数表；第 3 章三点投影；第 4 章验证选择；第 5 章均值瓶颈；第 6 章条件均值；第 7 章只计遮挡误差；第 8 章停止教师梯度；第 9 章四向量对比；第 10 章尺度与秩；第 11 章熵与量化；第 12 章软阈值；第 13 章查表；第 14 章有效池化；第 15 章排名；第 16 章任务混合；第 17 章截断指标；第 18 章盘口、bps 与 CSV；第 19 章 12 维特征和 OFI；第 20 章三步递推；第 21 章关系反转；第 22 章单格卷积与通道；第 23 章查表等价和输入维数；第 24 章三节点聚合；第 25 章 STFT 维数；第 26 章双向配对；第 27 章同位置不同未来；第 28 章随机状态；第 29 章分块梯度；第 30 章向量兼容；第 31 章正交变换。

### 验证记录

- 31 份 notebook 已重新执行；全部非空代码格有执行编号，无执行错误或 stderr 输出；源码摘要与唯一脚本一致。配套预览、stdout、JSON 与下载包已同步。
- 运行 `python scripts/build-representation-learning-code.py --check`，31 章全部通过；核对脚本重跑数据、保存输出、notebook 来源、静态预览和整包一致性。本机批量执行曾出现 Jupyter 内核通信错误，随后按章使用独立进程重建；错误输出的检查保持开启。
- 对 31 个入门函数分别运行默认值与修改值，共 62 组；检查结果可序列化且有限、全局 RNG 状态不变，并核对零学习率、PCA 误差、掩码不变性、对比温度、排名指标、负收益与梯度累积等手算。
- 与修订前保存的 31 章 JSON 对照，原有训练指标、数据和协议字段一致；新增入门记录、视觉通道及状态轨迹独立核对。实际 CPU 耗时按本次测量刷新，不要求时间数字重复。
- 从最终 ZIP 解压到全新目录，运行第 1 章；导出和读回 16 行 CSV，再修改未来报价，确认收益由正变负。源码与网站唯一脚本逐字节一致。
- 实验图生成与 `--check`、7 张新概念图的 `--check`、课程同步 `--check` 均通过。
- `npm run docs:build` 通过，无死链；构建器仍提示已有的大 chunk 体积提醒，未影响生成。
- 浏览器检查 31 章与阅读指南、实验环境共 33 个页面，另检查首页、3 个 notebook 预览、11 个手机宽度页面和 5 个深色模式页面；无页面脚本错误、公式错误、坏图或整页横向溢出。31 个 notebook 与 ZIP 的下载均返回 HTTP 200，并核对 notebook 的执行状态。
- 本次代码与实验验证环境为 macOS arm64、Python 3.13.5、PyTorch 2.11.0、CPU 单线程，精确包版本保存在实验包 `outputs/environment.json`。

### 仍需真实读者验收

以上是针对审读发现的内容与操作修订，不宣称已经证明学习效果。可邀请目标读者完成第 6 节的八项任务，记录实际停顿点，再决定下一轮改动。Windows／Linux／GPU 与远程 Colab 仍未在本轮验收；真实 L1／L2 训练、交易盈亏和完整论文模型复现不属于这些入门修订的证据。
