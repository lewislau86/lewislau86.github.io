---
title: "位置编码（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/positional-encoding) · <a href="/math-for-llms/notebooks/positional-encoding.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/positional-encoding.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 位置编码

[返回中文讲义](/math-for-llms/positional-encoding) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import cos, sin, pi, isclose
angle = pi/6
q, k = (1, 0), (1, 0)
chart = "同时平移查询和键的位置"
columns = ['查询位置', '键位置', '相对距离', '旋转后点积']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同时平移查询和键的位置
:::

<p class="nb-label">In [2]</p>

```python
def rotate(x, pos):
    c, s = cos(angle*pos), sin(angle*pos)
    return (c*x[0]-s*x[1], s*x[0]+c*x[1])


def score(i, j):
    return sum(a*b for a,b in zip(rotate(q,i), rotate(k,j)))


for i,j in [(2,2),(2,1),(3,1),(8,6),(9,6)]:
    value = score(i,j)
    record([i,j,i-j,f"{value:.3f}"],f"相位差为 {(i-j)*30} 度，保留有符号的点积。")
    assert isclose(value,cos((i-j)*angle),abs_tol=1e-12)
```

```text
2  2  0  1.000
2  1  1  0.866
3  1  2  0.500
8  6  2  0.500
9  6  3  0.000
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert isclose(score(3,1),score(8,6))
assert isclose(score(12,0),score(0,0))
```

[返回《位置编码》](/math-for-llms/positional-encoding) · [全书目录](/math-for-llms/)
