---
title: "梯度下降（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/gradient-descent) · <a href="/math-for-llms/notebooks/gradient-descent.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/gradient-descent.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 梯度下降

[返回中文讲义](/math-for-llms/gradient-descent) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 一步之前

计算两个坐标的斜率，先猜哪一个坐标会先越过目标。
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose, hypot


def loss(x, y):
    return ((x - 2) ** 2 + 9 * (y - 1) ** 2) / 2


def grad(x, y):
    return x - 2, 9 * (y - 1)


def step(z, rate):
    return tuple(v - rate * g for v, g in zip(z, grad(*z)))


start = (0, 0)
print(f"起点损失 {loss(*start):.6f}  梯度 {grad(*start)}")
```

```text
起点损失 6.500000  梯度 (-2, -9)
```

::: v-pre
## 2. 同一起点的四种步长

逐次保存轨迹。关注纵坐标误差是衰减、反号还是增大。
:::

<p class="nb-label">In [2]</p>

```python
rates = [1 / 9, 0.2, 2 / 9, 0.25]
tracks = []
for rate in rates:
    path = [start]
    for t in range(8):
        path.append(step(path[-1], rate))
        x, y = path[-1]
        assert isclose(x - 2, -2 * (1 - rate) ** (t + 1), abs_tol=1e-12)
        assert isclose(y - 1, -((1 - 9 * rate) ** (t + 1)), abs_tol=1e-12)
    tracks.append(path)
    print(f"步长 {rate:.6f}  一步 {loss(*path[1]):.6f}  八步 {loss(*path[-1]):.6f}")
```

```text
步长 0.111111  一步 1.580247  八步 0.303801
步长 0.200000  一步 4.160000  八步 0.182959
步长 0.222222  一步 5.709877  八步 4.535869
步长 0.250000  一步 8.156250  八步 159.892161
```

::: v-pre
## 3. 观察误差翻转

使用第二条轨迹。每次更新前后，哪个坐标从目标的一边跳到另一边？
:::

<p class="nb-label">In [3]</p>

```python
frames = []
for t, (x, y) in enumerate(tracks[1]):
    frames.append(
        dict(
            cells=[
                ["更新次数", str(t)],
                ["横向误差", f"{x-2:.4f}"],
                ["纵向误差", f"{y-1:.4f}"],
                ["损失", f"{loss(x,y):.5f}"],
            ],
            caption=f"第 {t} 步，纵坐标在目标{'上方' if y>1 else '下方'}，误差绝对值为 {abs(y-1):.4f}。",
        )
    )
    if t <= 3:
        print(f"步 {t}  x={x:.3f}  y={y:.3f}  损失 {loss(x,y):.5f}")
```

```text
步 0  x=0.000  y=0.000  损失 6.50000
步 1  x=0.400  y=1.800  损失 4.16000
步 2  x=0.720  y=0.360  损失 2.66240
步 3  x=0.976  y=1.512  损失 1.70394
```

::: v-pre
## 4. 沿负梯度精确搜索

最优单步学习率由当前梯度决定。核对新梯度与旧梯度正交。
:::

<p class="nb-label">In [4]</p>

```python
gx, gy = grad(*start)
exact = (gx * gx + gy * gy) / (gx * gx + 9 * gy * gy)
z = step(start, exact)
assert abs(sum(a * b for a, b in zip(grad(*z), grad(*start)))) < 1e-12
print(f"精确步长 {exact:.6f}  一步损失 {loss(*z):.6f}")
```

```text
精确步长 0.115962  一步损失 1.571623
```

::: v-pre
## 5. 从大步长开始回溯

每次不满足充分下降就减半，并记录多付出了几次前向计算。
:::

<p class="nb-label">In [5]</p>

```python
def search(z, rate=1.0, c=0.1):
    size = hypot(*grad(*z)) ** 2
    for trial in range(1, 41):
        candidate = step(z, rate)
        if loss(*candidate) <= loss(*z) - c * rate * size:
            return rate, trial, candidate
        rate *= 0.5
    raise RuntimeError("没有找到充分下降的步长")


rate, trials, dest = search(start)
print(f"回溯接受 {rate:g}  试算 {trials} 次  损失 {loss(*dest):.6f}")
```

```text
回溯接受 0.125  试算 4 次  损失 1.601562
```

::: v-pre
## 6. 在相同坐标范围中对照四条更新轨迹

网页滑块只选择前面已计算的学习率。超过同一坐标范围的点裁在边缘并明确标注。
:::

<p class="nb-label">In [6]</p>

```python
lens = dict(
    title="改变学习率，重放同一起点的八次更新",
    figure="gradient-descent-intuition",
    controls=[dict(label="学习率", values=rates, initial=rates[1])],
    scenarios=[],
)


def screen_gd(x, y):
    return [80 + 110 * max(-0.2, min(4.2, x)), 285 - 55 * max(-1.0, min(3.5, y))]


contours = []
from math import cos, sin, pi

for r in [0.5, 1, 1.5, 2]:
    contours.append(
        dict(
            points=[
                [
                    80 + 110 * (2 + r * cos(k * pi / 60)),
                    285 - 55 * (1 + r / 3 * sin(k * pi / 60)),
                ]
                for k in range(121)
            ],
            color="grid",
        )
    )
lens["background"] = contours
for rate, path in zip(rates, tracks):
    fs = []
    for k, (x, y) in enumerate(path):
        cropped = not (-0.2 <= x <= 4.2 and -1 <= y <= 3.5)
        fs.append(
            dict(
                lines=[
                    dict(points=[screen_gd(*pt) for pt in path[: k + 1]], color="blue")
                ],
                dots=[
                    dict(point=screen_gd(2, 1), color="gold"),
                    dict(point=screen_gd(x, y), color="blue"),
                ],
                metrics=[
                    ["更新次数", str(k)],
                    ["损失", f"{loss(x,y):.5f}"],
                    ["真实坐标", f"({x:.3f}, {y:.3f})"],
                ],
                caption=(
                    "已超出统一视窗，位置显示在边界；真实坐标与损失见读数。"
                    if cropped
                    else "橙点为目标，蓝色轨迹从同一起点出发。比较误差是否反号、缩小或增大。"
                ),
            )
        )
    lens["scenarios"].append(dict(params=[rate], frames=fs))
```

[返回《梯度下降》](/math-for-llms/gradient-descent) · [全书目录](/math-for-llms/)
