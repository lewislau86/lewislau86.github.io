---
title: "激活函数（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/activation-functions) · <a href="/math-for-llms/notebooks/activation-functions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/activation-functions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 激活函数

[返回中文讲义](/math-for-llms/activation-functions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用同一条直线拟合三个点

第二层接收两条分支，检查中间有无整流时的二阶差分。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, erf, sqrt, pi, fsum, isclose


def relu(x):
    return max(0, x)


for name, fn in [("恒等", lambda x: x), ("整流", relu)]:
    y = [fn(x)+fn(-x) for x in (-1, 0, 1)]
    print(f"{name}  三点 {y}  二阶差分 {y[0]-2*y[1]+y[2]}")
```

```text
恒等  三点 [0, 0, 0]  二阶差分 0
整流  三点 [1, 0, 1]  二阶差分 2
```

::: v-pre
## 2. 同时读取数值和局部斜率

GELU 使用高斯分布函数，SiLU 使用逻辑函数。在负半轴寻找斜率的变号位置。
:::

<p class="nb-label">In [2]</p>

```python
def sigmoid(x):
    t = exp(-abs(x))
    return 1/(1+t) if x >= 0 else t/(1+t)


def gate(x, kind):
    if kind == "GELU":
        p = (1+erf(x/sqrt(2)))/2
        dp = exp(-x*x/2)/sqrt(2*pi)
    elif kind == "SiLU":
        p = sigmoid(x)
        dp = p*(1-p)
    else:
        raise ValueError(kind)
    return x*p, p+x*dp


frames = []
for i in range(-16, 17):
    x = i/4
    g, dg = gate(x, "GELU")
    s, ds = gate(x, "SiLU")
    frames.append(dict(cells=[["输入", f"{x:g}"], ["SiLU 输出", f"{s:.4f}"],
                              ["SiLU 斜率", f"{ds:.4f}"], ["GELU 斜率", f"{dg:.4f}"]],
                       caption=f"输入为 {x:g} 时，GELU 输出为 {g:.4f}，ReLU 输出为 {relu(x):g}。"))
    if i in (-8, -4, 0, 4, 8):
        print(f"x={x:2g}  SiLU {s:.4f}  斜率 {ds:.4f}  GELU {g:.4f}  斜率 {dg:.4f}")
    for kind in ("GELU", "SiLU"):
        h = 1e-5
        slope = (gate(x+h, kind)[0]-gate(x-h, kind)[0])/(2*h)
        assert isclose(slope, gate(x, kind)[1], abs_tol=1e-8)
```

```text
x=-2  SiLU -0.2384  斜率 -0.0908  GELU -0.0455  斜率 -0.0852
x=-1  SiLU -0.2689  斜率 0.0723  GELU -0.1587  斜率 -0.0833
x= 0  SiLU 0.0000  斜率 0.5000  GELU 0.0000  斜率 0.5000
x= 1  SiLU 0.7311  斜率 0.9277  GELU 0.8413  斜率 1.0833
x= 2  SiLU 1.7616  斜率 1.0908  GELU 1.9545  斜率 1.0852
```

::: v-pre
## 3. 拆开 SwiGLU 的两条支路

固定内容和上游梯度，只改门的输入。注意门输入为零时哪个偏导仍然存在。
:::

<p class="nb-label">In [3]</p>

```python
def swiglu(a, b, upstream):
    value, slope = gate(b, "SiLU")
    return a*value, upstream*value, upstream*a*slope


for b in (-2, 0, 2):
    y, da, db = swiglu(3, b, 1)
    print(f"门 {b:2}  输出 {y:.4f}  内容梯度 {da:.4f}  门梯度 {db:.4f}")
```

```text
门 -2  输出 -0.7152  内容梯度 -0.2384  门梯度 -0.2724
门  0  输出 0.0000  内容梯度 0.0000  门梯度 1.5000
门  2  输出 5.2848  内容梯度 1.7616  门梯度 3.2724
```

::: v-pre
## 4. 只提高乙的分数

沿用三个候选的相对权重，计算概率向量对第二个分数的偏导。
:::

<p class="nb-label">In [4]</p>

```python
def column(p, j):
    return [v*((i == j)-p[j]) for i, v in enumerate(p)]


p = [0.6, 0.3, 0.1]
direction = column(p, 1)
assert abs(fsum(direction)) < 1e-12
print("乙的分数增加时  三个斜率", *(f"{v:.3f}" for v in direction))
print(f"乙的负对数概率斜率 {-direction[1]/p[1]:.3f}")
```

```text
乙的分数增加时  三个斜率 -0.180 0.210 -0.030
乙的负对数概率斜率 -0.700
```

::: v-pre
## 5. 穷举一层中的所有权重符号

两维输入固定。四种等可能的符号组合给出精确的总体二阶矩。
:::

<p class="nb-label">In [5]</p>

```python
from itertools import product
from statistics import mean


for variance in (0.5, 1.0):
    activations = [relu(sqrt(variance)*(a+b)) for a, b in product([-1, 1], repeat=2)]
    second = mean(x*x for x in activations)
    print(f"权重方差 {variance}  二阶矩 {second:.3f}  方差 {second-mean(activations)**2:.3f}")
print(f"八层零点 sigmoid 导数乘积 {0.25**8:.7g}")
```

```text
权重方差 0.5  二阶矩 0.500  方差 0.375
权重方差 1.0  二阶矩 1.000  方差 0.750
八层零点 sigmoid 导数乘积 1.525879e-05
```

[返回《激活函数》](/math-for-llms/activation-functions) · [全书目录](/math-for-llms/)
