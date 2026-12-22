# %% 把输出送回输入侧
# 导读：先算 A 的两列各有多长，再算它们之间的点积。
from math import hypot, sqrt

A = ((1, 0), (0, 1), (1, 1))
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

cols = list(zip(*A))
G = tuple(mv(cols, col) for col in cols)
print("G =", G)

# %% 解二次方程，检查两个方向
# 导读：先检查特征方程。再把特征向量整体乘以负数，看看等式是否仍成立。
# region roots
(a, b), (c, d) = G
trace, det = a+d, a*d-b*c
gap = sqrt(trace**2 - 4*det)
roots = ((trace+gap)/2, (trace-gap)/2)
axes = [(1, 1), (1, -1)]
for t, v in zip(roots, axes):
    print("特征值", t, "输入", v, "输出", mv(G, v))
    assert mv(G, v) == tuple(t*x for x in v)
# endregion roots

# %% 直接连乘与在特征基中缩放
# 导读：初始向量在两个方向上的系数是 2 和 1。试着把次数改成 10。
x = (3, 1)
for k in range(5):
    y = (2*roots[0]**k + roots[1]**k, 2*roots[0]**k - roots[1]**k)
    assert x == y
    print("次数", k, "结果", y)
    x = mv(G, x)

# %% 幂迭代只保留方向
# 导读：改用 (1, -1) 起步，看看还能不能找到最大的特征值。
# region power
x = (1, 0)
frames = []
for k in range(6):
    y = mv(G, x)
    rho = dot(x, y)/dot(x, x)
    err = hypot(*(a-rho*b for a, b in zip(y, x)))
    print(k, "商", round(rho, 5), "残差", round(err, 5))
    frames.append(dict(cells=[["迭代次数", str(k)], ["单位向量", f"{x[0]:.3f}, {x[1]:.3f}"],
                              ["瑞利商", f"{rho:.5f}"], ["残差长度", f"{err:.5f}"]],
                       caption=f"第 {k} 次归一化后，比较两个坐标，观察残差是否趋近于零。"))
    x = tuple(v/hypot(*y) for v in y)
# endregion power

# %% 重根也会产生增长
# 导读：把右上角的 1 换成 0，比较两种矩阵的幂。
J = ((1, 1), (0, 1))
z = (0, 1)
for k in range(5):
    print("次数", k, "向量", z)
    z = mv(J, z)
