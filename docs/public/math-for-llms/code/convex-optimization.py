# %% 两个读数的平方误差
# 导读：第一个读数是 x，第二个读数是 3y。先看两个坐标同时偏离 1 时谁贡献得更多。
from math import exp, log1p, isclose

# region objective
def loss(x, y):
    return ((x-2)**2 + (3*y-3)**2)/2


def grad(x, y):
    return x-2, 9*(y-1)


for z in [(0, 0), (1, 1), (2, 0), (2, 1)]:
    print(f"点 {z}  损失 {loss(*z):.2f}  梯度 {grad(*z)}")
# endregion objective

# %% 沿线段检查弦和函数
# 导读：固定两个端点，只移动插值系数。观察函数值与端点损失的加权平均之间的差。
# region chord
def section(t):
    return loss(2*t, t)


def chord(t):
    return (1-t)*section(0) + t*section(1)


frames, rows = [], []
for i in range(9):
    t = i/8
    f, line = section(t), chord(t)
    gap = line-f
    assert isclose(gap, 6.5*t*(1-t))
    rows.append((t, f, line))
    frames.append(dict(cells=[["插值比例", f"{t:g}"], ["函数值", f"{f:.4f}"],
                              ["弦高", f"{line:.4f}"], ["差值", f"{gap:.4f}"]],
                       caption=f"从原点走完 {t:.1%}，弦比曲线高 {gap:.4f}。"))
    if i % 2 == 0:
        print(f"t={t:g}  函数 {f:.4f}  弦 {line:.4f}  差 {gap:.4f}")
# endregion chord

# %% 在原点用切平面预报
# 导读：分别走横向、纵向和斜向，除以平方距离，读回两个曲率边界。
gx, gy = grad(0, 0)
for u, v in [(1, 0), (0, 1), (2, 1)]:
    remainder = loss(u, v) - (loss(0, 0)+gx*u+gy*v)
    ratio = 2*remainder/(u*u+v*v)
    assert 1 <= ratio <= 9
    print(f"方向 {(u,v)}  归一化曲率 {ratio:.2f}")

# %% 用梯度夹住最优差距
# 导读：假装还不知道最优点，利用强凸常数和光滑常数给当前损失差定界。
norm2 = gx*gx + gy*gy
gap = loss(0, 0)-loss(2, 1)
print(f"下界 {norm2/18:.6f}  真值 {gap:.6f}  上界 {norm2/2:.6f}")
assert norm2/18 <= gap <= norm2/2

# %% 对照没有有限最小点的凸函数
# 导读：让甲的分差越来越大。看负对数损失不断变小，却始终保持正值。
for g in (0, 2, 4, 8):
    print(f"分差 {g}  单条损失 {log1p(exp(-g)):.6f}")
