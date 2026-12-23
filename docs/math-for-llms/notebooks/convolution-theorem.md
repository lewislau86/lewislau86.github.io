---
title: "卷积定理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/convolution-theorem) · <a href="/math-for-llms/notebooks/convolution-theorem.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/convolution-theorem.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 卷积定理

[返回中文讲义](/math-for-llms/convolution-theorem) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用移位和加法算出参照答案

把最后一次闪光改成 8，先猜最早会影响哪个输出。
:::

<p class="nb-label">In [1]</p>

```python
from cmath import exp
from math import pi

x = [1, 2, 0, 4]
h = [1, 0.5, 0.25]

def direct(x, h):
    out = [0.0]*(len(x)+len(h)-1)
    for j, a in enumerate(x):
        for r, b in enumerate(h):
            out[j+r] += a*b
    return out


reference = direct(x, h)
print("线性卷积", reference)
```

```text
线性卷积 [1.0, 2.5, 1.25, 4.5, 2.0, 1.0]
```

::: v-pre
## 2. 用最朴素的 DFT 验证频域乘法

正变换与逆变换的缩放不同。这里保留任意长度，便于只补一个零。
:::

<p class="nb-label">In [2]</p>

```python
def transform(x, sign=-1):
    n = len(x)
    scale = 1/n if sign == 1 else 1
    return [scale*sum(a*exp(sign*2j*pi*k*j/n) for j, a in enumerate(x))
            for k in range(n)]


def via_spectrum(x, h, length):
    if length < max(len(x), len(h)):
        raise ValueError("不能裁掉输入")
    a = transform(x + [0]*(length-len(x)))
    b = transform(h + [0]*(length-len(h)))
    result = transform([u*v for u, v in zip(a, b)], sign=1)
    assert max(abs(z.imag) for z in result) < 1e-9
    return [round(z.real, 10)+0.0 for z in result]


print("循环卷积", via_spectrum(x, h, len(x)))
```

```text
循环卷积 [3.0, 3.5, 1.25, 4.5]
```

::: v-pre
## 3. 每轮多留一个位置，追踪折回到开头的尾巴

先找能容下完整输出的最短长度，再判断继续补零的作用。
:::

<p class="nb-label">In [3]</p>

```python
frames = []
lengths = range(len(x), len(reference)+3)
for length in lengths:
    y = via_spectrum(x, h, length)
    folded = [sum(reference[j::length]) for j in range(length)]
    assert max(abs(a-b) for a, b in zip(folded, y)) < 1e-9
    tail = max(0, len(reference)-length)
    print(f"L={length}  前两项 {y[:2]}  折回 {tail} 格")
    frames.append(dict(cells=[["变换长度", str(length)], ["折回格数", str(tail)],
                              ["第 0 格", f"{y[0]:g}"], ["第 1 格", f"{y[1]:g}"]],
                       caption=f"长度 {length}，" + (f"尾部 {tail} 格绕回开头。" if tail else "全部响应都能放下。"),
                       plot=dict(values=y, low=0, high=max(reference)*1.2, left="下标 0",
                                 right=f"下标 {length-1}", bars=True)))
```

```text
L=4  前两项 [3.0, 3.5]  折回 2 格
L=5  前两项 [2.0, 2.5]  折回 1 格
L=6  前两项 [1.0, 2.5]  折回 0 格
L=7  前两项 [1.0, 2.5]  折回 0 格
L=8  前两项 [1.0, 2.5]  折回 0 格
```

::: v-pre
## 4. 将输入按块处理，叠加相邻的响应

块长改成 1 或 3，观察最后一个短块和重叠区。
:::

<p class="nb-label">In [4]</p>

```python
def overlap_add(x, h, size):
    out = [0.0]*(len(x)+len(h)-1)
    for start in range(0, len(x), size):
        block = x[start:start+size]
        values = via_spectrum(block, h, len(block)+len(h)-1)
        for j, v in enumerate(values):
            out[start+j] += v
    return out


print("分块结果", overlap_add(x, h, 2))
assert all(overlap_add(x, h, b) == reference for b in (1, 2, 3, 4))
```

```text
分块结果 [1.0, 2.5, 1.25, 4.5, 2.0, 1.0]
```

::: v-pre
## 5. 单独考察一个有零点的滤波器

改动正则强度，比较接近零的响应和恰好为零的响应。
:::

<p class="nb-label">In [5]</p>

```python
alternating = [1, -1, 1, -1]
print("平均滤波后", via_spectrum(alternating, [0.5, 0.5], 4))
lam = 0.01
print("正则逆增益", [round(v/(v*v+lam), 4) for v in (1, 0.01, 0)])
```

```text
平均滤波后 [0.0, 0.0, 0.0, 0.0]
正则逆增益 [0.9901, 0.9901, 0.0]
```

[返回《卷积定理》](/math-for-llms/convolution-theorem) · [全书目录](/math-for-llms/)
