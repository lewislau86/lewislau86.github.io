---
title: "二阶方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/second-order-methods) · <a href="/math-for-llms/notebooks/second-order-methods.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/second-order-methods.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 二阶方法

[返回中文讲义](/math-for-llms/second-order-methods) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 原点处的二次模型

把损失变化拆成线性收益和弯曲代价。试着把两个方向调换。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, isclose


def dot(u, v):
    return sum(x*y for x, y in zip(u, v, strict=True))


def hv(v):
    return v[0], 9*v[1]


def loss(x, y):
    return ((x-2)**2+9*(y-1)**2)/2


g = (-2, -9)
for d in [(1, 0), (0, 1), (2, 1)]:
    quadratic = dot(d, hv(d))/2
    assert loss(*d) == loss(0, 0)+dot(g, d)+quadratic
    print(f"位移 {d}  线性项 {dot(g,d)}  二次项 {quadratic:g}")
```

```text
位移 (1, 0)  线性项 -2  二次项 0.5
位移 (0, 1)  线性项 -9  二次项 4.5
位移 (2, 1)  线性项 -13  二次项 6.5
```

::: v-pre
## 2. 用线性方程决定两个坐标的步长

只在对角线上添加阻尼。这里的线性系统可按分量求解。
:::

<p class="nb-label">In [2]</p>

```python
def solve(damping):
    return -g[0]/(1+damping), -g[1]/(9+damping)


frames, rows = [], []
for r in [9, 4, 2, 1, 0.5, 0]:
    x, y = solve(r)
    val = loss(x, y)
    rows.append((r, x, y, val))
    print(f"阻尼 {r:g}  步 ({x:.4f}, {y:.4f})  损失 {val:.6f}")
    frames.append(dict(cells=[["阻尼", f"{r:g}"], ["横向步", f"{x:.4f}"],
                              ["纵向步", f"{y:.4f}"], ["新损失", f"{val:.5f}"]],
                       caption=f"从同一个原点解方程，阻尼为 {r:g} 时步长为 {hypot(x,y):.4f}。"))
assert solve(0) == (2, 1)
```

```text
阻尼 9  步 (0.2000, 0.5000)  损失 2.745000
阻尼 4  步 (0.4000, 0.6923)  损失 1.706036
阻尼 2  步 (0.6667, 0.8182)  损失 1.037649
阻尼 1  步 (1.0000, 0.9000)  损失 0.545000
阻尼 0.5  步 (1.3333, 0.9474)  损失 0.234688
阻尼 0  步 (2.0000, 1.0000)  损失 0.000000
```

::: v-pre
## 3. 不展开矩阵，做两次共轭梯度迭代

线性方程右侧取负梯度。残差平方足够小时提前退出，避免除以零。
:::

<p class="nb-label">In [3]</p>

```python
def cg(rhs, product):
    d, residual, p = (0, 0), rhs, rhs
    for k in range(2):
        rr = dot(residual, residual)
        if rr < 1e-24:
            break
        hp = product(p)
        if dot(p, hp) <= 0:
            raise ValueError("方向曲率非正")
        alpha = rr/dot(p, hp)
        d = tuple(a+alpha*b for a, b in zip(d, p))
        residual = tuple(a-alpha*b for a, b in zip(residual, hp))
        beta = dot(residual, residual)/rr
        p = tuple(a+beta*b for a, b in zip(residual, p))
        print(f"迭代 {k+1}  残差范数 {hypot(*residual):.6f}")
    return d


d = cg(tuple(-v for v in g), hv)
assert hypot(d[0]-2, d[1]-1) < 1e-12
```

```text
迭代 1  残差范数 1.811207
迭代 2  残差范数 0.000000
```

::: v-pre
## 4. 方向相同，缩短整步

把完整牛顿步乘上统一系数，对照上面在矩阵里加入阻尼的结果。
:::

<p class="nb-label">In [4]</p>

```python
for scale in [0.25, 0.5, 1]:
    x, y = solve(0)
    print(f"整步比例 {scale:g}  损失 {loss(scale*x,scale*y):.6f}")
```

```text
整步比例 0.25  损失 3.656250
整步比例 0.5  损失 1.625000
整步比例 1  损失 0.000000
```

::: v-pre
## 5. 负曲率反例

尝试从 1 最小化负平方。牛顿步找到驻点，却让目标升高。
:::

<p class="nb-label">In [5]</p>

```python
x = 1
slope, curvature = -2*x, -2
trial = x-slope/curvature
print(f"负平方  原值 {-x*x:g}  牛顿后 {-(trial**2)+0:g}")
assert isclose(trial, 0) and -(trial**2) > -x*x
```

```text
负平方  原值 -1  牛顿后 0
```

[返回《二阶方法》](/math-for-llms/second-order-methods) · [全书目录](/math-for-llms/)
