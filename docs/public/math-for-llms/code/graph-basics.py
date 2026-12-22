# %% 六篇文档的互链
# 导读：把引用方向暂时抹去，重复记录只算一次。先猜哪两篇文档的邻居最多。
from itertools import combinations, product
from math import comb
from collections import deque

# region graph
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
# endregion graph

# %% 从一篇文档出发
# 导读：只在第一次看到邻居时登记距离。把起点换成 C，最远要走几步？
# region distance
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
# endregion distance

# %% 逐条撤销链接
# 导读：每次只删一条，下一轮恢复原图。比较 A 能到达的文档数与全图分量数。
# region cuts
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
# endregion cuts

# %% 撤掉文档，检查三角形
# 导读：删一个顶点时要同时删掉关联的边。再比较两个桥端点与普通顶点的局部聚类系数。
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

# %% 让相邻文档分到不同批次
# 导读：按 A 到 F 的顺序尝试分配颜色，颜色相同的文档可以放在同一批。
def coloring(k):
    for colors in product(range(k), repeat=len(nodes)):
        assignment = dict(zip(nodes, colors))
        if all(assignment[u] != assignment[v] for u, v in edges):
            return colors

print("两色方案", coloring(2))
print("三色方案", coloring(3))
