---
title: 大模型后训练：对齐、推理与智能体
description: 2026 年 7 月版逐章导读，附手算、思考题和中文原书分节阅读入口。
pageClass: post-training-book
---

# 大模型后训练：对齐、推理与智能体

[后训练专栏](../index.md) · [从第 1 章开始 →](./paradigm.md) · [原书网站](https://2218342221.github.io/llm-post-training-book/)

一条查询答对了，可能是模型学会了更好的解法，也可能只是多试了几次。把它放进一个能查表、调工具的助手里，情况更复杂。训练、采样、环境和判分，哪一步改变了结果？

<PostTrainingMap />

## 怎样读这本书

每篇先用一个小例子提出问题，再按原书小节查推导。文中的手算均为本站教学示例。点击“展开原书”后才从原站加载中文 PDF。若浏览器没有自动跳转，请在阅读器中输入链接标出的文件页码。页码依据 2026 年 7 月版，原站更新后可能变化。

- **想读懂偏好模型**，从[分差和胜率](./reward.md)到[策略梯度](./policy-gradient.md)，再看 [DPO 的相对间隔](./direct-alignment.md)。
- **想做推理训练**，先算[候选覆盖率](./test-time.md)，再检查[验证器](./rlvr.md)、[组内优势](./group-relative.md)和[信用分配](./credit.md)。
- **想训练工具型助手**，从[动作与观察](./agency.md)读到[环境重放](./environments.md)，然后核对[采样概率](./mismatch.md)和[任务成本](./efficiency.md)。

[前言](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=19) · [如何使用本书](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=23) · [记号](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=27) · [参考文献](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=737) · [英文版](https://2218342221.github.io/llm-post-training-book/post-training-en.pdf)

## 第一部分 · 基础 {#part-1}

- [第 1 章 · 后训练范式](./paradigm.md)<br>把“查上个月的客户数”拆成三种训练样本。
- [第 2 章 · 预备知识：作为策略的语言模型](./policy.md)<br>用两个动作算出一条生成路径的概率。
- [第 3 章 · 监督微调](./sft.md)<br>手算按 token 平均和按样本平均的差异。
- [第 4 章 · 后训练的数据](./data.md)<br>用任务来源划分训练集和验证集。

## 第二部分 · 反馈与对齐 {#part-2}

- [第 5 章 · 偏好建模与奖励模型](./reward.md)<br>把一组奖励分差换算成成对偏好概率。
- [第 6 章 · 面向语言模型的策略梯度方法](./policy-gradient.md)<br>用只含两个动作的策略解释基线为何能减小波动。
- [第 7 章 · RLHF 的工程实践](./rlhf-practice.md)<br>按输入输出区分策略、价值、奖励和参考模型。
- [第 8 章 · 直接对齐算法](./direct-alignment.md)<br>手算 DPO 的相对间隔，解释训练曲线。
- [第 9 章 · 在线、迭代与博弈论式对齐](./online-alignment.md)<br>设计一次采样、标注与再训练的循环。

## 第三部分 · 推理 {#part-3}

- [第 10 章 · 推理与测试时计算](./test-time.md)<br>分开计算候选覆盖率和最终答对率。
- [第 11 章 · 可验证奖励的强化学习](./rlvr.md)<br>写出一个同时检查格式、数值和单位的判分规则。
- [第 12 章 · 组相对策略优化的解剖](./group-relative.md)<br>从二元奖励手算 GRPO 的组内相对优势。
- [第 13 章 · 信用分配与过程监督](./credit.md)<br>利用同一前缀的多次续写估计中间决策价值。
- [第 14 章 · 强化学习究竟教会了什么？](./what-rl-teaches.md)<br>用不同采样预算检查训练改变了什么。
- [第 15 章 · 超越可验证领域](./beyond-verifiable.md)<br>把可核对的硬约束与表达偏好分开。

## 第四部分 · 智能体 {#part-4}

- [第 16 章 · 从推理到智能体](./agency.md)<br>把一次查单拆成动作、观察和结束条件。
- [第 17 章 · 工具集成的强化学习](./tool-use.md)<br>为交错的工具轨迹标出策略损失范围。
- [第 18 章 · 长时域智能体强化学习](./long-horizon.md)<br>从单步条件成功率估算长任务的完成率。
- [第 19 章 · 环境、沙箱与任务供给](./environments.md)<br>检查训练环境的初始化、隔离与判分。
- [第 20 章 · 多智能体训练与自博弈](./self-play.md)<br>设计能区分自身进步和对手变化的评测。

## 第五部分 · 系统 {#part-5}

- [第 21 章 · 大规模后训练的系统](./systems.md)<br>为同步训练的一步绘制时间顺序。
- [第 22 章 · 采样与训练的失配](./mismatch.md)<br>用实际采样概率核对训练端计算的概率比。
- [第 23 章 · 效率与成本控制](./efficiency.md)<br>比较固定预算下的成功数和单位成功成本。

## 第六部分 · 评测与安全 {#part-6}

- [第 24 章 · 评测与测量](./evaluation.md)<br>读懂配对评测中改对与改错的题数。
- [第 25 章 · 安全对齐与稳健性](./safety.md)<br>把误拒与越权操作分别计数。
- [第 26 章 · 开放问题与前沿](./frontiers.md)<br>将一句能力主张变成可以被反驳的预测。

## 附录 · 数学与实现 {#part-7}

- [附录 A · 数学背景](./math.md)<br>计算 KL 散度的方向差异。
- [附录 B · 扩展推导](./derivations.md)<br>从两次选择推到逐 token 对数梯度。
- [附录 C · 参考实现](./implementation.md)<br>用三个 token 核对因果模型的 logits 与标签。
- [附录 D · 术语表](./glossary.md)<br>区分 rollout、reward、return 与 advantage。
