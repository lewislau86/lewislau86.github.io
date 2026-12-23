---
title: "极小极大定理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/minimax-theorem) · <a href="/math-for-llms/notebooks/minimax-theorem.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/minimax-theorem.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 极小极大定理

[返回中文讲义](/math-for-llms/minimax-theorem) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
matrix = ((4,0),(1,3))
chart = "逐个概率比较两列的保底收益"
columns = ['首行概率', '第一列', '第二列', '保底值']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 逐个概率比较两列的保底收益
:::

<p class="nb-label">In [2]</p>

```python
def against_columns(p):
    return tuple(p*a + (1-p)*b for a,b in zip(*matrix))


bounds = {}
for p in (F(0),F(1,6),F(1,3),F(1,2),F(2,3),F(1)):
    left, right = against_columns(p)
    bounds[p] = min(left,right)
    record([p,left,right,bounds[p]],
           f"列方取较低的一列，行方至少得到 {bounds[p]} 分。")
```

```text
0  1  3  1
1/6  3/2  5/2  3/2
1/3  2  2  2
1/2  5/2  3/2  3/2
2/3  3  1  1
1  4  0  0
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
q = F(1,2)
upper = max(q*a+(1-q)*b for a,b in matrix)
assert max(bounds.values()) == upper == 2
assert against_columns(F(1,3)) == (2,2)
print("列方给出的上界", upper, "上下界差", upper-max(bounds.values()))
```

```text
列方给出的上界 2 上下界差 0
```

[返回《极小极大定理》](/math-for-llms/minimax-theorem) · [全书目录](/math-for-llms/)
