---
title: "图的基本概念（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/graph-basics) · <a href="/math-for-llms/notebooks/graph-basics.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/graph-basics.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 图的基本概念

[返回中文讲义](/math-for-llms/graph-basics) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 六篇文档的互链

把引用方向暂时抹去，重复记录只算一次。先猜哪两篇文档的邻居最多。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import combinations, product
from math import comb
from collections import deque

nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]

def adjacency(vertices, links):
    adj = {v: set() for v in vertices}
    for u, v in links:
        assert u != v
        adj[u].add(v)
        adj[v].add(u)
    return adj

graph = adjacency(nodes, edges)
degrees = [len(graph[v]) for v in nodes]
assert sum(degrees) == 2*len(edges)
print("度数", degrees)
print(f"握手总数 {sum(degrees)}，密度 {len(edges)/comb(len(nodes), 2):.4f}")
```

```text
度数 [2, 2, 3, 3, 2, 2]
握手总数 14，密度 0.4667
```

::: v-pre
## 2. 从一篇文档出发

只在第一次看到邻居时登记距离。把起点换成 C，最远要走几步？
:::

<p class="nb-label">In [2]</p>

```python
def distances(adj, start):
    queue = deque([start])
    dist = {start: 0}
    while queue:
        u = queue.popleft()
        for v in sorted(adj[u]):
            if v not in dist:
                dist[v] = dist[u]+1
                queue.append(v)
    return dist

dist = distances(graph, "A")
ecc = [max(distances(graph, v).values()) for v in nodes]
print("从 A 出发", [dist[v] for v in nodes])
print("离心率", ecc, "直径", max(ecc))
```

```text
从 A 出发 [0, 1, 1, 2, 3, 3]
离心率 [3, 3, 2, 2, 3, 3] 直径 3
```

::: v-pre
## 3. 逐条撤销链接

每次只删一条，下一轮恢复原图。比较 A 能到达的文档数与全图分量数。
:::

<p class="nb-label">In [3]</p>

```python
def components(adj):
    unseen = set(adj)
    groups = []
    while unseen:
        group = set(distances(adj, min(unseen)))
        groups.append("".join(sorted(group)))
        unseen -= group
    return groups

base = len(components(graph))
frames, bridges = [], []
for edge in sorted(edges, key=lambda e: e == "CD"):
    cut = adjacency(nodes, [e for e in edges if e != edge])
    parts = components(cut)
    if len(parts) > base:
        bridges.append(edge)
    frames.append(dict(cells=[["撤销链接", edge], ["分量数", str(len(parts))],
                              ["A 可达", str(len(parts[0]))], ["还能到 F", "能" if "F" in parts[0] else "不能"]],
                       caption=f"只撤销 {edge}，连通分量为 {'、'.join(parts)}。"))
print("桥", bridges)
```

```text
桥 ['CD']
```

::: v-pre
## 4. 撤掉文档，检查三角形

删一个顶点时要同时删掉关联的边。再比较两个桥端点与普通顶点的局部聚类系数。
:::

<p class="nb-label">In [4]</p>

```python
cuts = []
clustering = []
for v in nodes:
    sub = adjacency(nodes.replace(v, ""), [e for e in edges if v not in e])
    if len(components(sub)) > base:
        cuts.append(v)
    pairs = list(combinations(sorted(graph[v]), 2))
    closed = sum(b in graph[a] for a, b in pairs)
    clustering.append(closed/len(pairs) if pairs else 0)
triangles = [a+b+c for a, b, c in combinations(nodes, 3)
             if b in graph[a] and c in graph[a] and c in graph[b]]
print("割点", cuts, "三角形", triangles)
print(f"平均局部聚类系数 {sum(clustering)/len(nodes):.6f}")
```

```text
割点 ['C', 'D'] 三角形 ['ABC', 'DEF']
平均局部聚类系数 0.777778
```

::: v-pre
## 5. 让相邻文档分到不同批次

按 A 到 F 的顺序尝试分配颜色，颜色相同的文档可以放在同一批。
:::

<p class="nb-label">In [5]</p>

```python
def coloring(k):
    for colors in product(range(k), repeat=len(nodes)):
        assignment = dict(zip(nodes, colors))
        if all(assignment[u] != assignment[v] for u, v in edges):
            return colors

print("两色方案", coloring(2))
print("三色方案", coloring(3))
```

```text
两色方案 None
三色方案 (0, 1, 2, 0, 1, 2)
```

[返回《图的基本概念》](/math-for-llms/graph-basics) · [全书目录](/math-for-llms/)
