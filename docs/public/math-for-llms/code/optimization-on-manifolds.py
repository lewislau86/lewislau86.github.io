# %% 准备输入与记录表
from math import hypot, degrees, atan2, isclose
# 目标为 (1, 0)，损失为 1-x。初始点为 (0, 1)。
x, y = 0.0, 1.0
eta = 0.5
chart = "在单位圆上逐步对齐目标向量"
columns = ['轮次', '方向误差', '损失', '切梯度模长']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 在单位圆上逐步对齐目标向量
# region model
losses = []
for step in range(7):
    gx, gy = -1 + x*x, x*y
    assert abs(x*gx + y*gy) < 1e-12
    losses.append(1-x)
    record([step, f"{degrees(atan2(y,x)):.3f}", f"{1-x:.6f}", f"{hypot(gx,gy):.5f}"],
           f"当前点 ({x:.5f}, {y:.5f})，方向误差以度为单位。")
    if step < 6:
        u, v = x - eta*gx, y - eta*gy
        norm = hypot(u, v)
        x, y = u/norm, v/norm
        assert isclose(hypot(x,y), 1)
# endregion model

# %% 用独立条件复核
assert all(a > b for a,b in zip(losses, losses[1:]))
assert isclose(losses[1], 1-1/5**0.5)
print("六次更新后的损失", round(losses[-1], 7))
