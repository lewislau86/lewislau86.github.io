---
title: "20.3 · 离散傅里叶变换与 FFT"
description: "手算四点 DFT，写出基二 FFT。用相同的 64 点频率网格比较补零与延长观测，辨别混叠、泄漏和分辨率。"
pageClass: math-book
outline: 2
---

# 20.3 · 离散傅里叶变换与 FFT

[全书目录](./index.md) · [上一节](./fourier-transform.md) · [术语表](./glossary.md) · [下一节](./convolution-theorem.md)

::: tip 本章学习目标
能给频谱下标标上 Hz，推导一次蝶形合并，区分采样造成的混叠与截窗造成的泄漏，并判断补零能解决哪种问题。

**前置：** [20.2 傅里叶变换](./fourier-transform.md) · [2.2 矩阵运算](./matrix-operations.md)。

**实践方式：** [dft-and-fft.ipynb](/math-for-llms/notebooks/dft-and-fft)（打开实验室可逐格运行） · <a href="/math-for-llms/code/dft-and-fft.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

光强传感器每秒采样 16 次。技术员截取 1 秒记录，发现频谱里 3 Hz 和 4 Hz 两格几乎一样高。他怀疑灯在两种频率间切换。你给这段记录补了 48 个零，最高点出现在 3.5 Hz。

这次到底多知道了什么？我们先用一个频率已知的振荡器做对照。为看清一个峰，实验同时记录余弦与正弦两路，用一个复数表示。只有单路实读数时还会看到镜像，稍后再处理。

## 1. 用四个点检查正负号 {#dft}

给定 $N$ 个等间隔样本 $x[0],\ldots,x[N-1]$。离散傅里叶变换（DFT）把它换成 $N$ 个复数。沿用正变换不缩放、逆变换除以 $N$ 的约定。

$$
X[k]=\sum_{n=0}^{N-1}x[n]e^{-2\pi i kn/N},
\qquad
x[n]=\frac1N\sum_{k=0}^{N-1}X[k]e^{2\pi i kn/N}.
$$

先把 $x$ 设为 $(0,1,0,0)$。只有 $n=1$ 参与求和，$k$ 每加一，箭头顺时针转四分之一圈，结果依次为 $1,-i,-1,i$。如果输出相反，先查指数的符号。若把 1 放在第 0 格，四个结果全是 1，就发现不了这个错误。

::: info 动手核对
以下代码与输出来自本站[中文实验](./notebooks/dft-and-fft.md)。在实验室选择「运行全部」，或<a href="/math-for-llms/code/dft-and-fft.py" download>下载完整脚本</a>后运行 `python dft-and-fft.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/dft-and-fft.py)。
:::

<<< @/public/math-for-llms/code/dft-and-fft.py#dft

```text
实部与虚部 [(1, 0), (0, -1), (-1, 0), (0, 1)]
```

把正变换写成矩阵 $F$，两列做共轭内积，得到单位根的等比和。列号相同，和为 $N$。列号不同，公比 $r\ne1$ 但 $r^N=1$，和为零。因此 $F^*F=NI$，逆矩阵是 $F^*/N$。若希望坐标变换本身保持长度，两个方向都除以 $\sqrt N$。本节使用的能量公式则是

$$
\sum_n|x[n]|^2=\frac1N\sum_k|X[k]|^2.
$$

## 2. 第十三格为什么可以写成负三赫兹 {#bins}

采样率为 $f_s$ 时，第 $k$ 格在 $N$ 个采样间隔里转 $k$ 圈，格距 $\Delta f=f_s/N$。一段时长按 $N/f_s$ 计的记录，时间点从 0 排到 $(N-1)/f_s$，不重复下一段的第一个点。

离散指数的频率加上任意整数倍 $f_s$，在所有采样位置都只多转整数圈。所以通常把后半段折回负频率标注。取 $N=16$、$f_s=16$ Hz。

| 原始下标 | 频率标注 | 含义 |
| --- | --- | --- |
| 0 | 0 Hz | 样本和，除以 16 才是平均 |
| 1 至 7 | 1 至 7 Hz | 正频率 |
| 8 | $-8$ Hz 或 $+8$ Hz | 奈奎斯特格，两种标注给出同一串交替符号 |
| 9 至 15 | $-7$ 至 $-1$ Hz | 负频率 |

`fftshift` 只重排格子，频率轴也要一起移动。对实数输入，$X[N-k]=\overline{X[k]}$（$1\le k<N$）。要画单边振幅谱，恰好落格的实余弦会平分到正负两格，通常把正频率的模乘 $2/N$。直流和偶数长度的奈奎斯特格各自只有一份，不能翻倍。

现在考虑一盏以 13 Hz 起伏的灯，减去背景，只保留零初相的余弦。采样以后它等价于 $-3$ Hz 的余弦，又因为余弦是偶函数，结果和 3 Hz 完全相同。这叫混叠（aliasing）。若要从均匀采样唯一恢复一般实基带信号，一个常用充分条件是先限带到 $B$ Hz，再以 $f_s>2B$ 采样。已经混在一起的两份解释，靠改变 FFT 长度无法分开。

## 3. 从两次半长变换拼出全部频点 {#fft}

直接按定义算 $N$ 个频点，每格累加 $N$ 项。快速傅里叶变换（FFT）利用这些和式之间的重复。令 $W_N=e^{-2\pi i/N}$，先把偶下标和奇下标拆开，分别做长度 $N/2$ 的 DFT，结果记为 $E,O$。

偶数下标上 $W_N^{2jk}=W_{N/2}^{jk}$。奇数下标多出一个 $W_N^k$。两个半长结果每隔 $N/2$ 格重复，额外的旋转因子却刚好变号。于是对 $0\le k<N/2$，

$$
X[k]=E[k]+W_N^kO[k],\qquad
X[k+N/2]=E[k]-W_N^kO[k].
$$

一个乘积送去做一次加法和一次减法，这就是蝶形运算（butterfly）。拿四点例子核对，偶子序列全零，奇子序列为 $(1,0)$，变换得到 $(1,1)$。乘上 $1,-i$，再做加减，正好回到刚才手算的四个数。

<<< @/public/math-for-llms/code/dft-and-fft.py#fft

```text
变换与重建误差均低于 1e-10 True
时域与频域能量 16.0 16.0
```

长度为 16，拆到单点共四层，每层 8 个蝶形。递推式 $C(N)=2C(N/2)+O(N)$ 给出 $O(N\log N)$。这里为了看清递推，切片和临时列表都保留了。长度为 2 的幂是这段基二代码的限制，实际 FFT 还有混合基等算法。实验验证的是数值一致性，没有用这段 Python 去推断硬件速度。

[![每只蝶形都将同一个旋转后的奇路值分别加、减到偶路。上下两个输出因此共用一次旋转因子的乘法。](/math-for-llms/figures/dft-and-fft-intuition.svg)](/math-for-llms/figures/dft-and-fft-intuition.svg)

每只蝶形都将同一个旋转后的奇路值分别加、减到偶路。上下两个输出因此共用一次旋转因子的乘法。

## 4. 同一根谱线怎么散到了十几格 {#leakage}

让复数输入为 $x[n]=e^{2\pi i f_0n/f_s}$。在第 $k$ 格做投影，剩余的每步相位差为 $2\pi\delta$，其中 $\delta=f_0/f_s-k/N$。有限等比和给出

$$
\frac{|X[k]|}{N}
=\left|\frac{\sin(\pi N\delta)}{N\sin(\pi\delta)}\right|.
$$

分母为零时按极限取 1。若 $f_0=3$ Hz，除了对应格，其他格刚好相消。若 $f_0=3.5$ Hz，记录里有三圈半。把这段样本作周期延拓，接缝处的相位接不上，别的格也有了投影。这种现象叫频谱泄漏（spectral leakage）。

```text
3 和 13 Hz 的余弦样本重合 True
3.5 Hz 相邻两格 [0.63764, 0.63764]
```

<MathSteps lesson="dft-and-fft" title="让一个振荡器从 3 Hz 走到 4 Hz">每根柱子对应一格，纵轴是复数幅度除以 16。滑到 3.5 Hz，两根等高的柱子来自同一个振荡器。</MathSteps>

中间两格各有约 0.63764 的归一化幅度。能量占比要先平方再加，合计约 81.32%，余下的分到其他格。这和上面的混叠可以分别出现。本例 3.5 Hz 远低于 8 Hz，照样会泄漏。

## 5. 同样算 64 点，看看峰两边 {#padding}

让第一组保留最早 16 个样本，末尾填 48 个零。第二组继续采样，凑够 64 个真实样本。两组都以 16 Hz 采样，都能在 $3.5/0.25=14$ 号格读到峰顶。为公平比较，幅度分别除以 16 和 64。

```text
补零 3.25、3.5、3.75 Hz [0.90068, 1.0, 0.90068]
实测 3.25、3.5、3.75 Hz [0.0, 1.0, 0.0]
```

![两种方法都在 3.5 赫兹达到峰顶，但只有观测四秒的橙线在相邻两格降到零。](/math-for-llms/figures/dft-and-fft.svg)

看峰顶左右相距 0.25 Hz 的两个圆点。第一组仍然接近 0.9，第二组已经为零。填零只是把原来那 16 项指数和算在更密的频率上，因为后面每项都乘零。真正多采三秒会引入新的相位抵消，矩形窗主瓣的首个零点从偏移 1 Hz 移到 0.25 Hz。

所以补零有实际用处，例如观察单峰形状，或减小只读最近一格带来的偏差。要判断附近是否还有一盏灯，除了采样时长，还要看强弱比、噪声和选用的窗。不能把格距直接当成分辨两个信号的保证。

## 6. 一个长窗，还是许多个短窗 {#stft}

硬截一段记录相当于乘矩形窗。把两端权重逐渐降低，常能压低远处旁瓣，也会扩大主瓣。实验选周期 Hann 窗 $w[n]=(1-\cos(2\pi n/N))/2$，把 3.5 Hz 输入乘上窗函数，用权重之和校准幅度。

```text
矩形窗 第 2、3 格 [0.21531, 0.63764]
周期 Hann 窗 第 2、3 格 [0.16972, 0.84884]
```

第 2 格离峰 1.5 Hz，第 3 格只差 0.5 Hz。两处变化方向相反。尝试把输入改成 3 Hz，观察恰好落格时两种窗在相邻格的差异。窗函数的选择要结合你想找的是强峰附近的细节，还是远处的弱信号。

如果灯在第二秒突然改频，整段频谱很难直接标明切换时刻。短时傅里叶变换（STFT）每次把窗移 $H$ 个样本，对每段各算一次频谱。

$$
S[m,k]=\sum_{n=0}^{L-1}x[mH+n]w[n]e^{-2\pi i kn/L}.
$$

这里取窗长和变换长度同为 $L$。窗长控制每次观测覆盖多久，步长控制相邻列间隔多久。缩小步长会增加重叠，单列的频率响应仍由窗决定。语音特征可以沿时间排列各帧的功率谱，再汇总到感知频带。FNet 则把离散傅里叶变换用作编码器中的信息混合操作，序列坐标是词元下标，没有物理采样率时，频率应按每词元周期数解释。

::: warning 常见误区
- 复指数的单峰和实余弦的镜像峰要分开读。实验的泄漏对照用复指数，混叠对照只取实部。
- 选错正逆变换的缩放，会让重建长度或能量多出一个 $N$ 因子。
- 加窗后校正纯音的幅度用窗权之和。估计噪声功率时还要处理窗平方和及频率单位。
:::

## 本章结论

技术员看到的两格可以由一个振荡器解释。补零揭示了格子之间的峰形，继续采样才让这个峰真正变窄。下一节还要补零一次，目的换成了给卷积的尾部留出位置。

## 检查理解

<details><summary>1 · 四点输入全是 1，变换后哪格有值？</summary>

第 0 格是 4，其余三格为零。除以 4 才得到均值 1。

</details>

<details><summary>2 · 采样率为 48 Hz，取 12 点，原始下标 11 是多少 Hz？</summary>

格距 4 Hz，下标 11 按负频率解释为 $(11-12)\times4=-4$ Hz。

</details>

<details><summary>3 · 为什么 16 Hz 采样时正好 8 Hz 的正弦可能全零？</summary>

若初相为零，就采在 $\sin(\pi n)$ 的零点上。这是采样边界需要额外条件的例子。

</details>

<details><summary>4 · 8 点基二 FFT 有多少个蝶形？</summary>

三层，每层四个，共十二个。部分旋转因子等于 1，实际乘法还可以精简。

</details>

<details><summary>5 · 输入是长度 16、单位振幅、3 Hz 的实余弦，采样率 16 Hz。第 3 格的模是多少？</summary>

余弦分成两份幅度 $1/2$ 的复指数，分别落在 3 和 13 号格。每格的模都是 8。

</details>

<details><summary>6 · 3.5 Hz 实验里怎样算相邻两格以外的能量占比？</summary>

总能量归一化为 1，两格外的占比约为 $1-2(0.63764)^2$，即约 18.68%。

</details>

<details><summary>7 · 把 16 个样本补到 128 点，频率格距和首零点偏移各是多少？</summary>

采样率仍为 16 Hz。格距变为 0.125 Hz，矩形观测窗决定的首零点偏移仍为 1 Hz。

</details>

<details><summary>8 · 窗长固定，STFT 步长减半，频率分辨能力会翻倍吗？</summary>

相邻分析时刻更密，单窗的频率响应保持不变。相邻帧共享的样本反而更多。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/03-Discrete-Fourier-Transform-and-FFT/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/03-Discrete-Fourier-Transform-and-FFT/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/20-Fourier-Analysis-and-Signal-Processing/03-Discrete-Fourier-Transform-and-FFT/exercises.ipynb)。
- [NumPy · 离散傅里叶变换的排列与归一化](https://numpy.org/doc/stable/reference/routines.fft.html) · [Stanford EE261](https://see.stanford.edu/Course/EE261)。
- Lee-Thorp 等，[FNet: Mixing Tokens with Fourier Transforms](https://arxiv.org/abs/2105.03824)。

下一节：[20.4 卷积定理](./convolution-theorem.md)。
