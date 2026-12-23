---
title: "混合专家与路由（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/expert-routing) · <a href="/math-for-llms/notebooks/expert-routing.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/expert-routing.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 混合专家与路由

[返回中文讲义](/math-for-llms/expert-routing) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from collections import Counter
from math import ceil
routes = [0,0,0,0,0,1,1,2]
experts = 4
loads = Counter(routes)
chart = "给相同路由分配不同容量"
columns = ['容量因子', '每专家上限', '接收数', '溢出数']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 给相同路由分配不同容量
:::

<p class="nb-label">In [2]</p>

```python
for factor in (1,1.25,2,2.5):
    cap = ceil(factor*len(routes)/experts)
    accepted = sum(min(loads[e],cap) for e in range(experts))
    overflow = sum(max(0,loads[e]-cap) for e in range(experts))
    record([factor,cap,accepted,overflow],
           f"最忙的专家收到 {max(loads.values())} 次请求，其中 {min(cap,max(loads.values()))} 次可执行。")
    assert accepted+overflow == len(routes)
```

```text
1  2  5  3
1.25  3  6  2
2  4  7  1
2.5  5  8  0
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert loads[3] == 0 and overflow == 0
balanced = Counter([0,1,2,3]*2)
assert sum(min(n,2) for n in balanced.values()) == len(routes)
```

[返回《混合专家与路由》](/math-for-llms/expert-routing) · [全书目录](/math-for-llms/)
