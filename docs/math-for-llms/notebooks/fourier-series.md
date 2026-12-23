---
title: "傅里叶级数（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/fourier-series) · <a href="/math-for-llms/notebooks/fourier-series.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/fourier-series.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 傅里叶级数

[返回中文讲义](/math-for-llms/fourier-series) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 测量一个周期的投影

用中点取样避开开关瞬间。比较奇数和偶数频率的读数。
:::

<p class="nb-label">In [1]</p>

```python
from math import pi, sin, fsum

count = 4096
grid = [(j+0.5)/count - 0.5 for j in range(count)]
light = [float(t > 0) for t in grid]


def project(k):
    return 2*fsum(x*sin(2*pi*k*t) for x, t in zip(light, grid))/count


print("均值", sum(light)/count)
print("正弦系数", [round(abs(project(k)), 5) for k in range(1, 6)])
```

```text
均值 0.5
正弦系数 [0.63662, 0.0, 0.21221, 0.0, 0.12732]
```

::: v-pre
## 2. 只叠加前 m 个非零谐波

把观察点从 0 改到 0.25。这里的 m 计数正弦项，不含常数。
:::

<p class="nb-label">In [2]</p>

```python
def partial(t, m, averaged=False):
    total = 0.5
    for k in range(1, 2*m, 2):
        weight = 1-k/(2*m) if averaged else 1
        total += weight * 2*sin(2*pi*k*t)/(pi*k)
    return total


print("开灯瞬间", [partial(0, m) for m in (1, 4, 16)])
```

```text
开灯瞬间 [0.5, 0.5, 0.5]
```

::: v-pre
## 3. 找到开灯后的第一个峰

每次把项数翻倍，先猜峰到开关的距离和峰高各怎么变。
:::

<p class="nb-label">In [3]</p>

```python
def first_peak(m):
    t = 1/(4*m)
    mse = 0.25 - sum(2/(pi*k)**2 for k in range(1, 2*m, 2))
    return t, partial(t, m), mse


sizes = [1, 2, 4, 8, 16, 32]
for m in sizes:
    t, peak, mse = first_peak(m)
    print(f"{m:2d} 项  峰位 {t:.7f}  峰高 {peak:.5f}  均方误差 {mse:.6f}")
```

```text
 1 项  峰位 0.2500000  峰高 1.13662  均方误差 0.047358
 2 项  峰位 0.1250000  峰高 1.10021  均方误差 0.024842
 4 项  峰位 0.0625000  峰高 1.09211  均方误差 0.012601
 8 项  峰位 0.0312500  峰高 1.09014  均方误差 0.006324
16 项  峰位 0.0156250  峰高 1.08965  均方误差 0.003165
32 项  峰位 0.0078125  峰高 1.08953  均方误差 0.001583
```

::: v-pre
## 4. 独立积分并检查平均后的过冲

把网格加密一倍，观察数值积分与系数法的差异。
:::

<p class="nb-label">In [4]</p>

```python
m = 16
measured = fsum((x-partial(t, m))**2 for t, x in zip(grid, light))/count
smooth = [partial(t, m, True) for t in grid]
print(f"中点积分 {measured:.6f}  平均后范围 {min(smooth):.5f} 至 {max(smooth):.5f}")
assert abs(measured-first_peak(m)[2]) < 1e-5
```

```text
中点积分 0.003165  平均后范围 0.00994 至 0.99006
```

::: v-pre
## 5. 在同一个横轴上逐步加入高频

固定纵轴，比较跳点两侧的波纹。曲线取样只用于显示。
:::

<p class="nb-label">In [5]</p>

```python
axis = [j/512 for j in range(-128, 129)]
frames = []
for m in sizes:
    t, peak, mse = first_peak(m)
    frames.append(dict(cells=[["非零正弦项", str(m)], ["首峰时间", f"{t:.7f} s"],
                              ["峰高", f"{peak:.5f}"], ["均方误差", f"{mse:.6f}"]],
                       caption=f"加入到第 {2*m-1} 次谐波，开灯时的近似值仍是 0.5。",
                       plot=dict(values=[round(partial(u, m), 4) for u in axis],
                                 low=-0.15, high=1.15, left="−0.25 s", right="0.25 s")))
print("最高谐波", 2*sizes[-1]-1)
```

```text
最高谐波 63
```

[返回《傅里叶级数》](/math-for-llms/fourier-series) · [全书目录](/math-for-llms/)
