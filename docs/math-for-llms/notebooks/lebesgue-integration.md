---
title: "勒贝格积分（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/lebesgue-integration) · <a href="/math-for-llms/notebooks/lebesgue-integration.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/lebesgue-integration.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 勒贝格积分

[返回中文讲义](/math-for-llms/lebesgue-integration) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把走过同一成本的路径合并

每次检索花 1 分，答错再花 4 分。八个整数代表这组假想请求的次数。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, fsum, isclose
from collections import Counter

paths = [f"{i:03b}" for i in range(8)]
counts = [2, 4, 2, 4, 1, 1, 2, 0]
losses = [int(x[0]) + 4*int(x[2]) for x in paths]
print("路径成本", losses, "总次数", sum(counts))
```

```text
路径成本 [0, 4, 0, 4, 1, 5, 1, 5] 总次数 16
```

::: v-pre
## 2. 对同一个简单函数用两种方式积分

按不同成本聚合，再与逐条求和核对。改变频数时，分母也要同步变化。
:::

<p class="nb-label">In [2]</p>

```python
def simple_integral(values, frequencies):
    mass = Counter()
    for value, count in zip(values, frequencies, strict=True):
        mass[value] += count
    total = sum(frequencies)
    return sorted(mass.items()), sum(v*c for v, c in mass.items()) / total


groups, average = simple_integral(losses, counts)
print("成本与次数", groups)
print("平均成本", average)
assert average == sum(l*c for l, c in zip(losses, counts)) / sum(counts)
```

```text
成本与次数 [(0, 4), (1, 3), (4, 8), (5, 1)]
平均成本 2.5
```

::: v-pre
## 3. 把平方函数的高度切成等份

高度分界 j/m 的原像边界是它的平方根。每个矩形的宽度都由相邻边界相减得到。
:::

<p class="nb-label">In [3]</p>

```python
def staircase(m):
    return [(sqrt(j/m), sqrt((j+1)/m), j/m) for j in range(m)]


def area(m):
    return fsum((right-left)*height for left, right, height in staircase(m))


for a, b, h in staircase(4):
    print(f"[{a:.4f}, {b:.4f})  高 {h:.2f}  面积 {(b-a)*h:.6f}")
```

```text
[0.0000, 0.5000)  高 0.00  面积 0.000000
[0.5000, 0.7071)  高 0.25  面积 0.051777
[0.7071, 0.8660)  高 0.50  面积 0.079459
[0.8660, 1.0000)  高 0.75  面积 0.100481
```

::: v-pre
## 4. 在嵌套网格上从下方逼近

图中的折线以真实的横坐标绘制。播放器只在固定的 64 个横轴中点抽查阶梯高度。
:::

<p class="nb-label">In [4]</p>

```python
rows, frames = [], []
exact = 1/3
xs = [(i+0.5)/64 for i in range(64)]
for k in range(7):
    m = 2**k
    lower = area(m)
    assert 0 <= exact-lower <= 1/m
    assert not rows or lower >= rows[-1][1]
    rows.append((m, lower))
    print(f"{m:2d} 层  积分 {lower:.6f}  误差 {exact-lower:.6f}")
    frames.append(dict(cells=[["等高分层", str(m)], ["阶梯积分", f"{lower:.6f}"],
                              ["实际误差", f"{exact-lower:.6f}"], ["误差上界", f"{1/m:g}"]],
                       caption=f"高度步长 1/{m}，柱高表示在横轴中点向下取整后的函数值。",
                       plot=dict(values=[int(x*x*m)/m for x in xs], low=0, high=1,
                                 bars=True, left="接近 0", right="接近 1")))
```

```text
 1 层  积分 0.000000  误差 0.333333
 2 层  积分 0.146447  误差 0.186887
 4 层  积分 0.231717  误差 0.101616
 8 层  积分 0.279370  误差 0.053964
16 层  积分 0.305169  误差 0.028165
32 层  积分 0.318816  误差 0.014517
64 层  积分 0.325917  误差 0.007417
```

::: v-pre
## 5. 窄尖峰的面积会消失吗

在开区间 (0, 1/n) 上取高度 n，其余地方取零。比较固定点的值和整个面积。
:::

<p class="nb-label">In [5]</p>

```python
def spike(x, n):
    return n if 0 < x < 1/n else 0


for n in (2, 4, 8, 16, 32):
    integral = n*(1/n)
    assert isclose(integral, 1)
    print(f"n={n:2d}  在 0.2 处 {spike(0.2, n)}  积分 {integral:g}")
```

```text
n= 2  在 0.2 处 2  积分 1
n= 4  在 0.2 处 4  积分 1
n= 8  在 0.2 处 0  积分 1
n=16  在 0.2 处 0  积分 1
n=32  在 0.2 处 0  积分 1
```

[返回《勒贝格积分》](/math-for-llms/lebesgue-integration) · [全书目录](/math-for-llms/)
