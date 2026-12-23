---
title: "Transformer 架构（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/transformer-architecture) · <a href="/math-for-llms/notebooks/transformer-architecture.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/transformer-architecture.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# Transformer 架构

[返回中文讲义](/math-for-llms/transformer-architecture) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, sqrt, isclose
q = (1, 1)
keys = [(0,0), (1,1), (2,2)]
values = [2, 4, 10]
scores = [sum(a*b for a,b in zip(q,k))/sqrt(len(q)) for k in keys]
chart = "逐个放开可见的键"
columns = ['可见位置', '当前分数', '归一化分母', '加权输出']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 逐个放开可见的键
:::

<p class="nb-label">In [2]</p>

```python
def read(end, v):
    visible = scores[:end]
    weights = [exp(s-max(visible)) for s in visible]
    z = sum(weights)
    return z, sum(a*b for a,b in zip(weights,v))/z


for end in range(1,4):
    z, output = read(end, values)
    record([end, f"{scores[end-1]:.3f}", f"{z:.3f}", f"{output:.3f}"],
           f"固定同一个查询，前 {end} 个分数减去最大值后取指数，再归一化。")
```

```text
1  0.000  1.000  2.000
2  1.414  1.243  3.609
3  2.828  1.302  8.517
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert read(2, values) == read(2, [2,4,-1000])
assert isclose(read(3, [1,1,1])[1], 1)
assert read(3, values)[1] != read(3, [2,4,-1000])[1]
```

[返回《Transformer 架构》](/math-for-llms/transformer-architecture) · [全书目录](/math-for-llms/)
