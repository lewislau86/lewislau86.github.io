---
title: "赋范空间（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/normed-spaces) · <a href="/math-for-llms/notebooks/normed-spaces.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/normed-spaces.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 赋范空间

[返回中文讲义](/math-for-llms/normed-spaces) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用三把尺量同一组误差

三个位置只允许报同一个数。先猜总偏差最小的常数会不会也让最大偏差最小。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, isclose
from statistics import mean, median

values = [1, 0, 1]


def errors(c):
    r = [abs(v - c) for v in values]
    return sum(r), sqrt(sum(t*t for t in r)), max(r)


choices = [median(values), mean(values), (min(values) + max(values))/2]
for c in choices:
    one, two, worst = errors(c)
    print(f"c={c:.4f}  总和 {one:.4f}  二范数 {two:.4f}  最大 {worst:.4f}")
```

```text
c=1.0000  总和 1.0000  二范数 1.0000  最大 1.0000
c=0.6667  总和 1.3333  二范数 0.8165  最大 0.6667
c=0.5000  总和 1.5000  二范数 0.8660  最大 0.5000
```

::: v-pre
## 2. 让维度增长

把总量 1 平分到更多坐标。比较不同维度下范数比值的变化。
:::

<p class="nb-label">In [2]</p>

```python
for n in (1, 4, 16, 64):
    v = [1/n] * n
    ratio = sum(v) / sqrt(sum(t*t for t in v))
    assert isclose(ratio, sqrt(n))
    print(f"维度 {n:2d}  一范数 / 二范数 = {ratio:.2f}")
```

```text
维度  1  一范数 / 二范数 = 1.00
维度  4  一范数 / 二范数 = 2.00
维度 16  一范数 / 二范数 = 4.00
维度 64  一范数 / 二范数 = 8.00
```

::: v-pre
## 3. 缩窄三角形，保持峰顶

用积分公式求连续函数的范数。这里没有用有限网格估算最大值。
:::

<p class="nb-label">In [3]</p>

```python
def tent(n, t):
    return max(1 - n*abs(t), 0)


spikes = []
for n in (1, 4, 16, 64):
    area, l2, peak = 1/n, sqrt(2/(3*n)), tent(n, 0)
    spikes.append((n, area, l2, peak))
    print(f"n={n:2d}  L1={area:.5f}  L2={l2:.5f}  峰值={peak}")
```

```text
n= 1  L1=1.00000  L2=0.81650  峰值=1
n= 4  L1=0.25000  L2=0.40825  峰值=1
n=16  L1=0.06250  L2=0.20412  峰值=1
n=64  L1=0.01562  L2=0.10206  峰值=1
```

::: v-pre
## 4. 给线性读数施加最坏扰动

限制每个坐标的改变量，再把预算改为所有坐标的绝对改变量之和。
:::

<p class="nb-label">In [4]</p>

```python
g = [2, -1, 3]
eps = 0.1
box = [eps if a >= 0 else -eps for a in g]
axis = max(range(len(g)), key=lambda i: abs(g[i]))
sparse = [box[i] if i == axis else 0 for i in range(len(g))]
for name, step, dual in [("逐项限制", box, sum(map(abs, g))),
                         ("总量限制", sparse, max(map(abs, g)))]:
    gain = sum(a*b for a, b in zip(g, step))
    assert isclose(gain, eps*dual)
    print(f"{name}  最大增量 {gain:.3f}")
```

```text
逐项限制  最大增量 0.600
总量限制  最大增量 0.300
```

::: v-pre
## 5. 逐次逼近平均值

试着把 q 改成 0.8。观察相同步数下的误差和相邻两步给出的后验界。
:::

<p class="nb-label">In [5]</p>

```python
q = 0.5
assert 0 < q < 1
target, c = mean(values), 0.0
frames = []
for k in range(1, 7):
    previous = c
    c = q*c + (1-q)*target
    bound = q*abs(c-previous)/(1-q)
    gap = abs(target-c)
    assert gap <= bound + 1e-12
    print(f"第 {k} 步  预测 {c:.5f}  距离 {gap:.5f}  上界 {bound:.5f}")
    frames.append(dict(cells=[["迭代次数", str(k)], ["当前常数", f"{c:.5f}"],
                              ["实际距离", f"{gap:.5f}"], ["后验上界", f"{bound:.5f}"]],
                       caption=f"从 {previous:.5f} 出发，把到均值的距离缩为原来的 {q:.0%}。"))
```

```text
第 1 步  预测 0.33333  距离 0.33333  上界 0.33333
第 2 步  预测 0.50000  距离 0.16667  上界 0.16667
第 3 步  预测 0.58333  距离 0.08333  上界 0.08333
第 4 步  预测 0.62500  距离 0.04167  上界 0.04167
第 5 步  预测 0.64583  距离 0.02083  上界 0.02083
第 6 步  预测 0.65625  距离 0.01042  上界 0.01042
```

[返回《赋范空间》](/math-for-llms/normed-spaces) · [全书目录](/math-for-llms/)
