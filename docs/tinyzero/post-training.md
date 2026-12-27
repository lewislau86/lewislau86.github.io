---
title: "第 34 章：从一手棋到下一个词"
description: "一份棋谱能支持多种学习任务。选择训练方法之前，先追踪动作由谁采样、反馈由谁给出、更新后怎样独立检验。"
pageClass: tinyzero-course
---

# 第 34 章：从一手棋到下一个词

[全书目录](./index.md) · [第 33 章 · 我的棋手真的变强了吗](./training-lab.md) · [进入大模型后训练](../post-training/index.md)

::: tip 本章学习目标
- 把同一个决策表示成示范、偏好和可验证轨迹。
- 检查策略概率与搜索票数的来源，为一道算术题生成组内反馈。

**前置**　[第 33 章 · 我的棋手真的变强了吗](./training-lab.md)

**实践方式**　[post-training.ipynb](./notebooks/post-training.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

最后再看一次 B7。你可以直接告诉模型“走 H6”，也可以让它在两手里选更好的，或者让它自己下完看结果。这三句话放到语言模型上，各自需要怎样的数据？

<TinyZeroMap active="lab" />

::: info 实验代码
<a href="/tinyzero/standalone/post-training.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/post-training.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/post-training.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 一盘棋能写出几种训练记录？

::: details 展开代码 · 同一局面写出三种记录

<<< @/public/tinyzero/code/post-training.py#step1

:::

```text
['H6'] 状态转移 1 黑方结果 1
['B7'] 状态转移 1 黑方结果 None
['B7', 'F5'] 状态转移 2 黑方结果 -1
['F5'] 状态转移 1 黑方结果 None
```

把前 40 手当作提示词，落子视为回答。示范给出 H6，偏好对把 H6 排在 B7 前，轨迹还要写入动作后的状态和结果。B7 后的棋局尚未结束，追加白方 F5 才有黑负。比较偏好时可以用[第 13 章的反事实证明](./credit-assignment.md#branches)，而裁判逐步执行时要忠实保留未结束状态。

[![同一盘面可以只示范 H6、比较 H6 和 B7，或执行 B7 和 F5 后按终局打分。](/tinyzero/figures/feedback.svg)](/tinyzero/figures/feedback.svg)

从左往右读，每一行只保留一种反馈。若删掉最后一行的 F5，前两行仍能用，最后一行却少了裁判判负所需的一步。

| 手里的数据 | 可以动手做什么 | 还需要补什么 |
| --- | --- | --- |
| 提示和一个答案 | [监督微调](../post-training/datawhale/sft-practice.md) | 序列训练时标明哪些 token 计入损失 |
| 同题下的优选和次选 | [DPO](../post-training/datawhale/dpo-practice.md) | 记录偏好依据，按所用配方计算当前与参考模型的序列对数概率 |
| 自己采样的轨迹和终局 | [可验证奖励](../post-training/alignment/rlvr.md) | 保存行为策略、动作、验证器及其返回值 |
| 老师搜索后的分布 | [蒸馏](../post-training/rlhf/synthetic.md) | 保留教师版本、预算和候选覆盖范围 |

## 2. 模型概率为什么不能拿票数填？

<<< @/public/tinyzero/code/post-training.py#step2

```text
H6 网络 0.02103 搜索 0.00000
B7 网络 0.02586 搜索 0.08333
```

[![网络给 H6 约 2.1% 的概率，搜索没有访问它。B7 的网络概率约为 2.6%，访问占比约为 8.3%。](/tinyzero/figures/post-training.svg)](/tinyzero/figures/post-training.svg)

黑棋在当前模型下有约 2.1% 的概率直接选 H6。12 次模拟却没给它一票。若当时从票数分布抽签，实际采样分布是 $\pi_{\mathrm{search}}$。若直接按网络抽签，才是 $p_\theta$。需要行为策略概率的算法必须知道当时用的是哪一套。

以 PPO 的概率比为例。对同一个状态和同一个动作，记新策略的对数概率为 $\ell_t=\log p_\theta(a_t\mid s_t)$，旧策略的为 $\ell_t^{\mathrm{old}}$。两者相减再取指数，就得到 $\rho_t=\exp(\ell_t-\ell_t^{\mathrm{old}})$。只知道最后选择了 B7，无法唯一恢复分母。离线偏好数据可以用于其他训练目标，不要替它编一列旧概率。

## 3. 把棋盘换成一道加法题

::: details 展开代码 · 换一道有裁判的算术题

<<< @/public/tinyzero/code/post-training.py#step3

:::

```text
奖励 [1, 1, 0, 0, 1, 0] 组内优势 [1.0, 1.0, -1.0, -1.0, 1.0, -1.0]
奖励 [0, 0, 0, 0, 0, 0] 组内优势 [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
```

玩具策略只在 41、42、43 三个字符串中抽签。这里能精确记录每个候选的对数概率。裁判接受一到三位十进制数字，比较整数值。尚未完成的回答单独标记为未知。本例从同一个问题抽六次，计算简化的组内相对优势

$$
A_i=\frac{r_i-\bar r}{\sqrt{\frac1K\sum_j(r_j-\bar r)^2}+\varepsilon}.
$$

[![组内六次采样有三次答对，答案 42 得正优势，答案 41 得负优势。](/tinyzero/figures/group.svg)](/tinyzero/figures/group.svg)

先竖看第三列。回答 41 得到的奖励是零，减去本组均值以后却有了负号。再横看最后一行，正负相抵，恰好说明这些分数衡量的是组内相对表现。

三对三错时，答对得 $+1$，答错得 $-1$。整组全错时，每个分子都是零。只加一个很小的分母保护项无法创造组内差异。需要改变采样或题目难度，或者补充有区分度的反馈。

## 4. 带着哪些问题继续读？

回到 TinyLLM。生成一个回答需要连续选许多个 token，序列对数概率是各步条件对数概率之和。五子棋每走一步还会换到对手视角，普通文本续写通常不这样换号。棋盘能精确复制，很多开放问答却没有唯一裁判。

下一次看到“加大推理预算”，先找[搜索产生的新候选](./exploration.md#trace)。看到“训练后能力提升”，再找[固定基准与封存测试](./beyond-imitation.md#criteria)。最后检查哪些数据真的经过了反向传播。

## 动手实验

把算术题策略改成只输出 42，检查全对时组内优势。然后给裁判一个尚未完成的字符串，解释为什么它不能直接进入这组六个数。把两次实验与[组内采样](../post-training/datawhale/grpo-practice.md)对照。

::: warning 常见误区
这里演示数据字段和简化优势计算，未训练语言模型。完整 PPO 或 GRPO 还涉及序列掩码、采样策略、损失与更新约束。不同实现的归一化约定也可能不同。
:::

## 本章结论

一份棋谱能支持多种学习任务。选择训练方法之前，先追踪动作由谁采样、反馈由谁给出、更新后怎样独立检验。

## 检查理解

**只有一条获胜回答，可以直接得到一对偏好吗？**

<details><summary>参考答案</summary>

还需要同一提示下可比较的另一个回答及可信的排序依据。

</details>

**多想一会儿会不会自动改变模型？**

<details><summary>参考答案</summary>

增加推理预算能改变本次输出，只有保存经验并执行参数更新才会改变下一轮使用的权重。

</details>

## 参考资料

- [TinyLLM · 语言模型损失](../tinyllm/language-model-loss.md)
- [大模型后训练 · 策略梯度](../post-training/rlhf/policy-gradients.md)
- [大模型后训练 · 推理时扩展](../post-training/rlhf/reasoning.md)

[进入大模型后训练 →](../post-training/index.md)
