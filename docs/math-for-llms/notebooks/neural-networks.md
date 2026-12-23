---
title: "神经网络（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/neural-networks) · <a href="/math-for-llms/notebooks/neural-networks.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/neural-networks.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 神经网络

[返回中文讲义](/math-for-llms/neural-networks) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product


def relu(z):
    return max(0, z)
chart = "两道折线怎样拼出异或"
columns = ['输入', '第一单元', '第二单元', '输出']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 两道折线怎样拼出异或
:::

<p class="nb-label">In [2]</p>

```python
outputs = []
for a,b in product((0,1), repeat=2):
    s = a + b
    h1, h2 = relu(s), relu(s-1)
    out = h1 - 2*h2
    outputs.append(out)
    record([f"({a}, {b})", h1, h2, out],
           f"输入和为 {s}，第二单元从第一单元的输出中扣掉 {2*h2}。")
```

```text
(0, 0)  0  0  0
(0, 1)  1  0  1
(1, 0)  1  0  1
(1, 1)  2  1  0
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert outputs == [a ^ b for a,b in product((0,1), repeat=2)]
def loss(w):
    return 0.5*(relu(w)-1)**2
eps = 1e-5
gradient = (loss(2+eps)-loss(2-eps))/(2*eps)
assert abs(gradient-1) < 1e-9
print(f"差分梯度 {gradient:.6f}")
```

```text
差分梯度 1.000000
```

[返回《神经网络》](/math-for-llms/neural-networks) · [全书目录](/math-for-llms/)
