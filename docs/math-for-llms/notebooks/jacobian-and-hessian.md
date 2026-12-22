---
title: "雅可比矩阵与海森矩阵（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/jacobian-and-hessian) · <a href="/math-for-llms/notebooks/jacobian-and-hessian.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/jacobian-and-hessian.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 雅可比矩阵与海森矩阵

[返回中文讲义](/math-for-llms/jacobian-and-hessian) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两个参数，两个概率

先看每一列的和。甲的概率增加时，乙的概率必须减少多少？
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, isclose


def loss(w, b):
    g = 2*w+b
    return max(-g, 0) + log1p(exp(-abs(g)))


w, b = 1.0, -1.0
p = exp(-loss(w, b))
q = p*(1-p)
J = ((2*q, q), (-2*q, -q))
H = ((4*q, 2*q), (2*q, q))
for name, matrix in [("J", J), ("H", H)]:
    for x, y in matrix:
        print(f"{name}  {x: .6f}  {y: .6f}")
```

```text
J   0.393224   0.196612
J  -0.393224  -0.196612
H   0.786448   0.393224
H   0.393224   0.196612
```

::: v-pre
## 2. 向前送一个扰动，向后传一组权重

用甲的负对数损失给两个概率加权。把方向换成 (1,-2) 再检查内积。
:::

<p class="nb-label">In [2]</p>

```python
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


v, u = (1, 0), (-1/p, 0)
jv = tuple(dot(row, v) for row in J)
grad = tuple(dot(col, u) for col in zip(*J))
print("Jv", *(f"{a:.6f}" for a in jv))
print("转置乘 u", *(f"{a:.6f}" for a in grad))
assert isclose(dot(u, jv), dot(grad, v), abs_tol=1e-12)
```

```text
Jv 0.393224 -0.393224
转置乘 u -0.537883 -0.268941
```

::: v-pre
## 3. 只算海森矩阵在一个方向上的作用

对照显式矩阵乘法。沿等高线走，返回的两个分量会同时消失吗？
:::

<p class="nb-label">In [3]</p>

```python
def hvp(v):
    scale = q*(2*v[0]+v[1])
    return 2*scale, scale


for direction in [(1, -2), (2, 1), (1, 0)]:
    hv = hvp(direction)
    assert all(isclose(x, dot(row, direction)) for x, row in zip(hv, H))
    print(f"方向 {direction}  Hv ({hv[0]:.6f}, {hv[1]:.6f})")
```

```text
方向 (1, -2)  Hv (0.000000, 0.000000)
方向 (2, 1)  Hv (1.966119, 0.983060)
方向 (1, 0)  Hv (0.786448, 0.393224)
```

::: v-pre
## 4. 将真实损失与两种预测对齐

保持偏置不动，把权重增量从 0.4 连续减半。观察两列误差的缩小速度。
:::

<p class="nb-label">In [4]</p>

```python
frames, rows = [], []
for h in [0.4, 0.2, 0.1, 0.05, 0.025]:
    actual = loss(w+h, b)
    linear = loss(w, b) + grad[0]*h
    quadratic = linear + 0.5*H[0][0]*h*h
    err1, err2 = abs(actual-linear), abs(actual-quadratic)
    rows.append((h, actual, linear, quadratic))
    print(f"h={h:g}  真值 {actual:.6f}  一阶 {linear:.6f}  二阶 {quadratic:.6f}")
    frames.append(dict(cells=[["权重增量", f"{h:g}"], ["真实损失", f"{actual:.6f}"],
                              ["一阶误差", f"{err1:.6f}"], ["二阶误差", f"{err2:.6f}"]],
                       caption=f"权重增加 {h:g}，补上曲率后，绝对误差缩小到原来的 {err2/err1:.2%}。"))
```

```text
h=0.4  真值 0.152978  一阶 0.098109  二阶 0.161024
h=0.2  真值 0.220417  一阶 0.205685  二阶 0.221414
h=0.1  真值 0.263282  一阶 0.259473  二阶 0.263406
h=0.05  真值 0.287335  一阶 0.286368  二阶 0.287351
h=0.025  真值 0.300058  一阶 0.299815  二阶 0.300060
```

::: v-pre
## 5. 用损失的四个角核对混合偏导

从两行函数值中分别估算权重斜率，再沿偏置方向作差。
:::

<p class="nb-label">In [5]</p>

```python
h = 1e-4
cross = (loss(w+h, b+h)-loss(w-h, b+h)-loss(w+h, b-h)+loss(w-h, b-h))/(4*h*h)
print(f"混合偏导  差分 {cross:.6f}  解析 {H[0][1]:.6f}")
assert abs(cross-H[0][1]) < 1e-7
```

```text
混合偏导  差分 0.393224  解析 0.393224
```

[返回《雅可比矩阵与海森矩阵》](/math-for-llms/jacobian-and-hessian) · [全书目录](/math-for-llms/)
