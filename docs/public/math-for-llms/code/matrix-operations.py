# %% 让两维输入通过三行权重
# 导读：每一行提出一个问题。第三行读出的数和前两行有什么关系？
# region forward
A = [[1, 0], [0, 1], [1, 1]]
x = [3, 1]


def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))


def apply(W, v):
    return [dot(row, v) for row in W]


y = apply(A, x)
print('逐行点积', y)
# endregion forward

# %% 逐列累加，检查另一种读法
# 导读：第一列贡献多少？加入第二列后，哪一个输出完全没变？
cols = list(zip(*A, strict=True))
total = [0]*len(A)
frames = []
for j in range(len(x)+1):
    if j:
        part = [x[j-1]*v for v in cols[j-1]]
        total = [a+b for a, b in zip(total, part)]
        print('列贡献', part, '累积', total)
    frames.append(dict(cells=[['已读列数', str(j)]] +
                       [[f'输出 {i}', str(v)] for i, v in enumerate(total, 1)],
                       caption=(f'第 {j} 列乘以 {x[j-1]}，加入 {part}。' if j else '从零向量开始。')))
assert total == y

# %% 一次处理一批输入，核对转置方向
# 导读：每个样本放在一行，输出也要让每行对应同一个样本。为什么需要转置权重？
# region batch
def transpose(M):
    return [list(col) for col in zip(*M, strict=True)]


def mm(L, R):
    columns = transpose(R)
    return [[dot(row, col) for col in columns] for row in L]


X = [x, [1, -1], [0, 2]]
Y = mm(X, transpose(A))
assert Y == [apply(A, row) for row in X]
print('批量输出', Y)
# endregion batch

# %% 交换两次变换的顺序
# 导读：对一个向量先剪切再缩放，和先缩放再剪切，哪一维会不同？
S = [[1, 1], [0, 1]]
D = [[2, 0], [0, 1]]
print('先剪切', apply(mm(D, S), x), '先缩放', apply(mm(S, D), x))
assert mm(D, S) != mm(S, D)
assert mm(A, mm(D, S)) == mm(mm(A, D), S)

# %% 练习：从三个输出中恢复两个输入
# 导读：先读前两行就能得到原输入。交换相乘顺序后，尝试一个第三项与前两项不一致的向量。
# region inverse
L = [[1, 0, 0], [0, 1, 0]]
assert mm(L, A) == [[1, 0], [0, 1]]
assert apply(L, y) == x
print('先读再写', apply(mm(A, L), [3, 1, 7]))
print('转置读回', apply(transpose(A), y))
# endregion inverse
