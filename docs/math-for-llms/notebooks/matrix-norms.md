---
title: "矩阵范数（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/matrix-norms) · <a href="/math-for-llms/notebooks/matrix-norms.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/matrix-norms.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 矩阵范数

[返回中文讲义](/math-for-llms/matrix-norms) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 按行、按列、按元素度量

先判断哪一列的绝对值之和最大，再把第三行乘以 2 重跑本格。后续各格使用原矩阵。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, sqrt, radians, sin, cos
A = ((1, 0), (0, 1), (1, 1))
def mv(M, x):
    return tuple(sum(a*b for a, b in zip(row, x, strict=True)) for row in M)

def row_max(M):
    return max(sum(map(abs, row)) for row in M)

one = row_max(zip(*A))
inf_norm = row_max(A)
fro = hypot(*(a for row in A for a in row))
print("列和最大值", one, "行和最大值", inf_norm, "F 范数", fro)
```

```text
列和最大值 2 行和最大值 2 F 范数 2.0
```

::: v-pre
## 2. 用两个奇异值算三种范数

本例两列等长，和与差方向正交。先把每根输入轴归一化。
:::

<p class="nb-label">In [2]</p>

```python
axes = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
sigma = [hypot(*mv(A, x)) for x in axes]
print("谱范数", round(max(sigma), 6), "核范数", round(sum(sigma), 6))
print("奇异值的二范数", round(hypot(*sigma), 6))
```

```text
谱范数 1.732051 核范数 2.732051
奇异值的二范数 2.0
```

::: v-pre
## 3. 扫描单位圆

先猜哪个角度的放大倍数最大，再和刚才的谱范数对照。
:::

<p class="nb-label">In [3]</p>

```python
frames, gains = [], []
for deg in range(-45, 136, 15):
    r = radians(deg)
    x = (cos(r), sin(r))
    gain = hypot(*mv(A, x))
    gains.append((deg, gain))
    print(deg, "度", round(gain, 5))
    frames.append(dict(cells=[["方向角", f"{deg}°"], ["输入长度", f"{hypot(*x):.3f}"],
                              ["输出长度", f"{gain:.4f}"], ["谱范数", f"{max(sigma):.4f}"]],
                       caption=f"输入转到 {deg}°，达到最大放大倍数的 {gain/max(sigma):.1%}。"))
```

```text
-45 度 1.0
-30 度 1.06488
-15 度 1.22474
0 度 1.41421
15 度 1.58114
30 度 1.69293
45 度 1.73205
60 度 1.69293
75 度 1.58114
90 度 1.41421
105 度 1.22474
120 度 1.06488
135 度 1.0
```

::: v-pre
## 4. 矩阵相乘时上界有多松

把第二个矩阵的放大方向换成与第一个相同的方向，比较乘积。
:::

<p class="nb-label">In [4]</p>

```python
D = ((3, 0), (0, 1))
for B in [((1, 0), (0, 3)), D]:
    lengths = [hypot(*mv(B, mv(D, x))) for x in [(1, 0), (0, 1)]]
    print("对角乘积的谱范数", max(lengths), "上界", 3*3)
```

```text
对角乘积的谱范数 3.0 上界 9
对角乘积的谱范数 9.0 上界 9
```

::: v-pre
## 5. 在小奇异值方向加入扰动

将第二个读数增加固定的 0.001，比较解的相对变化。
:::

<p class="nb-label">In [5]</p>

```python
for eps in [1, 0.1, 0.01, 0.001]:
    delta = 0.001/eps
    print("条件数", 1/eps, "解的变化量", delta)
```

```text
条件数 1.0 解的变化量 0.001
条件数 10.0 解的变化量 0.01
条件数 100.0 解的变化量 0.1
条件数 1000.0 解的变化量 1.0
```

[返回《矩阵范数》](/math-for-llms/matrix-norms) · [全书目录](/math-for-llms/)
