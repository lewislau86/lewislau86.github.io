---
title: "流形上的优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/optimization-on-manifolds) · <a href="/math-for-llms/notebooks/optimization-on-manifolds.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/optimization-on-manifolds.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 流形上的优化

[返回中文讲义](/math-for-llms/optimization-on-manifolds) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, degrees, atan2, isclose
# 目标为 (1, 0)，损失为 1-x。初始点为 (0, 1)。
x, y = 0.0, 1.0
eta = 0.5
chart = "在单位圆上逐步对齐目标向量"
columns = ['轮次', '方向误差', '损失', '切梯度模长']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 在单位圆上逐步对齐目标向量
:::

<p class="nb-label">In [2]</p>

```python
losses = []
for step in range(7):
    gx, gy = -1 + x*x, x*y
    assert abs(x*gx + y*gy) < 1e-12
    losses.append(1-x)
    record([step, f"{degrees(atan2(y,x)):.3f}", f"{1-x:.6f}", f"{hypot(gx,gy):.5f}"],
           f"当前点 ({x:.5f}, {y:.5f})，方向误差以度为单位。")
    if step < 6:
        u, v = x - eta*gx, y - eta*gy
        norm = hypot(u, v)
        x, y = u/norm, v/norm
        assert isclose(hypot(x,y), 1)
```

```text
0  90.000  1.000000  1.00000
1  63.435  0.552786  0.89443
2  39.340  0.226603  0.63392
3  21.754  0.071213  0.37061
4  11.255  0.019233  0.19518
5  5.681  0.004912  0.09900
6  2.848  0.001235  0.04968
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert all(a > b for a,b in zip(losses, losses[1:]))
assert isclose(losses[1], 1-1/5**0.5)
print("六次更新后的损失", round(losses[-1], 7))
```

```text
六次更新后的损失 0.0012349
```

[返回《流形上的优化》](/math-for-llms/optimization-on-manifolds) · [全书目录](/math-for-llms/)
