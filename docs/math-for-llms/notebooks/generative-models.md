---
title: "生成模型（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/generative-models) · <a href="/math-for-llms/notebooks/generative-models.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/generative-models.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 生成模型

[返回中文讲义](/math-for-llms/generative-models) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from math import log2, isclose
first = {"A": 0.6, "B": 0.4}
second = {"A": {"A": 0.75, "B": 0.25}, "B": {"A": 0.25, "B": 0.75}}
chart = "枚举两步生成的所有结局"
columns = ['序列', '首步概率', '条件概率', '联合概率']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 枚举两步生成的所有结局
:::

<p class="nb-label">In [2]</p>

```python
joint = {}
for a,b in product(first, repeat=2):
    p, q = first[a], second[a][b]
    joint[a+b] = p*q
    record([a+b, f"{p:.2f}", f"{q:.2f}", f"{p*q:.2f}"],
           f"先沿 {a} 分支分配概率，再把其中的 {q:.0%} 分给 {b}。")
```

```text
AA  0.60  0.75  0.45
AB  0.60  0.25  0.15
BA  0.40  0.25  0.10
BB  0.40  0.75  0.30
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
def entropy(probs):
    return -sum(p*log2(p) for p in probs if p)
assert isclose(sum(joint.values()), 1)
bits = entropy(joint.values())
assert isclose(bits, entropy(first.values()) + sum(
    first[a]*entropy(second[a].values()) for a in first))
print(f"联合熵 {bits:.4f} bit")
```

```text
联合熵 1.7822 bit
```

[返回《生成模型》](/math-for-llms/generative-models) · [全书目录](/math-for-llms/)
