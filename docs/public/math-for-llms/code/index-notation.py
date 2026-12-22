# %% 先固定输出格，再展开求和轴
# 导读：用两个查询、四个键、三个特征。挑第二个查询与第三个键，先算三个乘积。
from math import exp, isclose, sqrt

# region dot
Q = [[1, 2, 0], [2, -1, 3]]
K = [[1, 0, 1], [0, 2, 1], [3, 2, 1], [-1, 1, 0]]
terms = [a*b for a, b in zip(Q[1], K[2], strict=True)]
print('逐项乘积', terms, '点积', sum(terms))
# endregion dot
frames = []
for t, term in enumerate(terms, 1):
    frames.append(dict(cells=[['查询分量', str(Q[1][t-1])], ['键分量', str(K[2][t-1])],
                              ['本项乘积', str(term)], ['部分和', str(sum(terms[:t]))]],
                       caption=f'固定 i = 2、j = 3，读到特征 a = {t}。'
                               f'已累加 {terms[:t]}，还剩 {len(terms)-t} 项。'))

# %% 用显式循环实现 ia,ja->ij
# 导读：先确定输出行列数。再把收缩轴移到循环最外层，两种写法应得到同一张表。
# region contract
I, J, D = len(Q), len(K), len(Q[0])
assert all(len(row) == D for row in Q + K)
scores = [[sum(Q[i][a] * K[j][a] for a in range(D))
           for j in range(J)] for i in range(I)]
print('分数', scores)
# endregion contract
alt = [[0]*J for _ in range(I)]
for a in range(D):
    for i in range(I):
        for j in range(J):
            alt[i][j] += Q[i][a]*K[j][a]
assert scores == alt and scores[1][2] == sum(terms)

# %% 把对角线和迹分开
# 导读：检查相同标签在一个操作数里出现两次时，取出的是哪些元素。保留标签和消去标签有何区别？
square = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
diag = [square[i][i] for i in range(len(square))]
print('对角线', diag, '迹', sum(diag))

# %% 从分数到输出：这一次消去键位置
# 导读：本例为没有掩码的交叉注意力。改变某一个值向量，先判断分数表是否会变化。
# region values
V = [[1, 0], [0, 1], [2, 1], [1, -1]]


def normalize(row):
    m = max(row)
    u = [exp((z-m)/sqrt(D)) for z in row]
    return [x / sum(u) for x in u]


A = [normalize(row) for row in scores]
Y = [[sum(A[i][j]*V[j][v] for j in range(J))
      for v in range(len(V[0]))] for i in range(I)]
for row in Y:
    print('输出', [round(x, 5) for x in row])
# endregion values
assert len(V) == J and all(isclose(sum(row), 1) for row in A)

# %% 练习：同时打乱键和值，再只打乱键
# 导读：保留每对键和值之间的绑定关系。对照只交换键时第一行输出的变化。
order = [2, 1, 0, 3]


def permute(values):
    return [sum(A[0][order[j]] * values[j][v] for j in range(J))
            for v in range(len(V[0]))]


paired = permute([V[j] for j in order])
unpaired = permute(V)
assert all(isclose(a, b) for a, b in zip(paired, Y[0]))
assert not all(isclose(a, b) for a, b in zip(unpaired, Y[0]))
print('同步交换', [round(x, 5) for x in paired])
print('只换键', [round(x, 5) for x in unpaired])
