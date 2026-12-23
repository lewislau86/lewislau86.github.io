---
title: "采样方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/sampling-methods) · <a href="/math-for-llms/notebooks/sampling-methods.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/sampling-methods.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 采样方法

[返回中文讲义](/math-for-llms/sampling-methods) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 让同一个随机数落到三段区间里

顺序固定为甲、乙、丙。累积边界属于右侧区间，用整数权重避免边界误差。
:::

<p class="nb-label">In [1]</p>

```python
from math import log, exp, sqrt, fsum, isclose
from random import Random
from statistics import mean
from itertools import accumulate
from bisect import bisect_right
from math import nextafter


def draw(weights, u):
    if not 0 <= u < 1 or not weights or min(weights) < 0 or sum(weights) <= 0:
        raise ValueError("需要非负权重、正总重和左闭右开的单位区间")
    bounds = list(accumulate(weights))
    return bisect_right(bounds, min(u*bounds[-1], nextafter(bounds[-1], 0)))


weights = [6, 3, 1]
for u in (0.15, 0.60, 0.88, 0.90):
    print(f"随机数 {u:.2f}  选中 {'甲乙丙'[draw(weights, u)]}")
```

```text
随机数 0.15  选中 甲
随机数 0.60  选中 乙
随机数 0.88  选中 乙
随机数 0.90  选中 丙
```

::: v-pre
## 2. 用同一批随机数寻找丙

每轮抽一百次，重复六十四轮。比较直接、偏向丙后加权、等宽分层三种估计。
:::

<p class="nb-label">In [2]</p>

```python
def trial(seed, n):
    rng = Random(seed)
    us = [rng.random() for _ in range(n)]
    direct = mean(draw(weights, u) == 2 for u in us)
    tilted = mean(0.2*(draw([2, 1, 3], u) == 2) for u in us)
    stratified = mean(draw(weights, (i+u)/n) == 2 for i, u in enumerate(us))
    return direct, tilted, stratified


trials = [trial(seed, 100) for seed in range(64)]
for name, values in zip(["直接", "加权", "分层"], zip(*trials)):
    rmse = sqrt(mean((v-0.1)**2 for v in values))
    print(f"{name}  均值 {mean(values):.4f}  范围 [{min(values):.3f}, {max(values):.3f}]  均方根误差 {rmse:.4f}")
```

```text
直接  均值 0.1027  范围 [0.050, 0.170]  均方根误差 0.0308
加权  均值 0.0987  范围 [0.080, 0.126]  均方根误差 0.0100
分层  均值 0.1000  范围 [0.100, 0.100]  均方根误差 0.0000
```

::: v-pre
## 3. 让提议分布越来越偏爱丙

固定甲乙之比为二比一，列举三种可能结果，直接算出方差和权重二阶矩。
:::

<p class="nb-label">In [3]</p>

```python
def metrics(r):
    if not 0 < r < 1:
        raise ValueError("三个候选都要有机会被提议")
    q = [2*(1-r)/3, (1-r)/3, r]
    w = [p/v for p, v in zip([0.6, 0.3, 0.1], q)]
    second = fsum(v*t*t for v, t in zip(q, w))
    variance = r*w[2]**2-0.1**2
    return w[2], sqrt(variance/100), 1/second


rows, frames = [], []
for i in range(1, 20):
    r = i/20
    weight, se, frac = metrics(r)
    rows.append((r, se, frac))
    frames.append(dict(cells=[["提议丙的概率", f"{r:.2f}"], ["丙的权重", f"{weight:.4f}"],
                              ["一百次的标准误", f"{se:.5f}"], ["权重 ESS 极限占比", f"{frac:.3f}"]],
                       caption=f"让丙占提议的 {i*5}%，估计的目标仍是原分布中丙的概率。"))
    if i in (2, 10, 18):
        print(f"提议 {r:.2f}  权重 {weight:.4f}  标准误 {se:.5f}  ESS 占比极限 {frac:.4f}")
```

```text
提议 0.10  权重 1.0000  标准误 0.03000  ESS 占比极限 1.0000
提议 0.50  权重 0.2000  标准误 0.01000  ESS 占比极限 0.6098
提议 0.90  权重 0.1111  标准误 0.00333  ESS 占比极限 0.1233
```

::: v-pre
## 4. 检查一条马尔可夫链的流量

每步均匀提议三个候选之一。被拒绝时留在原处，把这部分概率记到对角线。
:::

<p class="nb-label">In [4]</p>

```python
def metropolis(p):
    matrix = []
    for i, x in enumerate(p):
        row = [min(1, y/x)/len(p) if i != j else 0 for j, y in enumerate(p)]
        row[i] = 1-fsum(row)
        matrix.append(row)
    return matrix


p = [0.6, 0.3, 0.1]
matrix = metropolis(p)
for i, row in enumerate(matrix):
    print("甲乙丙"[i], "出发", *(f"{x:.4f}" for x in row))
    for j in range(3):
        assert isclose(p[i]*row[j], p[j]*matrix[j][i])
print(f"甲到丙的平稳流量 {p[0]*matrix[0][2]:.5f}")
```

```text
甲 出发 0.7778 0.1667 0.0556
乙 出发 0.3333 0.5556 0.1111
丙 出发 0.3333 0.3333 0.3333
甲到丙的平稳流量 0.03333
```

::: v-pre
## 5. 同一组噪声下的硬选择和软选择

保持随机数不变，只降低连续松弛的温度。观察最大分量的位置。
:::

<p class="nb-label">In [5]</p>

```python
u = [0.25, 0.55, 0.9]
scores = [log(v)-log(-log(t)) for v, t in zip(p, u)]
winner = scores.index(max(scores))
print("硬选择", "甲乙丙"[winner])
for tau in (1, 0.25, 0.05):
    values = [exp((x-max(scores))/tau) for x in scores]
    soft = [v/fsum(values) for v in values]
    assert soft.index(max(soft)) == winner
    print(f"温度 {tau}  软选择", *(f"{v:.4f}" for v in soft))
```

```text
硬选择 丙
温度 1  软选择 0.2298 0.2664 0.5038
温度 0.25  软选择 0.0386 0.0697 0.8918
温度 0.05  软选择 0.0000 0.0000 1.0000
```

[返回《采样方法》](/math-for-llms/sampling-methods) · [全书目录](/math-for-llms/)
