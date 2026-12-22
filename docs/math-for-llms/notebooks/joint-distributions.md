---
title: "联合分布（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/joint-distributions) · <a href="/math-for-llms/notebooks/joint-distributions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/joint-distributions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 联合分布

[返回中文讲义](/math-for-llms/joint-distributions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从生成规则构建联合表

甲后面再来甲的概率是 0.8，乙后面来甲的概率是 0.3。先看每行的和。
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose, log
from itertools import product

names = "甲乙"
first = [0.6, 0.4]
transition = [[0.8, 0.2], [0.3, 0.7]]
joint = [[p*x for x in row] for p, row in zip(first, transition)]
second = [sum(col) for col in zip(*joint)]
for i, row in enumerate(joint):
    print(f"首位{names[i]}  {row[0]:.2f}  {row[1]:.2f}  行和 {sum(row):.2f}")
print("列和", *(f"{x:.2f}" for x in second))
assert isclose(sum(second), 1)
```

```text
首位甲  0.48  0.12  行和 0.60
首位乙  0.12  0.28  行和 0.40
列和 0.60 0.40
```

::: v-pre
## 2. 反向条件化

在末位已知的条件下反推首位。列归一化与原来的行归一化有何不同？
:::

<p class="nb-label">In [2]</p>

```python
for j, mass in enumerate(second):
    print(f"已知末位{names[j]}  首位甲 {joint[0][j]/mass:.2f}")
```

```text
已知末位甲  首位甲 0.80
已知末位乙  首位甲 0.30
```

::: v-pre
## 3. 保持边缘不动，重排四格

固定两个位置的甲概率均为 0.6。只改变左上角，另外三格由行列和决定。
:::

<p class="nb-label">In [3]</p>

```python
def table(t):
    p = first[0]
    return [[t, p-t], [p-t, 1-2*p+t]]


frames = []
for t in [0.2, 0.3, 0.36, 0.48, 0.6]:
    cells = table(t)
    assert min(map(min, cells)) >= -1e-12
    assert all(isclose(sum(row), p) for row, p in zip(cells, first))
    cov = t-first[0]**2
    print(f"甲甲 {t:.2f}  协方差 {cov:.2f}  相关系数 {cov/0.24:.3f}")
    frames.append(dict(cells=[[names[i]+names[j], f"{cells[i][j]:.2f}"]
                              for i, j in product(range(2), repeat=2)],
                       caption=f"两边的甲概率仍为 0.6。甲甲占 {t:.2f}，协方差为 {cov:.2f}。"))
```

```text
甲甲 0.20  协方差 -0.16  相关系数 -0.667
甲甲 0.30  协方差 -0.06  相关系数 -0.250
甲甲 0.36  协方差 0.00  相关系数 0.000
甲甲 0.48  协方差 0.12  相关系数 0.500
甲甲 0.60  协方差 0.24  相关系数 1.000
```

::: v-pre
## 4. 延长到三个位置

假设每一步都只依赖前一个词元。检查八条路径的概率总和，再对照对数和。
:::

<p class="nb-label">In [4]</p>

```python
def sequence(i, j, k):
    return first[i]*transition[i][j]*transition[j][k]


assert isclose(sum(sequence(*s) for s in product(range(2), repeat=3)), 1)
value = sequence(0, 1, 0)
assert isclose(log(value), sum(map(log, [first[0], transition[0][1], transition[1][0]])))
print(f"甲乙甲 {value:.6f}  负对数 { -log(value):.6f}")
```

```text
甲乙甲 0.036000  负对数 3.324236
```

::: v-pre
## 5. 两两独立是否足够

用两个公平比特生成第三个异或位。核对三张两变量表，再看三者同时为零。
:::

<p class="nb-label">In [5]</p>

```python
triples = [(x, y, x ^ y) for x, y in product(range(2), repeat=2)]
for i, j in [(0, 1), (1, 2), (0, 2)]:
    assert len({(t[i], t[j]) for t in triples}) == 4
print(f"三者全零 {triples.count((0,0,0))/4:.3f}  边缘连乘 {0.5**3:.3f}")
```

```text
三者全零 0.250  边缘连乘 0.125
```

[返回《联合分布》](/math-for-llms/joint-distributions) · [全书目录](/math-for-llms/)
