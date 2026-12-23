---
title: "流形（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/manifolds) · <a href="/math-for-llms/notebooks/manifolds.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/manifolds.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 流形

[返回中文讲义](/math-for-llms/manifolds) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import sin, cos, hypot, isclose
# 从 (1, 0) 沿单位圆逆时针转动，角度用弧度。
angles = [1 / 2**k for k in range(6)]
chart = "比较切线近似与圆上的真实位置"
columns = ['转角', '线性预测长度', '位置误差', '误差除以角度平方']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 比较切线近似与圆上的真实位置
:::

<p class="nb-label">In [2]</p>

```python
ratios = []
for h in angles:
    x, y = cos(h), sin(h)
    error = hypot(x - 1, y - h)
    ratio = error / h**2
    ratios.append(ratio)
    record([h, f"{hypot(1,h):.6f}", f"{error:.7f}", f"{ratio:.6f}"],
           f"圆上坐标为 ({x:.5f}, {y:.5f})，切线上为 (1, {h})。")
```

```text
1.0  1.414214  0.4862648  0.486265
0.5  1.118034  0.1241344  0.496537
0.25  1.030776  0.0311958  0.499133
0.125  1.007782  0.0078091  0.499783
0.0625  1.001951  0.0019529  0.499946
0.03125  1.000488  0.0004883  0.499986
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert all(isclose(hypot(cos(h), sin(h)), 1) for h in angles)
assert abs(ratios[-1] - 0.5) < 0.0001
print("最小角度下的二阶系数", round(ratios[-1], 5))
```

```text
最小角度下的二阶系数 0.49999
```

[返回《流形》](/math-for-llms/manifolds) · [全书目录](/math-for-llms/)
