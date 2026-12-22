---
title: "极限与连续性（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/limits-and-continuity) · <a href="/math-for-llms/notebooks/limits-and-continuity.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/limits-and-continuity.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 极限与连续性

[返回中文讲义](/math-for-llms/limits-and-continuity) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一个洞，三种填法

先将分子因式分解，再猜填入哪个数能使函数在 1 处连续。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, expm1, log, log1p, sin, isclose


def probe(x, fill):
    return fill if x == 1 else (x*x - 1) / (x - 1)


for fill in (0, 2, 9):
    print("左、中、右", [probe(x, fill) for x in (0.875, 1, 1.125)])
```

```text
左、中、右 [1.875, 0, 2.125]
左、中、右 [1.875, 2, 2.125]
左、中、右 [1.875, 9, 2.125]
```

::: v-pre
## 2. 在零附近，先算指数再减一会怎样

将 h 依次缩小。比较两种写法在浮点数里的表现。
:::

<p class="nb-label">In [2]</p>

```python
for h in (1e-4, 1e-12, 1e-17):
    direct = (exp(h) - 1) / h
    stable = expm1(h) / h
    print(f"h={h:g} 直接 {direct:.6f} 稳定 {stable:.6f}")
print("对数", log(1 + h) / h, log1p(h) / h)
assert isclose(sin(h) / h, 1)
```

```text
h=0.0001 直接 1.000050 稳定 1.000050
h=1e-12 直接 1.000089 稳定 1.000000
h=1e-17 直接 0.000000 稳定 1.000000
对数 0.0 1.0
```

::: v-pre
## 3. 把三个得分差放在同一温度下

先固定得分差，再从高温往低温读。中间一列始终对应并列。
:::

<p class="nb-label">In [3]</p>

```python
def probability(gap, temperature):
    if temperature <= 0:
        raise ValueError("温度必须为正")
    r = exp(-abs(gap) / temperature)
    return 1 / (1 + r) if gap >= 0 else r / (1 + r)


temperatures = (10, 2, 1, 0.5, 0.25, 0.1)
frames = []
for t in temperatures:
    row = [probability(g, t) for g in (-1, 0, 1)]
    print(f"T={t:g}", [round(v, 6) for v in row])
    assert isclose(row[0] + row[2], 1) and row[1] == 0.5
    frames.append(dict(cells=[["温度 T", f"{t:g}"]] +
                       [[f"得分差 {g}", f"{v:.6f}"] for g, v in zip((-1, 0, 1), row)],
                       caption=f"甲领先 1 分时，乙仍分到 {row[0]:.6f} 的概率。"))
```

```text
T=10 [0.475021, 0.5, 0.524979]
T=2 [0.377541, 0.5, 0.622459]
T=1 [0.268941, 0.5, 0.731059]
T=0.5 [0.119203, 0.5, 0.880797]
T=0.25 [0.017986, 0.5, 0.982014]
T=0.1 [4.5e-05, 0.5, 0.999955]
```

::: v-pre
## 4. 同时缩小温度和得分差

让分差也等于温度。和上一格的固定分差对比，哪一个比值变了？
:::

<p class="nb-label">In [4]</p>

```python
for t in (1, 0.1, 0.01):
    print("同速缩小", t, round(probability(t, t), 6))
```

```text
同速缩小 1 0.731059
同速缩小 0.1 0.731059
同速缩小 0.01 0.731059
```

::: v-pre
## 5. 用二分法找一个给定概率

固定温度为 1。把目标概率改成 0.9 前，先检查右端点是否够远。
:::

<p class="nb-label">In [5]</p>

```python
lo, hi, target = 0.0, 2.0, 0.8
assert probability(lo, 1) <= target <= probability(hi, 1)
for _ in range(32):
    mid = (lo + hi) / 2
    if probability(mid, 1) < target:
        lo = mid
    else:
        hi = mid
print("得分差", round((lo + hi) / 2, 6), "区间宽度", f"{hi-lo:.2e}")
assert lo <= log(target / (1 - target)) <= hi
```

```text
得分差 1.386294 区间宽度 4.66e-10
```

[返回《极限与连续性》](/math-for-llms/limits-and-continuity) · [全书目录](/math-for-llms/)
