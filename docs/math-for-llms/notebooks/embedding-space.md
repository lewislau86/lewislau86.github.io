---
title: "嵌入空间（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/embedding-space) · <a href="/math-for-llms/notebooks/embedding-space.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/embedding-space.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 嵌入空间

[返回中文讲义](/math-for-llms/embedding-space) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, isclose
q = (1, 0)
base = (3, 4)
chart = "方向相同的向量放大后会怎样"
columns = ['放大倍数', '点积', '余弦', '欧氏距离']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 方向相同的向量放大后会怎样
:::

<p class="nb-label">In [2]</p>

```python
def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def unit(v):
    norm = hypot(*v)
    if not norm:
        raise ValueError("零向量没有方向")
    return tuple(x/norm for x in v)


for scale in (0.2, 0.5, 1, 2):
    v = tuple(scale*x for x in base)
    cos = dot(unit(q), unit(v))
    distance = hypot(*(a-b for a,b in zip(q,v)))
    record([scale, f"{dot(q,v):.2f}", f"{cos:.2f}", f"{distance:.3f}"],
           f"候选长度变为 {hypot(*v):g}，方向保持不变。")
    assert isclose(cos, 0.6)
```

```text
0.2  0.60  0.60  0.894
0.5  1.50  0.60  2.062
1  3.00  0.60  4.472
2  6.00  0.60  9.434
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert dot(q,base) > dot(q,q) > dot(unit(q),unit(base))
assert isclose(sum((a-b)**2 for a,b in zip(unit(q),unit(base))), 2-2*cos)
```

[返回《嵌入空间》](/math-for-llms/embedding-space) · [全书目录](/math-for-llms/)
