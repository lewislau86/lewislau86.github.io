---
title: "互信息（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/mutual-information) · <a href="/math-for-llms/notebooks/mutual-information.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/mutual-information.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 互信息

[返回中文讲义](/math-for-llms/mutual-information) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从联合表直接算互信息

把联合概率和独立假设逐格相除。哪一格最常见，哪一格的比值最大？
:::

<p class="nb-label">In [1]</p>

```python
from math import log2, isclose

def contributions(table):
    row = [sum(r) for r in table]
    col = [sum(c) for c in zip(*table)]
    assert isclose(sum(row), 1) and min(map(min, table)) >= 0
    for i, r in enumerate(table):
        for j, a in enumerate(r):
            if a > 0:
                b = row[i]*col[j]
                yield a, b, log2(a/b)

def mi(table):
    return sum(a*v for a, b, v in contributions(table))

joint = [[0.48, 0.12], [0.12, 0.28]]
scores = list(contributions(joint))
gain = mi(joint)
print(f"互信息 {gain:.6f} bit")
```

```text
互信息 0.185277 bit
```

::: v-pre
## 2. 区分单次证据与平均收益

每一步加上一个格子的加权贡献，观察累加值是否只增不减。
:::

<p class="nb-label">In [2]</p>

```python
frames = []
total = 0
for name, (a, b, v) in zip(["甲甲", "甲乙", "乙甲", "乙乙"], scores):
    total += a*v
    frames.append(dict(cells=[["词元对", name], ["PMI", f"{v:+.4f}"],
                              ["加权贡献", f"{a*v:+.4f}"], ["累计 / bit", f"{total:.4f}"]],
                       caption=f"{name} 实际占 {a:.0%}，独立时占 {b:.0%}。本格按实际比例加权。"))
    print(f"{name}：PMI {v:+.6f}，贡献 {a*v:+.6f}，累计 {total:.6f}")
```

```text
甲甲：PMI +0.415037，贡献 +0.199218，累计 0.199218
甲乙：PMI -1.000000，贡献 -0.120000，累计 0.079218
乙甲：PMI -1.000000，贡献 -0.120000，累计 -0.040782
乙乙：PMI +0.807355，贡献 +0.226059，累计 0.185277
```

::: v-pre
## 3. 让前一个词元通过噪声通道

上文以概率 e 翻转，目标不变。把 e 改成 1，猜测信息是否全部消失。
:::

<p class="nb-label">In [3]</p>

```python
def noisy(table, e):
    return [[(1-e)*a+e*b for a, b in zip(table[i], table[1-i])] for i in range(2)]

for e in [0, 0.1, 0.25, 0.5, 1]:
    retained = mi(noisy(joint, e))
    assert -1e-12 <= retained <= gain+1e-12
    print(f"翻转 {e:.0%}：保留 {retained:.6f} bit")
```

```text
翻转 0%：保留 0.185277 bit
翻转 10%：保留 0.115479 bit
翻转 25%：保留 0.043953 bit
翻转 50%：保留 0.000000 bit
翻转 100%：保留 0.185277 bit
```

::: v-pre
## 4. 单独看不到，合在一起能确定

两枚独立公平硬币的异或值是标签。固定其中一枚，再看另一枚提供多少信息。
:::

<p class="nb-label">In [4]</p>

```python
unseen = [[0.25, 0.25], [0.25, 0.25]]
given_zero = [[0.5, 0], [0, 0.5]]
given_one = [[0, 0.5], [0.5, 0]]
conditional = (mi(given_zero)+mi(given_one))/2
print(f"异或：单独 {mi(unseen):.6f}，知道另一枚后 {conditional:.6f} bit")
```

```text
异或：单独 0.000000，知道另一枚后 1.000000 bit
```

::: v-pre
## 5. 穷举四对独立样本

总体完全独立。枚举所有等可能的数据集，量出把频率代入公式的平均偏差。
:::

<p class="nb-label">In [5]</p>

```python
from itertools import product

n = 4
values = []
for draws in product(range(4), repeat=n):
    freq = [draws.count(i)/n for i in range(4)]
    values.append(mi([freq[:2], freq[2:]]))
bias = sum(values)/len(values)
print(f"{len(values)} 份数据，平均经验互信息 {bias:.6f} bit")
```

```text
256 份数据，平均经验互信息 0.237288 bit
```

[返回《互信息》](/math-for-llms/mutual-information) · [全书目录](/math-for-llms/)
