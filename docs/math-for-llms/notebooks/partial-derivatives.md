---
title: "偏导数与梯度（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/partial-derivatives) · <a href="/math-for-llms/notebooks/partial-derivatives.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/partial-derivatives.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 偏导数与梯度

[返回中文讲义](/math-for-llms/partial-derivatives) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 让偏置也能移动

甲是正确词元。把权重增加 0.1，再试着只改偏置，让分差回到起点。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, hypot, isclose, log1p


def loss(w, b):
    g = 2*w + b
    return max(-g, 0) + log1p(exp(-abs(g)))


w, b = 1.0, -1.0
base = loss(w, b)
for dw, db in [(0, 0), (0.1, 0), (0, 0.1), (0.1, -0.2)]:
    print(f"改动 ({dw:g}, {db:g})  损失 {loss(w+dw, b+db):.6f}")
```

```text
改动 (0, 0)  损失 0.313262
改动 (0.1, 0)  损失 0.263282
改动 (0, 0.1)  损失 0.287335
改动 (0.1, -0.2)  损失 0.313262
```

::: v-pre
## 2. 用两条坐标线算偏导数

改变 h 看差分与手算何时开始偏离。每次只动一个坐标。
:::

<p class="nb-label">In [2]</p>

```python
def gradient(w, b):
    g = 2*w + b
    r = -exp(-max(g, 0)) / (1 + exp(-abs(g)))
    return 2*r, r


def diff(u, v, h=1e-5):
    return (loss(w+h*u, b+h*v) - loss(w-h*u, b-h*v)) / (2*h)


gw, gb = gradient(w, b)
print(f"解析梯度 ({gw:.6f}, {gb:.6f})")
for h in [0.1, 0.01, 1e-5]:
    print(f"h={h:g}  差分 ({diff(1,0,h):.6f}, {diff(0,1,h):.6f})")
assert isclose(gw, diff(1, 0)) and isclose(gb, diff(0, 1))
```

```text
解析梯度 (-0.537883, -0.268941)
h=0.1  差分 (-0.539091, -0.269093)
h=0.01  差分 (-0.537895, -0.268943)
h=1e-05  差分 (-0.537883, -0.268941)
```

::: v-pre
## 3. 固定预算，比较五个单位方向

先预测哪一步损失下降最多。把沿等高线的方向反过来，会发生什么？
:::

<p class="nb-label">In [3]</p>

```python
directions = []
frames = []
for name, a, c in [("只动偏置", 0, 1), ("只动权重", 1, 0), ("沿等高线", 1, -2),
                   ("最陡上升", -2, -1), ("最陡下降", 2, 1)]:
    u, v = a/hypot(a, c), c/hypot(a, c)
    slope = gw*u + gb*v
    value = loss(w+0.1*u, b+0.1*v)
    assert abs(slope-diff(u, v)) < 1e-9
    print(f"{name}  方向导数 {slope:.6f}  新损失 {value:.6f}")
    directions.append((name, u, v, slope, value))
    frames.append(dict(cells=[["方向", name], ["分差变化", f"{0.1*(2*u+v):+.4f}"],
                              ["方向导数", f"{slope:.4f}"], ["新损失", f"{value:.4f}"]],
                       caption=f"{name}，走 0.1 后损失相对起点变化 {value-base:+.5f}。"))
```

```text
只动偏置  方向导数 -0.268941  新损失 0.287335
只动权重  方向导数 -0.537883  新损失 0.263282
沿等高线  方向导数 0.000000  新损失 0.313262
最陡上升  方向导数 0.601371  新损失 0.378479
最陡下降  方向导数 -0.601371  新损失 0.257867
```

::: v-pre
## 4. 缩小步长看一阶误差

沿最陡下降方向走半步，误差大约缩小到几分之一？
:::

<p class="nb-label">In [4]</p>

```python
_, u, v, slope, _ = directions[-1]
for h in [0.1, 0.05, 0.025]:
    error = loss(w+h*u, b+h*v) - (base+h*slope)
    print(f"步长 {h:g}  一阶误差 {error:.7f}")
    assert 0 < error <= 5*h*h/8
```

```text
步长 0.1  一阶误差 0.0047429
步长 0.05  一阶误差 0.0012074
步长 0.025  一阶误差 0.0003045
```

::: v-pre
## 5. 两条坐标轴会漏掉什么

原点处单独定义值为零。比较沿两条坐标轴和对角线靠近原点的结果。
:::

<p class="nb-label">In [5]</p>

```python
def example(x, y):
    return x*y/(x*x+y*y) if x or y else 0.0


for t in [1, 0.1, 0.001]:
    print(f"t={t:g}  横轴 {example(t,0):g}  纵轴 {example(0,t):g}  对角 {example(t,t):g}")
```

```text
t=1  横轴 0  纵轴 0  对角 0.5
t=0.1  横轴 0  纵轴 0  对角 0.5
t=0.001  横轴 0  纵轴 0  对角 0.5
```

[返回《偏导数与梯度》](/math-for-llms/partial-derivatives) · [全书目录](/math-for-llms/)
