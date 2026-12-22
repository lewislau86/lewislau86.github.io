---
title: "特征值与特征向量（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/eigenvalues) · <a href="/math-for-llms/notebooks/eigenvalues.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/eigenvalues.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 特征值与特征向量

[返回中文讲义](/math-for-llms/eigenvalues) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把输出送回输入侧

先算 A 的两列各有多长，再算它们之间的点积。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, sqrt

A = ((1, 0), (0, 1), (1, 1))
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

cols = list(zip(*A))
G = tuple(mv(cols, col) for col in cols)
print("G =", G)
```

```text
G = ((2, 1), (1, 2))
```

::: v-pre
## 2. 解二次方程，检查两个方向

先检查特征方程。再把特征向量整体乘以负数，看看等式是否仍成立。
:::

<p class="nb-label">In [2]</p>

```python
(a, b), (c, d) = G
trace, det = a+d, a*d-b*c
gap = sqrt(trace**2 - 4*det)
roots = ((trace+gap)/2, (trace-gap)/2)
axes = [(1, 1), (1, -1)]
for t, v in zip(roots, axes):
    print("特征值", t, "输入", v, "输出", mv(G, v))
    assert mv(G, v) == tuple(t*x for x in v)
```

```text
特征值 3.0 输入 (1, 1) 输出 (3, 3)
特征值 1.0 输入 (1, -1) 输出 (1, -1)
```

::: v-pre
## 3. 直接连乘与在特征基中缩放

初始向量在两个方向上的系数是 2 和 1。试着把次数改成 10。
:::

<p class="nb-label">In [3]</p>

```python
x = (3, 1)
for k in range(5):
    y = (2*roots[0]**k + roots[1]**k, 2*roots[0]**k - roots[1]**k)
    assert x == y
    print("次数", k, "结果", y)
    x = mv(G, x)
```

```text
次数 0 结果 (3.0, 1.0)
次数 1 结果 (7.0, 5.0)
次数 2 结果 (19.0, 17.0)
次数 3 结果 (55.0, 53.0)
次数 4 结果 (163.0, 161.0)
```

::: v-pre
## 4. 幂迭代只保留方向

改用 (1, -1) 起步，看看还能不能找到最大的特征值。
:::

<p class="nb-label">In [4]</p>

```python
x = (1, 0)
frames = []
for k in range(6):
    y = mv(G, x)
    rho = dot(x, y)/dot(x, x)
    err = hypot(*(a-rho*b for a, b in zip(y, x)))
    print(k, "商", round(rho, 5), "残差", round(err, 5))
    frames.append(dict(cells=[["迭代次数", str(k)], ["单位向量", f"{x[0]:.3f}, {x[1]:.3f}"],
                              ["瑞利商", f"{rho:.5f}"], ["残差长度", f"{err:.5f}"]],
                       caption=f"第 {k} 次归一化后，比较两个坐标，观察残差是否趋近于零。"))
    x = tuple(v/hypot(*y) for v in y)
```

```text
0 商 2.0 残差 1.0
1 商 2.8 残差 0.6
2 商 2.97561 残差 0.21951
3 商 2.99726 残差 0.07397
4 商 2.9997 残差 0.02469
5 商 2.99997 残差 0.00823
```

::: v-pre
## 5. 重根也会产生增长

把右上角的 1 换成 0，比较两种矩阵的幂。
:::

<p class="nb-label">In [5]</p>

```python
J = ((1, 1), (0, 1))
z = (0, 1)
for k in range(5):
    print("次数", k, "向量", z)
    z = mv(J, z)
```

```text
次数 0 向量 (0, 1)
次数 1 向量 (1, 1)
次数 2 向量 (2, 1)
次数 3 向量 (3, 1)
次数 4 向量 (4, 1)
```

[返回《特征值与特征向量》](/math-for-llms/eigenvalues) · [全书目录](/math-for-llms/)
