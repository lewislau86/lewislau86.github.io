---
title: "σ 代数（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/sigma-algebras) · <a href="/math-for-llms/notebooks/sigma-algebras.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/sigma-algebras.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# σ 代数

[返回中文讲义](/math-for-llms/sigma-algebras) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 三个字段给出八条可能的路径

三位数字依次表示检索、引用、出错。这里只问事件能否判断，不指定概率。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product

paths = ["".join(row) for row in product("01", repeat=3)]
omega = frozenset(paths)
error = frozenset(x for x in paths if x[2] == "1")
print("完整路径", paths)
print("答错事件", sorted(error))
```

```text
完整路径 ['000', '001', '010', '011', '100', '101', '110', '111']
答错事件 ['001', '011', '101', '111']
```

::: v-pre
## 2. 让观察值相同的路径留在同一块

把前缀长度从 1 改成 2，观察哪几条路径仍然无法区分。
:::

<p class="nb-label">In [2]</p>

```python
def partition(observe):
    groups = {}
    for x in paths:
        groups.setdefault(observe(x), set()).add(x)
    return [frozenset(g) for g in groups.values()]


def by_prefix(k):
    return partition(lambda x: x[:k])


print("前两位相同的分块", [sorted(b) for b in by_prefix(2)])
```

```text
前两位相同的分块 [['000', '001'], ['010', '011'], ['100', '101'], ['110', '111']]
```

::: v-pre
## 3. 穷举所有整块的并

先只拿空集，每读一块，就把“取它”的选择加入已有结果。
:::

<p class="nb-label">In [3]</p>

```python
def events(blocks):
    choices = {frozenset()}
    for block in blocks:
        choices |= {a | block for a in choices}
    return choices


def visible(event, blocks):
    return all(not (event & b) or b <= event for b in blocks)


known = events(by_prefix(2))
print("能否判断答错", error in known)
print("能否判断检索且未引用", frozenset(x for x in paths if x[:2] == "10") in known)
```

```text
能否判断答错 False
能否判断检索且未引用 True
```

::: v-pre
## 4. 从空日志逐步开放字段

每根柱子对应一块，高度为包含的完整路径数。事件个数包括空集和全集。
:::

<p class="nb-label">In [4]</p>

```python
frames, stages = [], []
for k in range(4):
    blocks = by_prefix(k)
    family = events(blocks)
    assert len(family) == 2**len(blocks)
    assert all(omega-a in family and visible(a, blocks) for a in family)
    assert all(a | b in family for a in family for b in family)
    verdict = "能" if error in family else "不能"
    stages.append((k, blocks, len(family)))
    print(f"前 {k} 位  分块 {len(blocks)}  事件 {len(family)}  {verdict}判断答错")
    frames.append(dict(cells=[["可见位数", str(k)], ["信息块", str(len(blocks))],
                              ["可判定事件", str(len(family))], ["能否判断答错", verdict]],
                       caption=f"只看前 {k} 位，每块还包含 {len(blocks[0])} 条完整路径。",
                       plot=dict(values=list(map(len, blocks)), low=0, high=len(paths),
                                 bars=True, left="第一块", right="每块的路径数")))
```

```text
前 0 位  分块 1  事件 2  不能判断答错
前 1 位  分块 2  事件 4  不能判断答错
前 2 位  分块 4  事件 16  不能判断答错
前 3 位  分块 8  事件 256  能判断答错
```

::: v-pre
## 5. 把两位压缩成一个计数

只保存前两位中 1 的总数，会把 01 和 10 合并。比较还能回答哪些问题。
:::

<p class="nb-label">In [5]</p>

```python
compressed = partition(lambda x: x[:2].count("1"))
retrieved = frozenset(x for x in paths if x[0] == "1")
print("压缩后的分块", [sorted(b) for b in compressed])
print("事件数", len(events(compressed)), "能否判断检索", visible(retrieved, compressed))
assert events(compressed) < known
```

```text
压缩后的分块 [['000', '001'], ['010', '011', '100', '101'], ['110', '111']]
事件数 8 能否判断检索 False
```

[返回《σ 代数》](/math-for-llms/sigma-algebras) · [全书目录](/math-for-llms/)
