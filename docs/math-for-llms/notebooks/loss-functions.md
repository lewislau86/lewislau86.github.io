---
title: "损失函数（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/loss-functions) · <a href="/math-for-llms/notebooks/loss-functions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/loss-functions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 损失函数

[返回中文讲义](/math-for-llms/loss-functions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一个分数，两种标签

把原始分数推到正负一千。先看哪一组判断是错的，再检查损失和梯度。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log, log1p, fsum, isclose
from statistics import mean, median

def binary(z, y):
    t = exp(-abs(z))
    p = 1/(1+t) if z >= 0 else t/(1+t)
    return max(z, 0)-y*z+log1p(t), p-y


for z, y in [(1000, 1), (-1000, 1), (0, 0)]:
    loss, grad = binary(z, y)
    print(f"分数 {z}  标签 {y}  损失 {loss:.4f}  梯度 {grad:.4f}")
```

```text
分数 1000  标签 1  损失 0.0000  梯度 0.0000
分数 -1000  标签 1  损失 1000.0000  梯度 -1.0000
分数 0  标签 0  损失 0.6931  梯度 0.5000
```

::: v-pre
## 2. 改变两条记录的权重

两行分别有一个和三个有效位置。所有位置共用同一个分数，空位用 None 表示。
:::

<p class="nb-label">In [2]</p>

```python
groups = [[1, None, None], [0, 0, 0]]


def reductions(z):
    valid = [[binary(z, y) for y in row if y is not None] for row in groups]
    valid = [row for row in valid if row]
    if not valid:
        raise ValueError("没有有效标签")
    pooled = [item for row in valid for item in row]
    by_token = [mean(item[j] for item in pooled) for j in (0, 1)]
    by_row = [mean(mean(item[j] for item in row) for row in valid) for j in (0, 1)]
    return by_token, by_row


rows, frames = [], []
for i in range(1, 20):
    p = i/20
    z = log(p/(1-p))
    (a, g), (b, h) = reductions(z)
    rows.append((p, g, h))
    frames.append(dict(cells=[["预测概率", f"{p:.2f}"], ["共享分数", f"{z:.3f}"],
                              ["按位置的梯度", f"{g:.3f}"], ["按行的梯度", f"{h:.3f}"]],
                       caption=f"预测概率为 {p:.2f} 时，按位置平均损失为 {a:.4f}，按行平均为 {b:.4f}。"))
    if i in (5, 8, 10):
        print(f"概率 {p:.2f}  位置损失 {a:.4f}  梯度 {g:.3f}  行损失 {b:.4f}  梯度 {h:.3f}")
```

```text
概率 0.25  位置损失 0.5623  梯度 0.000  行损失 0.8370  梯度 -0.250
概率 0.40  位置损失 0.6122  梯度 0.150  行损失 0.7136  梯度 -0.100
概率 0.50  位置损失 0.6931  梯度 0.250  行损失 0.6931  梯度 0.000
```

::: v-pre
## 3. 用有限差分复核相反的方向

只改变共享分数，不改变标签或分母。差分间距和更新步长是两个量。
:::

<p class="nb-label">In [3]</p>

```python
z0 = log(2/3)
step = 1e-5
for j, name in enumerate(["位置", "行"]):
    before, g = reductions(z0)[j]
    slope = (reductions(z0+step)[j][0]-reductions(z0-step)[j][0])/(2*step)
    assert isclose(g, slope, abs_tol=1e-9)
    moved = z0-reductions(z0)[0][1]
    print(f"按{name}  差分 {slope:.4f}  同一步前后 {before:.4f} → {reductions(moved)[j][0]:.4f}")
```

```text
按位置  差分 0.1500  同一步前后 0.6122 → 0.5924
按行  差分 -0.1000  同一步前后 0.7136 → 0.7312
```

::: v-pre
## 4. 一个远离其余观测的目标

比较均值、中位数与 Huber 梯度的零点。阈值固定为一。
:::

<p class="nb-label">In [4]</p>

```python
targets = [0, 1, 2, 2, 25]


def huber_grad(x):
    return mean(max(-1, min(1, x-y)) for y in targets)


lo, hi = min(targets), max(targets)
for _ in range(60):
    mid = (lo+hi)/2
    if huber_grad(mid) < 0:
        lo = mid
    else:
        hi = mid
print(f"平方 {mean(targets):.3f}  绝对值 {median(targets):.3f}  Huber {mid:.3f}")
```

```text
平方 6.000  绝对值 2.000  Huber 1.667
```

::: v-pre
## 5. 从三个候选中找出乙

甲、乙、丙的相对权重为 6、3、1。只保留甲与乙时，再算一次偏好损失。
:::

<p class="nb-label">In [5]</p>

```python
def contrast(scores, target, tau):
    if tau <= 0:
        raise ValueError("温度必须为正")
    peak = max(scores)
    offsets = [(v-peak)/tau for v in scores]
    weights = [exp(v) for v in offsets]
    total = fsum(weights)
    loss = log(total)-offsets[target]
    grad = [(w/total-(i == target))/tau for i, w in enumerate(weights)]
    return loss, grad


scores = list(map(log, [6, 3, 1]))
for tau in (1, 0.5):
    loss, grad = contrast(scores, 1, tau)
    assert abs(fsum(grad)) < 1e-12
    print(f"温度 {tau}  三选一损失 {loss:.5f}  乙的梯度 {grad[1]:.5f}")
pair = binary(scores[1]-scores[0], 1)[0]
assert isclose(pair, contrast(scores[:2], 1, 1)[0])
print(f"乙胜甲的偏好损失 {pair:.5f}")
```

```text
温度 1  三选一损失 1.20397  乙的梯度 -0.70000
温度 0.5  三选一损失 1.63142  乙的梯度 -1.60870
乙胜甲的偏好损失 1.09861
```

[返回《损失函数》](/math-for-llms/loss-functions) · [全书目录](/math-for-llms/)
