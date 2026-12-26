---
title: "第 12 章 · 直接对齐算法"
description: "从参考策略的对数比读出 DPO 的隐式奖励。"
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 af321f73f469019b9d481a4fd96403c9b6a871f1 -->

# 第 12 章 · 直接对齐算法

[后训练](../index.md) · [全书目录](./index.md) · [上一篇](./policy-gradients.md) · [下一篇](./cai.md)

::: tip 本章学习目标
从参考策略的对数比读出 DPO 的隐式奖励。
:::

<PostTrainingMap />

::: info 代码阅读
以下是原书的示意片段，依赖前文定义与张量形状。[对照原章](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/12-direct-alignment.md)。
:::

直接对齐算法（Direct Alignment Algorithms, DAAs）允许我们在无需训练奖励模型或使用强化学习优化器的情况下，直接优化RLHF目标。
其中最具代表性、并掀起学术界大规模关注的，是直接偏好优化（Direct Preference Optimization, DPO）<sup><a href="#ref-1">[1]</a></sup>。
DPO 将 KL 正则化奖励最大化问题中的最优策略关系代入偏好模型，得到可直接训练策略的分类损失。实际训练最小化偏好损失，并不保证有限数据和有限优化步骤下达到原目标的全局最优。
自2023年5月发布以来，经过社区对数据和超参数（尤其是意外地低学习率）的探索，DPO及其变体被广泛应用于主流模型，如Zephyr-$\beta$（2023年10月）<sup><a href="#ref-2">[2]</a></sup>、Llama 3 Instruct <sup><a href="#ref-3">[3]</a></sup>、Tülu 2 <sup><a href="#ref-4">[4]</a></sup>、Tülu 3 <sup><a href="#ref-5">[5]</a></sup>、Nemotron 4 340B <sup><a href="#ref-6">[6]</a></sup>等。
严格来说，Sequence Likelihood Calibration（SLiC-HF）<sup><a href="#ref-7">[7]</a></sup>更早提出，但因有效性和运气等原因未被广泛采用。

DPO和DAAs最重要的意义，是极大降低了语言模型后训练的技术门槛。

## 直接偏好优化（Direct Preference Optimization, DPO）

下面我们将直观解释DPO的原理，并推导其核心公式。

### DPO的原理

DPO表面上是直接优化策略以求解RLHF目标。
其损失函数本质上是log概率的成对关系。
Bradley-Terry奖励模型推导出的损失函数如下：

<span id="eq:dpo_core"></span>

$$
\begin{aligned}
h_\theta(x,y_c,y_r)&=\log\frac{\pi_\theta(y_c|x)}{\pi_{\mathrm{ref}}(y_c|x)}
-\log\frac{\pi_\theta(y_r|x)}{\pi_{\mathrm{ref}}(y_r|x)},\\
\mathcal{L}_{\mathrm{DPO}}&=-\mathbb{E}_{(x,y_c,y_r)\sim\mathcal{D}}
\big[\log\sigma(\beta h_\theta(x,y_c,y_r))\big].
\end{aligned}
$$

这里用到DPO的隐式奖励：

<span id="eq:dpo_reward"></span>

$$
r(x, y) = \beta  \log \frac{\pi_\theta(y \mid x)}{\pi_{\text{ref}}(y \mid x)}
$$

这个奖励来自Bradley-Terry模型下的最优策略推导（见[式 12.8](./direct-alignment.md#eq:dpo_opt_policy)）。
这是用策略与参考策略的 log 概率比参数化的隐式奖励，不是一个概率。完整奖励还可包含仅依赖 prompt 的加法项 $\beta\log Z(x)$；该项在成对奖励差中抵消。

观察[式 12.1](./direct-alignment.md#eq:dpo_core)中的损失，优化目标是让选中回复的log比率大于被拒回复（归一化参考模型）。
实际中，这就是对模型在数据中token序列的log概率求和。
因此，DPO实质上是在拉大选中与被拒回复概率的差距。

有了[式 12.2](./direct-alignment.md#eq:dpo_reward)中的奖励，我们可以写出损失的梯度，进一步理解机制：

<span id="eq:dpo_gradient"></span>

$$
\begin{aligned}
\nabla_\theta\mathcal{L}_{\mathrm{DPO}}
=-\beta\mathbb{E}_{\mathcal{D}}\Big[&\sigma(r_\theta(x,y_r)-r_\theta(x,y_c))\\
&\cdot\big(\nabla_\theta\log\pi_\theta(y_c|x)-\nabla_\theta\log\pi_\theta(y_r|x)\big)\Big].
\end{aligned}
$$

直观理解如下：

- $\sigma(\cdot)$中的第一项，为参数更新赋予0到1的权重，当奖励估计错误时（被拒样本更优），权重更大。
- 内部括号$[\cdot]$项提升选中回复$y_c$的概率，降低被拒回复$y_r$的概率。
- $\beta$控制优化中排序与KL距离的平衡。

核心直觉是，DPO“隐式拟合了一个奖励模型，其对应最优策略可解析写出”（归功于梯度上升和ML工具）。
DPO 确实直接更新策略参数；同一个语言模型同时给出了隐式奖励的参数化，而不是先独立训练奖励模型再用 RL 优化策略。

在 Bradley-Terry 偏好假设、足够的模型表达能力与充分优化等条件下，可以通过这一参数化联系偏好拟合与 KL 正则化目标的最优策略。经验训练效果仍受数据覆盖、模型容量和优化过程限制。
与策略梯度类RL方法的区别在于，DPO的生成不是在线的，而是离线的，因此$\beta$更易调节，但最优值依赖于具体模型与数据。

对每批偏好数据，DPO 直接计算离线偏好损失并更新策略，省去了训练循环中的在线 rollout 和显式价值估计。

<span id="fig:dpo-meme"></span>

![DPO简洁性梗图，致谢Tom Goldstein。](/post-training/rlhf/images/dpo_meme.jpeg)

<p class="post-caption">DPO简洁性梗图，致谢Tom Goldstein。</p>

### DPO公式推导

DPO推导分两步：
1. 推导RLHF目标的最优策略形式；
2. 用Bradley-Terry模型推导如何从偏好数据获得该解。

#### 1. RLHF最优解推导

对固定奖励函数 $r$、$\beta>0$ 和参考策略，在其支持集上考虑：

<span id="eq:rlhf_opt_eq_repeat"></span>

$$
\begin{aligned}
\pi^* &= \arg\max_\pi J(\pi),\\
J(\pi) &= \mathbb{E}_{x\sim\mathcal{D}}\left[
\mathbb{E}_{y\sim\pi(\cdot|x)}r(x,y)
-\beta D_{\mathrm{KL}}(\pi(\cdot|x)\|\pi_{\mathrm{ref}}(\cdot|x))\right].
\end{aligned}
$$

展开 KL，并将目标乘以负数 $-1/\beta$，最大化转为最小化。这里相等的是最优策略集合，不是目标函数的数值：

<span id="eq:dpo_deriv_1"></span>

$$
\pi^*=\arg\min_\pi\mathbb{E}_{x\sim\mathcal{D},\,y\sim\pi(\cdot|x)}
\left[\log\frac{\pi(y|x)}{\pi_{\mathrm{ref}}(y|x)}-\frac{r(x,y)}{\beta}\right].
$$

定义有限的配分函数（partition function）：

<span id="eq:dpo_partition"></span>

$$
Z(x)=\sum_y\pi_{\mathrm{ref}}(y|x)\exp(r(x,y)/\beta).
$$

令 $q(y|x)=\pi_{\mathrm{ref}}(y|x)\exp(r(x,y)/\beta)/Z(x)$，则：

<span id="eq:dpo_deriv_10"></span>

$$
\pi^*=\arg\min_\pi\mathbb{E}_{x\sim\mathcal{D}}
\left[D_{\mathrm{KL}}(\pi(\cdot|x)\|q(\cdot|x))-\log Z(x)\right].
$$

$Z(x)$ 与待优化策略无关。由 KL 非负性，当策略等于 $q$ 时取得最小值，因此：

<span id="eq:dpo_opt_policy"></span>

$$
\pi^*(y|x)=\frac{1}{Z(x)}\pi_{\mathrm{ref}}(y|x)\exp(r(x,y)/\beta).
$$

#### 2. Bradley-Terry模型下的DPO目标

回顾第7章奖励建模与第6章偏好数据，Bradley-Terry模型为：

<span id="eq:bradley_terry_dpo"></span>

$$
p^*(y_1 \succ y_2 \mid x) = \frac{\exp\left(r^*(x,y_1)\right)}{\exp\left(r^*(x,y_1)\right) + \exp\left(r^*(x, y_2)\right)}
$$

对[式 12.8](./direct-alignment.md#eq:dpo_opt_policy)取对数并代入，得DPO奖励：

<span id="eq:dpo_reward_full"></span>

$$
r^*(x, y) = \beta \log \frac{\pi^*(y \mid x)}{\pi_{\text{ref}}(y \mid x)} + \beta \log Z(x)
$$

代入Bradley-Terry公式，化简后得：

<span id="eq:dpo_loss_deriv3"></span>

$$
p^*(y_1 \succ y_2 \mid x) = \sigma\left(\beta \log \frac{\pi^*(y_1 \mid x)}{\pi_{\text{ref}}(y_1 \mid x)} - \beta \log \frac{\pi^*(y_2 \mid x)}{\pi_{\text{ref}}(y_2 \mid x)}\right)
$$

这正是DPO的损失函数（见[式 12.1](./direct-alignment.md#eq:dpo_core)）。

#### 3. Bradley-Terry DPO梯度推导

DPO梯度如[式 12.3](./direct-alignment.md#eq:dpo_gradient)所示，推导如下：

<span id="eq:dpo_grad_0"></span>

$$
\nabla_\theta\mathcal{L}_{\mathrm{DPO}}=-\mathbb{E}_{\mathcal{D}}\left[\nabla_\theta\log\sigma(\beta h_\theta)\right].
$$

利用sigmoid和log的求导性质，可化为：

<span id="eq:dpo_grad_3"></span>

$$
\begin{aligned}
\nabla_\theta\mathcal{L}_{\mathrm{DPO}}
&=-\beta\mathbb{E}_{\mathcal{D}}\left[\sigma(-\beta h_\theta)\nabla_\theta h_\theta\right],\\
\nabla_\theta h_\theta
&=\nabla_\theta\log\pi_\theta(y_c|x)-\nabla_\theta\log\pi_\theta(y_r|x).
\end{aligned}
$$

## 数值问题、局限与变体

DPO算法已出现多种变体，旨在解决其局限。
例如，DPO在无奖励模型评分的情况下，对每对偏好数据赋予同等权重，忽略了更丰富的标签信息。
为此，相关算法尝试重新平衡优化目标：

- **REBEL**：将奖励模型分数作为选中与被拒回复之间的margin，提升RLHF问题的求解准确性 <sup><a href="#ref-8">[8]</a></sup>。
- **保守 DPO（cDPO）与恒等偏好优化（IPO）**：cDPO 用标签平滑处理潜在偏好噪声 <sup><a href="#ref-1">[1]</a></sup>；IPO 在其一般偏好优化框架中采用恒等映射，并使用平方损失约束相对 log 概率比，以缓解对确定性偏好的过拟合 <sup><a href="#ref-9">[9]</a></sup>。
- **带偏移的DPO（ODPO）**：要求选中与被拒回复的likelihood差异大于某个阈值，不再一视同仁 <sup><a href="#ref-10">[10]</a></sup>。

有些变体通过调整损失函数或内存优化提升学习信号或效率：

- **ORPO（Odds Ratio Policy Optimization）**：将选中回复的负对数似然与基于 odds ratio 的偏好损失结合，抑制相对不受偏好的回答，无需参考模型 <sup><a href="#ref-11">[11]</a></sup>。
- **SimPO（Simple Preference Optimization）**：以长度归一化的回答 log 概率作为隐式奖励，并引入目标奖励间隔；无需参考模型 <sup><a href="#ref-12">[12]</a></sup>。

<span id="fig:dpo_issue"></span>

![DPO中的偏好“位移”问题示意。](/post-training/rlhf/images/dpo_displacement.png)

<p class="post-caption">DPO中的偏好“位移”问题示意。</p>

DPO的一个突出问题是：优化目标仅仅是拉大选中与被拒回复概率的间隔。
数值上，可能出现两者概率都下降、被拒回复下降更多的情况（见[图 12.2](./direct-alignment.md#fig:dpo_issue)）。
这对泛化的影响尚不明确，有研究认为这会提升未被覆盖行为的概率 <sup><a href="#ref-13">[13]</a></sup> <sup><a href="#ref-14">[14]</a></sup>。
如Cal-DPO <sup><a href="#ref-15">[15]</a></sup>、AlphaPO <sup><a href="#ref-16">[16]</a></sup>等方法通过调整优化过程或奖励形状缓解这种**偏好位移**。
实际影响尚不明朗，但这可能是在线RL方法优于DPO的原因之一。

另一个DPO类方法性能上限低于在线RLHF的主要原因，是其训练信号来自其他模型的补全。
在线变体如**Online DPO** <sup><a href="#ref-17">[17]</a></sup>，或结合奖励模型重标记的新生成数据的**Discriminator-Guided DPO（D2PO）** <sup><a href="#ref-18">[18]</a></sup>，通过实时生成新补全并引入偏好信号，缓解了这一问题。

还有许多DAA变体，如Direct Nash Optimization（DNO）<sup><a href="#ref-19">[19]</a></sup>、Binary Classifier Optimization（BCO）<sup><a href="#ref-20">[20]</a></sup>等，但目前算法选择远不如初始模型和数据重要 <sup><a href="#ref-5">[5]</a></sup> <sup><a href="#ref-21">[21]</a></sup> <sup><a href="#ref-22">[22]</a></sup>。

## 实现注意事项

DAA如DPO的实现方式与策略梯度优化器有很大不同。
DPO损失函数的典型实现如下 <sup><a href="#ref-1">[1]</a></sup>：

```python
import torch.nn.functional as F

# logps 是仅对回答 token 求和的序列 log 概率；参考模型保持冻结
pi_logratios = policy_chosen_logps - policy_rejected_logps
ref_logratios = reference_chosen_logps - reference_rejected_logps

logits = pi_logratios - ref_logratios  # 即 h_{\pi_\theta}^{y_w,y_l}

losses = -F.logsigmoid(beta * logits)

chosen_rewards = beta * (policy_chosen_logps - reference_chosen_logps).detach()
rejected_rewards = beta * (policy_rejected_logps - reference_rejected_logps).detach()
```

这可以直接用于标准语言模型训练流程（只需加一个参考模型）。

这种方式更简单，也提升了开发体验，但有一些新的注意点：

1. **$\beta$ 不是固定的 KL 距离**：$\beta$ 来自正则化系数，并在 DPO 损失中缩放 log 概率比。实际 KL 还受训练数据、学习率、训练步数与模型影响，不能由 $\beta$ 直接指定，也不保证每一步都趋近全局最优。应通过评测与实际分布漂移监测选择超参数。
2. **缓存log概率**：简单实现中，policy和reference模型同时前向推理，方便损失计算，但会使显存消耗翻倍。可先离线计算参考模型log概率，训练时直接查表，显著降低显存需求。

## DAA与RL：在线与离线数据

本质问题是：我们是否需要强化学习的内部机制（如值函数、策略梯度等）来实现RLHF对齐？
当然，二者各有成熟体系，关键在于理解两者的本质差异和性能表现。

多项研究发现，基于策略梯度和RL的方法在性能上优于DPO及其变体。
这些研究通过控制数据、算法对比训练模型 <sup><a href="#ref-23">[23]</a></sup> <sup><a href="#ref-24">[24]</a></sup>，或研究RL优化循环中on-policy数据的作用 <sup><a href="#ref-25">[25]</a></sup>，都显示DPO略逊一筹。

尽管如此，DAA因其简单性在主流模型中广泛应用。
DAA为训练数据和配置的快速迭代提供了极大便利，而数据往往比算法本身更重要，因此DPO在实际中依然很有价值。

随着以RL为主的推理模型兴起，未来会有更多投资回归RL偏好微调，这将提升RL基础设施的健壮性，并进一步拉开DAA与RLHF在线优化的性能差距。

::: warning 常见误区
离线偏好对覆盖不到的回答仍可能获得高概率。
:::

## 本章结论

DPO 用两条回答的相对变化直接训练生成策略。

## 检查理解

两条回答的概率相对参考都减半，DPO 的偏好间隔怎样变？

<details><summary>参考答案</summary>

两个对数比相等，差为零。仅凭这一对看不出两条回答的概率质量流向了哪里。

</details>

## 参考资料

[RLHF 中文手册 · 本节原稿](https://github.com/jweihe/RLHF-book-Chinese/blob/af321f73f469019b9d481a4fd96403c9b6a871f1/chapters/12-direct-alignment.md)

<p id="ref-1">[1] <a href="https://scholar.google.com/scholar?q=Direct%20preference%20optimization%3A%20Your%20language%20model%20is%20secretly%20a%20reward%20model" target="_blank" rel="noopener">Direct preference optimization: Your language model is secretly a reward model</a>（2024）</p>

<p id="ref-2">[2] <a href="https://openreview.net/forum?id=aKkAwZB6JV" target="_blank" rel="noopener">Zephyr: Direct Distillation of LM Alignment</a>（2024）</p>

<p id="ref-3">[3] <a href="https://arxiv.org/abs/2407.21783" target="_blank" rel="noopener">The llama 3 herd of models</a>（2024）</p>

<p id="ref-4">[4] <a href="https://arxiv.org/abs/2311.10702" target="_blank" rel="noopener">Camels in a changing climate: Enhancing lm adaptation with tulu 2</a>（2023）</p>

<p id="ref-5">[5] <a href="https://arxiv.org/abs/2411.15124" target="_blank" rel="noopener">TÜLU 3: Pushing Frontiers in Open Language Model Post-Training</a>（2024）</p>

<p id="ref-6">[6] <a href="https://arxiv.org/abs/2406.11704" target="_blank" rel="noopener">Nemotron-4 340B Technical Report</a>（2024）</p>

<p id="ref-7">[7] <a href="https://arxiv.org/abs/2305.10425" target="_blank" rel="noopener">Slic-hf: Sequence likelihood calibration with human feedback</a>（2023）</p>

<p id="ref-8">[8] <a href="https://arxiv.org/abs/2404.16767" target="_blank" rel="noopener">Rebel: Reinforcement learning via regressing relative rewards</a>（2024）</p>

<p id="ref-9">[9] <a href="https://scholar.google.com/scholar?q=A%20general%20theoretical%20paradigm%20to%20understand%20learning%20from%20human%20preferences" target="_blank" rel="noopener">A general theoretical paradigm to understand learning from human preferences</a>（2024）</p>

<p id="ref-10">[10] <a href="https://arxiv.org/abs/2402.10571" target="_blank" rel="noopener">Direct preference optimization with an offset</a>（2024）</p>

<p id="ref-11">[11] <a href="https://scholar.google.com/scholar?q=Reference-free%20monolithic%20preference%20optimization%20with%20odds%20ratio" target="_blank" rel="noopener">Reference-free monolithic preference optimization with odds ratio</a>（2024）</p>

<p id="ref-12">[12] <a href="https://scholar.google.com/scholar?q=Simpo%3A%20Simple%20preference%20optimization%20with%20a%20reference-free%20reward" target="_blank" rel="noopener">Simpo: Simple preference optimization with a reference-free reward</a>（2025）</p>

<p id="ref-13">[13] <a href="https://arxiv.org/abs/2410.08847" target="_blank" rel="noopener">Unintentional unalignment: Likelihood displacement in direct preference optimization</a>（2024）</p>

<p id="ref-14">[14] <a href="https://arxiv.org/abs/2407.10490" target="_blank" rel="noopener">Learning dynamics of llm finetuning</a>（2024）</p>

<p id="ref-15">[15] <a href="https://arxiv.org/abs/2412.14516" target="_blank" rel="noopener">Cal-dpo: Calibrated direct preference optimization for language model alignment</a>（2024）</p>

<p id="ref-16">[16] <a href="https://arxiv.org/abs/2501.03884" target="_blank" rel="noopener">AlphaPO--Reward shape matters for LLM alignment</a>（2025）</p>

<p id="ref-17">[17] <a href="https://arxiv.org/abs/2402.04792" target="_blank" rel="noopener">Direct language model alignment from online ai feedback</a>（2024）</p>

<p id="ref-18">[18] <a href="https://arxiv.org/abs/2405.01511" target="_blank" rel="noopener">D2po: Discriminator-guided dpo with response evaluation models</a>（2024）</p>

<p id="ref-19">[19] <a href="https://arxiv.org/abs/2404.03715" target="_blank" rel="noopener">Direct nash optimization: Teaching language models to self-improve with general preferences</a>（2024）</p>

<p id="ref-20">[20] <a href="https://arxiv.org/abs/2404.04656" target="_blank" rel="noopener">Binary classifier optimization for large language model alignment</a>（2024）</p>

<p id="ref-21">[21] <a href="https://arxiv.org/abs/2410.04203" target="_blank" rel="noopener">Rainbowpo: A unified framework for combining improvements in preference optimization</a>（2024）</p>

<p id="ref-22">[22] <a href="https://arxiv.org/abs/2502.01237" target="_blank" rel="noopener">The Differences Between Direct Alignment Algorithms are a Blur</a>（2025）</p>

<p id="ref-23">[23] <a href="https://arxiv.org/abs/2406.09279" target="_blank" rel="noopener">Unpacking DPO and PPO: Disentangling Best Practices for Learning from Preference Feedback</a>（2024）</p>

<p id="ref-24">[24] <a href="https://arxiv.org/abs/2404.10719" target="_blank" rel="noopener">Is dpo superior to ppo for llm alignment? a comprehensive study</a>（2024）</p>

<p id="ref-25">[25] <a href="https://arxiv.org/abs/2404.14367" target="_blank" rel="noopener">Preference fine-tuning of llms should leverage suboptimal, on-policy data</a>（2024）</p>

[继续阅读 · 宪法 AI 与 AI 反馈 →](./cai.md)
