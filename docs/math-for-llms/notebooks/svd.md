---
title: "奇异值分解（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/svd) · <a href="/math-for-llms/notebooks/svd.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/svd.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 奇异值分解

[返回中文讲义](/math-for-llms/svd) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 找出单位输入轴

一个单位向量沿两个坐标同向移动，另一个反向。预测第三个读数。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, hypot

A = ((1, 0), (0, 1), (1, 1))
V = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
def dot(x, y):
    return sum(i*j for i, j in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

images = [mv(A, v) for v in V]
print("输出点积", dot(*images))
```

```text
输出点积 0.0
```

::: v-pre
## 2. 分离方向和伸长倍数

这里 V 和 U 列表中的每一项都是一根列向量。
:::

<p class="nb-label">In [2]</p>

```python
sigma = [hypot(*y) for y in images]
U = [tuple(t/s for t in y) for y, s in zip(images, sigma)]
for s, u in zip(sigma, U):
    print("奇异值", round(s, 5), "输出轴", tuple(round(i, 4) for i in u))
```

```text
奇异值 1.73205 输出轴 (0.4082, 0.4082, 0.8165)
奇异值 1.0 输出轴 (0.7071, -0.7071, 0.0)
```

::: v-pre
## 3. 一层一层叠加外积

先只写第一项。哪一行已经完全正确？
:::

<p class="nb-label">In [3]</p>

```python
def trunc(k):
    return [[sum(sigma[t]*U[t][i]*V[t][j] for t in range(k))
             for j in range(2)] for i in range(3)]

frames = []
for k in range(3):
    B = trunc(k)
    loss = sum((a-b)**2 for row, approx in zip(A, B) for a, b in zip(row, approx))
    kept = sum(s*s for s in sigma[:k])/sum(s*s for s in sigma)
    print("秩", k, "误差平方", round(loss, 6), "保留", f"{kept:.0%}")
    frames.append(dict(cells=[["保留项数", str(k)], ["第一行", f"{B[0][0]:.1f}, {B[0][1]:.1f}"],
                              ["误差平方和", f"{loss:.2f}"], ["保留能量", f"{kept:.0%}"]],
                       caption=f"叠加 {k} 个外积后，第三行是 ({B[2][0]:.1f}, {B[2][1]:.1f})。"))
```

```text
秩 0 误差平方 4 保留 0%
秩 1 误差平方 1.0 保留 75%
秩 2 误差平方 0.0 保留 100%
```

::: v-pre
## 4. 试一条看似次要的输入

比较两个输出。保留大部分总能量，能保证每个输入都准确吗？
:::

<p class="nb-label">In [4]</p>

```python
for x in [(3, 1), (1, -1)]:
    print(x, "原输出", mv(A, x), "近似", tuple(round(t, 4)+0.0 for t in mv(trunc(1), x)))
```

```text
(3, 1) 原输出 (3, 1, 4) 近似 (2.0, 2.0, 4.0)
(1, -1) 原输出 (1, -1, 0) 近似 (0.0, 0.0, 0.0)
```

::: v-pre
## 5. 伪逆把伸长变成缩短

先沿输出轴读坐标，除以非零奇异值，再沿输入轴还原。
:::

<p class="nb-label">In [5]</p>

```python
z = (3, 1, 7)
fit = tuple(sum(dot(u, z)/s*v[j] for u, s, v in zip(U, sigma, V)) for j in range(2))
print("最小二乘解", tuple(round(t, 5) for t in fit))
print("回代", tuple(round(t, 5) for t in mv(A, fit)))
```

```text
最小二乘解 (4.0, 2.0)
回代 (4.0, 2.0, 6.0)
```

[返回《奇异值分解》](/math-for-llms/svd) · [全书目录](/math-for-llms/)
