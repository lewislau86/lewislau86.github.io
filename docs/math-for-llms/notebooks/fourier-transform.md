---
title: "傅里叶变换（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/fourier-transform) · <a href="/math-for-llms/notebooks/fourier-transform.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/fourier-transform.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 傅里叶变换

[返回中文讲义](/math-for-llms/fourier-transform) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 对一次闪光做中点积分

宽度用秒，频率用 Hz。试着把积分分段数减到 8。
:::

<p class="nb-label">In [1]</p>

```python
from cmath import exp, phase
from math import pi, sin

def integrate(f, width, delay=0, steps=2048):
    dt = width/steps
    start = delay - width/2
    return dt * sum(exp(-2j*pi*f*(start+(n+0.5)*dt)) for n in range(steps))


print("半秒脉冲", [round(abs(integrate(f, 0.5)), 5) for f in range(5)])
```

```text
半秒脉冲 [0.5, 0.31831, 0.0, 0.1061, 0.0]
```

::: v-pre
## 2. 在零频处补上连续极限

比较带符号的解析式与积分的复数结果，注意第二瓣的符号。
:::

<p class="nb-label">In [2]</p>

```python
def sinc(u):
    return sin(pi*u)/(pi*u) if u else 1.0


def spectrum(f, width, delay=0):
    return width*sinc(width*f)*exp(-2j*pi*f*delay)


print("3 Hz 实部", round(spectrum(3, 0.5).real, 5))
errors = [abs(integrate(f, 0.5)-spectrum(f, 0.5)) for f in range(-8, 9)]
print("最大误差低于百万分之一", max(errors) < 1e-6)
```

```text
3 Hz 实部 -0.1061
最大误差低于百万分之一 True
```

::: v-pre
## 3. 只推迟开灯时间

把延迟改成半秒。只在幅度非零时读相位。
:::

<p class="nb-label">In [3]</p>

```python
delay = 0.25
a, b = integrate(1, 0.5), integrate(1, 0.5, delay)
print(f"1 Hz 幅度 {abs(a):.5f} → {abs(b):.5f}  相位差 {phase(b/a)/pi:.2f}π")
assert abs(b-spectrum(1, 0.5, delay)) < 1e-6
```

```text
1 Hz 幅度 0.31831 → 0.31831  相位差 -0.50π
```

::: v-pre
## 4. 在有限频带里累加能量

用梯形法扩大积分区间，保持频率步长不变。
:::

<p class="nb-label">In [4]</p>

```python
def band_energy(limit, step=0.01):
    n = round(limit/step)
    power = [abs(spectrum(j*step, 0.5))**2 for j in range(n+1)]
    return step*(power[0]+2*sum(power[1:-1])+power[-1])


for limit in (2, 8, 32):
    print(f"±{limit} Hz 能量 {band_energy(limit):.5f}")
print(f"高斯标准差下界 {1/(4*pi):.5f}")
```

```text
±2 Hz 能量 0.45141
±8 Hz 能量 0.48737
±32 Hz 能量 0.49683
高斯标准差下界 0.07958
```

::: v-pre
## 5. 固定高度，把闪光时间缩短

图上画频谱模，峰高按脉冲面积变化。对比零点向外走的距离。
:::

<p class="nb-label">In [5]</p>

```python
widths = [1, 0.8, 2/3, 0.5, 1/3, 0.25]
freqs = [j/16 for j in range(-96, 97)]
frames = []
for width in widths:
    values = [round(abs(spectrum(f, width)), 5) for f in freqs]
    frames.append(dict(cells=[["脉宽", f"{width:.3f} s"], ["零频幅度", f"{values[len(freqs)//2]:.3f}"],
                              ["首个正零点", f"{1/width:g} Hz"], ["主瓣宽度", f"{2/width:g} Hz"]],
                       caption=f"光强固定为 1，闪光持续 {width:.3f} 秒，左右零点之间就是主瓣。",
                       plot=dict(values=values, low=0, high=1.05, left="−6 Hz", right="6 Hz")))
print("首个正零点", [round(1/w, 2) for w in widths])
```

```text
首个正零点 [1.0, 1.25, 1.5, 2.0, 3.0, 4.0]
```

[返回《傅里叶变换》](/math-for-llms/fourier-transform) · [全书目录](/math-for-llms/)
