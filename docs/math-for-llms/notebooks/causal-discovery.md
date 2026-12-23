---
title: "因果发现（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/causal-discovery) · <a href="/math-for-llms/notebooks/causal-discovery.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/causal-discovery.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 因果发现

[返回中文讲义](/math-for-llms/causal-discovery) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从两个有噪声的通道得到联合计数

A 是检索，M 是证据到达，Y 是答对。每个通道在五格里有四格照抄输入。
:::

<p class="nb-label">In [1]</p>

```python
from collections import Counter
from itertools import product, combinations
from fractions import Fraction as F
from math import log

bits = (0, 1)
copies = 4


def channel(x, u):
    return x if u < copies else 1-x


chain = []
for a, u, v in product(bits, range(5), range(5)):
    m = channel(a, u)
    chain.append((a, m, channel(m, v)))
for a in bits:
    print(f"A={a}  按 MY=00,01,10,11", *(chain.count((a, m, y)) for m, y in product(bits, repeat=2)))
```

```text
A=0  按 MY=00,01,10,11 16 4 1 4
A=1  按 MY=00,01,10,11 4 1 4 16
```

::: v-pre
## 2. 用二乘二行列式找分离集

对三个候选点对先查边际，再分层。只有每个非空层都独立，才记为条件独立。
:::

<p class="nb-label">In [2]</p>

```python
def det(rows, i, j):
    c = Counter((r[i], r[j]) for r in rows)
    return c[0, 0]*c[1, 1] - c[0, 1]*c[1, 0]


def skeleton(rows):
    removed = {}
    for i, j in combinations(range(3), 2):
        k = 3-i-j
        if det(rows, i, j) == 0:
            removed[i, j] = ()
        elif all(det([r for r in rows if r[k] == b], i, j) == 0 for b in bits):
            removed[i, j] = (k,)
    return removed


def examine(rows):
    print("两端行列式", det(rows, 0, 2), "按 M 分层",
          *(det([r for r in rows if r[1] == b], 0, 2) for b in bits))
    removed = skeleton(rows)
    assert set(removed) == {(0, 2)}
    print("A 与 Y 的分离集", "{M}" if removed[0, 2] else "空集")
    return "A — M — Y" if removed[0, 2] else "A → M ← Y"


line = examine(chain)
print(line)
```

```text
两端行列式 225 按 M 分层 0 0
A 与 Y 的分离集 {M}
A — M — Y
```

::: v-pre
## 3. 换成两个原因汇入同一标记

中间列现在是复核标记。检索和答对由独立硬币决定，至少有一个为真时更容易被标记。
:::

<p class="nb-label">In [3]</p>

```python
review = [(a, int(u < (4 if a or y else 1)), y)
          for a, y, u in product(bits, bits, range(5))]
vee = examine(review)
print(vee.replace("M", "R"))
```

```text
两端行列式 0 按 M 分层 3 -12
A 与 Y 的分离集 空集
A → R ← Y
```

::: v-pre
## 4. 比较三个方向的拟合和复杂度

每个二元节点每种父配置需要一个自由参数。这里用越小越好的 BIC。
:::

<p class="nb-label">In [4]</p>

```python
def likelihood(rows, parents):
    ll, params = 0.0, 0
    for i, ps in enumerate(parents):
        params += 2**len(ps)
        table = Counter((tuple(r[j] for j in ps), r[i]) for r in rows)
        for (key, value), n in table.items():
            ll += n*log(n/(table[key, 0]+table[key, 1]))
    return -2*ll + params*log(len(rows))


graphs = {"A → M → Y": ((), (0,), (1,)),
          "A ← M → Y": ((1,), (), (1,)),
          "A ← M ← Y": ((1,), (2,), ()),
          "A → M ← Y": ((), (0, 2), ())}
for graph, parents in graphs.items():
    print(graph, f"BIC {likelihood(chain, parents):.3f}")
```

```text
A → M → Y BIC 188.955
A ← M → Y BIC 188.955
A ← M ← Y BIC 188.955
A → M ← Y BIC 199.495
```

::: v-pre
## 5. 逐个截断分解，预测强制检索的结果

仅对前三个能拟合链数据的图，按各自的父节点表重建分布。把 copies 改为 3 后重跑全本。
:::

<p class="nb-label">In [5]</p>

```python
def predict(parents, action):
    mass = F(0)
    for m, y in product(bits, repeat=2):
        row = (action, m, y)
        prob = F(1)
        for i in (1, 2):  # 已指定 A，略过它的因子
            sample = [r for r in chain if all(r[j] == row[j] for j in parents[i])]
            prob *= F(sum(r[i] == row[i] for r in sample), len(sample))
        mass += y*prob
    return mass


predictions = []
frames = []
for graph, parents in list(graphs.items())[:3]:
    p0, p1 = [predict(parents, a) for a in bits]
    predictions.append((graph, p0, p1))
    print(graph, "关闭", p0, "开启", p1, "差", p1-p0)
    frames.append(dict(cells=[["候选图", graph], ["关闭", str(p0)],
                              ["开启", str(p1)], ["差值", str(p1-p0)]],
                       caption=f"按 {graph} 的分解移去 A 的因子，得到干预差 {p1-p0}。"))
assert predictions[0][2]-predictions[0][1] == F(2*copies-5, 5)**2
```

```text
A → M → Y 关闭 8/25 开启 17/25 差 9/25
A ← M → Y 关闭 1/2 开启 1/2 差 0
A ← M ← Y 关闭 1/2 开启 1/2 差 0
```

[返回《因果发现》](/math-for-llms/causal-discovery) · [全书目录](/math-for-llms/)
