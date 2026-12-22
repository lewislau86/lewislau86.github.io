# %% 把向量长度写成二次型
# 导读：改变输入，核对两个计算顺序是否始终相等。
from math import sqrt, log
A = ((1, 0), (0, 1), (1, 1))
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

cols = tuple(zip(*A))
G = tuple(mv(cols, c) for c in cols)
for x in [(3, 1), (1, -1), (0, 0)]:
    y = mv(A, x)
    print(x, "二次型", dot(x, mv(G, x)), "输出长度平方", dot(y, y))

# %% 改变非对角元
# 导读：固定对角为 2，增大非负的交叉项，寻找从碗底变成鞍点的分界。
# region family
frames = []
for t in [0, 1, 1.5, 2, 2.5, 3]:
    small, large = 2-t, 2+t
    kind = "正定" if small > 0 else ("半正定，奇异" if small == 0 else "不定")
    print("交叉项", t, "最小特征值", small, kind)
    frames.append(dict(cells=[["非对角元", str(t)], ["行列式", str(small*large)],
                              ["最小特征值", str(small)], ["类型", kind]],
                       caption=f"沿单位差方向取值 {small}，沿单位和方向取值 {large}。"))
# endregion family

# %% 逐项解出下三角因子
# 导读：先从左上角开平方，最后一个根号下的数等于舒尔补。
# region chol
def chol2(M):
    (a, b), (c, d) = M
    if b != c or a <= 0:
        raise ValueError("需要对称矩阵和正的首主元")
    l11 = sqrt(a)
    l21 = c/l11
    rest = d-l21**2
    if rest <= 0:
        raise ValueError("第二个主元非正")
    return ((l11, 0), (l21, sqrt(rest)))

L = chol2(G)
print("下三角", [[round(v, 5) for v in row] for row in L])
print("对数行列式", round(2*sum(log(L[i][i]) for i in range(2)), 6))
# endregion chol

# %% 从半正定出发加一个对角项
# 导读：给奇异矩阵的两个对角元同时加上相同的量，比较小特征值和条件数。
for alpha in [0, 0.01, 0.1, 1]:
    cond = (4+alpha)/alpha if alpha else float("inf")
    print("平移", alpha, "新特征值", (4+alpha, alpha), "条件数", f"{cond:g}")

# %% 用三角方程白化
# 导读：向量左乘下三角因子的逆，验算变换后的协方差。
def forward(x):
    a = x[0]/L[0][0]
    return a, (x[1]-L[1][0]*a)/L[1][1]

W = tuple(zip(forward((1, 0)), forward((0, 1))))
print("白化", [[round(dot(i, mv(G, j)), 6) for j in W] for i in W])
