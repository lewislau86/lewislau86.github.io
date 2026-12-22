---
title: "图的表示（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/graph-representations) · <a href="/math-for-llms/notebooks/graph-representations.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/graph-representations.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 图的表示

[返回中文讲义](/math-for-llms/graph-representations) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从边表到接收矩阵

每条无向边发两条消息，行是接收者，列是发送者。先看 C 会收到哪些值。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt

nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
n = len(nodes)
arcs = [(nodes.index(u), nodes.index(v)) for a, b in edges
        for u, v in [(a, b), (b, a)]]
A = [[0]*n for _ in nodes]
for src, dst in arcs:
    A[dst][src] += 1
x = [1, 2, 4, 8, 16, 32]
dense = [sum(a*b for a, b in zip(row, x)) for row in A]
print("C 行", A[2])
print("邻居之和", dense)
```

```text
C 行 [1, 1, 0, 1, 0, 0]
邻居之和 [6, 5, 11, 52, 40, 24]
```

::: v-pre
## 2. 把非零元按行装入 CSR

按接收者排序，同一行内再按发送者排序。检查行指针的最后一个数。
:::

<p class="nb-label">In [2]</p>

```python
def pack(size, pairs):
    rows = [[] for _ in range(size)]
    for src, dst in pairs:
        rows[dst].append(src)
    ptr, col = [0], []
    for row in rows:
        col.extend(sorted(row))
        ptr.append(len(col))
    return ptr, col

ptr, col = pack(n, arcs)
print("行指针", ptr)
print("列下标", col)
```

```text
行指针 [0, 2, 4, 7, 10, 12, 14]
列下标 [1, 2, 0, 2, 0, 1, 3, 2, 4, 5, 3, 5, 3, 4]
```

::: v-pre
## 3. 同一条消息，三种算法

比较逐边累加、按行读取与稠密矩阵乘法。试着把 x 改成全一向量。
:::

<p class="nb-label">In [3]</p>

```python
out = [0]*n
for src, dst in arcs:
    out[dst] += x[src]
frames = []
for i, name in enumerate(nodes):
    ids = col[ptr[i]:ptr[i+1]]
    val = sum(x[j] for j in ids)
    assert dense[i] == out[i] == val
    frames.append(dict(cells=[["接收者", name], ["左闭右开", f"[{ptr[i]}, {ptr[i+1]})"],
                              ["发送者", "".join(nodes[j] for j in ids)], ["求和", str(val)]],
                       caption=f"只读 {name} 对应的 {len(ids)} 项，计算 " + " + ".join(str(x[j]) for j in ids) + f" = {val}。"))
print("按边累加", out)
print("单向 A 到 C", pack(n, [(0, 2)]))
```

```text
按边累加 [6, 5, 11, 52, 40, 24]
单向 A 到 C ([0, 0, 0, 1, 1, 1, 1], [0])
```

::: v-pre
## 4. 从关联矩阵生成拉普拉斯矩阵

每列任选一个正方向，把其中一列的两个符号同时翻转，乘积会改变吗？
:::

<p class="nb-label">In [4]</p>

```python
B = [[int(v == b)-int(v == a) for a, b in edges] for v in nodes]
L = [[sum(u*v for u, v in zip(r, t)) for t in B] for r in B]
degree = [sum(row) for row in A]
assert all(L[i][j] == degree[i]*(i == j)-A[i][j] for i in range(n) for j in range(n))
smooth = [sum(a*x[j]/sqrt(degree[i]*degree[j]) for j, a in enumerate(row))
          for i, row in enumerate(A)]
print("拉普拉斯 C 行", L[2])
print(f"对称归一化后 C 收到 {smooth[2]:.6f}")
```

```text
拉普拉斯 C 行 [-1, -1, 3, -1, 0, 0]
对称归一化后 C 收到 3.891412
```

::: v-pre
## 5. 只算数组本身的字节数

采用 32 位下标和 32 位浮点值，省略框架开销。把平均入度改大，看何时稠密更省。
:::

<p class="nb-label">In [5]</p>

```python
size, fanin = 100000, 20
nnz = size*fanin
memory = [4*size**2, 12*nnz, 8*nnz+4*(size+1)]
for name, b in zip(["稠密", "COO", "CSR"], memory):
    print(f"{name} {b:,} 字节")
```

```text
稠密 40,000,000,000 字节
COO 24,000,000 字节
CSR 16,400,004 字节
```

[返回《图的表示》](/math-for-llms/graph-representations) · [全书目录](/math-for-llms/)
