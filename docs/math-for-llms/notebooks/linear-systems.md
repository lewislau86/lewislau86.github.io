---
title: "线性方程组（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/linear-systems) · <a href="/math-for-llms/notebooks/linear-systems.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/linear-systems.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 线性方程组

[返回中文讲义](/math-for-llms/linear-systems) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用分数做两行消元

第一行给出两个数之和，第二行给出它们的差。先预测消去第一列后第二行是什么。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F

def solve2(matrix, target):
    rows = [[F(a), F(b), F(c)] for (a, b), c in zip(matrix, target, strict=True)]
    rows.sort(key=lambda row: abs(row[0]), reverse=True)
    (a, b, c), (d, e, f) = rows
    if not a:
        raise ValueError('第一列全零，无法唯一求解')
    pivot, rhs = e - d*b/a, f - d*c/a
    if not pivot:
        raise ValueError('无解' if rhs else '无穷多解')
    v = rhs / pivot
    return (c-b*v)/a, v


u, v = solve2([[1, 1], [1, -1]], [4, 2])
print('解', u, v)
assert solve2([[0, 1], [1, 1]], [1, 4]) == (3, 1)
```

```text
解 3 1
```

::: v-pre
## 2. 同样的系数，改变右端

让第二条方程左侧是第一条的两倍。什么样的右端会出现矛盾？
:::

<p class="nb-label">In [2]</p>

```python
for last in (8, 9):
    try:
        solve2([[1, 1], [2, 2]], [4, last])
    except ValueError as error:
        print('末项', last, error)
```

```text
末项 8 无穷多解
末项 9 无解
```

::: v-pre
## 3. 三次观测拟合两个参数

第三次记录的和比前两项相加多 3。只改第三项和三项共同分担误差，哪种方案的平方损失更小？
:::

<p class="nb-label">In [3]</p>

```python
A = [[1, 0], [0, 1], [1, 1]]
b = [3, 1, 7]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


cols = list(zip(*A))
gram = [[dot(c, d) for d in cols] for c in cols]
fit = solve2(gram, [dot(c, b) for c in cols])
res = [t-dot(row, fit) for row, t in zip(A, b)]
print('拟合参数', *fit, '残差', *res, '平方和', dot(res, res))
assert all(dot(c, res) == 0 for c in cols)
```

```text
拟合参数 4 2 残差 -1 -1 1 平方和 3
```

::: v-pre
## 4. 从精确读数走向最小二乘解

让两个参数各增加 t，检查平方损失和残差的方向。候选只沿一条直线变化。
:::

<p class="nb-label">In [4]</p>

```python
frames = []
for t in (0, 0.5, 1, 1.5, 2):
    guess = (3+t, 1+t)
    err = [target-dot(row, guess) for row, target in zip(A, b)]
    loss = dot(err, err)
    print('增量', t, '平方和', loss)
    assert loss == 3+6*(t-1)**2
    frames.append(dict(cells=[['共同增量', str(t)], ['参数', f'({guess[0]:g}, {guess[1]:g})'],
                              ['和的残差', f'{err[2]:g}'], ['残差平方和', f'{loss:g}']],
                       caption=f'两项读数各差 {-t if t else 0:g}，第三项差 {err[2]:g}。'
                               + ('此处残差与两列都垂直。' if t == 1 else '仍有可消去的误差。')))
```

```text
增量 0 平方和 9
增量 0.5 平方和 4.5
增量 1 平方和 3
增量 1.5 平方和 4.5
增量 2 平方和 9
```

::: v-pre
## 5. 练习：对角线加上惩罚项

把系数的平方和也算入代价。比较参数长度和数据拟合误差，注意二者的取舍。
:::

<p class="nb-label">In [5]</p>

```python
for lam in (0, 1, 3):
    reg = [[v + lam*(i == j) for j, v in enumerate(row)] for i, row in enumerate(gram)]
    w = solve2(reg, [dot(c, b) for c in cols])
    e = [t-dot(row, w) for row, t in zip(A, b)]
    print('惩罚系数', lam, '参数', *w, '拟合误差平方和', dot(e, e))
```

```text
惩罚系数 0 参数 4 2 拟合误差平方和 3
惩罚系数 1 参数 11/4 7/4 拟合误差平方和 55/8
惩罚系数 3 参数 7/4 5/4 拟合误差平方和 141/8
```

[返回《线性方程组》](/math-for-llms/linear-systems) · [全书目录](/math-for-llms/)
