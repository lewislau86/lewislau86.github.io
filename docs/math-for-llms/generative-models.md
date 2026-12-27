---
title: "14.7 · 生成模型"
description: "枚举两步生成的联合分布，验证熵的链式法则，再比较自回归、变分、对抗、流和扩散模型。"
pageClass: math-book
outline: 2
---

# 14.7 · 生成模型

[全书目录](./index.md) · [上一节](./reinforcement-learning.md) · [术语表](./glossary.md) · [下一节](./convolutional-networks.md)

::: tip 本章学习目标
枚举两步生成的联合分布，验证熵的链式法则，再比较自回归、变分、对抗、流和扩散模型。

**前置：** [9.1 熵](./entropy.md) · [14.3 概率模型](./probabilistic-models.md)。

**实践方式：** [generative-models.ipynb](/math-for-llms/notebooks/generative-models)（打开实验室可逐格运行） · <a href="/math-for-llms/code/generative-models.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

只写两个字符，每个位置只能写 A 或 B。第一步写 A 的概率是 0.6，下一步有四分之三的概率重复上一个字符。读者拿到一张写着 AB 的纸条。模型给它多大概率？如果把所有可能的纸条都列出来，会不会还有概率漏在树外？

## 1. 顺着树枝相乘，跨过树枝相加

自回归模型把联合分布拆成一串条件分布：

$$
p(x_{1:T})=\prod_{t=1}^{T}p(x_t\mid x_{1:t-1}).
$$

AB 要先选 A，再走不重复的分支，概率为 $0.6\times0.25=0.15$。若只问第二位为 B，AB 和 BB 都要算进去，得到 $0.15+0.30=0.45$。这与已知第一位为 A 时的条件概率 0.25 不同。

对每个前缀，所有子分支的条件概率和为一。因此把最后一层叶子按父节点求和，恰好恢复上一层的质量。逐层向上求和，最终回到一。这个论证针对固定长度。允许无限续写时还要检查序列是否以概率一终止。

[![每个叶子的数值等于沿路两条边相乘。末尾为 A 的两条绿色路径概率相加，得到最后一个符号为 A 的边缘概率。](/math-for-llms/figures/generative-models.svg)](/math-for-llms/figures/generative-models.svg)

每个叶子的数值等于沿路两条边相乘。末尾为 A 的两条绿色路径概率相加，得到最后一个符号为 A 的边缘概率。

## 2. 用多少比特描述一张纸条

对 AB，信息量是 $-\log_2 0.15\approx2.737$ bit。它等于第一步和第二步各自信息量之和。对四个结局按真实概率取平均，就有

$$
H(X_1,X_2)=H(X_1)+\sum_a p(a)H(X_2\mid X_1=a).
$$

第一步约需 0.971 bit。两个后续分布只是交换 A 和 B，熵都约为 0.811 bit。合计约 1.782 bit，小于四种结果等概率时的 2 bit。

## 动手实验 · 枚举两步生成的所有结局 {#lab}

先手算最后一个叶子 BB 的概率，再用两种方式计算联合熵。把两行条件概率都改成各一半，观察第二步的熵。

<MathSteps lesson="generative-models" title="枚举两步生成的所有结局">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/generative-models.md)。</MathSteps>

<<< @/public/math-for-llms/code/generative-models.py#model

下面是脚本的实际输出，前四列依次为序列、首步概率、条件概率、联合概率。

```text
AA  0.60  0.75  0.45
AB  0.60  0.25  0.15
BA  0.40  0.25  0.10
BB  0.40  0.75  0.30
联合熵 1.7822 bit
```

## 3. 训练时给正确前缀，生成时用自己的前缀

训练时把正确前缀交给模型，最小化目标词元的负对数概率之和。预测错第一步仍能在正确前缀上学习第二步。采样时模型接收自己刚生成的字符，早先选择会改变后续分布。若要评价模型，先固定分词、掩码与长度口径，按有效词元平均负对数似然。用自然对数时，困惑度是平均损失的指数。

只走每层概率最大的分支也未必得到全局最大概率。若第一步仍是 0.6 和 0.4，但 A 后两个选择各占一半，B 后必为 B，贪心走 A 最多得到 0.3，BB 却有 0.4。

## 4. 如果先抽一个隐变量

变分自编码器（VAE）先从先验 $p(z)$ 抽取隐变量，再由解码器给出 $p_\theta(x\mid z)$。直接算边缘似然可能要积分。引入近似后验 $q_\phi(z\mid x)$，得到证据下界

$$
\log p_\theta(x)\ge
E_q[\log p_\theta(x\mid z)]-D_{\rm KL}(q_\phi(z\mid x)\Vert p(z)).
$$

第一项奖励重构，第二项惩罚编码分布偏离先验。下界与对数似然之差恰为近似后验到真实后验的 KL 散度。若解码器完全忽略隐变量，重构仍可能不错，应检查改变隐变量是否真的改变输出。

## 5. 另外三种生成路径

| 方法 | 从哪里开始 | 核心计算 | 读结果时检查什么 |
| --- | --- | --- | --- |
| 生成对抗网络 | 随机向量 | 生成器和判别器交替优化 | 样本是否集中在少数模式 |
| 归一化流 | 已知密度的基分布 | 可逆映射和雅可比行列式 | 正反变换能否还原，体积项符号是否正确 |
| 扩散模型 | 高噪声样本 | 逐步估计噪声或去噪方向 | 采样步数、噪声日程和条件是否一致 |

例如归一化流把 $z$ 放大为 $x=2z$，长度加倍，每单位长度的密度就要减半，故 $p_X(x)=p_Z(x/2)/2$。扩散模型中的分数函数 $\nabla_x\log p_t(x)$ 描述当前噪声水平下密度增长的方向。一次局部估计还不能替代整条反向采样轨迹。

::: warning 常见误区
单张纸条的信息量与整棵树的熵不同。评测另一模型时，平均负对数概率还取决于用来抽样的真实分布。
:::

## 本章结论

路径概率沿条件分支相乘，事件概率对互斥路径求和。不同生成方法对密度、潜变量与采样成本作出不同选择。

## 检查理解

<details><summary>1 · 看到第二位为 B，第一位为 A 的概率是多少？</summary>

用 AB 的概率除以第二位为 B 的概率，得到 0.15/0.45，即三分之一。

</details>

<details><summary>2 · 若第二位必定重复第一位，联合熵剩多少？</summary>

第二位的条件熵为零，只剩第一位约 0.971 bit。

</details>

<details><summary>3 · 四张纸条各抽一次再平均信息量，能得到这里的熵吗？</summary>

不能。那样相当于用均匀分布加权，应按四张纸条各自的概率加权。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/07-Generative-Models/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/07-Generative-Models/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/07-Generative-Models/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/generative-models.md) · [打开静态图](/math-for-llms/figures/generative-models.svg)。

[下一节 · 14.8 卷积与卷积神经网络 →](./convolutional-networks.md)
