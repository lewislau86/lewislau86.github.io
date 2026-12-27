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

routes = [0, 0, 0, 0, 0, 1, 1, 2]
experts = 4
loads = Counter(routes)
chart = "给相同路由分配不同容量"
columns = ["容量因子", "每专家上限", "接收数", "溢出数"]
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
for factor in (1, 1.25, 2, 2.5):
    cap = ceil(factor * len(routes) / experts)
    accepted = sum(min(loads[e], cap) for e in range(experts))
    overflow = sum(max(0, loads[e] - cap) for e in range(experts))
    record(
        [factor, cap, accepted, overflow],
        f"最忙的专家收到 {max(loads.values())} 次请求，其中 {min(cap,max(loads.values()))} 次可执行。",
    )
    assert accepted + overflow == len(routes)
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
balanced = Counter([0, 1, 2, 3] * 2)
assert sum(min(n, 2) for n in balanced.values()) == len(routes)
```

::: v-pre
## 4. 保持路由不变，只调专家容量

圆点对应原始词元编号；绿色已接收、橙色溢出、灰色空闲名额。
:::

<p class="nb-label">In [4]</p>

```python
factors = [1, 1.25, 2, 2.5]
lens = dict(
    title="提高专家容量，观察溢出与空闲",
    figure="expert-routing",
    controls=[dict(label="容量因子", values=factors, initial=1)],
    scenarios=[],
)
for factor in factors:
    cap = ceil(factor * len(routes) / experts)
    dots_lens = []
    labels_lens = []
    for e in range(experts):
        ids = [t + 1 for t, r in enumerate(routes) if r == e]
        labels_lens.append(dict(point=[70, 95 + 62 * e], text=f"专家 {e}"))
        for t in range(max(cap, len(ids))):
            pt = [180 + 65 * t, 95 + 62 * e]
            color = "grid" if t >= len(ids) else "teal" if t < cap else "gold"
            dots_lens.append(dict(point=pt, color=color, r=19))
            labels_lens.append(
                dict(point=pt, text=str(ids[t]) if t < len(ids) else "空", small=True)
            )
    accepted = sum(min(loads[e], cap) for e in range(experts))
    assert accepted + sum(max(0, loads[e] - cap) for e in range(experts)) == len(routes)
    lens["scenarios"].append(
        dict(
            params=[factor],
            frames=[
                dict(
                    dots=dots_lens,
                    labels=labels_lens,
                    metrics=[
                        ["每专家容量", str(cap)],
                        ["接收", str(accepted)],
                        ["溢出", str(len(routes) - accepted)],
                        ["空闲名额", str(experts * cap - accepted)],
                    ],
                    caption="只增加容量，不改变词元的专家选择；提高容量会同时增加预留名额。",
                )
            ],
        )
    )
```

[返回《混合专家与路由》](/math-for-llms/expert-routing) · [全书目录](/math-for-llms/)
