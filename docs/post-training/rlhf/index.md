---
title: RLHF 中文手册
description: Nathan Lambert 著、Junwei He 维护的中文译本。沿偏好数据、奖励建模与策略优化读懂 RLHF。
pageClass: post-training-book
---

# RLHF 中文手册

[后训练专栏](../index.md) · [从第 1 章开始阅读 →](./introduction.md)

让两位读者选择更好的摘要，一位看重简洁，另一位看重细节。把他们的选择放进同一个数据集，模型到底学到了谁的偏好？顺着这条线，读到最后的评测、风格和产品体验。

<PostTrainingMap />

## 怎样读这本书

- **先看全貌**，从[定义与背景](./setup.md)进入[训练概览](./optimization.md)，弄清一次更新里谁生成、谁评分、谁提供参考。
- **顺着训练流程读**，从[指令微调](./instruction-tuning.md)到[偏好数据](./preference-data.md)、[奖励建模](./reward-models.md)与[正则化](./regularization.md)，再对照[策略梯度](./policy-gradients.md)和[直接对齐](./direct-alignment.md)。
- **分析模型为什么变差**，把[评测](./evaluation.md)、[过度优化](./over-optimization.md)和[风格与信息](./style.md)放在一起读。

::: info 关于这个版本
[Nathan Lambert 原著](https://github.com/natolambert/rlhf-book)，[Junwei He 维护中文译本](https://github.com/jweihe/RLHF-book-Chinese)。收录 2026 年 9 月修订稿，共 19 章，时间性表述沿用原稿语境。可查阅[译本勘误](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/docs/ERRATA.md)与[中文 PDF](https://jweihe.github.io/RLHF-book-Chinese/book.pdf)。示意代码保留原书上下文，本站未运行原书训练。
:::

<!-- toc -->

## 第一部分 · 背景与流程 {#part-1}

- [第 1 章 · 引言](./introduction.md)<br>从指令、偏好和可验证反馈辨认三类训练信号。
- [第 2 章 · 关键相关工作](./related-works.md)<br>沿控制、摘要和指令跟随的研究找出共同问题。
- [第 3 章 · 定义与背景](./setup.md)<br>把语言模型的条件概率对应到状态、动作与轨迹。
- [第 4 章 · 训练概览](./optimization.md)<br>画出策略、参考模型和奖励模型的数据流。

## 第二部分 · 偏好与奖励 {#part-2}

- [第 5 章 · 偏好的本质](./preferences.md)<br>区分个人判断、群体偏好与可核验的事实。
- [第 6 章 · 偏好数据](./preference-data.md)<br>比较排序、打分和单条反馈保留了哪些信息。
- [第 7 章 · 奖励建模](./reward-models.md)<br>用 Bradley–Terry 模型把分差转换成胜率。
- [第 8 章 · 正则化](./regularization.md)<br>分清采样 token 的对数比与全词表 KL 散度。

## 第三部分 · 训练算法 {#part-3}

- [第 9 章 · 指令微调](./instruction-tuning.md)<br>从一轮对话找出角色标记、回答和结束符。
- [第 10 章 · 拒绝采样](./rejection-sampling.md)<br>对同一批候选比较逐题筛选与全局筛选。
- [第 11 章 · 策略梯度算法](./policy-gradients.md)<br>比较 REINFORCE、PPO 和 GRPO 如何估计优势。
- [第 12 章 · 直接对齐算法](./direct-alignment.md)<br>从参考策略的对数比读出 DPO 的隐式奖励。

## 第四部分 · 反馈与推理 {#part-4}

- [第 13 章 · 宪法 AI 与 AI 反馈](./cai.md)<br>分开检查评判原则、生成回答和提供反馈的模型。
- [第 14 章 · 推理训练与推理时扩展](./reasoning.md)<br>区分更新权重和增加推理时采样预算。
- [第 15 章 · 合成数据与蒸馏](./synthetic.md)<br>辨认生成数据的教师、筛选过程与学习数据的学生。

## 第五部分 · 评测与产品 {#part-5}

- [第 16 章 · 评测](./evaluation.md)<br>把提示、解码与判分方式纳入评测设计。
- [第 17 章 · 过度优化](./over-optimization.md)<br>比较训练用奖励与独立评价随优化强度的变化。
- [第 18 章 · 风格与信息](./style.md)<br>识别回答长度、排版和信息量之间的混淆。
- [第 19 章 · 产品、用户体验与模型个性](./character.md)<br>从真实交互区分模型行为、系统提示和产品设计。
