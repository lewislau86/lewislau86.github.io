---
title: "导数与微分（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/derivatives) · <a href="/math-for-llms/notebooks/derivatives.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/derivatives.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 导数与微分

[返回中文讲义](/math-for-llms/derivatives) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 只动一个权重

甲是正确词元。先猜权重增大一小步，损失应当上升还是下降。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, isclose


def loss(w):
    g = 2*w - 1
    return max(-g, 0) + log1p(exp(-abs(g)))


w = 1.0
g = 2*w - 1
p = 1 / (1 + exp(-g))
print(f"分差 {g:g} 概率 {p:.6f} 损失 {loss(w):.6f}")
```

```text
分差 1 概率 0.731059 损失 0.313262
```

::: v-pre
## 2. 顺着计算图往回走

逐项写出损失对概率、概率对分差、分差对权重的导数。漏掉最后一项会差几倍？
:::

<p class="nb-label">In [2]</p>

```python
dL_dp = -1 / p
dp_dg = p * (1 - p)
dg_dw = 2
slope = dL_dp * dp_dg * dg_dw
curvature = dg_dw**2 * dp_dg
print(f"斜率 {slope:.6f} 二阶导数 {curvature:.6f}")
assert isclose(slope, 2 * (p - 1))
```

```text
斜率 -0.537883 二阶导数 0.786448
```

::: v-pre
## 3. 用割线检查斜率

每次把步长减半，比较前向差分和中心差分的绝对误差。
:::

<p class="nb-label">In [3]</p>

```python
def differences(f, x, h):
    forward = (f(x + h) - f(x)) / h
    center = (f(x + h) - f(x - h)) / (2*h)
    return forward, center


steps = [0.5 / 2**i for i in range(6)]
frames = []
for h in steps:
    a, b = differences(loss, w, h)
    ea, eb = abs(a - slope), abs(b - slope)
    print(f"h={h:g} 前向误差 {ea:.7f} 中心误差 {eb:.7f}")
    frames.append(dict(cells=[["步长 h", f"{h:g}"], ["中心斜率", f"{b:.7f}"],
                              ["前向误差", f"{ea:.7f}"], ["中心误差", f"{eb:.7f}"]],
                       caption=f"在权重左右各走 {h:g}，用两端的损失计算中心斜率。"))
assert isclose(differences(loss, w, 1e-5)[1], slope, abs_tol=1e-8)
```

```text
h=0.5 前向误差 0.1652155 中心误差 0.0283363
h=0.25 前向误差 0.0904892 中心误差 0.0074446
h=0.125 前向误差 0.0472220 中心误差 0.0018849
h=0.0625 前向误差 0.0240980 中心误差 0.0004727
h=0.03125 前向误差 0.0121693 中心误差 0.0001183
h=0.015625 前向误差 0.0061145 中心误差 0.0000296
```

::: v-pre
## 4. 步长太小与函数有尖角

分别检查浮点数能否移动，以及左右两边是否同意中心差分的答案。
:::

<p class="nb-label">In [4]</p>

```python
print("极小步长", w + 1e-18 == w, differences(loss, w, 1e-18))
relu = lambda x: max(x, 0.0)
right, center = differences(relu, 0, 0.25)
left = (relu(0) - relu(-0.25)) / 0.25
print("ReLU 左、中心、右", left, center, right)
```

```text
极小步长 True (0.0, 0.0)
ReLU 左、中心、右 0.0 0.5 1.0
```

::: v-pre
## 5. 用微分预估一次更新

若步长减半，线性预测的误差会缩小多少？试着再加上二阶项。
:::

<p class="nb-label">In [5]</p>

```python
for dw in (0.2, 0.1, 0.05):
    actual = loss(w + dw) - loss(w)
    linear = slope * dw
    quadratic = linear + curvature * dw**2 / 2
    print(f"步长 {dw:g} 实际变化 {actual:.6f} 一阶 {linear:.6f} 二阶 {quadratic:.6f}")
```

```text
步长 0.2 实际变化 -0.092844 一阶 -0.107577 二阶 -0.091848
步长 0.1 实际变化 -0.049979 一阶 -0.053788 二阶 -0.049856
步长 0.05 实际变化 -0.025926 一阶 -0.026894 二阶 -0.025911
```

[返回《导数与微分》](/math-for-llms/derivatives) · [全书目录](/math-for-llms/)
