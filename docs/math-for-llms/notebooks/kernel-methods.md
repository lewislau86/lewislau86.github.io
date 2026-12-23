---
title: "核方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/kernel-methods) · <a href="/math-for-llms/notebooks/kernel-methods.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/kernel-methods.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 核方法

[返回中文讲义](/math-for-llms/kernel-methods) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用两种方式计算同一张表

在三个点上分别做特征点积和核计算。试着去掉根号 2，检查哪一项变了。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, sqrt, isclose

x = [-1, 0, 1]
y = [1, 0, 1]


def phi(t):
    return [1, sqrt(2)*t, t*t]


def kernel(a, b):
    return (1 + a*b)**2


def dot(a, b):
    return sum(u*v for u, v in zip(a, b, strict=True))


K = [[kernel(a, b) for b in x] for a in x]
for a, row in zip(x, K):
    assert all(isclose(k, dot(phi(a), phi(b)), abs_tol=1e-12) for k, b in zip(row, x))
    print(row)
```

```text
[4, 1, 0]
[1, 1, 1]
[0, 1, 4]
```

::: v-pre
## 2. 用三角分解解核岭方程

只给对角线加正则项。下面的求解器要求输入为实对称正定矩阵。
:::

<p class="nb-label">In [2]</p>

```python
def solve_spd(A, b):
    n = len(b)
    L = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            t = A[i][j] - dot(L[i][:j], L[j][:j])
            L[i][j] = sqrt(t) if i == j else t/L[j][j]
    u = []
    for i in range(n):
        u.append((b[i] - dot(L[i][:i], u))/L[i][i])
    a = [0.0]*n
    for i in reversed(range(n)):
        a[i] = (u[i] - sum(L[j][i]*a[j] for j in range(i+1, n)))/L[i][i]
    return a


def ridge(lam):
    A = [[k + (lam if i == j else 0) for j, k in enumerate(row)]
         for i, row in enumerate(K)]
    alpha = solve_spd(A, y)
    assert all(isclose(dot(row, alpha), t, abs_tol=1e-12) for row, t in zip(A, y))
    return alpha


def predict(alpha, t):
    return dot(alpha, [kernel(a, t) for a in x])


lam = 1.0
alpha = ridge(lam)
print("核系数", [round(a, 5) for a in alpha])
print("训练点预测", [round(predict(alpha, t), 5) for t in x])
```

```text
核系数 [0.25, -0.25, 0.25]
训练点预测 [0.75, 0.25, 0.75]
```

::: v-pre
## 3. 沿正则化路径读出新点

固定核和三个训练点。先看正则很强时的预测，再逐步减小惩罚。
:::

<p class="nb-label">In [3]</p>

```python
probe = 0.5
frames = []
for strength in (10, 3, 1, 0.1, 0.01, 0):
    a = ridge(strength)
    preds = [predict(a, t) for t in x]
    sse = sum((p-t)**2 for p, t in zip(preds, y))
    penalty = dot(a, preds)
    estimate = predict(a, probe)
    print(f"λ={strength:g}  预测 {estimate:.5f}  训练平方和 {sse:.5f}  范数平方 {penalty:.5f}")
    frames.append(dict(cells=[["正则系数", f"{strength:g}"], [f"在 {probe:g} 处", f"{estimate:.5f}"],
                              ["训练平方和", f"{sse:.5f}"], ["函数范数平方", f"{penalty:.5f}"]],
                       caption=f"λ = {strength:g} 时，中间训练点的预测为 {preds[1]:.5f}。"))
```

```text
λ=10  预测 0.16776  训练平方和 1.06475  范数平方 0.03826
λ=3  预测 0.30769  训练平方和 0.47929  范数平方 0.14793
λ=1  预测 0.37500  训练平方和 0.18750  范数平方 0.31250
λ=0.1  预测 0.29880  训练平方和 0.01019  范数平方 0.77459
λ=0.01  预测 0.25609  训练平方和 0.00014  范数平方 0.97095
λ=0  预测 0.25000  训练平方和 0.00000  范数平方 1.00000
```

::: v-pre
## 4. 在核矩阵上做中心化

减去行均值和列均值，再补回总均值。核对线性方向和弯曲方向的特征值。
:::

<p class="nb-label">In [4]</p>

```python
means = [sum(row)/len(row) for row in K]
grand = sum(means)/len(means)
Kc = [[k - m - n + grand for k, n in zip(row, means)] for row, m in zip(K, means)]
assert all(abs(sum(row)) < 1e-12 for row in Kc)
for name, v in [("线性", [-1, 0, 1]), ("弯曲", [1, -2, 1])]:
    kv = [dot(row, v) for row in Kc]
    eig = dot(v, kv)/dot(v, v)
    assert all(isclose(a, eig*b, abs_tol=1e-12) for a, b in zip(kv, v))
    print(f"{name}方向特征值 {eig:.5f}")
```

```text
线性方向特征值 4.00000
弯曲方向特征值 0.66667
```

::: v-pre
## 5. 用一个地标近似高斯核

只保留原点作地标。观察带宽变大时，对左端点自身相似度的估计有何变化。
:::

<p class="nb-label">In [5]</p>

```python
for sigma in (0.5, 1, 2, 4):
    def rbf(a, b):
        return exp(-(a-b)**2/(2*sigma**2))

    approx = rbf(-1, 0)**2/rbf(0, 0)
    print(f"带宽 {sigma:g}  真实 {rbf(-1,-1):.4f}  单地标近似 {approx:.4f}")
```

```text
带宽 0.5  真实 1.0000  单地标近似 0.0183
带宽 1  真实 1.0000  单地标近似 0.3679
带宽 2  真实 1.0000  单地标近似 0.7788
带宽 4  真实 1.0000  单地标近似 0.9394
```

[返回《核方法》](/math-for-llms/kernel-methods) · [全书目录](/math-for-llms/)
