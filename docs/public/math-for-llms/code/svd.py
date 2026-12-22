# %% 找出单位输入轴
# 导读：一个单位向量沿两个坐标同向移动，另一个反向。预测第三个读数。
from math import sqrt, hypot

A = ((1, 0), (0, 1), (1, 1))
V = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
def dot(x, y):
    return sum(i*j for i, j in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

images = [mv(A, v) for v in V]
print("输出点积", dot(*images))

# %% 分离方向和伸长倍数
# 导读：这里 V 和 U 列表中的每一项都是一根列向量。
# region axes
sigma = [hypot(*y) for y in images]
U = [tuple(t/s for t in y) for y, s in zip(images, sigma)]
for s, u in zip(sigma, U):
    print("奇异值", round(s, 5), "输出轴", tuple(round(i, 4) for i in u))
# endregion axes

# %% 一层一层叠加外积
# 导读：先只写第一项。哪一行已经完全正确？
# region truncate
def trunc(k):
    return [[sum(sigma[t]*U[t][i]*V[t][j] for t in range(k))
             for j in range(2)] for i in range(3)]

frames = []
for k in range(3):
    B = trunc(k)
    loss = sum((a-b)**2 for row, approx in zip(A, B) for a, b in zip(row, approx))
    kept = sum(s*s for s in sigma[:k])/sum(s*s for s in sigma)
    print("秩", k, "误差平方", round(loss, 6), "保留", f"{kept:.0%}")
    frames.append(dict(cells=[["保留项数", str(k)], ["第一行", f"{B[0][0]:.1f}, {B[0][1]:.1f}"],
                              ["误差平方和", f"{loss:.2f}"], ["保留能量", f"{kept:.0%}"]],
                       caption=f"叠加 {k} 个外积后，第三行是 ({B[2][0]:.1f}, {B[2][1]:.1f})。"))
# endregion truncate

# %% 试一条看似次要的输入
# 导读：比较两个输出。保留大部分总能量，能保证每个输入都准确吗？
for x in [(3, 1), (1, -1)]:
    print(x, "原输出", mv(A, x), "近似", tuple(round(t, 4)+0.0 for t in mv(trunc(1), x)))

# %% 伪逆把伸长变成缩短
# 导读：先沿输出轴读坐标，除以非零奇异值，再沿输入轴还原。
z = (3, 1, 7)
fit = tuple(sum(dot(u, z)/s*v[j] for u, s, v in zip(U, sigma, V)) for j in range(2))
print("最小二乘解", tuple(round(t, 5) for t in fit))
print("回代", tuple(round(t, 5) for t in mv(A, fit)))
