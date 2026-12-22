---
title: "向量空间与子空间（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/subspaces) · <a href="/math-for-llms/notebooks/subspaces.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/subspaces.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 向量空间与子空间

[返回中文讲义](/math-for-llms/subspaces) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 确定哪些输出可以到达

取上一节矩阵的前两列。用第三项等于前两项之和这条规则判断向量能否到达。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, isclose

a, b = (1, 0, 1), (0, 1, 1)
normal = (-1, -1, 1)
target = (3, 1, 7)


def dot(x, y):
    return sum(u*v for u, v in zip(x, y, strict=True))


def combine(c, x, d, y):
    return tuple(c*u+d*v for u, v in zip(x, y, strict=True))


for z in (a, b, combine(3, a, 1, b), target):
    print(z, '法向分量的点积', dot(z, normal))
```

```text
(1, 0, 1) 法向分量的点积 0
(0, 1, 1) 法向分量的点积 0
(3, 1, 4) 法向分量的点积 0
(3, 1, 7) 法向分量的点积 3
```

::: v-pre
## 2. 沿法向移回平面

从目标中减去法向分量。对照线性方程组一节，检查最近点与残差能否同时对上。
:::

<p class="nb-label">In [2]</p>

```python
def project(z):
    scale = dot(z, normal)/dot(normal, normal)
    return combine(1, z, -scale, normal)


p = project(target)
residual = combine(1, target, -1, p)
print('投影', p, '残差', residual)
assert project(p) == p and dot(p, normal) == 0
assert dot(a, residual) == dot(b, residual) == 0
```

```text
投影 (4.0, 2.0, 6.0) 残差 (-1.0, -1.0, 1.0)
```

::: v-pre
## 3. 用两条正交基再次计算

从第二条基向量中去掉第一条的分量，再把两条向量都缩成单位长度。
:::

<p class="nb-label">In [3]</p>

```python
def unit(v):
    length = hypot(*v)
    if not length:
        raise ValueError('零向量无法归一化')
    return tuple(x/length for x in v)


v = combine(1, b, -dot(a, b)/dot(a, a), a)
q1, q2 = unit(a), unit(v)
recovered = combine(dot(target, q1), q1, dot(target, q2), q2)
assert all(isclose(x, y) for x, y in zip(recovered, p))
print('正交化后', v, '两基点积', dot(q1, q2))
print('重建', [round(x, 6) for x in recovered])
```

```text
正交化后 (-0.5, 1.0, 0.5) 两基点积 0.0
重建 [4.0, 2.0, 6.0]
```

::: v-pre
## 4. 沿不可见的方向移动输入

给二列矩阵加上第三列 a+b。输入加上零空间向量的倍数，跟踪输出是否变化。
:::

<p class="nb-label">In [4]</p>

```python
def forward(x):
    u, v, w = x
    return (u+w, v+w, u+v+2*w)


x0 = (4, 2, 0)
frames = []
for t in (-2, -1, 0, 1, 2, 3):
    x = combine(1, x0, t, normal)
    y = forward(x)
    assert y == p
    print(t, x, y, dot(x, x))
    frames.append(dict(cells=[['自由参数', str(t)], ['输入', str(x)], ['输出', str(y)],
                              ['输入长度平方', str(dot(x, x))]],
                       caption=f'在同一组解中走到 t = {t}。输出不变，输入与零空间方向的点积为 {dot(x, normal)}。'))
```

```text
-2 (6, 4, -2) (4, 2, 6) 56
-1 (5, 3, -1) (4, 2, 6) 35
0 (4, 2, 0) (4, 2, 6) 20
1 (3, 1, 1) (4, 2, 6) 11
2 (2, 0, 2) (4, 2, 6) 8
3 (1, -1, 3) (4, 2, 6) 11
```

::: v-pre
## 5. 练习：在所有解里挑长度最短的一个

把任意解沿零空间方向的分量去掉。对这个对称矩阵，输入侧与输出侧恰好用同一法向。
:::

<p class="nb-label">In [5]</p>

```python
shortest = project(x0)
assert forward(shortest) == p
assert dot(shortest, normal) == 0
print('最短解', shortest, '长度平方', dot(shortest, shortest))
```

```text
最短解 (2.0, 0.0, 2.0) 长度平方 8.0
```

[返回《向量空间与子空间》](/math-for-llms/subspaces) · [全书目录](/math-for-llms/)
