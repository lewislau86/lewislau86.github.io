---
title: "矩阵分解（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/matrix-decompositions) · <a href="/math-for-llms/notebooks/matrix-decompositions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/matrix-decompositions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 矩阵分解

[返回中文讲义](/math-for-llms/matrix-decompositions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先做一次带换行的 LU

首元素为零但矩阵可逆。比较换行前后的首主元，记得同步交换右端。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, sqrt, copysign
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

def lu2(M):
    order = sorted(range(2), key=lambda i: -abs(M[i][0]))
    (a, b), (c, d) = (M[i] for i in order)
    if not a:
        raise ValueError("第一列无主元")
    m = c/a
    if not d-m*b:
        raise ValueError("第二列无主元")
    return order, ((1, 0), (m, 1)), ((a, b), (0, d-m*b))

order, L, U = lu2(((0, 1), (2, 1)))
print("行号", order, "上三角", U)
```

```text
行号 [1, 0] 上三角 ((2, 1), (0, 1.0))
```

::: v-pre
## 2. 一次分解，反复代入

固定系数矩阵，按同一顺序排列每个右端。
:::

<p class="nb-label">In [2]</p>

```python
def solve_lower(L, y):
    a = y[0]/L[0][0]
    return a, (y[1]-L[1][0]*a)/L[1][1]

def solve_upper(U, y):
    b = y[1]/U[1][1]
    return (y[0]-U[0][1]*b)/U[0][0], b

def solve_lu(y):
    return solve_upper(U, solve_lower(L, [y[i] for i in order]))

for rhs in [(1, 7), (2, 10)]:
    print("右端", rhs, "解", solve_lu(rhs))
```

```text
右端 (1, 7) 解 (3.0, 1.0)
右端 (2, 10) 解 (4.0, 2.0)
```

::: v-pre
## 3. 在增广矩阵上做两次 Householder 反射

只反射第 k 行及其下方的部分，对最后一列做同样的运算。
:::

<p class="nb-label">In [3]</p>

```python
A = ((1, 0), (0, 1), (1, 1))
z = (3, 1, 7)
def reduce_qr(A, z):
    rows = [list(row)+[v] for row, v in zip(A, z, strict=True)]
    history = []
    for k in range(len(A[0])):
        u = [row[k] for row in rows[k:]]
        length = hypot(*u)
        if length == 0:
            raise ValueError("本例要求满列秩")
        u[0] += copysign(length, u[0])
        for j in range(k, len(rows[0])):
            scale = 2*dot(u, [row[j] for row in rows[k:]])/dot(u, u)
            for row, v in zip(rows[k:], u):
                row[j] -= scale*v
        history.append([row[:] for row in rows])
    return history

steps = reduce_qr(A, z)
T = steps[-1]
fit = solve_upper(T[:2], [row[-1] for row in T[:2]])
print("QR 解", tuple(round(v, 5) for v in fit))
print("末项平方", round(T[-1][-1]**2, 5))
```

```text
QR 解 (4.0, 2.0)
末项平方 3.0
```

::: v-pre
## 4. 用正规方程与 Cholesky 复算

两条路线都应回到同一个输入。本例的三角因子由第 3.7 节推得。
:::

<p class="nb-label">In [4]</p>

```python
cols = tuple(zip(*A))
G = tuple(mv(cols, col) for col in cols)
a = sqrt(G[0][0])
c = G[1][0]/a
C = ((a, 0), (c, sqrt(G[1][1]-c*c)))
normal = solve_upper(tuple(zip(*C)), solve_lower(C, mv(cols, z)))
print("正规方程解", tuple(round(t, 5) for t in normal))
print("回代", tuple(round(t, 5) for t in mv(A, normal)))
```

```text
正规方程解 (4.0, 2.0)
回代 (4.0, 2.0, 6.0)
```

::: v-pre
## 5. 记录消元前后的读数

第三行系数归零后，右端留下的数对应无法消去的残差。
:::

<p class="nb-label">In [5]</p>

```python
frames = []
for k, rows in enumerate([[list(row)+[t] for row, t in zip(A, z)], *steps]):
    a, b, c = rows[-1]
    print("反射次数", k, "末行", [round(t, 5)+0.0 for t in rows[-1]])
    frames.append(dict(cells=[["反射次数", str(k)], ["末行第一列", f"{abs(a):.4f}"],
                              ["末行第二列", f"{abs(b):.4f}"], ["末行右端", f"{abs(c):.4f}"]],
                       caption=f"完成 {k} 次反射。表中显示绝对值，留意最后一行的系数。"))
```

```text
反射次数 0 末行 [1.0, 1.0, 7.0]
反射次数 1 末行 [0.0, 0.70711, 2.82843]
反射次数 2 末行 [0.0, 0.0, 1.73205]
```

[返回《矩阵分解》](/math-for-llms/matrix-decompositions) · [全书目录](/math-for-llms/)
