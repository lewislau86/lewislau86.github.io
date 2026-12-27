---
title: "TinyZero：从零训练一个会下五子棋的 AI"
description: "从第九手该下在哪里开始，亲手实现棋盘、蒙特卡洛树搜索、策略价值网络和自我对弈训练。"
pageClass: tinyzero-course
---

# TinyZero：从零训练一个会下五子棋的 AI

[知识库首页](../index.md) · [全书目录](#全书目录) · [第 0 章 · 环境准备](./setup.md) · [先下一手](./play.md) · [打开 Notebook](./notebooks/setup.md)

白棋刚下完第八手。你执黑，桌上有 73 个空位，只有一个能让你撑过下一轮。先去[五子棋实验室](./play.md)落一子。输了就悔棋，再试一次。

<details><summary>我下完了，为什么只有一个落点？</summary>

从左往右读第五行。A5 有一颗黑子，B5 到 E5 是四颗白子。白棋只能向右延伸，下一手落在 F5 就赢。黑棋眼下没有能直接连五的点，只能先抢 F5。

</details>

你大概只看了几秒钟。要让电脑也找到这一步，可以把“先赢，赢不了就挡”写进程序。可要是双方都还差两手，程序该看哪里？

我们会带着这盘棋走完全书。先让程序把几种走法试到终局，再让神经网络学着判断哪些落点值得多试。等它和自己下过六局，再拿掉搜索，看它还会不会选中第九手。

[![当前网络用搜索下棋，终局后从样本池抽取数据更新权重，下一轮使用新网络。](/tinyzero/figures/learning-loop.svg)](/tinyzero/figures/learning-loop.svg)

沿着箭头读一圈。棋手下棋时一直用同一份权重，直到训练那一步才改写参数。左下角的比赛只负责检验，这条分支让我们知道新版值不值得留下。

<TinyZeroMap />

## 全书目录

全书 10 部分，共 35 章（第 0–34 章）。点章节名进入正文，点配图可以放大查看。每章都有独立脚本、带输出的 Notebook 和改动练习。想直接训练棋手，可以先试[个人训练场](./play.md#studio)。

**实战篇 · 第 0–12 章** 从第九手的 F5 防守题出发，训练一个能和自己下棋的 AI。第 0–4 章可以在浏览器运行，第 5–12 章用 PyTorch 在本地或 Colab 运行。

**[进阶篇 · 第 13–34 章](#roadmap)** 可以先跳读[第 27 章 · 先向人类棋手学习](./human-games.md)，把 227 盘真人棋谱分成训练集和测试集。按顺序读可以从第 8 章的一盘败局出发，研究搜索、奖励和训练数据怎样改变棋力。第 13–34 章的 Notebook 用 PyTorch 在本地或 Colab 运行。最后搭建个人训练场，把棋局里的学习信号与大模型后训练对照起来。

### 第一部分 · 棋盘与对手 {#board}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 0 章 · 环境准备](./setup.md) | 跑通 Notebook 和终端，在第九手改一个坐标 | 网页和本地的第五行一致，能保存并回放棋谱 |
| [第 1 章 · 轮到你了](./board.md) | 写出落子、换手、判胜和悔棋 | 四个方向都能判胜，重复落子会被拒绝 |
| [第 2 章 · 为什么它不堵四](./players.md) | 写随机玩家和规则玩家 | 第一题会挡，第二题双方都能赢时会先赢 |

### 第二部分 · 模拟与搜索 {#search}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 3 章 · 把一盘棋下到最后](./rollout.md) | 从不同的第九手出发，模拟到终局 | 回放一局，分别从黑白两方核对得分 |
| [第 4 章 · 把时间花在哪一手](./mcts.md) | 搭一棵蒙特卡洛搜索树（MCTS） | 手算一条分支，核对每个节点的访问次数和得分正负 |

### 第三部分 · 策略与价值 {#network}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 5 章 · 让网络看懂局面](./encoding.md) | 用 PyTorch 把棋子分成己方和对方两层，屏蔽非法落点 | 换手后两层交换，已占位置的概率为零 |
| [第 6 章 · 同时猜落点和胜负](./two-heads.md) | 写策略头和价值头，拟合一小批固定样本 | 对照样本标签检查两路预测，确认参数得到更新 |
| [第 7 章 · 让搜索用上网络](./puct.md) | 用网络预测引导搜索（PUCT） | 对照同一局面的初始概率、访问次数和最终落点 |

### 第四部分 · 自我对弈 {#training}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 8 章 · 自己给自己出题](./self-play.md) | 把一盘自我对弈拆成逐手的训练样本 | 取相邻两手，核对行动方、搜索分布和胜负标签 |
| [第 9 章 · 第一次完整训练](./training.md) | 收集棋谱、抽样训练、保存模型，再开一局 | 重新加载检查点，核对下一局用到的权重 |

### 第五部分 · 评测与对局 {#evaluation}

| 章 | 动手做 | 怎么知道做对了 |
| --- | --- | --- |
| [第 10 章 · 它到底学会了什么](./diagnosis.md) | 关掉搜索，再逐步增加搜索次数 | 比较同一局面的落点和耗时，找出一盘败局的转折点 |
| [第 11 章 · 新版本真的更强吗](./arena.md) | 让不同版本交换先后手，和固定对手比赛 | 在留出的开局上统计胜和负，报告多个训练种子的平均与范围 |
| [第 12 章 · 把自己的 AI 放进浏览器](./export.md) | 在网页棋盘上装入自己训练的模型 | 核对 Python 与网页的合法动作和预测，再亲自下一局 |

## 进阶篇 · 输了这一盘，下次会怎么走？ {#roadmap}

打开[第 8 章的棋谱](./notebooks/self-play.md)，停在第 40 手。黑棋沿斜线已经有 E3、F4、G5 和 I7。白棋也只差一手就能赢。轮到黑棋，你会先堵 F5，还是找自己的胜点？

<details><summary>查看第 41 手的两种结局</summary>

**实战走了 B7。** 白棋接着走 F5，黑棋输了。把第 41 手改成 H6，黑棋立刻连成 E3、F4、G5、H6、I7，白棋没有机会再下。

更奇怪的地方在训练数据里。这次搜索给了 B7 一次访问，给 H6 零次。于是策略头拿到的目标是 B7 占 1/12、H6 占 0。价值头收到的黑方标签是 −1。输棋这件事，并没有直接告诉策略头应该改走 H6。

这里复盘的是初始化种子 7、对局种子 2026、每手 12 次搜索的第一局。可以先看[两列标签怎样生成](./self-play.md#targets)，再看[预测减目标怎样决定梯度](./two-heads.md#gradient)。

</details>

进阶篇分为五部分，共 22 章。可以从[第 13 章的反事实复盘](./credit-assignment.md)开始，也可以先用[第 28 章的四条曲线](./beyond-imitation.md#curves)看训练是否带来进步。网页的个人模型由你主动开始训练，每盘完成后保存在本机。

| 想先研究什么 | 从哪里开始 |
| --- | --- |
| 明明能赢，为什么越练越悲观？ | [第 13–18 章 · 回报、价值与奖励设计](#feedback) |
| 搜索找到的好棋，网络能学会吗？ | [第 19–22 章 · 搜索、蒸馏与计算成本](#search-budget) |
| 如何教它认出没见过的棋形？ | [第 23–26 章 · 在线学习、课程与泛化](#continual) |
| 换个对手，优势还在吗？ | [第 27–31 章 · 示范、评测、对抗与联赛](#league) |
| 怎样保存进步，又怎样把经验用到语言模型上？ | [第 32–34 章 · 个人训练场与大模型后训练](#lab) |

### 第六部分 · 一盘败棋教会了模型什么 {#feedback}

第 41 手有 41 个合法点。逐个试走就会发现，H6 立即获胜，F5 能挡住白棋，其余 39 个点都给白棋留下了下一手获胜的机会。现在把这张棋盘交给一个经常错过 H6 的棋手。问它“这局能赢吗”，究竟是在问棋局，还是在问棋手？

| 章节 | 动手实验 | 要回答的问题 |
| --- | --- | --- |
| [第 13 章 · 输棋该怪哪一步](./credit-assignment.md) | 从第 40 手分叉，分别走 B7、F5、H6，做反事实复盘 | 哪些后果能由裁判直接证明，哪些还要估计？ |
| [第 14 章 · 明明能赢，为什么越练越悲观](./policy-value.md) | 比较最优走法、当前棋手的平均回报和网络估值 | 预测自己会输，和盘面已经必败，相差多远？ |
| [第 15 章 · 没有标准答案，梯度从哪来](./policy-gradient.md) | 关闭搜索，按策略抽一手，手算一次 REINFORCE 更新 | 同一动作拿到正负回报，更新方向怎样变化？ |
| [第 16 章 · 和棋也值得鼓励吗](./advantage.md) | 比较实际回报和价值预测，把差值作为优势估计 | 加入基线后，哪些动作会得到鼓励？ |
| [第 17 章 · 为什么搜索还在教它走 B7](./learning-signals.md) | 用示范、采样回报和搜索分布分别计算梯度 | 三种信号何时会把同一落点推向相反方向？ |
| [第 18 章 · 给四连加分会怎样](./reward-shaping.md) | 对照终局奖励、棋形加分和基于势函数的奖励塑形 | 它会为了多得几分，放弃立即取胜的机会吗？ |

### 第七部分 · 把搜索找到的好棋教给网络 {#search-budget}

沿用第 8 章第一局的初始网络和第 41 手的搜索随机数。第 34 次模拟首次试到 H6，第 35 次它就以两票独占第一。此时按票数落子会选 H6，按访问比例抽签却只有 2/35 的机会选中它。这个差别决定了下一盘怎么下，也决定了学生能从这份分布学到多少。

| 章节 | 动手实验 | 要回答的问题 |
| --- | --- | --- |
| [第 19 章 · 多想几步能发现 H6 吗](./exploration.md) | 冻结参数，逐档增加搜索预算，再单独改变探索方式 | 首次发现、访问最多和真正落子分别发生在何时？ |
| [第 20 章 · 和自己下棋，谁在教谁](./policy-iteration.md) | 保存每代模型，用新网络重新分析旧棋谱 | 同一局面的搜索目标会变吗？新一代还会走到这里吗？ |
| [第 21 章 · 关掉搜索，还能下对吗](./search-distillation.md) | 让学生拟合高预算搜索的落点分布，再逐步撤掉搜索 | 学生记住了原题，还是学会了新棋形？ |
| [第 22 章 · 时间花在训练还是落子上](./compute-budget.md) | 交叉测试大小网络和高低搜索预算，记录耗时与得分 | 下一盘和下一千盘，哪种方案更划算？ |

### 第八部分 · 让棋手从下一盘继续学 {#continual}

| 章节 | 动手实验 | 要回答的问题 |
| --- | --- | --- |
| [第 23 章 · 跟你下一盘，学到哪一手](./online-learning.md) | 读入人机棋谱，分别尝试模仿对手和重新搜索 | 保存棋谱、复盘纠错和更新权重各发生在什么时候？ |
| [第 24 章 · 让 AI 给自己出题](./curriculum.md) | 从一步获胜练到多步攻防，对照随机抽题、由易到难和按弱项出题 | 同样多的练习，哪套课程更有用？ |
| [第 25 章 · 换个方向还认得吗](./continual-learning.md) | 同步旋转棋盘和答案，再轮流练攻防，加入旧样本回放 | 怎样分开测量迁移和遗忘？ |
| [第 26 章 · 哪种网络更懂棋形](./inductive-bias.md) | 用同一批棋题比较全连接网络、卷积网络、ResNet 和 Transformer | 平移棋形或添上无关棋子，谁还能找到胜点？ |

### 第九部分 · 给自己的 AI 找对手 {#league}

先让 AI 坐在棋手旁边看棋，再换它上场。第 27 章可以从[第 9 章](./training.md)直接接上，再用[换色联赛](./league.md)检验不同版本。

| 章节 | 动手实验 | 要回答的问题 |
| --- | --- | --- |
| [第 27 章 · 先向人类棋手学习](./human-games.md) | [拆开真人棋谱](./notebooks/human-games.md)，对照随机起步、真人、引擎和混合示范，再做自我对弈 | 猜得准人类的下一手，就能赢过原来的自己吗？ |
| [第 28 章 · 从模仿人类到超越人类](./beyond-imitation.md) | 保存每轮自弈后的模型，画出四条学习曲线，安排新版挑战旧版 | 如果越来越猜不中人类的下一手，怎样判断棋力有没有提高？ |
| [第 29 章 · 两个 AI 一起练](./two-agents.md) | 让两个独立网络轮换执黑，再与共享权重的自我对弈比较 | 对手也在学习，自己的成绩应该怎样解读？ |
| [第 30 章 · 陪练能改变棋风吗](./playing-style.md) | 改变陪练组合，测开局偏好、主动进攻和漏防频率 | 行为差异能延续到陌生对手身上吗？ |
| [第 31 章 · 和过去的自己打一场联赛](./league.md) | 冻结历史版本，交换先后手，对照交手矩阵与 Elo | 如果三位棋手互相克制，单一排名会漏掉什么？ |

#### 第 28 章实验 · 输给旧版以后，还要接着练吗？ {#beyond-imitation}

[第 27 章的真人组](./human-games.md#results)自弈三盘后，对刚学完棋谱的旧版只拿到 20.83% 的平均得分。先把旧版保存下来，给新版两种机会。一条路线从输棋的版本继续练，另一条回到旧版重新练。给两边相同的训练预算，看看谁先追上起点，也允许两边都没追上。

在[第 28 章](./beyond-imitation.md#curves)并排看四条曲线，分别记录**真人落点命中率、自弈训练损失、战术题正确率和对固定对手的得分率**。回到第 27 章的 C4 和 H4，预测真人只认 C4，一步获胜题两个点都算对。再用一批新开局交换先后手，决定候选版能否替换当前冠军。

赢过模仿版只说明跨过了自己的起点。要回答能否超越人类，还要和棋力明确的真人在相同规则与用时下比赛。

### 第十部分 · 从个人训练场到大模型后训练 {#lab}

打开[个人训练场](./play.md#studio)练一局，刷新后检查轮次，再用冠军和候选版挑战同一组开局。

| 章节 | 动手实验 | 要回答的问题 |
| --- | --- | --- |
| [第 32 章 · 关掉网页，明天接着练](./browser-training.md) | 在浏览器后台更新模型，保存进度，再中断恢复 | 只保存权重，能从上次那一步接着训练吗？ |
| [第 33 章 · 我的棋手真的变强了吗](./training-lab.md) | 在训练场切换人机陪练、自我对弈和双模型对抗 | 怎样用新开局和固定对手决定保留新版还是回退？ |
| [第 34 章 · 从一手棋到下一个词](./post-training.md) | 把 H6 和 B7 改写成示范、偏好对与可验证奖励，对照一道语言模型任务 | 哪些反馈能直接拿来训练，哪些还缺验证器或采样记录？ |

### 读过 TinyLLM，从哪里接上？ {#bridge}

[自动求导](../tinyllm/tensors-and-autograd.md)、[交叉熵](../tinyllm/language-model-loss.md)和[优化器](../tinyllm/optimizers.md)仍然用得上。预测下一个字时，训练语料里已经写着下一个字。复盘这盘棋时，棋谱写着 B7，照抄棋谱恰好会学到错着。进阶篇要追问的是，**谁来决定这一步的训练目标？**

可以从[策略梯度](../deep-rl/policy-policy-gradient.md)读到[优势函数](../deep-rl/actor-critic-advantage-actor-critic.md)，再回到[第 9 章的样本池](./training.md#coverage)，看看里面保存了哪些信号。

想从五子棋接着读[大模型后训练](../post-training/index.md)，可以带上三个问题。多想一会儿能解决什么，见[推理时扩展](../post-training/rlhf/reasoning.md)。思考结果怎样传给学生，见[合成数据与蒸馏](../post-training/rlhf/synthetic.md)。得分上升时为什么还要单独看胜负，见[过度优化](../post-training/rlhf/over-optimization.md)。

## 把实验带走

<a href="/tinyzero/tinyzero.zip" download>下载完整实验包</a> · [安装步骤](./setup.md#install) · [查看三组训练棋谱与损失](/tinyzero/models/history.json) · [把模型放到棋盘上](./export.md)

如果只有一刻钟，试试下面三步。

1. 在[规则玩家实验](./notebooks/players.md)里故意让黑棋先防守，看看它错过了什么。
2. 回到开篇的防守题，在[诊断实验](./diagnosis.md#ties)里查查新模型为什么挑了 C1。
3. 到[网页棋盘](./play.md)选择「训练后」，执黑走 D4。悔棋后切回「规则玩家」，走同样的一手。留意两个白方怎样处理自己的胜点。

这本书记录了一次很小的训练。训练后的棋手会走完一盘棋，也会漏掉一步就能赢的机会。第 11 章保留了它与初始版本、规则玩家的全部 48 局比赛结果。

## 和《深度强化学习》一起读

先跑实验。遇到某个数说不清来历，就从左边的问题跳回推导。中间一列对应 [Hugging Face 深度强化学习](../deep-rl/index.md)，右边一列可以对照[大模型的数学底座](../math-for-llms/index.md)。

| 带着棋盘上的问题读 | 强化学习基础 | 数学与验算 |
| --- | --- | --- |
| [0–1 · 网页点了一次，棋谱为什么多了两步？](./setup.md#episode) | [状态、动作与奖励](../deep-rl/basics-rl-framework.md) | [马尔可夫链](../math-for-llms/markov-chains.md) |
| [2–3 · D4 当下没输，为什么均分是负的？](./rollout.md#return) | [状态价值和动作价值](../deep-rl/tabular-two-types-value-based-methods.md) | [期望与加权平均](../math-for-llms/expectation-and-moments.md#expectation) |
| [4 · 回传时为什么每层取反？](./mcts.md#bellman) | [贝尔曼方程](../deep-rl/tabular-bellman-equation.md) | [折扣回报](../math-for-llms/reinforcement-learning.md) |
| [5–6 · 两点各占一半，损失为什么还有 0.693？](./two-heads.md#gradient) | [策略与价值](../deep-rl/basics-two-methods.md) | [交叉熵的梯度](../math-for-llms/cross-entropy.md#gradient) |
| [7–8 · 十二票怎样变成下一手？](./self-play.md#temperature) | [探索与利用](../deep-rl/basics-exp-exp-tradeoff.md) | [按概率抽样](../math-for-llms/sampling-methods.md#cdf) |
| [9 · 抽 512 次还会漏掉样本吗？](./training.md#coverage) | [经验回放](../deep-rl/dqn-deep-q-algorithm.md) | [小批量与梯度](../math-for-llms/stochastic-optimization.md#batch) |
| [10–11 · 如何看待一次首选和一组胜负？](./arena.md#paired) | [自我对弈与评估](../deep-rl/marl-self-play.md) | [配对比较](../math-for-llms/hypothesis-testing.md#paired) |
| [12 · 网页为什么敢减掉最高分？](./export.md#stable) | [策略如何选点](../deep-rl/policy-what-are-policy-based-methods.md) | [浮点数与概率](../math-for-llms/floating-point-arithmetic.md#logits) |
| [27 · 棋谱给了一个答案，还有别的胜点吗？](./human-games.md#clone) | [策略如何选点](../deep-rl/policy-what-are-policy-based-methods.md) | [交叉熵的梯度](../math-for-llms/cross-entropy.md#gradient) |

## 对照阅读的开源项目

| 项目 | 带着哪一个问题去读 |
| --- | --- |
| [YoujiaZhang / AlphaGo-Zero-Gobang](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang) | 从 [Board](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/Board.md) 读到 [MCTS](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/MCTS.md)，搜索每试下一手，棋盘要提供哪些信息？ |
| [junxiaosong / AlphaZero_Gomoku](https://github.com/junxiaosong/AlphaZero_Gomoku) | 对照 [纯搜索](https://github.com/junxiaosong/AlphaZero_Gomoku/blob/master/mcts_pure.py) 和 [网络引导的搜索](https://github.com/junxiaosong/AlphaZero_Gomoku/blob/master/mcts_alphaZero.py)，到达树的末端时，它们怎样估计胜负？ |
| [Nagi-ovo / alphazero-gomoku](https://github.com/Nagi-ovo/alphazero-gomoku) · [配套教程](https://blog.nagi.fun/alphazero) | 顺着 [alphazero.py](https://github.com/Nagi-ovo/alphazero-gomoku/blob/main/alphazero.py) 找一盘棋怎样进入样本池、新旧模型怎样对赛。 |

本书用自己的 9×9 棋盘和 Python 实验包。只需下载一份，后面逐步给它加上搜索和学习能力。

[开始第 0 章 · 环境准备 →](./setup.md)
