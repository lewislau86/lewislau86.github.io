---
title: "集合与逻辑（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/sets-and-logic) · <a href="/math-for-llms/notebooks/sets-and-logic.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/sets-and-logic.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 集合与逻辑

[返回中文讲义](/math-for-llms/sets-and-logic) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 一条序列，三种计数方式

把两条短句拼在一起。先数位置，再数不同词元，最后找出两句共享的词元。
:::

<p class="nb-label">In [1]</p>

```python
from collections import Counter
from itertools import product

tokens = ['我', '爱', '猫', '我', '爱', '狗']
docs = ['甲'] * 3 + ['乙'] * 3
U = set(range(1, len(tokens) + 1))
A, B = set(tokens[:3]), set(tokens[3:])
assert len(A | B) == len(A) + len(B) - len(A & B)
print('位置数', len(U), '词表大小', len(A | B), '“我”的次数', Counter(tokens)['我'])
print('共有', sorted(A & B), '只在甲', sorted(A - B))
```

```text
位置数 6 词表大小 4 “我”的次数 2
共有 ['我', '爱'] 只在甲 ['猫']
```

::: v-pre
## 2. 逐行建立因果掩码和文档掩码

把查询移到第 4 个位置。只看过去和自己，能否挡住上一条短句？
:::

<p class="nb-label">In [2]</p>

```python
def allowed(i):
    past = {j for j in U if j <= i}
    same = {j for j in U if docs[j-1] == docs[i-1]}
    return past, same, past & same


rows = [allowed(i) for i in sorted(U)]
visible = {(i, j) for i, (_, _, keys) in enumerate(rows, 1) for j in keys}
for i, (_, _, keys) in enumerate(rows, 1):
    print('查询', i, '可见', sorted(keys))
frames = []
for i, (past, same, keys) in enumerate(rows, 1):
    assert U - keys == (U - past) | (U - same)
    frames.append(dict(
        cells=[['键 ' + str(j), '可读' if j in keys else '屏蔽'] for j in sorted(U)],
        caption=f'查询 {i}（{docs[i-1]} · {tokens[i-1]}）：因果条件允许 {sorted(past)}，'
                f'同文档条件允许 {sorted(same)}，取交集后剩 {sorted(keys)}。'))
```

```text
查询 1 可见 [1]
查询 2 可见 [1, 2]
查询 3 可见 [1, 2, 3]
查询 4 可见 [4]
查询 5 可见 [4, 5]
查询 6 可见 [4, 5, 6]
```

::: v-pre
## 3. 枚举真值表，找出把“且”写成“或”的后果

用 1 表示真。先看两列条件恰好有一列为真的情况。
:::

<p class="nb-label">In [3]</p>

```python
print('因果 同文档 且 或 蕴含')
for p, q in product([0, 1], repeat=2):
    print(p, q, p & q, p | q, int(not p or q))
bad = {(i, j) for i, (past, same, _) in enumerate(rows, 1) for j in past | same}
print('正确', len(visible), '误放行', len(bad - visible))
assert (4, 3) in bad - visible and (4, 5) in bad - visible
```

```text
因果 同文档 且 或 蕴含
0 0 0 0 1
0 1 0 1 1
1 0 0 1 0
1 1 1 1 1
正确 12 误放行 15
```

::: v-pre
## 4. 交换量词，比较每行非空和公共列非空

先让每个查询自己挑键，再要求它们都挑同一个键。
:::

<p class="nb-label">In [4]</p>

```python
each = all(any((i, j) in visible for j in U) for i in U)
shared = any(all((i, j) in visible for i in U) for j in U)
print('每行有键', each, '有公共键', shared)
assert each and not shared
assert all((i, i) in visible for i in U)
assert all((i, k) in visible for i, j in visible for h, k in visible if h == j)
```

```text
每行有键 True 有公共键 False
```

::: v-pre
## 5. 练习：限制窗口，并检查是否出现空行

窗口宽度包含当前位置。把小于等于换成严格小于后，哪两行需要额外处理？
:::

<p class="nb-label">In [5]</p>

```python
window = {(i, j) for i, j in visible if i - j < 2}
strict = {(i, j) for i, j in visible if i != j}
empty = sorted(U - {i for i, j in strict})
print('窗口内的配对数', len(window), '严格过去时的空行', empty)
assert empty == [1, 4]
```

```text
窗口内的配对数 10 严格过去时的空行 [1, 4]
```

[返回《集合与逻辑》](/math-for-llms/sets-and-logic) · [全书目录](/math-for-llms/)
