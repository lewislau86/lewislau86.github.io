# %% 按行、按列、按元素度量
# 导读：先判断哪一列的绝对值之和最大，再把第三行乘以 2 重跑本格。后续各格使用原矩阵。
from math import hypot, sqrt, radians, sin, cos
A = ((1, 0), (0, 1), (1, 1))
def mv(M, x):
    return tuple(sum(a*b for a, b in zip(row, x, strict=True)) for row in M)

# region norms
def row_max(M):
    return max(sum(map(abs, row)) for row in M)

one = row_max(zip(*A))
inf_norm = row_max(A)
fro = hypot(*(a for row in A for a in row))
print("列和最大值", one, "行和最大值", inf_norm, "F 范数", fro)
# endregion norms

# %% 用两个奇异值算三种范数
# 导读：本例两列等长，和与差方向正交。先把每根输入轴归一化。
axes = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
sigma = [hypot(*mv(A, x)) for x in axes]
print("谱范数", round(max(sigma), 6), "核范数", round(sum(sigma), 6))
print("奇异值的二范数", round(hypot(*sigma), 6))

# %% 扫描单位圆
# 导读：先猜哪个角度的放大倍数最大，再和刚才的谱范数对照。
# region gain
frames, gains = [], []
for deg in range(-45, 136, 15):
    r = radians(deg)
    x = (cos(r), sin(r))
    gain = hypot(*mv(A, x))
    gains.append((deg, gain))
    print(deg, "度", round(gain, 5))
    frames.append(dict(cells=[["方向角", f"{deg}°"], ["输入长度", f"{hypot(*x):.3f}"],
                              ["输出长度", f"{gain:.4f}"], ["谱范数", f"{max(sigma):.4f}"]],
                       caption=f"输入转到 {deg}°，达到最大放大倍数的 {gain/max(sigma):.1%}。"))
# endregion gain

# %% 矩阵相乘时上界有多松
# 导读：把第二个矩阵的放大方向换成与第一个相同的方向，比较乘积。
D = ((3, 0), (0, 1))
for B in [((1, 0), (0, 3)), D]:
    lengths = [hypot(*mv(B, mv(D, x))) for x in [(1, 0), (0, 1)]]
    print("对角乘积的谱范数", max(lengths), "上界", 3*3)

# %% 在小奇异值方向加入扰动
# 导读：将第二个读数增加固定的 0.001，比较解的相对变化。
for eps in [1, 0.1, 0.01, 0.001]:
    delta = 0.001/eps
    print("条件数", 1/eps, "解的变化量", delta)
