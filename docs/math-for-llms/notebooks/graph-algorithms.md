---
title: "图算法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/graph-algorithms) · <a href="/math-for-llms/notebooks/graph-algorithms.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/graph-algorithms.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 图算法

[返回中文讲义](/math-for-llms/graph-algorithms) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 按跳数找文档

每条边先只算一步。记录第一次到达的前驱，用它从 F 倒推回 A。
:::

<p class="nb-label">In [1]</p>

```python
from collections import deque
from heapq import heappush, heappop
from math import inf

nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
weights = dict(zip(edges, [1, 5, 1, 2, 2, 3, 2]))
adj = {v: {} for v in nodes}
for (u, v), cost in weights.items():
    adj[u][v] = adj[v][u] = cost

def path(parent, v):
    chain = [v]
    while parent[v] is not None:
        v = parent[v]
        chain.append(v)
    return "".join(reversed(chain))

parent = {"A": None}
queue = deque(parent)
while queue:
    u = queue.popleft()
    for v in adj[u]:
        if v not in parent:
            parent[v] = u
            queue.append(v)
few = path(parent, "F")
cost = sum(adj[u][v] for u, v in zip(few, few[1:]))
print(f"最少跳数 {few}，{len(few)-1} 跳，成本 {cost}")
```

```text
最少跳数 ACDF，3 跳，成本 10
```

::: v-pre
## 2. 按成本确认距离

堆里可以有两个到 C 的报价，取出时要跳过过期的那一个。
:::

<p class="nb-label">In [2]</p>

```python
def dijkstra(g, start):
    assert all(w >= 0 for row in g.values() for w in row.values())
    dist = dict.fromkeys(g, inf)
    dist[start] = 0
    parent = {start: None}
    heap = [(0, start)]
    trace = []
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        for v, w in g[u].items():
            if d+w < dist[v]:
                dist[v] = d+w
                parent[v] = u
                heappush(heap, (d+w, v))
        trace.append((u, d, dist.copy()))
    return dist, parent, trace

dist, pred, trace = dijkstra(adj, "A")
best = path(pred, "F")
print(f"最低成本 {best}，{len(best)-1} 跳，成本 {dist['F']}")
```

```text
最低成本 ABCDF，4 跳，成本 7
```

::: v-pre
## 3. 用所有点对的动态规划复核

每一轮只新增一个可用的中间点。最后的 A 行应和单源结果相同。
:::

<p class="nb-label">In [3]</p>

```python
table = {u: {v: 0 if u == v else adj[u].get(v, inf) for v in nodes} for u in nodes}
for k in nodes:
    for i in nodes:
        for j in nodes:
            table[i][j] = min(table[i][j], table[i][k]+table[k][j])
assert table["A"] == dist
frames = []
for u, d, row in trace:
    frames.append(dict(cells=[["确认顶点", u], ["最终成本", str(d)],
                              ["C 的报价", str(row["C"])], ["F 的报价", "∞" if row["F"] == inf else str(row["F"])]],
                       caption=f"确认 {u} 后，起点到 {u} 的最短路线是 {path(pred, u)}。其余未确认的报价仍可更新。"))
print("从 A 出发的成本", list(dist.values()))

def bellman(vertices, arcs, start):
    d = dict.fromkeys(vertices, inf)
    d[start] = 0
    for _ in range(len(vertices)-1):
        old = d.copy()
        for u, v, w in arcs:
            d[v] = min(d[v], old[u]+w)
        if d == old:
            break
    if any(d[u]+w < d[v] for u, v, w in arcs):
        raise ValueError("起点可达负环")
    return d

discount = [("A", "B", 2), ("A", "C", 5), ("C", "B", -4)]
print("有向折扣图中 A 到 B", bellman("ABC", discount, "A")["B"])
```

```text
从 A 出发的成本 [0, 1, 2, 4, 6, 7]
有向折扣图中 A 到 B 1
```

::: v-pre
## 4. 只付一次建边费用

按成本从低到高选边，已经连通的端点不必再接。检查生成树上的 A 到 F。
:::

<p class="nb-label">In [4]</p>

```python
root = {v: v for v in nodes}

def find(v):
    while root[v] != v:
        root[v] = root[root[v]]
        v = root[v]
    return v

tree = []
spanning = {v: {} for v in nodes}
for e in sorted(edges, key=weights.get):
    u, v = e
    a, b = find(u), find(v)
    if a != b:
        root[a] = b
        tree.append(e)
        spanning[u][v] = spanning[v][u] = weights[e]
print("最小生成树", tree, "总成本", sum(weights[e] for e in tree))
print("树上 A 到 F 的成本", dijkstra(spanning, "A")[0]["F"])
```

```text
最小生成树 ['AB', 'BC', 'CD', 'DE', 'EF'] 总成本 8
树上 A 到 F 的成本 8
```

::: v-pre
## 5. 把链接改成先后依赖

只保留字母序从小到大的方向。补一条返回边，看拓扑排序能否完成。
:::

<p class="nb-label">In [5]</p>

```python
def order(arcs):
    degree = {v: 0 for v in nodes}
    out = {v: [] for v in nodes}
    for u, v in arcs:
        degree[v] += 1
        out[u].append(v)
    ready = deque(v for v in nodes if degree[v] == 0)
    result = []
    while ready:
        u = ready.popleft()
        result.append(u)
        for v in out[u]:
            degree[v] -= 1
            if degree[v] == 0:
                ready.append(v)
    return "".join(result) if len(result) == len(nodes) else "存在环"

print("依赖顺序", order(edges), "加入 FC 后", order(edges+["FC"]))
```

```text
依赖顺序 ABCDEF 加入 FC 后 存在环
```

[返回《图算法》](/math-for-llms/graph-algorithms) · [全书目录](/math-for-llms/)
