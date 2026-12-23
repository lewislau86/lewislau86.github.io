# %% 准备输入与记录表
from math import atan2, degrees, radians, sin, cos, hypot, isclose
theta = radians(120)
a, b = (1, 0), (cos(theta), sin(theta))
chart = "同一对端点的弦与大圆短弧"
columns = ['进度', '弦上模长', '弦方向转角', '短弧转角']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一对端点的弦与大圆短弧
# region model
angles = []
for k in range(7):
    t = k / 6
    x, y = (1-t) + t*b[0], t*b[1]
    u, v = sin((1-t)*theta)/sin(theta), sin(t*theta)/sin(theta)
    sx, sy = u + v*b[0], v*b[1]
    assert isclose(hypot(sx, sy), 1)
    angle = degrees(atan2(sy, sx))
    angles.append(angle)
    record([f"{k}/6", f"{hypot(x,y):.5f}", f"{degrees(atan2(y,x)):.3f}", f"{angle:.3f}"],
           f"球面插值点为 ({sx:.4f}, {sy:.4f})。两个转角都以度为单位。")
# endregion model

# %% 用独立条件复核
assert all(isclose(y-x, 20) for x,y in zip(angles, angles[1:]))
print("弦长与弧长", round(hypot(b[0]-a[0], b[1]-a[1]), 5), round(theta, 5))
