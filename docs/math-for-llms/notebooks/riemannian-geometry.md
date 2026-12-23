---
title: "黎曼几何（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/riemannian-geometry) · <a href="/math-for-llms/notebooks/riemannian-geometry.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/riemannian-geometry.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 黎曼几何

[返回中文讲义](/math-for-llms/riemannian-geometry) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import radians, cos, pi, isclose
delta = radians(60)
chart = "同样的经度变化，在不同纬度走多远"
columns = ['纬度', '纬圈半径', '经度度量系数', '纬圈弧长']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同样的经度变化，在不同纬度走多远
:::

<p class="nb-label">In [2]</p>

```python
lengths = {}
for latitude in (0, 30, 45, 60, 75, 89):
    radius = cos(radians(latitude))
    g = radius**2
    arc = g**0.5 * delta
    lengths[latitude] = arc
    record([latitude, f"{radius:.5f}", f"{g:.5f}", f"{arc:.5f}"],
           f"沿纬圈走 60 度，占这一圈的六分之一。纬圈周长为 {2*pi*radius:.5f}。")
```

```text
0  1.00000  1.00000  1.04720
30  0.86603  0.75000  0.90690
45  0.70711  0.50000  0.74048
60  0.50000  0.25000  0.52360
75  0.25882  0.06699  0.27103
89  0.01745  0.00030  0.01828
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert isclose(lengths[0], pi/3)
assert isclose(lengths[60], pi/6)
print("北纬 60 度与赤道的长度比", round(lengths[60]/lengths[0], 4))
```

```text
北纬 60 度与赤道的长度比 0.5
```

[返回《黎曼几何》](/math-for-llms/riemannian-geometry) · [全书目录](/math-for-llms/)
