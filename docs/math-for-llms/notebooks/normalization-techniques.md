---
title: "归一化方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/normalization-techniques) · <a href="/math-for-llms/notebooks/normalization-techniques.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/normalization-techniques.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 归一化方法

[返回中文讲义](/math-for-llms/normalization-techniques) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 固定第一行，只改第三行

三篇文档各有四个特征。沿列做训练态 BatchNorm，沿行做 LayerNorm。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, fsum, isclose
from statistics import mean


def norm(x, eps=1e-5, center=True):
    shift = mean(x) if center else 0
    v = [t-shift for t in x]
    scale = sqrt(mean(t*t for t in v)+eps)
    return [t/scale for t in v]


def batch(x):
    columns = [norm(col) for col in zip(*x)]
    return [list(row) for row in zip(*columns)]


a = [1, 2, 3, 6]
b = [3, 4, 5, 8]
frames, rows = [], []
for c in range(-9, 12):
    x = [a, b, [c, 6, 7, 10]]
    bn, ln = batch(x)[0][0], norm(a)[0]
    rows.append((c, bn, ln))
    frames.append(dict(cells=[["丙的首项", str(c)], ["第一列均值", f"{(4+c)/3:.3f}"],
                              ["甲的 BN 首项", f"{bn:.4f}"], ["甲的 LN 首项", f"{ln:.4f}"]],
                       caption=f"丙的首项改成 {c}，甲的原始首项一直是 {a[0]}。"))
    if c in (-9, -1, 5, 11):
        print(f"丙 {c:2}  甲的 BN {bn:.5f}  甲的 LN {ln:.5f}")
```

```text
丙 -9  甲的 BN 0.50800  甲的 LN -1.06904
丙 -1  甲的 BN 0.00000  甲的 LN -1.06904
丙  5  甲的 BN -1.22474  甲的 LN -1.06904
丙 11  甲的 BN -0.92582  甲的 LN -1.06904
```

::: v-pre
## 2. 冻结统计量，再更换批次

用第一批的总体方差模拟一次校准，比较另一批的首个坐标。
:::

<p class="nb-label">In [2]</p>

```python
ref = [1, 3, 5]
mu = mean(ref)
var = mean((t-mu)**2 for t in ref)
frozen = (1-mu)/sqrt(var+1e-5)
print(f"冻结均值 {mu}  方差 {var:.5f}  甲的输出 {frozen:.5f}")
print(f"换批重算 {norm([1, 3, -9])[0]:.5f}")
```

```text
冻结均值 3  方差 2.66667  甲的输出 -1.22474
换批重算 0.50800
```

::: v-pre
## 3. 给每个坐标加上常数

比较平移前后的均值、均方根，再把同一行切成两个组。
:::

<p class="nb-label">In [3]</p>

```python
def rms(x):
    return sqrt(mean(t*t for t in x))


for shift in (0, 10):
    x = [t+shift for t in a]
    for name, center in (("LN", True), ("RMS", False)):
        y = norm(x, center=center)
        mu_out = 0.0 if abs(mean(y)) < 1e-12 else mean(y)
        print(f"平移 {shift:2}  {name}  首项 {y[0]:.4f}  均值 {mu_out:.4f}  均方根 {rms(y):.6f}")
grouped = norm(a[:2])+norm(a[2:])
print("分组后", *(f"{v:.5f}" for v in grouped))
```

```text
平移  0  LN  首项 -1.0690  均值 0.0000  均方根 0.999999
平移  0  RMS  首项 0.2828  均值 0.8485  均方根 1.000000
平移 10  LN  首项 -1.0690  均值 0.0000  均方根 0.999999
平移 10  RMS  首项 0.8375  均值 0.9898  均方根 1.000000
分组后 -0.99998 0.99998 -1.00000 1.00000
```

::: v-pre
## 4. 几乎相同的四个坐标

改变根号内的稳定项。用解析公式检查归一化后保留了多少方差。
:::

<p class="nb-label">In [4]</p>

```python
for eps in (1e-8, 1e-6, 1e-4):
    y = norm([0.999, 0.999, 1.001, 1.001], eps)
    ratio = rms(y)**2
    assert isclose(ratio, 1e-6/(1e-6+eps))
    print(f"稳定项 {eps:g}  输出方差 {ratio:.6f}")
```

```text
稳定项 1e-08  输出方差 0.990099
稳定项 1e-06  输出方差 0.500000
稳定项 0.0001  输出方差 0.009901
```

::: v-pre
## 5. 把梯度传过一条残差支路

残差分支固定为乘二。比较两个放置位置对整体平移的响应。
:::

<p class="nb-label">In [5]</p>

```python
def block(x, pre):
    if pre:
        return [t+2*z for t, z in zip(x, norm(x))]
    return norm([3*t for t in x])


h = 1e-4
for pre in (True, False):
    plus = block([t+h for t in a], pre)
    minus = block([t-h for t in a], pre)
    slope = (fsum(plus)-fsum(minus))/(2*h)
    assert isclose(slope, 4 if pre else 0, abs_tol=1e-8)
    print("前置" if pre else "后置", f"输出和沿平移方向的导数 {round(slope, 5)+0.0:.5f}")
```

```text
前置 输出和沿平移方向的导数 4.00000
后置 输出和沿平移方向的导数 0.00000
```

[返回《归一化方法》](/math-for-llms/normalization-techniques) · [全书目录](/math-for-llms/)
