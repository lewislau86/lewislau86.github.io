---
title: "向量与空间（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/vectors) · <a href="/math-for-llms/notebooks/vectors.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/vectors.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 向量与空间

[返回中文讲义](/math-for-llms/vectors) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从两个分量读出三种长度

把两个特征看成平面上的坐标。沿网格走、沿直线走、只数最大的偏移，分别会得到多长？
:::

<p class="nb-label">In [1]</p>

```python
from math import dist, hypot, isclose

x = (3, 1)
u = (1, 1)


def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))


print('三种范数', sum(map(abs, x)), round(hypot(*x), 5), max(map(abs, x)))
assert isclose(hypot(*x)**2, dot(x, x))
```

```text
三种范数 4 3.16228 3
```

::: v-pre
## 2. 同一个查询，用点积和余弦排两次序

一个键与查询完全同向，另一个键更长。预测两个指标分别选谁。
:::

<p class="nb-label">In [2]</p>

```python
def cosine(a, b):
    if not hypot(*a) or not hypot(*b):
        raise ValueError('零向量没有方向')
    return dot(a, b) / (hypot(*a)*hypot(*b))


keys = [x, (4, 4), (-3, -1)]
for k in keys:
    print(k, '点积', dot(x, k), '余弦', round(cosine(x, k), 5))
assert max(keys, key=lambda k: dot(x, k)) != max(keys, key=lambda k: cosine(x, k))
```

```text
(3, 1) 点积 10 余弦 1.0
(4, 4) 点积 16 余弦 0.89443
(-3, -1) 点积 -10 余弦 -1.0
```

::: v-pre
## 3. 把输入分成平行和垂直两部分

先猜投影落在直线 y = x 的哪一点。用点积和勾股关系检查结果。
:::

<p class="nb-label">In [3]</p>

```python
alpha = dot(x, u) / dot(u, u)
p = tuple(alpha*i for i in u)
r = tuple(a-b for a, b in zip(x, p))
print('投影', p, '残差', r, '正交检查', dot(r, u))
assert isclose(dot(r, u), 0, abs_tol=1e-12)
assert isclose(dot(x, x), dot(p, p) + dot(r, r))
```

```text
投影 (2.0, 2.0) 残差 (1.0, -1.0) 正交检查 0.0
```

::: v-pre
## 4. 沿直线滑动，找最短距离

仔细看残差与方向的点积如何变号。在最短距离处它应该等于多少？
:::

<p class="nb-label">In [4]</p>

```python
frames = []
for t in (0, 1, 1.5, 2, 2.5, 3, 4):
    y = tuple(t*i for i in u)
    err = tuple(a-b for a, b in zip(x, y))
    sq = dot(err, err)
    assert isclose(sq, dist(x, y)**2)
    print(t, sq, dot(err, u))
    frames.append(dict(cells=[['系数 t', str(t)], ['候选点', str(y)],
                              ['距离平方', f'{sq:g}'], ['残差点积', f'{dot(err, u):g}']],
                       caption=f'沿 (1, 1) 走到 t = {t}。' +
                       ('残差垂直于直线。' if t == alpha else '向投影点靠近还能缩短距离。')))
```

```text
0 10 4
1 4 2
1.5 2.5 1.0
2 2 0
2.5 2.5 -1.0
3 4 -2
4 10 -4
```

::: v-pre
## 5. 练习：把方向向量放大，检查投影是否移动

将方向改成两倍或反向。比较系数和投影点，解释哪个量依赖于基向量的选择。
:::

<p class="nb-label">In [5]</p>

```python
for scale in (2, -1, 0.5):
    v = tuple(scale*i for i in u)
    k = dot(x, v)/dot(v, v)
    projected = tuple(k*i for i in v)
    assert projected == p
    print('方向', v, '系数', k, '投影', projected)
```

```text
方向 (2, 2) 系数 1.0 投影 (2.0, 2.0)
方向 (-1, -1) 系数 -2.0 投影 (2.0, 2.0)
方向 (0.5, 0.5) 系数 4.0 投影 (2.0, 2.0)
```

[返回《向量与空间》](/math-for-llms/vectors) · [全书目录](/math-for-llms/)
