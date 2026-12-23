---
title: "规模定律（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/scaling-laws) · <a href="/math-for-llms/notebooks/scaling-laws.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/scaling-laws.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 规模定律

[返回中文讲义](/math-for-llms/scaling-laws) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, isclose
budget = 64
floor = 1.0
chart = "固定计算预算，交换参数和数据"
columns = ['参数单位', '数据单位', '参数项', '总损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 固定计算预算，交换参数和数据
:::

<p class="nb-label">In [2]</p>

```python
losses = {}
for n in (2,4,8,16,32):
    tokens = budget/n
    parameter_term = 2/sqrt(n)
    loss = floor + parameter_term + 1/sqrt(tokens)
    losses[n] = loss
    record([n,int(tokens),f"{parameter_term:.3f}",f"{loss:.3f}"],
           f"预算乘积为 {budget}，数据不足贡献 {1/sqrt(tokens):.3f}。")
```

```text
2  32  1.414  2.591
4  16  1.000  2.250
8  8  0.707  2.061
16  4  0.500  2.000
32  2  0.354  2.061
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
optimum = 2*sqrt(budget)
assert min(losses,key=losses.get) == optimum
assert isclose(losses[optimum]-floor, 2*sqrt(2/sqrt(budget)))
```

[返回《规模定律》](/math-for-llms/scaling-laws) · [全书目录](/math-for-llms/)
