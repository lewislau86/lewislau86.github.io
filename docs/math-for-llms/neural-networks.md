---
title: "14.2 · 神经网络"
description: "构造一个能计算异或的两单元网络，沿计算图反传误差，并检查初始化与梯度。"
pageClass: math-book
outline: 2
---

# 14.2 · 神经网络

[全书目录](./index.md) · [上一节](./linear-models.md) · [术语表](./glossary.md) · [下一节](./probabilistic-models.md)

::: tip 本章学习目标
构造一个能计算异或的两单元网络，沿计算图反传误差，并检查初始化与梯度。

**前置：** [5.3 链式法则与反向传播](./backpropagation.md) · [14.1 线性模型](./linear-models.md)。

**实践方式：** [neural-networks.ipynb](/math-for-llms/notebooks/neural-networks)（打开实验室可逐格运行） · <a href="/math-for-llms/code/neural-networks.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

两只传感器各报一个比特。只有它们意见相反才报警。若把四种状态画在单位正方形上，报警的两个点恰好占据一条对角线。能用一条直线把它们和另外两个点隔开吗？

## 1. 在中心点得到矛盾

设分数为 $z=w_1a+w_2b+c$，正数报警。两个报警点的分数和必须大于零，两个安静点的分数和必须小于等于零。展开却发现两者都等于 $w_1+w_2+2c$。

再叠一层仿射变换也无济于事。用列向量记输入，$W_2(W_1x+b_1)+b_2$ 仍能合并成一个矩阵和一个偏置。关键在于让某些输入经过不同的计算路径。

## 2. 在输入和为一的地方折一下

令 $s=a+b$，激活函数取 $\rho(u)=\max(0,u)$。构造两个隐藏单元

$$
h_1=\rho(s),\qquad h_2=\rho(s-1),\qquad \widehat y=h_1-2h_2.
$$

当 $s$ 从零走到一，输出随它一起上升。超过一以后，第二个单元开始以两倍速度扣减，输出转为下降。代入 $(1,1)$ 时两个隐藏量分别为 2 和 1，相减后恰好回到零。这个构造在四个角点实现了真值表，区间之外的输出未必落在零到一之间。

[![左边四个点按输入之和折到右边的横轴：两个异或为 1 的点落在峰顶，另外两个落在两端。](/math-for-llms/figures/neural-networks.svg)](/math-for-llms/figures/neural-networks.svg)

左边四个点按输入之和折到右边的横轴：两个异或为 1 的点落在峰顶，另外两个落在两端。

## 动手实验 · 两道折线怎样拼出异或 {#lab}

先只看第一单元，预测哪一行会错。播放到最后一行，再把第二单元的系数从 −2 改为 −1，观察哪条断言失败。

<MathSteps lesson="neural-networks" title="两道折线怎样拼出异或">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/neural-networks.md)。</MathSteps>

<<< @/public/math-for-llms/code/neural-networks.py#model

下面是脚本的实际输出，前四列依次为输入、第一单元、第二单元、输出。

```text
(0, 0)  0  0  0
(0, 1)  1  0  1
(1, 0)  1  0  1
(1, 1)  2  1  0
差分梯度 1.000000
```

## 3. 一次反传怎样给两层分配责任

对一条样本写 $z=W_1x+b_1$、$h=\rho(z)$、$o=W_2h+b_2$。取平方损失 $L=\|o-y\|^2/2$，先求输出误差 $\delta_2=o-y$，再逆向传播：

$$
\delta_1=(W_2^\top\delta_2)\odot\rho'(z),\quad
\nabla_{W_1} L=\delta_1x^\top,\quad
\nabla_{W_2} L=\delta_2h^\top.
$$

若输入有 3 维、隐藏层有 5 维、输出有 2 维，两个外积的形状分别是 $5\times3$ 与 $2\times5$。共享偏置在批内接收每个样本的贡献，取平均损失时还要除以批大小。

异或构造已经完全命中标签，平方损失导数为零。为了真的查出反传错误，脚本另取 $L(w)=(\rho(w)-1)^2/2$，在 $w=2$ 处用中心差分核对导数 1。避开折点，才能把差分和同一条光滑分支比较。

## 4. 深度增加后，信号会不会越走越小

设某层有 $m$ 个输入，独立零均值权重的方差为 $v$。在权重和输入独立的初始化近似下，预激活的二阶矩约为 $mv\,E[x^2]$。若预激活分布关于零对称，ReLU 留下约一半二阶矩，令 $v=2/m$ 可抵消这次缩减。这给出 He 初始化的直觉，不保证训练以后每层分布仍相同。

## 5. 训练之前先做一个小检查

先在少量样本上关闭 dropout，检查能否把训练损失降下来。若某层长期没有正激活，检查偏置、输入尺度和学习率。若训练准确率高而验证集很差，再考虑数据切分、正则化和容量。做多类分类时把原始分数交给带稳定对数求和的交叉熵，避免重复做 softmax。

::: warning 常见误区
这里给出一组手工构造的权重。它证明模型有这种表达能力，无法据此估计随机初始化训练成功的概率。
:::

## 本章结论

隐藏层用两个折点特征改变了可分性。反向传播沿各自激活的分支传递误差，差分检查要选在误差非零且可导的位置。

## 检查理解

<details><summary>1 · 只保留第一单元会怎样？</summary>

输入和为二时输出二，两个传感器同时为真也会报警。

</details>

<details><summary>2 · 把两个隐藏单元的偏置都设为零呢？</summary>

在当前权重下它们会给出相同特征，线性组合只能得到输入和的倍数。

</details>

<details><summary>3 · 为何不能在零点用中心差分判定 ReLU 实现有错？</summary>

左右导数分别为零和一。中心差分得到二者平均，而自动微分可以约定返回零。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/02-Neural-Networks/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/02-Neural-Networks/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/02-Neural-Networks/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/neural-networks.md) · [打开静态图](/math-for-llms/figures/neural-networks.svg)。

[下一节 · 14.3 概率模型 →](./probabilistic-models.md)
