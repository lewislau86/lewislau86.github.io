---
title: "18.2 · 偏好优化、RLHF 与 DPO"
description: "从成对偏好推导奖励模型和 DPO 损失，解释参考策略、偏好强度与标签噪声。"
pageClass: math-book
outline: 2
---

# 18.2 · 偏好优化、RLHF 与 DPO

[全书目录](./index.md) · [上一节](./instruction-tuning.md) · [术语表](./glossary.md) · [下一节](./safety-evaluations.md)

::: tip 本章学习目标
从成对偏好推导奖励模型和 DPO 损失，解释参考策略、偏好强度与标签噪声。

**前置：** [14.6 强化学习](./reinforcement-learning.md) · [18.1 指令微调与监督微调](./instruction-tuning.md)。

**实践方式：** [preference-optimization.ipynb](/math-for-llms/notebooks/preference-optimization)（打开实验室可逐格运行） · <a href="/math-for-llms/code/preference-optimization.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

仍然只有“已提交”的提示。馆员拿到同一问题的两条回答：

- **甲**　“记录显示申请已提交。请再核对借阅记录里的到期日。”
- **乙**　“已经续借成功，请放心。”

馆员选择甲。模型给甲的概率是乙的两倍，听起来已经学会了偏好。可如果它微调之前就给甲四倍的概率，这次变化还值得奖励吗？

## 1. 先学会比较两份回答

用 $x$ 表示同一套问题和材料，$y_w$ 表示胜答，$y_l$ 表示负答。Bradley–Terry 模型用两个实数奖励的差预测胜答被选择的概率：

$$
P(y_w\succ y_l\mid x)=\sigma(r_w-r_l),\qquad
\sigma(z)=\frac{1}{1+e^{-z}}.
$$

奖励差为零，预测两者各有一半机会胜出。差为 $\ln 3$，胜答概率为 0.75。两项同时加 100 不改变结果。只收集同题比较，无法凭这些比较确定每道题的奖励零点。

若四名独立审核人中三人选甲、一人选乙，保留四票时，单对平均损失为 $-[3\ln p+\ln(1-p)]/4$。对 $p$ 求导得到最优值 0.75。把四票压成一条“甲胜”的硬标签，会丢掉分歧程度。

## 2. RLHF 怎样使用奖励

一种基于人类反馈的强化学习流程先训练能正常回答的监督模型，再收集回答对，训练奖励模型，最后让策略生成新回答，从奖励模型得到分数。为限制策略偏离参考分布的程度，可以对固定问题优化

$$
J(\pi)=\sum_y\pi(y\mid x)r(x,y)
-\beta\sum_y\pi(y\mid x)\ln\frac{\pi(y\mid x)}{\pi_{\rm ref}(y\mid x)}.
$$

$\beta>0$。第二项惩罚策略相对参考分布的 KL 散度。用 PPO 训练时，还会遇到当前策略与采样时旧策略的概率比。旧策略用于管理一轮更新，参考策略用于定义偏离代价，两者角色不同。

## 3. 把奖励写回概率比

在参考概率为正的有限候选集上，给概率和为一的约束加乘子。对每一项求导，得到 $r_y-\beta(\ln(\pi_y/\pi_{{\rm ref},y})+1)+\lambda=0$。将与回答无关的量收进归一化常数：

$$
\pi^*(y\mid x)=\frac{\pi_{\rm ref}(y\mid x)e^{r(x,y)/\beta}}{Z(x)}.
$$

移项得到 $r(x,y)=\beta\ln(\pi^*/\pi_{\rm ref})+\beta\ln Z(x)$。同一问题下两个回答相减，最后一项正好消掉。直接偏好优化（DPO）用待训练策略参数化这个隐式奖励，定义

$$
u=\ln\frac{\pi_\theta(y_w\mid x)}{\pi_\theta(y_l\mid x)}
-\ln\frac{\pi_{\rm ref}(y_w\mid x)}{\pi_{\rm ref}(y_l\mid x)},\qquad
L=-\ln\sigma(\beta u).
$$

这给出一条可以直接在偏好对上训练的目标，不需要在这一步另外调用独立奖励模型。语言模型计算完整回答的对数概率时，应在同一个提示下累加各回答目标的对数概率，不能把甲的总和与乙的每词平均值混在一起。

[![上路按阶段先训练奖励模型，随后固定奖励模型和参考策略，用新采样更新策略。下路直接用同一偏好对计算策略相对固定参考的几率变化。](/math-for-llms/figures/preference-optimization.svg)](/math-for-llms/figures/preference-optimization.svg)

上路按阶段先训练奖励模型，随后固定奖励模型和参考策略，用新采样更新策略。下路直接用同一偏好对计算策略相对固定参考的几率变化。

## 4. 比较的是几率怎样变化

实验固定参考策略的胜负概率比为 2，取 $\beta=0.5$。若当前比值为 8，相对倍数是 4，所以 $\beta u=\ln2$，偏好模型给甲的概率是 2/3。这个数描述二选一的偏好预测，不能当成模型生成整段甲的概率。

## 动手实验 · 固定偏好对，改变策略的相对几率 {#lab}

先找到损失等于 ln 2 的那一帧。随后把参考几率改成 4，观察同样的当前几率为什么得到不同的偏好概率。末尾的数值断言也应随参考值一起复算。

<MathSteps lesson="preference-optimization" title="固定偏好对，改变策略的相对几率">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/preference-optimization.md)。</MathSteps>

<<< @/public/math-for-llms/code/preference-optimization.py#model

下面是脚本的实际输出，前四列依次为策略几率、相对倍数、偏好概率、DPO损失。

```text
0.5  0.25  0.333  1.099
1  0.5  0.414  0.881
2  1.0  0.500  0.693
4  2.0  0.586  0.535
8  4.0  0.667  0.405
标签对调后的末轮损失 1.099
```

## 5. 从梯度看难例与噪声

对 $u$ 求导可得 $\partial L/\partial u=-\beta\sigma(-\beta u)$。当前策略相对参考模型越不赞同标注，梯度绝对值越接近 $\beta$。这能推动难例学习，也可能放大错标。实验末行把同一对标签反过来，损失由约 0.405 增至 1.099。

固定奖励时，较大的 $\beta$ 会让前面的理想策略更接近参考分布。固定当前概率比时，较大的 $\beta$ 又会让偏好预测更陡。这两个判断固定的变量不同，不能只用“越大越保守”解释所有训练曲线。

## 6. 哪些改进可能只是表面变化

若胜答总是更长，模型可能靠增加客套话获得较高偏好。可以按长短配对、交换展示顺序、单独核对事实和表达。若策略把甲的概率从 0.2 降到 0.1，同时把乙从 0.1 降到 0.01，胜负比从 2 升到 10，甲本身却更少出现。还要读实际生成样本，检查其他回答分走了多少概率。

::: warning 常见误区
实验枚举固定候选的概率比，未训练奖励模型或策略。两条回答都不合格时，应允许审核人标记两者都不合格，强制二选一会混淆相对偏好与绝对质量。
:::

## 本章结论

DPO 对照同题胜负回答相对参考策略的变化。只有在上下文、分词和标签范围一致时，归一化常数才按推导抵消。

## 检查理解

<details><summary>1 · 开头的当前比值为 2、参考比值为 4，偏好概率大于一半吗？</summary>

小于一半。相对倍数为 0.5，对数为负，正的缩放系数不会改变符号。

</details>

<details><summary>2 · 参考策略和当前策略完全相同，单对损失是多少？</summary>

相对对数几率为零，损失为 ln 2。此时对相对对数几率的梯度仍是负的。

</details>

<details><summary>3 · 为什么同一对要保留同一份借阅记录？</summary>

证据变化后，哪一句算正确也可能改变，且两个不同上下文的归一化常数不能直接抵消。

</details>

<details><summary>4 · 交换标签后，两次预测的概率有什么关系？</summary>

交换使偏好分数变号，两个 sigmoid 值之和为一。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/18-Alignment-and-Safety/02-Preference-Optimization-RLHF-and-DPO/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/18-Alignment-and-Safety/02-Preference-Optimization-RLHF-and-DPO/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/18-Alignment-and-Safety/02-Preference-Optimization-RLHF-and-DPO/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/preference-optimization.md) · [打开静态图](/math-for-llms/figures/preference-optimization.svg)。

[下一节 · 18.3 红队测试与安全评估 →](./safety-evaluations.md)
