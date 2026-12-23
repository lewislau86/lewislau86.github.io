---
title: "离散傅里叶变换与 FFT（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/dft-and-fft) · <a href="/math-for-llms/notebooks/dft-and-fft.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/dft-and-fft.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 离散傅里叶变换与 FFT

[返回中文讲义](/math-for-llms/dft-and-fft) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用四个样本核对变换方向

把唯一非零项从下标 1 移到 2，先猜哪几个频点会变号。
:::

<p class="nb-label">In [1]</p>

```python
from cmath import exp
from math import pi, cos

def dft(x, inverse=False):
    n = len(x)
    scale = 1/n if inverse else 1
    sign = 1 if inverse else -1
    return [scale*sum(v*exp(sign*2j*pi*k*j/n) for j, v in enumerate(x))
            for k in range(n)]


print("实部与虚部", [(round(v.real), round(v.imag)) for v in dft([0, 1, 0, 0])])
```

```text
实部与虚部 [(1, 0), (0, -1), (-1, 0), (0, 1)]
```

::: v-pre
## 2. 递归拆开偶数和奇数下标

这一版仅支持长度为 2 的幂。跟踪同一个乘积怎样用两次。
:::

<p class="nb-label">In [2]</p>

```python
def fft(x):
    n = len(x)
    if n < 1 or n & (n-1):
        raise ValueError("长度必须是 2 的幂")
    if n == 1:
        return list(x)
    even, odd = fft(x[::2]), fft(x[1::2])
    turns = [exp(-2j*pi*k/n)*v for k, v in enumerate(odd)]
    return [a+b for a, b in zip(even, turns)] + [a-b for a, b in zip(even, turns)]


fs = 16
n = 16


def tone(f, size=n):
    return [exp(2j*pi*f*j/fs) for j in range(size)]


x = tone(3.5)
spec = fft(x)
err = max(abs(a-b) for a, b in zip(spec, dft(x)))
inv = max(abs(a-b) for a, b in zip(x, dft(spec, True)))
print("变换与重建误差均低于 1e-10", max(err, inv) < 1e-10)
print("时域与频域能量", round(sum(abs(v)**2 for v in x), 5),
      round(sum(abs(v)**2 for v in spec)/n, 5))
```

```text
变换与重建误差均低于 1e-10 True
时域与频域能量 16.0 16.0
```

::: v-pre
## 3. 分开测量混叠与泄漏

取实部模拟单通道传感器。再用复数信号避免负频率镜像干扰。
:::

<p class="nb-label">In [3]</p>

```python
alias = max(abs(a.real-b.real) for a, b in zip(tone(3), tone(fs-3)))
print("3 和 13 Hz 的余弦样本重合", alias < 1e-10)
freqs = [3, 3.2, 3.4, 3.5, 3.6, 3.8, 4]
frames = []
for f in freqs:
    values = [abs(v)/n for v in fft(tone(f))]
    outside = sum(v*v for k, v in enumerate(values) if k not in (3, 4))
    frames.append(dict(cells=[["输入频率", f"{f:g} Hz"], ["第 3 格", f"{values[3]:.4f}"],
                              ["第 4 格", f"{values[4]:.4f}"], ["两格外能量占比", f"{outside:.2%}"]],
                       caption=f"输入每秒转 {f:g} 圈。图中按 FFT 的原始下标排列，纵轴是模除以样本数。",
                       plot=dict(values=[round(v, 5) for v in values], low=0, high=1.05,
                                 left="k = 0", right=f"k = {n-1}", bars=True)))
print("3.5 Hz 相邻两格", [round(abs(spec[k])/n, 5) for k in (3, 4)])
```

```text
3 和 13 Hz 的余弦样本重合 True
3.5 Hz 相邻两格 [0.63764, 0.63764]
```

::: v-pre
## 4. 补零和延长观测各做一次

两种方法都算 64 点 FFT，记得分母只数实际观测的样本。
:::

<p class="nb-label">In [4]</p>

```python
long_n = 4*n
padded = fft(x + [0]*(long_n-n))
longer = fft(tone(3.5, long_n))
for name, data, length in [("补零", padded, n), ("实测", longer, long_n)]:
    print(name, "3.25、3.5、3.75 Hz", [round(abs(data[k])/length, 5) for k in (13, 14, 15)])
```

```text
补零 3.25、3.5、3.75 Hz [0.90068, 1.0, 0.90068]
实测 3.25、3.5、3.75 Hz [0.0, 1.0, 0.0]
```

::: v-pre
## 5. 让窗的两端逐渐变小

比较相同频率偏移处的幅度响应。用窗权之和校正整格正弦的增益。
:::

<p class="nb-label">In [5]</p>

```python
rect = [1]*n
hann = [0.5-0.5*cos(2*pi*j/n) for j in range(n)]
for name, win in [("矩形窗", rect), ("周期 Hann 窗", hann)]:
    y = fft([w*v for w, v in zip(win, x)])
    print(name, "第 2、3 格", [round(abs(y[k])/sum(win), 5) for k in (2, 3)])
```

```text
矩形窗 第 2、3 格 [0.21531, 0.63764]
周期 Hann 窗 第 2、3 格 [0.16972, 0.84884]
```

[返回《离散傅里叶变换与 FFT》](/math-for-llms/dft-and-fft) · [全书目录](/math-for-llms/)
