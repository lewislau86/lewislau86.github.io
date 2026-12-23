---
title: "20.2 · 傅里叶变换"
description: "从只亮半秒的矩形脉冲推导 sinc 频谱，区分幅度和相位，用有限频带的积分理解能量守恒与时频不确定性。"
pageClass: math-book
outline: 2
---

# 20.2 · 傅里叶变换

[全书目录](./index.md) · [上一节](./fourier-series.md) · [术语表](./glossary.md) · [下一节](./dft-and-fft.md)

::: tip 本章学习目标
能从周期级数读出连续频谱的单位，计算矩形脉冲的幅度、零点与延迟相位，说明能量集中度和标准差各自衡量什么。

**前置：** [20.1 傅里叶级数](./fourier-series.md) · [4.3 积分](./integration.md)。

**实践方式：** [fourier-transform.ipynb](/math-for-llms/notebooks/fourier-transform)（打开实验室可逐格运行） · <a href="/math-for-llms/code/fourier-transform.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

这次灯只亮半秒。甲在约定时刻按下开关，乙迟了四分之一秒。两人都交来一张频谱图，曲线完全重合。只看这张图，能判定谁迟到了吗？

先问他们画了什么。传感器可以交出每个频率上的复数，也可以只交出这个复数的模。后者少了方向，而延迟恰好写在方向里。我们先算一盏准时的灯，再让它迟到。

## 1. 把相邻两次闪光推到很远 {#limit}

把一次闪光记为 $x(t)$，支撑区间有限。暂时每隔 $T$ 秒重复它，取 $T$ 足够大，使一个周期完整容纳一次闪光。按上一节的公式，第 $k$ 个系数是

$$
c_k=\frac1T\int_{-T/2}^{T/2}x(t)e^{-2\pi i kt/T}\,dt.
$$

定义连续频率 $\nu$，用 Hz 计量，令

$$
X(\nu)=\int_{\mathbb R}x(t)e^{-2\pi i\nu t}\,dt.
$$

那么 $c_k=X(k/T)/T$。例如脉冲面积为 0.5，每隔 2 秒重复，直流系数是 0.25。把间隔拉到 10 秒，直流系数降到 0.05。同一份脉冲的 $X(0)$ 始终是 0.5。**周期系数里多出来的 $1/T$ 正好就是频率网格的间距。**

记 $\Delta\nu=1/T$。把系数放回级数，每一项变成 $X(k\Delta\nu)e^{2\pi i k\Delta\nu t}\Delta\nu$。当间隔越来越大，频率网格越来越密，就看到了逆变换积分的黎曼和形式。

$$
x(t)=\int_{\mathbb R}X(\nu)e^{2\pi i\nu t}\,d\nu.
$$

这里给出的是推导直觉。对光滑且快速衰减的函数可严格论证这对公式。若 $x$ 与 $X$ 都绝对可积，反演在连续点给回原函数。下面的矩形脉冲还有跳跃，反演用对称截断极限理解，在边界回到左右平均。

## 2. 先算中心，再找第一处抵消 {#pulse}

设亮度为 1，以 0 为中心，持续 $W$ 秒。频率为零时指数恒为 1，积分就是面积 $W$。频率非零时，奇对称的虚部消失，余下余弦的积分。

$$
X(\nu)=\int_{-W/2}^{W/2}e^{-2\pi i\nu t}\,dt
=\frac{\sin(\pi W\nu)}{\pi\nu}
=W\,\operatorname{sinc}(W\nu).
$$

本节取归一化定义 $\operatorname{sinc}(u)=\sin(\pi u)/(\pi u)$，在零点连续补成 1。把 $\nu$ 代成 $1/W$，箭头恰好转一圈。再转两圈、三圈也会抵消。因此第一对零点为 $\pm1/W$，两者之间的主瓣宽 $2/W$。

::: info 动手核对
以下代码与输出来自本站[中文实验](./notebooks/fourier-transform.md)。在实验室选择「运行全部」，或<a href="/math-for-llms/code/fourier-transform.py" download>下载完整脚本</a>后运行 `python fourier-transform.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/fourier-transform.py)。
:::

<<< @/public/math-for-llms/code/fourier-transform.py#integral

```text
半秒脉冲 [0.5, 0.31831, 0.0, 0.1061, 0.0]
```

读数对应 0、1、2、3、4 Hz。半秒的脉冲在 2 Hz 处恰好抵消。3 Hz 又有了响应，它的方向和零频一样吗？

<<< @/public/math-for-llms/code/fourier-transform.py#sinc

```text
3 Hz 实部 -0.1061
最大误差低于百万分之一 True
```

模为正，实部为负。这一瓣相对中央翻转了半圈。误差检查用的是 $-8$ 到 $8$ Hz 的 17 个整数频点，比较复数之差的模，避免符号写反时仍然过关。

![一秒脉冲的第一个正零点在一赫兹，半秒脉冲的在二赫兹，后者零频幅度减半。](/math-for-llms/figures/fourier-transform.svg)

沿着蓝线从中央往右走，碰到横轴时橙线还有高度。再看纵轴，缩短闪光也减小了面积。若希望两条曲线的中央一样高，就要把半秒脉冲的亮度翻倍。此时面积相同，能量却不相同。

<MathSteps lesson="fourier-transform" title="从一秒缩短到四分之一秒">纵轴画频谱的模。只改持续时间，观察中央高度和两侧第一个零点如何一起变化。</MathSteps>

## 3. 一次迟到留下多少相位 {#delay}

把整次闪光推迟 $\tau$ 秒，得到 $y(t)=x(t-\tau)$。积分里换元 $u=t-\tau$，与 $u$ 无关的因子可以提出来。

$$
Y(\nu)=e^{-2\pi i\nu\tau}X(\nu).
$$

如果只保存了 $|Y|$，乘上的因子就消失了。现在取 $W=0.5$、$\tau=0.25$。在 1 Hz，延迟四分之一个周期，方向应当顺时针转四分之一圈。实验分别对两个脉冲做积分，再取复数比值的主辐角。

```text
1 Hz 幅度 0.31831 → 0.31831  相位差 -0.50π
```

一个频点的相位只能给出模 $2\pi$ 的信息。1 Hz 上迟到 0.25 秒和 1.25 秒看起来一样。若参照信号已知，通常需要多个可靠频点、合理的延迟范围，并处理跨越主值区间的相位跳变。2 Hz 刚好是零点，不能拿它做除法。

有了这次换元，其他规律也可以从同一个定义推出。表中 $a$ 是非零实数，涉及求导时假定边界项消失且积分存在。

| 对时间信号做的操作 | 对频谱的影响 | 核对方式 |
| --- | --- | --- |
| $x(at)$ | $X(\nu/a)/\lvert a\rvert$ | 压缩时间会展开频率，面积也跟着变 |
| $e^{2\pi i\nu_0 t}x(t)$ | $X(\nu-\nu_0)$ | 给所有旋转加上同一频率 |
| $x'(t)$ | $2\pi i\nu X(\nu)$ | 分部积分把导数移到指数上 |
| $\overline{x(t)}$ | $\overline{X(-\nu)}$ | 实信号两侧呈共轭对称 |

若改用角频率 $\omega=2\pi\nu$，正变换指数写成 $-i\omega t$，逆变换把 $d\nu$ 换成 $d\omega/(2\pi)$。核对论文里的归一化时，先看指数，再看积分的变量。

## 4. 频带只收到九成能量，剩下的去了哪里 {#energy}

总面积量的是带符号的积分，总能量量的是模的平方积分。亮度为 1 时两个数碰巧相同。把高度改成 3，面积乘 3，能量乘 9。按本节的 Hz 约定，Plancherel 等式为

$$
\int_{\mathbb R}|x(t)|^2\,dt=\int_{\mathbb R}|X(\nu)|^2\,d\nu.
$$

对快速衰减的光滑函数，可以在 $\int x\overline{y}$ 中用逆变换展开 $y$，交换积分顺序，内层恰好得到 $X$，于是结果为 $\int X\overline Y$。取 $y=x$ 即得上式。再用这类函数在 $L^2$ 中的稠密性，把保持长度的映射延伸到所有有限能量信号。此时变换可以由均方极限定义。

先猜只保留中央主瓣能收回多少。脚本以 0.01 Hz 为步长，用梯形法同时计入正、负频率。

```text
±2 Hz 能量 0.45141
±8 Hz 能量 0.48737
±32 Hz 能量 0.49683
高斯标准差下界 0.07958
```

主瓣收到 $0.45141/0.5\approx90.28\%$。把范围扩大到正负 32 Hz 后更接近 0.5。要分清两种误差，可以先固定步长扩大范围，再固定范围减小步长。只有第一种操作能找回被截掉的旁瓣。

## 5. 主瓣宽度和标准差是两种尺度 {#uncertainty}

把 $|x|^2$ 和 $|X|^2$ 分别除以共同的非零总能量，得到时间轴和频率轴上的两份概率密度。若二阶矩存在，用各自的中心和标准差衡量集中程度，便有

$$
\sigma_t\sigma_\nu\ge\frac{1}{4\pi}.
$$

看看常数从哪里来。将信号归一化到单位能量，通过平移和调制把两个中心移到零。对足够光滑、衰减足够快的信号，把 $t|x(t)|^2$ 的导数积分，边界为零，于是

$$
1=-2\operatorname{Re}\int t\,\overline{x(t)}x'(t)\,dt
\le 2\|tx\|_2\|x'\|_2=4\pi\sigma_t\sigma_\nu.
$$

等号要求导数与 $-t x(t)$ 成正比，解出来就是高斯形状。例如 $e^{-\pi t^2}$ 在这个约定下变换后仍是自己，能量密度的两个方差都是 $1/(4\pi)$。矩形脉冲偏偏不适合拿来验证有限标准差的乘积。乘上 $\nu^2$ 后，频谱模平方的尾部只剩常数倍的正弦平方，积分发散。我们前面量的是两个零点之间的距离。

## 6. 让闪光越来越短，会得到什么 {#delta}

取高度 $1/W$ 保持面积为 1。让 $W$ 趋零，频谱 $\operatorname{sinc}(W\nu)$ 在每个固定频率趋向 1。时间域中，用任意光滑测试函数乘上这个窄脉冲再积分，得到它在零点附近的平均，极限就是测试函数在零点的值。这给出了狄拉克 δ 的作用方式。

因此在分布意义下，$\delta(t)$ 对应常数 1，常数 1 对应 $\delta(\nu)$。一个永远振荡的余弦拆成正负两个复指数，频谱就在 $\pm\nu_0$ 各放一个权重为 $1/2$ 的冲激。这解释了周期信号为什么常画成谱线。传感器只观测有限时长时，还要叠加截窗的影响。

::: warning 常见误区
- 幅度谱相同允许延迟不同。仅靠幅度无法给两次开灯排序。
- 零频是信号积分。时间平均还要指定时长，频带能量还要对模平方积分。
- 把 $\sin u/u$ 与归一化 sinc 混用，会把第一个零点错开一个 $\pi$ 因子。
:::

## 本章结论

要核实迟到，得保留可对齐的时间基准和复数相位。要核实闪光时长，可以量主瓣宽度，但要知道脉冲形状。真实采集卡只交出有限个数，下一节就检查这些数究竟允许我们读出哪些频率。

## 检查理解

<details><summary>1 · 宽为四分之一秒、高度为 2 的矩形脉冲，零频是多少？</summary>

高度乘宽度得到 0.5。总能量则是 $2^2/4=1$。

</details>

<details><summary>2 · 第一个正零点在 5 Hz，等高矩形脉冲持续多久？</summary>

按 $1/W=5$ 得 $W=0.2$ 秒。改变脉冲高度不会移动这个零点。

</details>

<details><summary>3 · 时间推迟八分之一秒，1 Hz 的相位变化是多少？</summary>

乘上 $e^{-2\pi i/8}$，即减少 $\pi/4$ 弧度，按整圈取模。

</details>

<details><summary>4 · 为什么不能直接把负频率丢掉再计算总能量？</summary>

实信号的两半模平方相等，积分正半轴后要补上另一半。一般复信号没有这项对称性。

</details>

<details><summary>5 · 把脉宽缩短一半，同时保持面积不变，能量怎么变？</summary>

高度翻倍，平方变成四倍，持续时间减半，最终能量翻倍。

</details>

<details><summary>6 · 矩形脉冲的主瓣有限，频率标准差也有限吗？</summary>

频谱衰减太慢，频率二阶矩发散。主瓣宽度只考察中心的两个零点。

</details>

<details><summary>7 · 为什么逆变换用角频率时常出现一个额外的因子？</summary>

因为 $d\nu=d\omega/(2\pi)$。也有约定把系数平均分给正逆两个方向。

</details>

<details><summary>8 · 永久亮灯的直流谱线能直接平方来算总能量吗？</summary>

永久亮灯的能量发散。可改用单位时间平均功率，或先截取一个有限时间窗分析，避免对冲激直接平方。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/02-Fourier-Transform/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/02-Fourier-Transform/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/02-Fourier-Transform/exercises.ipynb)。
- [Stanford EE261 · 傅里叶变换、反演与广义函数](https://see.stanford.edu/Course/EE261)。
- 站内延伸：[12.2 希尔伯特空间](./hilbert-spaces.md) · [20.1 跳点与过冲](./fourier-series.md#gibbs)。

下一节：[20.3 离散傅里叶变换与 FFT](./dft-and-fft.md)。
