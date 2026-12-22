---
title: "行列式（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/determinants) · <a href="/math-for-llms/notebooks/determinants.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/determinants.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 行列式

[返回中文讲义](/math-for-llms/determinants) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两条边围成多大面积

固定第一列为 (1, 1)，沿竖直方向移动第二列的终点。注意方向在何处翻转。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, isclose, isfinite, log, prod

def det2(M):
    (a, b), (c, d) = M
    return a*d - b*c


frames, shapes = [], []
for t in (-1, 0, 0.5, 1, 1.5, 2, 3):
    M = [[1, 1], [1, t]]
    det = det2(M)
    direction = '正向' if det > 0 else ('反向' if det < 0 else '共线')
    print(t, det, abs(det), direction)
    shapes.append((t, det))
    frames.append(dict(cells=[['第二列末项', str(t)], ['行列式', str(det)],
                              ['面积', str(abs(det))], ['方向', direction]],
                       caption=f'第二条边是 (1, {t})。' +
                       ('两列重合，面积消失。' if det == 0 else '面积取绝对值，方向看符号。')))
```

```text
-1 -2 2 反向
0 -1 1 反向
0.5 -0.5 0.5 反向
1 0 0 共线
1.5 0.5 0.5 正向
2 1 1 正向
3 2 2 正向
```

::: v-pre
## 2. 交换、缩放、加倍相加

矩阵取自上一节的正规方程。只改变一行，观察行列式的变化。
:::

<p class="nb-label">In [2]</p>

```python
G = [[2, 1], [1, 2]]
a, b = G
swapped = [b, a]
scaled = [[3*x for x in a], b]
sheared = [a, [y - x/2 for x, y in zip(a, b)]]
print('原值、换行、单行乘三、消元', *(det2(X) for X in (G, swapped, scaled, sheared)))
assert det2(G) == sheared[0][0]*sheared[1][1]
```

```text
原值、换行、单行乘三、消元 3 -3 9 3.0
```

::: v-pre
## 3. 带换行的消元，分开保存符号与对数

第一项为零，先选主元。为什么交换行时必须把符号翻转？
:::

<p class="nb-label">In [3]</p>

```python
def slogdet(M):
    rows = [list(map(float, row)) for row in M]
    n = len(rows)
    if any(len(row) != n for row in rows):
        raise ValueError('需要方阵')
    sign, total = 1, 0.0
    for k in range(n):
        i = max(range(k, n), key=lambda i: abs(rows[i][k]))
        if rows[i][k] == 0:
            return 0, -float('inf')
        if i != k:
            rows[i], rows[k] = rows[k], rows[i]
            sign *= -1
        pivot = rows[k][k]
        sign *= 1 if pivot > 0 else -1
        total += log(abs(pivot))
        for i in range(k+1, n):
            ratio = rows[i][k]/pivot
            for j in range(k+1, n):
                rows[i][j] -= ratio*rows[k][j]
    return sign, total


H = [[0, 2, 0], [1, 1, 0], [0, 0, 3]]
sign, total = slogdet(H)
assert isclose(sign*exp(total), -6)
assert slogdet([[1, 1], [1, 1]])[0] == 0
print('符号', sign, '对数绝对值', round(total, 6))
```

```text
符号 -1 对数绝对值 1.791759
```

::: v-pre
## 4. 对角连乘与对数累加

按常见的双精度计算。比较维度 1000 和 2000，先判断在哪一行真正越界。
:::

<p class="nb-label">In [4]</p>

```python
for n in (1000, 2000):
    for k in (2.0, 0.5):
        raw = prod([k]*n)
        print(n, k, '有限且非零', isfinite(raw) and raw != 0, '对数', round(n*log(k), 4))
```

```text
1000 2.0 有限且非零 True 对数 693.1472
1000 0.5 有限且非零 True 对数 -693.1472
2000 2.0 有限且非零 False 对数 1386.2944
2000 0.5 有限且非零 False 对数 -1386.2944
```

::: v-pre
## 5. 练习：同样的行列式，谁对扰动更敏感

保持面积不变，把一个方向放大、另一个方向缩小。对第二个读数增加相同的误差。
:::

<p class="nb-label">In [5]</p>

```python
for k in (1, 10, 1000):
    D = [[k, 0], [0, 1/k]]
    assert isclose(det2(D), 1)
    print('伸缩', k, '第二个解分量的变化', 0.001*k, '条件数', k*k)
```

```text
伸缩 1 第二个解分量的变化 0.001 条件数 1
伸缩 10 第二个解分量的变化 0.01 条件数 100
伸缩 1000 第二个解分量的变化 1.0 条件数 1000000
```

[返回《行列式》](/math-for-llms/determinants) · [全书目录](/math-for-llms/)
