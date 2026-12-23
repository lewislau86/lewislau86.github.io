---
title: "VC 维（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/vc-dimension) · <a href="/math-for-llms/notebooks/vc-dimension.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/vc-dimension.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# VC 维

[返回中文讲义](/math-for-llms/vc-dimension) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 固定三个有序的传感器读数

先写下三个位置全部可能的二元标签。输入顺序始终从暗到亮。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from math import comb

points = [2, 4, 7]


def words(m):
    return {''.join(bits) for bits in product("01", repeat=m)}


print("全部标记", sorted(words(len(points))))
```

```text
全部标记 ['000', '001', '010', '011', '100', '101', '110', '111']
```

::: v-pre
## 2. 枚举阈值和单区间能切出的标签

同一读数必须得到同一标签。把三个读数换成 2、2、7 再观察。
:::

<p class="nb-label">In [2]</p>

```python
def patterns(xs):
    grid = sorted(set(xs))
    positions = [grid.index(x) for x in xs]
    k = len(grid)
    threshold = {''.join(str(int(j >= t)) for j in positions) for t in range(k+1)}
    interval = {''.join(str(int(a <= j < b)) for j in positions)
                for a in range(k+1) for b in range(a, k+1)}
    return threshold, interval


th, iv = patterns(points)
print("阈值", sorted(th))
print("单区间缺失", sorted(words(len(points))-iv))
```

```text
阈值 ['000', '001', '011', '111']
单区间缺失 ['101']
```

::: v-pre
## 3. 两个点能否全部实现

打散只要求存在一组点。对实线上的互异点，顺序决定了所有可能性。
:::

<p class="nb-label">In [3]</p>

```python
for xs in ([2], [2, 7], [2, 4, 7], [2, 2, 7]):
    a, b = patterns(xs)
    print(xs, "阈值", len(a), "单区间", len(b), "全部", 2**len(xs))
```

```text
[2] 阈值 2 单区间 2 全部 2
[2, 7] 阈值 3 单区间 4 全部 4
[2, 4, 7] 阈值 4 单区间 7 全部 8
[2, 2, 7] 阈值 3 单区间 4 全部 8
```

::: v-pre
## 4. 逐个加入新点，检查增长函数

图中三根柱依次是阈值、单区间、所有标记。各自除以全部标记数。
:::

<p class="nb-label">In [4]</p>

```python
def sauer(m, d):
    return sum(comb(m, j) for j in range(min(m, d)+1))


rows, frames = [], []
for m in range(1, 9):
    a, b = patterns(list(range(m)))
    counts = [len(a), len(b), 2**m]
    assert counts[:2] == [sauer(m, 1), sauer(m, 2)]
    rows.append((m, *counts))
    print(f"{m} 点  阈值 {len(a)}  单区间 {len(b)}  全部 {2**m}")
    frames.append(dict(cells=[["互异点数", str(m)], ["阈值", str(len(a))],
                              ["单区间", str(len(b))], ["所有标记", str(2**m)]],
                       caption=f"{m} 个点，单区间覆盖全部标记中的 {len(b)/2**m:.2%}。",
                       plot=dict(values=[v/2**m for v in counts], low=0, high=1,
                                 bars=True, left="阈值", right="全部标记")))
```

```text
1 点  阈值 2  单区间 2  全部 2
2 点  阈值 3  单区间 4  全部 4
3 点  阈值 4  单区间 7  全部 8
4 点  阈值 5  单区间 11  全部 16
5 点  阈值 6  单区间 16  全部 32
6 点  阈值 7  单区间 22  全部 64
7 点  阈值 8  单区间 29  全部 128
8 点  阈值 9  单区间 37  全部 256
```

::: v-pre
## 5. 数一数能否给同一个前缀接两种末位

把最后一点拿掉。能向两边延伸的前缀会额外贡献一种标记。
:::

<p class="nb-label">In [5]</p>

```python
def split_prefixes(strings):
    left = {w[:-1] for w in strings if w[-1] == "0"}
    right = {w[:-1] for w in strings if w[-1] == "1"}
    return left | right, left & right


prefix, both = split_prefixes(patterns([1, 2, 3, 4])[1])
print("四点单区间", len(prefix), "+", len(both), "=", len(prefix)+len(both))
print("可接两种末位的前缀", sorted(both))
```

```text
四点单区间 7 + 4 = 11
可接两种末位的前缀 ['000', '001', '011', '111']
```

[返回《VC 维》](/math-for-llms/vc-dimension) · [全书目录](/math-for-llms/)
