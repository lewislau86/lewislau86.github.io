# %% 用精确消元找主元列
# 导读：矩阵的第三列是前两列的和。先预测最后一行能否产生新的主元。
from fractions import Fraction as F
from math import sqrt

# region pivots
def reduce_rows(M):
    R = [list(map(F, row)) for row in M]
    pivots = []
    for j in range(len(R[0])):
        k = len(pivots)
        i = next((i for i in range(k, len(R)) if R[i][j]), None)
        if i is None:
            continue
        R[k], R[i] = R[i], R[k]
        pivot = R[k][j]
        R[k] = [x/pivot for x in R[k]]
        for i, row in enumerate(R):
            if i != k:
                R[i] = [a-row[j]*b for a, b in zip(row, R[k])]
        pivots.append(j)
    return R, pivots


M = [[1, 0, 1], [0, 1, 1], [1, 1, 2]]
R, pivots = reduce_rows(M)
print('主元列（从 1 开始）', [j+1 for j in pivots])
for row in R:
    print(*row)
# endregion pivots

# %% 从原矩阵取出两列，把第三列拼回来
# 导读：用主元的位置选原矩阵的列，用化简后的非零行给出系数。交换两者的来源会怎样？
# region factor
def mm(A, B):
    return [[sum(x*y for x, y in zip(row, col, strict=True))
             for col in zip(*B, strict=True)] for row in A]


B = [[row[j] for j in pivots] for row in M]
C = R[:len(pivots)]
assert mm(B, C) == M
print('列基矩阵', B)
print('零空间检查', mm(M, [[-1], [-1], [1]]))
# endregion factor

# %% 小扰动改变精确秩
# 导读：只改变右下角，比较精确消元结果。分数由整数构造，避免先转成浮点数。
for eps in (F(0), F(1, 1000), F(1, 10**12)):
    perturbed = [row[:] for row in M]
    perturbed[-1][-1] += eps
    print('扰动', eps, '精确秩', len(reduce_rows(perturbed)[1]))

# %% 给定奇异值，逐步提高相对阈值
# 导读：换一张对角矩阵，直接读出奇异值。恰好等于阈值的项也丢弃。
# region threshold
spectrum = [100, 10, 1, 0.01]
frames = []
for rel in (0, 0.0001, 0.001, 0.01, 0.1):
    cutoff = rel*spectrum[0]
    kept = [s for s in spectrum if s > cutoff]
    error = sqrt(sum(s*s for s in spectrum if s <= cutoff))
    print(f'相对阈值 {rel:g}  数值秩 {len(kept)}  误差 {error:.5f}')
    frames.append(dict(cells=[['相对阈值', f'{rel:g}'], ['绝对阈值', f'{cutoff:g}'],
                              ['数值秩', str(len(kept))], ['截断误差', f'{error:.5f}']],
                       caption=f'严格保留大于 {cutoff:g} 的奇异值，留下 {kept}。'))
# endregion threshold

# %% 练习：低秩更新和更新后的总权重
# 导读：只改一个方向。比较更新矩阵与合并后权重的秩，再算大层的参数量。
delta = mm([[1], [2], [3]], [[1, 0, 0]])
merged = [[v+int(i == j) for j, v in enumerate(row)] for i, row in enumerate(delta)]
print('更新秩', len(reduce_rows(delta)[1]), '合并后秩', len(reduce_rows(merged)[1]))
n, r = 4096, 8
print('全矩阵', n*n, '两因子', 2*n*r, '参数量比', n*n//(2*n*r))
