---
title: "主成分分析（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/pca) · <a href="/math-for-llms/notebooks/pca.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/pca.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 主成分分析

[返回中文讲义](/math-for-llms/pca) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 六个二维样本

给每个样本同时加上 (10, 0)，再做中心化。观察哪些量改变。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, cos, sin, radians

samples = [(4, 2), (2, 0), (4, 1), (2, 1), (3, 2), (3, 0)]
n = len(samples)
mean = tuple(sum(col)/n for col in zip(*samples))
X = [(x-mean[0], y-mean[1]) for x, y in samples]
print("均值", mean, "中心化", X)
```

```text
均值 (3.0, 1.0) 中心化 [(1.0, 1.0), (-1.0, -1.0), (1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)]
```

::: v-pre
## 2. 用样本协方差找主轴

本例两列方差相等，协方差为正，可以直接写出两根单位主轴。
:::

<p class="nb-label">In [2]</p>

```python
def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))

cols = list(zip(*X))
C = [[dot(u, v)/(n-1) for v in cols] for u in cols]
assert C[0][0] == C[1][1] and C[0][1] > 0
axes = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
variances = [C[0][0]+sign*C[0][1] for sign in (1, -1)]
print("协方差", C)
print("解释方差比", [round(v/sum(variances), 3) for v in variances])
```

```text
协方差 [[0.8, 0.4], [0.4, 0.8]]
解释方差比 [0.75, 0.25]
```

::: v-pre
## 3. 旋转一条过均值的直线

猜测哪个角度能让投影方差最大，观察它和重建误差的关系。
:::

<p class="nb-label">In [3]</p>

```python
frames = []
for angle in range(0, 91, 15):
    r = radians(angle)
    w = (cos(r), sin(r))
    scores = [dot(x, w) for x in X]
    var = dot(scores, scores)/(n-1)
    cost = sum((x[i]-s*w[i])**2 for x, s in zip(X, scores) for i in range(2))
    print(angle, "方差", round(var, 4), "残差平方和", round(cost, 4))
    frames.append(dict(cells=[["方向角", f"{angle}°"], ["投影方差", f"{var:.4f}"],
                              ["解释比例", f"{var/sum(variances):.1%}"], ["残差平方和", f"{cost:.4f}"]],
                       caption=f"投影到 {angle}° 的直线，注意方差的分母是 {n-1}。"))
```

```text
0 方差 0.8 残差平方和 4.0
15 方差 1.0 残差平方和 3.0
30 方差 1.1464 残差平方和 2.2679
45 方差 1.2 残差平方和 2.0
60 方差 1.1464 残差平方和 2.2679
75 方差 1.0 残差平方和 3.0
90 方差 0.8 残差平方和 4.0
```

::: v-pre
## 4. 压成一列，再加回均值

检查哪两个点能被完整还原，哪个点会还原为两个半整数。
:::

<p class="nb-label">In [4]</p>

```python
def restore(row):
    t = dot(row, axes[0])
    return tuple(round(m+t*v, 5) for m, v in zip(mean, axes[0]))

recon = [restore(row) for row in X]
for raw, approx in zip(samples, recon):
    print(raw, "重建", approx)
```

```text
(4, 2) 重建 (4.0, 2.0)
(2, 0) 重建 (2.0, 0.0)
(4, 1) 重建 (3.5, 1.5)
(2, 1) 重建 (2.5, 0.5)
(3, 2) 重建 (3.5, 1.5)
(3, 0) 重建 (2.5, 0.5)
```

::: v-pre
## 5. 两个方向分别白化

把得分除以各自的标准差，验证新的样本协方差。
:::

<p class="nb-label">In [5]</p>

```python
white = [[dot(row, v)/sqrt(lam) for row in X] for v, lam in zip(axes, variances)]
print("白化协方差", [[round(dot(a, b)/(n-1), 5) for b in white] for a in white])
```

```text
白化协方差 [[1.0, 0.0], [0.0, 1.0]]
```

[返回《主成分分析》](/math-for-llms/pca) · [全书目录](/math-for-llms/)
