---
title: "凸优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/convex-optimization) · <a href="/math-for-llms/notebooks/convex-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/convex-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 凸优化

[返回中文讲义](/math-for-llms/convex-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两个读数的平方误差

第一个读数是 x，第二个读数是 3y。先看两个坐标同时偏离 1 时谁贡献得更多。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, isclose

def loss(x, y):
    return ((x-2)**2 + (3*y-3)**2)/2


def grad(x, y):
    return x-2, 9*(y-1)


for z in [(0, 0), (1, 1), (2, 0), (2, 1)]:
    print(f"点 {z}  损失 {loss(*z):.2f}  梯度 {grad(*z)}")
```

```text
点 (0, 0)  损失 6.50  梯度 (-2, -9)
点 (1, 1)  损失 0.50  梯度 (-1, 0)
点 (2, 0)  损失 4.50  梯度 (0, -9)
点 (2, 1)  损失 0.00  梯度 (0, 0)
```

::: v-pre
## 2. 沿线段检查弦和函数

固定两个端点，只移动插值系数。观察函数值与端点损失的加权平均之间的差。
:::

<p class="nb-label">In [2]</p>

```python
def section(t):
    return loss(2*t, t)


def chord(t):
    return (1-t)*section(0) + t*section(1)


frames, rows = [], []
for i in range(9):
    t = i/8
    f, line = section(t), chord(t)
    gap = line-f
    assert isclose(gap, 6.5*t*(1-t))
    rows.append((t, f, line))
    frames.append(dict(cells=[["插值比例", f"{t:g}"], ["函数值", f"{f:.4f}"],
                              ["弦高", f"{line:.4f}"], ["差值", f"{gap:.4f}"]],
                       caption=f"从原点走完 {t:.1%}，弦比曲线高 {gap:.4f}。"))
    if i % 2 == 0:
        print(f"t={t:g}  函数 {f:.4f}  弦 {line:.4f}  差 {gap:.4f}")
```

```text
t=0  函数 6.5000  弦 6.5000  差 0.0000
t=0.25  函数 3.6562  弦 4.8750  差 1.2188
t=0.5  函数 1.6250  弦 3.2500  差 1.6250
t=0.75  函数 0.4062  弦 1.6250  差 1.2188
t=1  函数 0.0000  弦 0.0000  差 0.0000
```

::: v-pre
## 3. 在原点用切平面预报

分别走横向、纵向和斜向，除以平方距离，读回两个曲率边界。
:::

<p class="nb-label">In [3]</p>

```python
gx, gy = grad(0, 0)
for u, v in [(1, 0), (0, 1), (2, 1)]:
    remainder = loss(u, v) - (loss(0, 0)+gx*u+gy*v)
    ratio = 2*remainder/(u*u+v*v)
    assert 1 <= ratio <= 9
    print(f"方向 {(u,v)}  归一化曲率 {ratio:.2f}")
```

```text
方向 (1, 0)  归一化曲率 1.00
方向 (0, 1)  归一化曲率 9.00
方向 (2, 1)  归一化曲率 2.60
```

::: v-pre
## 4. 用梯度夹住最优差距

假装还不知道最优点，利用强凸常数和光滑常数给当前损失差定界。
:::

<p class="nb-label">In [4]</p>

```python
norm2 = gx*gx + gy*gy
gap = loss(0, 0)-loss(2, 1)
print(f"下界 {norm2/18:.6f}  真值 {gap:.6f}  上界 {norm2/2:.6f}")
assert norm2/18 <= gap <= norm2/2
```

```text
下界 4.722222  真值 6.500000  上界 42.500000
```

::: v-pre
## 5. 对照没有有限最小点的凸函数

让甲的分差越来越大。看负对数损失不断变小，却始终保持正值。
:::

<p class="nb-label">In [5]</p>

```python
for g in (0, 2, 4, 8):
    print(f"分差 {g}  单条损失 {log1p(exp(-g)):.6f}")
```

```text
分差 0  单条损失 0.693147
分差 2  单条损失 0.126928
分差 4  单条损失 0.018150
分差 8  单条损失 0.000335
```

[返回《凸优化》](/math-for-llms/convex-optimization) · [全书目录](/math-for-llms/)
