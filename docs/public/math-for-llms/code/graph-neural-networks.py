# %% 一次局部图卷积
# 导读：只让 A 携带一个单位的信号。先加自环，再用两端的新度数算权重。
from math import sqrt, exp, isclose

# region gcn
nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
pairs = [(nodes.index(a), nodes.index(b)) for a, b in edges]
n = len(nodes)

def neighborhoods(n, pairs):
    rows = [[i] for i in range(n)]
    for i, j in pairs:
        rows[i].append(j)
        rows[j].append(i)
    return rows

def layer(x, rows):
    return [sum(x[j]/sqrt(len(row)*len(rows[j])) for j in row)
            for row in rows]

rows = neighborhoods(n, pairs)
seed = [1.0, 0, 0, 0, 0, 0]
first = layer(seed, rows)
print("加环度数", list(map(len, rows)))
print("第一层", [round(x, 6) for x in first])
# endregion gcn

# %% 逐层追踪与过平滑
# 导读：归一化后的差异是否会消失？比较首次到达的层数与很深时的数值。
# region depth
def energy(x):
    z = [a/sqrt(len(r)) for a, r in zip(x, rows)]
    return sum((z[i]-z[j])**2 for i, j in pairs)

history = [seed]
for _ in range(100):
    history.append(layer(history[-1], rows))
frames = []
for k in [0, 1, 2, 3, 5, 10, 20, 50]:
    x = history[k]
    print(f"层 {k:2d}：A {x[0]:.6f}，C {x[2]:.6f}，F {x[5]:.6f}，能量 {energy(x):.8f}")
    frames.append(dict(cells=[["层数", str(k)], ["A", f"{x[0]:.5f}"],
                              ["C", f"{x[2]:.5f}"], ["F", f"{x[5]:.5f}"]],
                       caption=f"第 {k} 层，非零顶点 {sum(v > 0 for v in x)} 个，归一化能量 {energy(x):.8f}。"))
if seed == [1, 0, 0, 0, 0, 0]:
    assert isclose(history[3][5], 1/48)
# endregion depth

# %% 同时重排特征和边
# 导读：置换表把旧下标映到新下标。读出时再按旧顺序取回结果。
# region permutation
perm = [4, 0, 5, 1, 3, 2]
moved = [0.0]*n
for i in range(n):
    moved[perm[i]] = seed[i]
new_rows = neighborhoods(n, [(perm[i], perm[j]) for i, j in pairs])
new_y = layer(moved, new_rows)
error = max(abs(new_y[perm[i]]-first[i]) for i in range(n))
assert error < 1e-12
print(f"重排还原后的最大误差 {error:.2e}，求和读出 {sum(new_y):.6f}")
# endregion permutation

# %% 换一种聚合器
# 导读：C 接收自己的特征和 A、B、D 三个邻居。分数只为演示局部归一化，不做参数训练。
values = [seed[j] for j in rows[2]]
scores = [2*v for v in values]
weights = [exp(s-max(scores)) for s in scores]
alpha = [a/sum(weights) for a in weights]
attention = sum(a*v for a, v in zip(alpha, values))
neighbors = [seed[j] for j in rows[2][1:]]
print(f"C 的邻居均值 {sum(neighbors)/len(neighbors):.6f}，含自身注意力 {attention:.6f}")
print("两个邻域的求和", sum([1, 1]), sum([1, 1, 1]))

# %% 同色起步的颜色细化
# 导读：把两个图放在一起编码颜色，保证相同数字代表相同签名。六环与两个三角形能分开吗？
def refine(graphs, steps):
    colors = [[0]*len(g) for g in graphs]
    for _ in range(steps):
        keys = [[(c[i], tuple(sorted(c[j] for j in row[1:]))) for i, row in enumerate(g)]
                for g, c in zip(graphs, colors)]
        palette = {key: i for i, key in enumerate(sorted({k for group in keys for k in group}))}
        colors = [[palette[k] for k in group] for group in keys]
    return [sorted(c) for c in colors]

cycle = neighborhoods(6, [(i, (i+1)%6) for i in range(6)])
two = neighborhoods(6, [e for e in pairs if e != (2, 3)])
colors = refine([cycle, two], 6)
print("六轮颜色", colors)
