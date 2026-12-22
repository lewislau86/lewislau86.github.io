---
title: "优化景观（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/optimization-landscape) · <a href="/math-for-llms/notebooks/optimization-landscape.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/optimization-landscape.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 优化景观

[返回中文讲义](/math-for-llms/optimization-landscape) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把一个权重拆成两个因子

两个标量层的乘积要拟合目标 2。先在原点和几组等价解处算梯度。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, isclose, sqrt

def loss(u, v):
    return (u*v-2)**2/2


def grad(u, v):
    return v*(u*v-2), u*(u*v-2)


def hessian(u, v):
    return v*v, 2*u*v-2, u*u


for z in [(0, 0), (1, 2), (2, 1), (-1, -2)]:
    print(f"点 {z}  损失 {loss(*z):g}  梯度范数 {hypot(*grad(*z)):g}")
```

```text
点 (0, 0)  损失 2  梯度范数 0
点 (1, 2)  损失 0  梯度范数 0
点 (2, 1)  损失 0  梯度范数 0
点 (-1, -2)  损失 0  梯度范数 0
```

::: v-pre
## 2. 在原点取两个截面

先看坐标轴，再沿两条对角线走。观察相同距离产生的相反变化。
:::

<p class="nb-label">In [2]</p>

```python
rows = []
for t in [i/4 for i in range(-6, 7)]:
    rows.append((t, loss(t, t), loss(t, -t)))
    assert loss(t, 0) == 2
    if t in (0, 0.5, 1):
        print(f"t={t:g}  同向 {loss(t,t):.5f}  反向 {loss(t,-t):.5f}")
```

```text
t=0  同向 2.00000  反向 2.00000
t=0.5  同向 1.53125  反向 2.53125
t=1  同向 0.50000  反向 4.50000
```

::: v-pre
## 3. 轻推一下再做梯度下降

用同一个学习率观察原点和正对角线上的小扰动。两个参数保持相等。
:::

<p class="nb-label">In [3]</p>

```python
u = v = 0.05
frames, trace = [], []
for k in range(13):
    gu, gv = grad(u, v)
    trace.append((k, u, v, loss(u, v)))
    if k % 2 == 0:
        print(f"步 {k}  乘积 {u*v:.6f}  损失 {loss(u,v):.6f}")
        frames.append(dict(cells=[["步数", str(k)], ["两个因子", f"{u:.5f}"],
                                  ["乘积", f"{u*v:.5f}"], ["损失", f"{loss(u,v):.5f}"]],
                           caption=f"第 {k} 步，两个参数各自的梯度为 {gu:.6f}。"))
    u, v = u-0.2*gu, v-0.2*gv
assert all(row[1] == row[2] for row in trace)
```

```text
步 0  乘积 0.002500  损失 1.995003
步 2  乘积 0.009584  损失 1.980878
步 4  乘积 0.036520  损失 1.927627
步 6  乘积 0.136039  损失 1.737175
步 8  乘积 0.466359  损失 1.176028
步 10  乘积 1.225882  损失 0.299630
步 12  乘积 1.882359  损失 0.006920
```

::: v-pre
## 4. 保持预测不变，改变曲率

在乘积为 2 的解上，海森矩阵的行列式为零，另一个特征值等于迹。
:::

<p class="nb-label">In [4]</p>

```python
for u in (0.25, 1, sqrt(2), 2, 8):
    v = 2/u
    a, b, c = hessian(u, v)
    assert isclose(a*c, b*b)
    print(f"因子 ({u:.4f}, {v:.4f})  最大特征值 {a+c:.4f}")
```

```text
因子 (0.2500, 8.0000)  最大特征值 64.0625
因子 (1.0000, 2.0000)  最大特征值 5.0000
因子 (1.4142, 1.4142)  最大特征值 4.0000
因子 (2.0000, 1.0000)  最大特征值 5.0000
因子 (8.0000, 0.2500)  最大特征值 64.0625
```

::: v-pre
## 5. 直线与弯曲路径

从 (1,2) 到 (2,1)，比较线性插值与保持乘积不变的路径。
:::

<p class="nb-label">In [5]</p>

```python
for t in (0, 0.25, 0.5, 0.75, 1):
    u = 1+t
    print(f"比例 {t:g}  直线 {loss(u,2-t):.6f}  曲线 {loss(u,2/u):.6f}")
```

```text
比例 0  直线 0.000000  曲线 0.000000
比例 0.25  直线 0.017578  曲线 0.000000
比例 0.5  直线 0.031250  曲线 0.000000
比例 0.75  直线 0.017578  曲线 0.000000
比例 1  直线 0.000000  曲线 0.000000
```

[返回《优化景观》](/math-for-llms/optimization-landscape) · [全书目录](/math-for-llms/)
