---
title: "14.4 · RNN 与 LSTM"
description: "展开循环网络的时间梯度，手算 LSTM 直接路径的保留量，辨认门控与截断反传的作用。"
pageClass: math-book
outline: 2
---

# 14.4 · RNN 与 LSTM

[全书目录](./index.md) · [上一节](./probabilistic-models.md) · [术语表](./glossary.md) · [下一节](./transformer-architecture.md)

::: tip 本章学习目标
展开循环网络的时间梯度，手算 LSTM 直接路径的保留量，辨认门控与截断反传的作用。

**前置：** [5.3 反向传播](./backpropagation.md) · [14.2 神经网络](./neural-networks.md)。

**实践方式：** [rnn-and-lstm.ipynb](/math-for-llms/notebooks/rnn-and-lstm)（打开实验室可逐格运行） · <a href="/math-for-llms/code/rnn-and-lstm.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

读到“钥匙放在蓝色盒子里”时记下颜色。隔了六个词才问“盒子是什么颜色”，模型要怎样把早先的信息带到提问的位置？先把颜色压成一个初值为一的标量，后面不再提供新线索。

## 1. 循环的含义是反复使用同一组参数

设每个输入 $x_t$ 有 $d$ 维，隐藏状态 $h_t$ 有 $m$ 维。普通循环神经网络（RNN）写作

$$
a_t=W_xx_t+W_hh_{t-1}+b,\qquad h_t=\tanh(a_t).
$$

$W_x$ 的形状是 $m\times d$，$W_h$ 是 $m\times m$。展开六个时间步会产生六份中间状态，但只有一份循环权重。做序列分类时可以读最后一个有效状态，做语言建模时通常每个有效位置都预测下一项。

## 2. 记忆怎样影响反向传播

令 $D_t=\operatorname{diag}(1-h_t^2)$，单步雅可比矩阵为 $J_t=D_tW_h$。若损失只在末尾计算，沿时间反传得到

$$
\nabla_{h_0} L=J_1^\top J_2^\top\cdots J_T^\top\nabla_{h_T}L.
$$

标量情形取循环系数 0.5，由于双曲正切的导数至多为一，六步之后导数绝对值至多为 $0.5^6=1/64$。若状态进入饱和区，实际值还会更小。多维情形要考察矩阵连乘，单步矩阵范数大于一也不能保证所有方向都增长。

## 3. LSTM 给细胞状态留一条加法路径

长短期记忆网络（LSTM）让遗忘门 $f_t$、输入门 $i_t$、输出门 $o_t$ 分别控制保留、写入和读出。各门由当前输入和上一步隐藏状态的仿射变换经过 sigmoid 得到，候选内容 $g_t$ 通常用双曲正切。

$$
c_t=f_t\odot c_{t-1}+i_t\odot g_t,\qquad
h_t=o_t\odot\tanh(c_t).
$$

暂时固定门值，令写入项为零。若每步 $f_t=0.9$，六步的保留量约为 0.531。即使细胞状态还保留一半，若输出门接近零，当前读出仍可能几乎看不见它。

[![沿每一排从左往右看信号缩小。上排是导数上界，下排是在固定遗忘门且没有新写入时的状态保留量，二者的定义不同。](/math-for-llms/figures/rnn-and-lstm.svg)](/math-for-llms/figures/rnn-and-lstm.svg)

沿每一排从左往右看信号缩小。上排是导数上界，下排是在固定遗忘门且没有新写入时的状态保留量，二者的定义不同。

## 动手实验 · 不再写入时的两条记忆路径 {#lab}

左列用线性递推作参照，右列固定遗忘门。把遗忘门改成 0.99，观察半衰期随之怎样变化。

<MathSteps lesson="rnn-and-lstm" title="不再写入时的两条记忆路径">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/rnn-and-lstm.md)。</MathSteps>

<<< @/public/math-for-llms/code/rnn-and-lstm.py#model

下面是脚本的实际输出，前四列依次为间隔步数、递归系数、遗忘门、直接路径。

```text
0  1.00000  0.90  1.00000
1  0.50000  0.90  0.90000
2  0.25000  0.90  0.81000
3  0.12500  0.90  0.72900
4  0.06250  0.90  0.65610
5  0.03125  0.90  0.59049
6  0.01562  0.90  0.53144
遗忘门路径半衰期 6.579 步
```

## 4. 从半衰期反选门值

把 $f^k=1/2$ 两边取对数，得到 $k=\log(1/2)/\log f$。希望二十步后还剩一半，常数门要取 $2^{-1/20}\approx0.966$。真实门由输入决定，变门情形应累加 $\log f_t$，直接取算术平均再乘方会掩盖一次接近清零的操作。

GRU 把旧状态和候选状态放到同一个加权和里。按“更新门表示写入比例”的约定，$h_t=(1-z_t)\odot h_{t-1}+z_t\odot\widetilde h_t$。重置门控制生成候选内容时读多少历史。对照不同实现时先看哪个系数乘旧状态。

## 5. 训练时哪一段历史得到监督

截断时间反传可以保留上一段的最终状态作为下一段输入，同时切断跨段导数。它节省显存，却限制了损失沿时间回传的范围。梯度裁剪可以限制过大的更新，无法恢复已经衰减的早期信号。

实践中可以把同一条有效序列补齐到两个不同长度，检查最后有效位置的读出是否一致。若不一致，优先检查填充位置是否也更新了状态。下一节将让当前位置直接读取历史向量，缩短信息到达的路径。

::: warning 常见误区
实验只跟踪直接路径。门值依赖隐藏状态，完整反传还要计入经过门和读出的其他路径。
:::

## 本章结论

常数门为 0.9 时，六步后直接保留量约为 0.53144。读出是否可用，还取决于输出门、非线性和后面的任务。

## 检查理解

<details><summary>1 · 若中间一步遗忘门降到 0.1，其余五步仍为 0.9 呢？</summary>

直接保留量变成 $0.1\times0.9^5=0.059049$。

</details>

<details><summary>2 · 六步展开会让参数变成六倍吗？</summary>

不会。参数共享，参数梯度需要累加各时间步的贡献。

</details>

<details><summary>3 · 裁剪能解决梯度消失吗？</summary>

裁剪只限制过大的范数，已经接近零的梯度通常保持原样。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/04-RNN-and-LSTM-Math/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/04-RNN-and-LSTM-Math/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/04-RNN-and-LSTM-Math/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/rnn-and-lstm.md) · [打开静态图](/math-for-llms/figures/rnn-and-lstm.svg)。

[下一节 · 14.5 Transformer 架构 →](./transformer-architecture.md)
