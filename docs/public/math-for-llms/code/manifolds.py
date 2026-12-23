# %% 准备输入与记录表
from math import sin, cos, hypot, isclose
# 从 (1, 0) 沿单位圆逆时针转动，角度用弧度。
angles = [1 / 2**k for k in range(6)]
chart = "比较切线近似与圆上的真实位置"
columns = ['转角', '线性预测长度', '位置误差', '误差除以角度平方']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 比较切线近似与圆上的真实位置
# region model
ratios = []
for h in angles:
    x, y = cos(h), sin(h)
    error = hypot(x - 1, y - h)
    ratio = error / h**2
    ratios.append(ratio)
    record([h, f"{hypot(1,h):.6f}", f"{error:.7f}", f"{ratio:.6f}"],
           f"圆上坐标为 ({x:.5f}, {y:.5f})，切线上为 (1, {h})。")
# endregion model

# %% 用独立条件复核
assert all(isclose(hypot(cos(h), sin(h)), 1) for h in angles)
assert abs(ratios[-1] - 0.5) < 0.0001
print("最小角度下的二阶系数", round(ratios[-1], 5))
