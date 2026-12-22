# %% 把一个权重拆成两个因子
# 导读：两个标量层的乘积要拟合目标 2。先在原点和几组等价解处算梯度。
from math import hypot, isclose, sqrt

# region model
def loss(u, v):
    return (u*v-2)**2/2


def grad(u, v):
    return v*(u*v-2), u*(u*v-2)


def hessian(u, v):
    return v*v, 2*u*v-2, u*u
# endregion model


for z in [(0, 0), (1, 2), (2, 1), (-1, -2)]:
    print(f"点 {z}  损失 {loss(*z):g}  梯度范数 {hypot(*grad(*z)):g}")

# %% 在原点取两个截面
# 导读：先看坐标轴，再沿两条对角线走。观察相同距离产生的相反变化。
# region slices
rows = []
for t in [i/4 for i in range(-6, 7)]:
    rows.append((t, loss(t, t), loss(t, -t)))
    assert loss(t, 0) == 2
    if t in (0, 0.5, 1):
        print(f"t={t:g}  同向 {loss(t,t):.5f}  反向 {loss(t,-t):.5f}")
# endregion slices

# %% 轻推一下再做梯度下降
# 导读：用同一个学习率观察原点和正对角线上的小扰动。两个参数保持相等。
u = v = 0.05
frames, trace = [], []
for k in range(13):
    gu, gv = grad(u, v)
    trace.append((k, u, v, loss(u, v)))
    if k % 2 == 0:
        print(f"步 {k}  乘积 {u*v:.6f}  损失 {loss(u,v):.6f}")
        frames.append(dict(cells=[["步数", str(k)], ["两个因子", f"{u:.5f}"],
                                  ["乘积", f"{u*v:.5f}"], ["损失", f"{loss(u,v):.5f}"]],
                           caption=f"第 {k} 步，两个参数各自的梯度为 {gu:.6f}。"))
    u, v = u-0.2*gu, v-0.2*gv
assert all(row[1] == row[2] for row in trace)

# %% 保持预测不变，改变曲率
# 导读：在乘积为 2 的解上，海森矩阵的行列式为零，另一个特征值等于迹。
for u in (0.25, 1, sqrt(2), 2, 8):
    v = 2/u
    a, b, c = hessian(u, v)
    assert isclose(a*c, b*b)
    print(f"因子 ({u:.4f}, {v:.4f})  最大特征值 {a+c:.4f}")

# %% 直线与弯曲路径
# 导读：从 (1,2) 到 (2,1)，比较线性插值与保持乘积不变的路径。
for t in (0, 0.25, 0.5, 0.75, 1):
    u = 1+t
    print(f"比例 {t:g}  直线 {loss(u,2-t):.6f}  曲线 {loss(u,2/u):.6f}")
