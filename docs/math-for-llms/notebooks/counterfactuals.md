---
title: "反事实（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/counterfactuals) · <a href="/math-for-llms/notebooks/counterfactuals.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/counterfactuals.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 反事实

[返回中文讲义](/math-for-llms/counterfactuals) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一个背景下计算两个潜在结果

先用共享阈值模型。难度、路由噪声和作答噪声一起确定一个单位。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
from itertools import product
from collections import Counter

units = list(product((0, 1), range(10), range(10)))


def potential(unit, a):
    d, u, v = unit
    return int(v < ((8, 9), (2, 5))[d][a])


def factual(unit):
    d, u, v = unit
    a = int(u < (2, 8)[d])
    return a, potential(unit, a)


def effect(group):
    return F(sum(potential(t, 1)-potential(t, 0) for t in group), len(group))


print("总体 ATE", effect(units))
print("已查 ATT", effect([t for t in units if factual(t)[0]]))
for d in (0, 1):
    print(f"D={d} CATE", effect([t for t in units if t[0] == d]))
```

```text
总体 ATE 1/5
已查 ATT 13/50
D=0 CATE 1/10
D=1 CATE 3/10
```

::: v-pre
## 2. 已知难题没查且答错，反推可能背景

从事实世界筛选，再对同一批背景强制开启检索。不要重新抽作答噪声。
:::

<p class="nb-label">In [2]</p>

```python
evidence = [t for t in units if t[0] == 1 and factual(t) == (0, 0)]
helped = [t for t in evidence if potential(t, 1)]
print("相容背景", len(evidence), "可挽回", len(helped))
print("作答噪声", sorted({t[2] for t in evidence}))
print("挽回概率", F(len(helped), len(evidence)))
```

```text
相容背景 16 可挽回 6
作答噪声 [2, 3, 4, 5, 6, 7, 8, 9]
挽回概率 3/8
```

::: v-pre
## 3. 固定两边的答对数，改变配对

难题的十个等可能位置中，关时两处答对，开时五处答对。允许两组重叠数改变。
:::

<p class="nb-label">In [3]</p>

```python
size, off, on = 10, 2, 5


def coupling(k):
    left = set(range(off))
    right = set(range(k)) | set(range(off, off+on-k))
    return [(int(i in left), int(i in right)) for i in range(size)]


lo, hi = max(0, off+on-size), min(off, on)
tables = []
for k in range(hi, lo-1, -1):
    pairs = coupling(k)
    counts = Counter(pairs)
    row = [counts[key] for key in [(0, 0), (0, 1), (1, 0), (1, 1)]]
    tables.append((k, row))
    assert sum(x for x, y in pairs) == off and sum(y for x, y in pairs) == on
    print(f"重叠 {k}  类型数", *row, "净增", row[1]-row[2])
```

```text
重叠 2  类型数 5 3 0 2 净增 3
重叠 1  类型数 4 4 1 1 净增 3
重叠 0  类型数 3 5 2 0 净增 3
```

::: v-pre
## 4. 两个不同的归因问题

关时答错的有几人会被挽回？开时答对的有几人依赖检索？分母不同。
:::

<p class="nb-label">In [4]</p>

```python
frames = []
for k, (neither, gain, loss, both) in tables:
    rescue = F(gain, size-off)
    necessary = F(gain, on)
    print(f"重叠 {k}  挽回 {rescue}  必要 {necessary}")
    frames.append(dict(cells=[["都对", str(both)], ["挽回数", str(gain)],
                              ["受损数", str(loss)], ["挽回概率", str(rescue)]],
                       caption=f"两边都对的有 {k} 份，挽回 {gain} 份、损失 {loss} 份，净增 {gain-loss} 份。"))
```

```text
重叠 2  挽回 3/8  必要 3/5
重叠 1  挽回 1/2  必要 4/5
重叠 0  挽回 5/8  必要 1
```

::: v-pre
## 5. 不指定配对，直接求界

把第三格的 on 从 5 改成 6，从第三格重跑，观察挽回概率上下界。
:::

<p class="nb-label">In [5]</p>

```python
lower, upper = F(on-hi, size-off), F(on-lo, size-off)
print("挽回概率范围", lower, "至", upper)
print("若假设无人受损", F(on-off, size-off) if on >= off else "与边际冲突")
assert [max(0, on-off), min(on, size-off)] == [on-hi, on-lo]
```

```text
挽回概率范围 3/8 至 5/8
若假设无人受损 3/8
```

[返回《反事实》](/math-for-llms/counterfactuals) · [全书目录](/math-for-llms/)
