---
title: "正则化方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/regularization) · <a href="/math-for-llms/notebooks/regularization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/regularization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 正则化方法

[返回中文讲义](/math-for-llms/regularization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两个方向的平方损失

将训练损失与惩罚项分开，方便检查两个模型是否用同一口径评分。
:::

<p class="nb-label">In [1]</p>

```python
from math import copysign, isclose

targets = (2, 1)
weights = (1, 9)


def loss(z):
    return sum(h*(x-t)**2/2 for h, x, t in zip(weights, z, targets))


print(f"无惩罚  最优训练损失 {loss(targets):.4f}")
```

```text
无惩罚  最优训练损失 0.0000
```

::: v-pre
## 2. 解出 L2 正则化路径

正则项取系数乘平方范数的一半。对照两个曲率方向的收缩比例。
:::

<p class="nb-label">In [2]</p>

```python
def ridge(lam):
    return tuple(h*t/(h+lam) for h, t in zip(weights, targets))


for lam in [0, 0.5, 1, 2, 4]:
    z = ridge(lam)
    total = loss(z)+lam*sum(x*x for x in z)/2
    print(f"系数 {lam:g}  L2 解 ({z[0]:.4f}, {z[1]:.4f})  训练 {loss(z):.4f}  总目标 {total:.4f}")
    assert all(isclose((h+lam)*x, h*t) for h, x, t in zip(weights, z, targets))
```

```text
系数 0  L2 解 (2.0000, 1.0000)  训练 0.0000  总目标 0.0000
系数 0.5  L2 解 (1.3333, 0.9474)  训练 0.2347  总目标 0.9035
系数 1  L2 解 (1.0000, 0.9000)  训练 0.5450  总目标 1.4500
系数 2  L2 解 (0.6667, 0.8182)  训练 1.0376  总目标 2.1515
系数 4  L2 解 (0.4000, 0.6923)  训练 1.7060  总目标 2.9846
```

::: v-pre
## 3. 算出 L1 软阈值解

试着把第一个目标改为负数。观察符号和归零阈值分别怎样变化。
:::

<p class="nb-label">In [3]</p>

```python
def soft(x, threshold):
    return copysign(max(abs(x)-threshold, 0), x)


def lasso(lam):
    return tuple(soft(t, lam/h) for t, h in zip(targets, weights))


frames, rows = [], []
for lam in [0, 0.5, 1, 1.5, 2, 3, 6, 9]:
    a, b = ridge(lam), lasso(lam)
    rows.append((lam, a, b))
    print(f"系数 {lam:g}  L1 解 ({b[0]:.4f}, {b[1]:.4f})")
    frames.append(dict(cells=[["惩罚系数", f"{lam:g}"], ["L2 横坐标", f"{a[0]:.4f}"],
                              ["L1 横坐标", f"{b[0]:.4f}"], ["L1 纵坐标", f"{b[1]:.4f}"]],
                       caption=f"系数为 {lam:g}，L1 解里有 {b.count(0)} 个零坐标。"))
```

```text
系数 0  L1 解 (2.0000, 1.0000)
系数 0.5  L1 解 (1.5000, 0.9444)
系数 1  L1 解 (1.0000, 0.8889)
系数 1.5  L1 解 (0.5000, 0.8333)
系数 2  L1 解 (0.0000, 0.7778)
系数 3  L1 解 (0.0000, 0.6667)
系数 6  L1 解 (0.0000, 0.3333)
系数 9  L1 解 (0.0000, 0.0000)
```

::: v-pre
## 4. 权重衰减与梯度惩罚

冻结预条件系数，隔离衰减项是否被一起缩放的影响。
:::

<p class="nb-label">In [4]</p>

```python
x, g, eta, lam = 2, 0.5, 0.1, 0.2
for scale in [1, 0.25]:
    coupled = x-eta*scale*(g+lam*x)
    separate = (1-eta*lam)*x-eta*scale*g
    print(f"缩放 {scale:g}  耦合 {coupled:.4f}  解耦 {separate:.4f}")
    assert isclose(coupled, separate) == (scale == 1)
```

```text
缩放 1  耦合 1.9100  解耦 1.9100
缩放 0.25  耦合 1.9775  解耦 1.9475
```

::: v-pre
## 5. 迭代还没收敛时的收缩

从零出发做三次梯度下降。每个方向的有效惩罚强度是否相同？
:::

<p class="nb-label">In [5]</p>

```python
for h, t in zip(weights, targets):
    ratio = 1-(1-0.1*h)**3
    equivalent = h*(1-ratio)/ratio
    assert isclose(t*ratio, h*t/(h+equivalent))
    print(f"曲率 {h}  保留比例 {ratio:.4f}  等效 L2 系数 {equivalent:.6f}")
```

```text
曲率 1  保留比例 0.2710  等效 L2 系数 2.690037
曲率 9  保留比例 0.9990  等效 L2 系数 0.009009
```

[返回《正则化方法》](/math-for-llms/regularization) · [全书目录](/math-for-llms/)
