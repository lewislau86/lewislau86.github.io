---
title: "RNN 与 LSTM（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/rnn-and-lstm) · <a href="/math-for-llms/notebooks/rnn-and-lstm.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/rnn-and-lstm.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# RNN 与 LSTM

[返回中文讲义](/math-for-llms/rnn-and-lstm) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose
r, f = 0.5, 0.9
state = memory = 1.0
chart = "不再写入时的两条记忆路径"
columns = ['间隔步数', '递归系数', '遗忘门', '直接路径']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 不再写入时的两条记忆路径
:::

<p class="nb-label">In [2]</p>

```python
for t in range(7):
    record([t, f"{state:.5f}", f"{f:.2f}", f"{memory:.5f}"],
           f"经过 {t} 次连乘，左侧是线性递推的保留量，右侧是细胞状态的直接保留量。")
    assert isclose(state, r**t) and isclose(memory, f**t)
    state *= r
    memory *= f
```

```text
0  1.00000  0.90  1.00000
1  0.50000  0.90  0.90000
2  0.25000  0.90  0.81000
3  0.12500  0.90  0.72900
4  0.06250  0.90  0.65610
5  0.03125  0.90  0.59049
6  0.01562  0.90  0.53144
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
from math import log
assert isclose(memory, f**7)
print(f"遗忘门路径半衰期 {log(0.5)/log(f):.3f} 步")
```

```text
遗忘门路径半衰期 6.579 步
```

[返回《RNN 与 LSTM》](/math-for-llms/rnn-and-lstm) · [全书目录](/math-for-llms/)
