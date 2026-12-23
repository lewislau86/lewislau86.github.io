---
title: "20.1 · 傅里叶级数"
description: "用一盏亮半秒、灭半秒的灯，推导傅里叶系数，追踪吉布斯过冲，再用 Parseval 等式核对均方误差。"
pageClass: math-book
outline: 2
---

# 20.1 · 傅里叶级数

[全书目录](./index.md) · [上一节](./llm-evaluation-and-observability.md) · [术语表](./glossary.md) · [下一节](./fourier-transform.md)

::: tip 本章学习目标
能从一个周期算出正弦系数，区分均方收敛与跳点处的行为，并用相位差解释旋转位置编码里的相对位置。

**前置：** [4.3 积分](./integration.md) · [12.2 希尔伯特空间](./hilbert-spaces.md#inner)。

**实践方式：** [fourier-series.ipynb](/math-for-llms/notebooks/fourier-series)（打开实验室可逐格运行） · <a href="/math-for-llms/code/fourier-series.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

灯塔每秒闪一次。前半秒亮，后半秒灭。传感器校准得很好，读数只可能是 0 或 1。你拿到一张用正弦波重建的曲线，发现刚开灯时，曲线冲到了 1.09。

同事猜测是频率不够多。你把正弦项从 4 个增加到 32 个，整条曲线确实贴近了原始记录，最高点却还在 1.09 左右。两个判断怎么会同时成立？

本章用一组自造的光强记录来回答这个问题。先让灯一直按节拍闪烁，下一节再关掉重复开关，只留一次闪光。

## 1. 一个频率就是一个投影方向 {#basis}

先选好时间原点。开灯记作 $t=0$，在区间 $(-1/2,0)$ 取 $x(t)=0$，在 $(0,1/2)$ 取 $x(t)=1$，然后每秒重复。单个开关时刻取什么值不影响积分。直流分量（DC）是一个周期的平均值，这里恰好等于亮灯时间的占比 $1/2$。

怎样量出“一秒转三圈”的成分？让记录乘上一个反向转动的复数，再对整周期取平均。用 $i^2=-1$ 和欧拉公式 $e^{i\theta}=\cos\theta+i\sin\theta$，把周期推广到 $T$ 秒。令 $e_k(t)=e^{2\pi i kt/T}$，频率是 $k/T$ Hz。

$$
\langle e_j,e_k\rangle_T
=\frac1T\int_0^T e^{2\pi i(j-k)t/T}\,dt
=\begin{cases}1,&j=k,\\0,&j\ne k.\end{cases}
$$

当两者速度相同，乘积始终是 1。速度不同，复平面上的箭头刚好转过整数圈，向量和为零。这一步用到了完整周期和整数倍频率。把计时器提前关掉，抵消可能就不干净了。

所以第 $k$ 个傅里叶系数（Fourier coefficient）和对称截断的部分和分别是

$$
c_k=\frac1T\int_0^T x(t)e^{-2\pi i kt/T}\,dt,
\qquad S_K(t)=\sum_{k=-K}^{K}c_ke^{2\pi i kt/T}.
$$

一个负号负责把目标频率转回静止，一个正号负责把这个坐标放回波形。对实信号有 $c_{-k}=\overline{c_k}$，把一对频率合并，得到 $a_k\cos(2\pi kt/T)+b_k\sin(2\pi kt/T)$，其中 $a_k=2\operatorname{Re}c_k$，$b_k=-2\operatorname{Im}c_k$。零频只出现一次。常用实数写法的 $a_0/2$ 就是 $c_0$。

## 2. 为什么第二次谐波消失了 {#square}

回到 $T=1$。减掉均值后，左右两半互为相反数。余弦是偶函数，乘上这个奇函数再积分，所有非零余弦系数都消失。正弦部分只需在亮着的半个周期积分。

$$
b_k=2\int_0^{1/2}\sin(2\pi kt)\,dt
=\frac{1-(-1)^k}{\pi k}.
$$

偶数 $k$ 对应完整的若干圈，在亮灯的半秒内也相互抵消。奇数 $k$ 多出半圈，留下 $2/(\pi k)$。先在纸上写下前三个非零系数，再看实验用 4,096 个中点独立测出的前五个正弦系数的绝对值。

::: info 动手核对
以下代码与输出来自本站[中文实验](./notebooks/fourier-series.md)。在实验室选择「运行全部」，或<a href="/math-for-llms/code/fourier-series.py" download>下载完整脚本</a>后运行 `python fourier-series.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/fourier-series.py)。
:::

<<< @/public/math-for-llms/code/fourier-series.py#sum

```text
均值 0.5
正弦系数 [0.63662, 0.0, 0.21221, 0.0, 0.12732]
开灯瞬间 [0.5, 0.5, 0.5]
```

脚本里的 $m$ 只数非零正弦项。设 $m=4$，实际使用的谐波编号是 1、3、5、7。常数另算。试把亮灯时间改成四分之一秒，这时第二次谐波的正弦在亮灯期间只转过半圈，系数会重新出现。修改占空比后也要重算均值和余弦系数。

## 3. 第一个峰到底在哪里 {#gibbs}

把上面的部分和记成 $P_m=S_{2m-1}$。它只有有限项，可以逐项求导。借用等比求和，或把每个余弦乘上 $2\sin(2\pi t)$ 化为两个正弦之差，前后相消就得到

$$
P_m'(t)=4\sum_{r=0}^{m-1}\cos(2\pi(2r+1)t)
=2\frac{\sin(4\pi mt)}{\sin(2\pi t)}.
$$

在开灯后的半秒内分母为正，分子第一次从正变负的位置是 $t_*=1/(4m)$。这样就能直接读峰高。即使显示曲线用的网格很稀，也不必碰运气找最大值。

![蓝线用四个正弦项，橙线用十六个，首峰向零点靠近而高度仍超过一。](/math-for-llms/figures/fourier-series.svg)

先看两个圆点到中央竖线的距离，再看它们离水平线 1 有多远。项数增加四倍，首峰离开关的距离缩到四分之一，高度却只变了一点。

<<< @/public/math-for-llms/code/fourier-series.py#peak

```text
 1 项  峰位 0.2500000  峰高 1.13662  均方误差 0.047358
 2 项  峰位 0.1250000  峰高 1.10021  均方误差 0.024842
 4 项  峰位 0.0625000  峰高 1.09211  均方误差 0.012601
 8 项  峰位 0.0312500  峰高 1.09014  均方误差 0.006324
16 项  峰位 0.0156250  峰高 1.08965  均方误差 0.003165
32 项  峰位 0.0078125  峰高 1.08953  均方误差 0.001583
```

沿导数从 0 积到 $t_*$，令 $u=4\pi mt$。由 $\sin(u/(2m))\sim u/(2m)$ 可得

$$
\lim_{m\to\infty}P_m(t_*)=\frac12+\frac1\pi\int_0^\pi\frac{\sin u}{u}\,du
\approx1.08949.
$$

这就是吉布斯现象（Gibbs phenomenon）。过冲约占跳跃高度的 8.95%。如果读数从 10 跳到 30，过冲约为 $20\times0.08949$。每次都在追一个离跳点越来越近的位置，这一点对理解极限很关键。

<MathSteps lesson="fourier-series" title="把正弦项从 1 个加到 32 个">横轴固定在开灯前后各四分之一秒，纵轴是重建光强。把首峰时间和均方误差分开看。</MathSteps>

## 4. 一边过冲，一边变准 {#parseval}

考虑整周期的均方误差。每个正弦的均方值为 $1/2$，不同方向的交叉项为零。原信号均方值是 $1/2$，均值贡献 $1/4$。减掉已经解释的部分，恰好就是脚本里的公式。

$$
\frac1T\int_0^T |x-P_m|^2\,dt
=\frac14-\sum_{r=0}^{m-1}\frac{2}{\pi^2(2r+1)^2}.
$$

同样的正交分解还说明，给定这组频率，把任一系数挪开都会增加误差。三角函数系在周期平方可积空间里完备，令截断阶数趋向无穷，就得到 **Parseval 等式**，即周期均方值等于 $\sum_k |c_k|^2$。本例顺手算出了所有正奇数平方倒数之和为 $\pi^2/8$。

| 提问方式 | 结论 | 所需条件或本例依据 |
| --- | --- | --- |
| 固定某个时刻，值趋向哪里 | 连续处趋向原值，跳点取左右极限平均 | 周期延拓后分段光滑是一个充分条件 |
| 整个周期的均方误差能否趋零 | 能，尖峰占据的区域缩小 | 平方可积与正交基的完备性 |
| 能否让所有时刻的误差同时任意小 | 本例不能 | 连续函数的一致极限仍连续 |

如果显示器更怕过冲，可以让高频权重逐渐减小。对 $S_0$ 到 $S_{2m-1}$ 做算术平均，编号 $k$ 的项只在后面 $2m-|k|$ 个部分和里出现，权重变为 $1-|k|/(2m)$。这叫 Fejér 平均。它相当于用非负、总质量为一的核做局部平均，取值留在原范围内，代价是边沿更缓。

```text
中点积分 0.003165  平均后范围 0.00994 至 0.99006
```

这里第一项是对普通部分和重新做中点积分，后两个数是 $m=16$ 时平均曲线在同一网格上的极值。想单独比较两条曲线，可以切换 `averaged`，保持频率上限和网格不动。

## 5. 为什么位置编码也用一对正弦和余弦 {#rope}

刚才一对频率给出两个实坐标。反过来，把查询和键的两个通道各看成一个复数 $q,k$，令位置 $p,r$ 分别引入旋转 $e^{ip\theta}$、$e^{ir\theta}$。这两个实向量的点积可以写成

$$
\operatorname{Re}\!\left(q\overline{k}\,e^{i(p-r)\theta}\right).
$$

同时平移两个位置，额外的相位抵消。这里的内容向量要保持不变。实际模型在更换上下文后还会更新内容，不能由这条恒等式断言最终输出不变。RoPE 的各组角频率也无须恰好在某段文本里转整数圈，推导只借用了旋转的乘法规律。

再看高频成分。方波的跳跃让系数按 $1/k$ 的量级衰减。若周期边界吻合且函数绝对连续，分部积分会把一次导数换成频率因子，$c_k(x')=(2\pi i k/T)c_k(x)$。每多一次满足条件的分部积分，都能再引出一个衰减因子。把方波积分成连续的三角波，非零系数就按 $1/k^2$ 衰减。

在坐标回归里，预先提供多组正弦、余弦特征，可以让网络直接使用较快的振荡。Tancik 等研究的频谱偏好涉及具体网络及训练过程。这里推导的系数衰减描述目标函数本身，两者可以分别测量。

::: warning 常见误区
- 改写跳点处的单个函数值不会改变任何积分系数。要控制边缘振铃，需调整重建方式。
- 把 $m$ 当成最高频率会把首峰时间算错。本例最高频率为 $2m-1$ Hz。
- 周期均方值是单位时间的平均功率。把信号无限重复后，非零周期信号的全时域能量发散。
:::

## 本章结论

灯的真实读数始终在 0 和 1 之间。1.09 出现在截断重建里。给出误差报告时，最好同时说明测量的是固定时刻、整段平均还是跟着峰顶移动的最大偏差。接下来让灯只亮一次，看看那些离散的频率坐标如何连成一条曲线。

## 检查理解

<details><summary>1 · 亮半秒、灭半秒，若把时间原点挪到亮灯区间的中间，均值会变吗？</summary>

不会。时间平移只给第 $k$ 个系数乘单位模相位。新的波形是偶函数，非零谐波可以只用余弦表示。

</details>

<details><summary>2 · 周期换成两秒，第七次谐波是多少 Hz？</summary>

基频为 $1/2$ Hz，第七次谐波是 $7/2=3.5$ Hz。

</details>

<details><summary>3 · 开关瞬间强制写成 1，级数也会变成 1 吗？</summary>

不会。积分忽略单点修改，部分和在此仍是 $1/2$。

</details>

<details><summary>4 · 为什么实信号的一对复系数只需保存一个？</summary>

因为 $c_{-k}=\overline{c_k}$。零频独立且为实数。

</details>

<details><summary>5 · 拿到奇数平方倒数和，如何求全部正整数平方倒数和？</summary>

设总和为 $S$。偶数项之和为 $S/4$，所以 $3S/4=\pi^2/8$，解得 $S=\pi^2/6$。

</details>

<details><summary>6 · 四个非零正弦项的首峰距离开关多少毫秒？</summary>

$1/(4\times4)$ 秒，即 62.5 毫秒。周期改变时还要乘周期长度。

</details>

<details><summary>7 · Fejér 平均给第七次谐波多大权重，若最高编号为 7？</summary>

从零阶到七阶一共八个部分和，只有最后一个包含它，权重为 $1/8$。

</details>

<details><summary>8 · 若两组位置同时后移十格，为何旋转后的点积不变？</summary>

每一对通道内两边乘了同一次正交旋转，内积保持不变。前提是旋转前的查询、键相同。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/01-Fourier-Series/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/01-Fourier-Series/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/01-Fourier-Series/exercises.ipynb)。
- [Stanford EE261 · The Fourier Transform and its Applications](https://see.stanford.edu/Course/EE261)。
- Su 等，[RoFormer](https://arxiv.org/abs/2104.09864) · Tancik 等，[Fourier Features](https://arxiv.org/abs/2006.10739)。
- 站内延伸：[15.4 位置编码](./positional-encoding.md)。

下一节：[20.2 傅里叶变换](./fourier-transform.md)。
