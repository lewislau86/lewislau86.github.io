# %% 从边表到接收矩阵
# 导读：每条无向边发两条消息，行是接收者，列是发送者。先看 C 会收到哪些值。
from math import sqrt

# region matrix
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
# endregion matrix

# %% 把非零元按行装入 CSR
# 导读：按接收者排序，同一行内再按发送者排序。检查行指针的最后一个数。
# region csr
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
# endregion csr

# %% 同一条消息，三种算法
# 导读：比较逐边累加、按行读取与稠密矩阵乘法。试着把 x 改成全一向量。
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

# %% 从关联矩阵生成拉普拉斯矩阵
# 导读：每列任选一个正方向，把其中一列的两个符号同时翻转，乘积会改变吗？
# region incidence
B = [[int(v == b)-int(v == a) for a, b in edges] for v in nodes]
L = [[sum(u*v for u, v in zip(r, t)) for t in B] for r in B]
degree = [sum(row) for row in A]
assert all(L[i][j] == degree[i]*(i == j)-A[i][j] for i in range(n) for j in range(n))
smooth = [sum(a*x[j]/sqrt(degree[i]*degree[j]) for j, a in enumerate(row))
          for i, row in enumerate(A)]
print("拉普拉斯 C 行", L[2])
print(f"对称归一化后 C 收到 {smooth[2]:.6f}")
# endregion incidence

# %% 只算数组本身的字节数
# 导读：采用 32 位下标和 32 位浮点值，省略框架开销。把平均入度改大，看何时稠密更省。
size, fanin = 100000, 20
nnz = size*fanin
memory = [4*size**2, 12*nnz, 8*nnz+4*(size+1)]
for name, b in zip(["稠密", "COO", "CSR"], memory):
    print(f"{name} {b:,} 字节")
