---
title: "Q 学习 · 引入 Q 学习"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit2/q-learning.mdx -->

# Q 学习 · 引入 Q 学习

[知识库首页](../index.md) · [全书目录](./index.md#part-5) · [上一篇](./tabular-mid-way-quiz.md) · [下一篇](./tabular-q-learning-example.md)

## 什么是Q-Learning？

Q-Learning是一种<strong>异策略的基于价值</strong>的方法，它<strong>使用时序差分方法来训练其动作价值函数</strong>：

- *异策略*：我们将在本单元的最后讨论这个问题。
- *基于价值的方法*：通过训练一个价值函数或动作价值函数来间接地找到最优策略，该函数能告诉我们<strong>每个状态或每个状态-动作对的价值</strong>。
- *使用时序差分方法*：<strong>在每一步更新其动作价值函数，而不是在回合结束时进行更新。</strong>

<strong>Q-learning是我们用来训练 Q 函数的算法</strong>，Q 函数是一个<strong>动作价值函数</strong>，用于确定在特定状态下采取特定动作的价值。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-function.jpg" alt="Q-function" />

<p class="post-caption">给定一个状态和动作，Q函数将输出对应的状态-动作值(也叫做Q值)</p>

<strong>Q来源于“Quality”（价值），即该状态下的动作价值。</strong>

让我们回顾一下价值和奖励之间的区别：

- *状态的价值*或*状态-动作对的价值*是智能体在此状态（或状态-动作对）开始行动并按照其策略行事时预期的累积奖励。
- *奖励*是在状态下执行动作后<strong>从环境中获得的反馈</strong>。

在内部，Q 函数有一个<strong>Q 表格，这个表中的每个单元格对应一个状态-动作对的价值。可以将这个 Q 表格视为 Q 函数的记忆或速查表。</strong>

让我们通过一个迷宫的例子来解释以上内容。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Maze-1.jpg" alt="Maze example" />

我们对Q表格进行初始化，所以其中的值都为0. 这个表格<strong>包含了每个状态的四个状态-动作值。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Maze-2.jpg" alt="Maze example" />

在这里我们可以看到，<strong>初始状态向上的状态-动作值为 0：</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Maze-3.jpg" alt="Maze example" />

因此，Q 函数包含一个 Q 表格，其中包含每个状态动作对的值。给定一个状态和动作，Q 函数会在其 Q 表格中搜索并输出该值。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-function-2.jpg" alt="Q-function" />

回顾一下，*Q-learning*是一个包含以下过程的<strong>强化学习算法</strong>:

- 训练一个 *Q-函数*（一个<strong>动作价值函数</strong>），其内部是一个<strong>包含所有状态-动作对值的Q表格。</strong>
- 给定状态和动作，我们的Q函数<strong>会在其 Q 表格中查找相应的值。</strong>
- 当训练完成后，<strong>我们有了一个最优的 Q-函数，这意味着我们有了最优的 Q 表格。</strong>
- 如果我们<strong>拥有最优的 Q 函数</strong>，我们<strong>拥有最优的策略</strong>，因为我们<strong>知道每个状态下应该采取的最佳动作。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/link-value-policy.jpg" alt="Link value policy" />

但是，在开始时<strong>我们的Q表格是没有用的，因为它给每个状态-动作对赋予了任意的值</strong>（大多数情况下，我们把 Q 表格初始化为 0）。随着智能体<strong>探索环境并更新 Q 表格，它会给我们更好的近似最优策略。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-1.jpg" alt="Q-learning" />

<p class="post-caption">可以看到随着训练，Q 表格变得更好了，因为借助它，我们可以知道每个状态-动作对的值。</p>

现在我们已经理解了什么是 Q-learning，Q 函数和 Q 表格，接下来<strong>让我们深入了解一下 Q-learning 算法</strong>。

## Q-learning 算法

这是 Q-learning 的伪代码；让我们研究一下其中的每一部分，并在实现它之前<strong>用一个简单的例子看看它是如何工作的。</strong>不要被它的形式吓到，它比看起来简单！

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-2.jpg" alt="Q-learning" />

### 第一步: 初始化 Q 表格

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-3.jpg" alt="Q-learning" />

我们需要初始化 Q 表格中的每个状态动作值。<strong>大多数情况下，我们用 0 来初始化。</strong>

### 第二步: 使用 epsilon 贪心策略选择一个动作

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-4.jpg" alt="Q-learning" />

epsilon-贪心策略是一种处理探索与利用权衡的策略。

其思想是首先定义初始 epsilon ɛ = 1.0：

- *概率 1 — ɛ*：智能体进行<strong>利用</strong>（即智能体选择具有最高状态-动作对值的动作）。
- 概率 ɛ：<strong>智能体进行探索</strong>（尝试随机动作）。

在训练开始时，<strong>由于 ɛ 值很高，进行探索的概率会很大，所以智能体大部分时间都在探索。但随着训练的进行，Q表格在估计中越来越准确，所以逐渐降低 epsilon 值</strong>，因为智能体逐渐不再需要探索，而需要更多地进行利用。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-5.jpg" alt="Q-learning" />

### 第三步: 执行动作 At, 得到奖励 Rt+1 和下一个状态 St+1

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-6.jpg" alt="Q-learning" />

### 第四步: 更新 Q(St, At)

需要注意的是，在时序差分学习中，我们在与环境交互之后更新策略或价值函数（取决于我们选择的强化学习方法）。

为了计算时序差分目标(TD target)，<strong>我们使用即时奖励 $R_{t+1}$ 加上下一个状态最佳状态-动作对的折扣价值</strong>（称之为自举）。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-7.jpg" alt="Q-learning" />

因此，$Q(S_t, A_t)$ <strong>更新公式如下：</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/Q-learning-8.jpg" alt="Q-learning" />

这意味着要更新 $Q(S_t, A_t)$：

- 需要 $S_t, A_t, R_{t+1}, S_{t+1}$。
- 需要更新给定状态-动作对的 Q 值，使用时序差分目标。

如何形成时序差分目标？

1. 在采取动作后获得奖励 $R_{t+1}$。
2. 为了获得<strong>最佳的下一个状态-动作对值</strong>，使用贪心策略来选择下一个最佳动作。需要注意的是，这不是一个 ε-贪心策略，其将始终采取具有最高状态-动作值的动作。

然后，在此Q值更新完成后，将开始一个新的状态，并<strong>再次使用 ε-贪心策略选择动作。</strong>

<strong>这就是为什么我们说Q学习是一种异策略算法。</strong>

## 异策略 vs 同策略

它们之间只有细微的区别：

- *异策略*：<strong>在行动（推断）和更新（训练）部分中</strong>使用<strong>不同的策略</strong>。

例如，使用 Q 学习，ε-贪心策略（行动策略），与<strong>用于选择最佳下一状态动作值来更新Q值（更新策略）</strong>的贪心策略不同。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/off-on-1.jpg" alt="Off-on policy" />

<p class="post-caption">行动策略</p>

与我们在训练部分中所使用的策略不同：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/off-on-2.jpg" alt="Off-on policy" />

<p class="post-caption">更新策略</p>

- 同策略：在<strong>行动和更新部分</strong>中使用<strong>相同的策略</strong>。

例如，在另一种基于值的算法Sarsa中，<strong>执行ε-贪心策略时，它选择的不是最优动作，而是下一个状态-动作对。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/off-on-3.jpg" alt="Off-on policy" />

<p class="post-caption">Sarsa</p>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit3/off-on-4.jpg" alt="Off-on policy" />

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit2/q-learning.mdx)
