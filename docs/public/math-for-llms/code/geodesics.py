# %% 准备输入与记录表
from math import atan2, degrees, radians, sin, cos, hypot, isclose

theta = radians(120)
a, b = (1, 0), (cos(theta), sin(theta))
chart = "同一对端点的弦与大圆短弧"
columns = ["进度", "弦上模长", "弦方向转角", "短弧转角"]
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
    x, y = (1 - t) + t * b[0], t * b[1]
    u, v = sin((1 - t) * theta) / sin(theta), sin(t * theta) / sin(theta)
    sx, sy = u + v * b[0], v * b[1]
    assert isclose(hypot(sx, sy), 1)
    angle = degrees(atan2(sy, sx))
    angles.append(angle)
    record(
        [f"{k}/6", f"{hypot(x,y):.5f}", f"{degrees(atan2(y,x)):.3f}", f"{angle:.3f}"],
        f"球面插值点为 ({sx:.4f}, {sy:.4f})。两个转角都以度为单位。",
    )
# endregion model

# %% 用独立条件复核
assert all(isclose(y - x, 20) for x, y in zip(angles, angles[1:]))
print("弦长与弧长", round(hypot(b[0] - a[0], b[1] - a[1]), 5), round(theta, 5))

# %% 转动视角，分步比较弦与球面插值
# 导读：在真实三维球面上放置同一对端点，绕竖轴转动相机；投影后的屏幕距离不作为球面长度。
from math import pi

views = list(range(-60, 61, 15))
lens = dict(
    title="转动球面视角，比较弦与等角度短弧",
    figure="geodesics",
    controls=[dict(label="观察方位角（度）", values=views, initial=0)],
    scenarios=[],
)
for view in views:
    angle_view = radians(view)

    def camera(x, y, z=0):
        xx = x * cos(angle_view) + z * sin(angle_view)
        zz = -x * sin(angle_view) + z * cos(angle_view)
        return [300 + 120 * xx, 190 - 120 * (0.9 * y + 0.35 * zz)]

    wire = []
    for lat in [-60, -30, 0, 30, 60]:
        phi = radians(lat)
        wire.append(
            dict(
                points=[
                    camera(
                        cos(phi) * cos(t * pi / 60),
                        sin(phi),
                        cos(phi) * sin(t * pi / 60),
                    )
                    for t in range(121)
                ],
                color="grid",
            )
        )
    arc_points = [camera(cos(theta * t / 60), sin(theta * t / 60)) for t in range(61)]
    fs = []
    for step_lens in range(7):
        t = step_lens / 6
        x, y = (1 - t) + t * b[0], t * b[1]
        norm = hypot(x, y)
        nangle = degrees(atan2(y, x))
        fs.append(
            dict(
                lines=[],
                dots=[
                    dict(point=camera(x, y), color="gold"),
                    dict(point=camera(x / norm, y / norm), color="blue"),
                    dict(point=camera(cos(t * theta), sin(t * theta)), color="teal"),
                ],
                metrics=[
                    ["进度", f"{step_lens}/6"],
                    ["弦上模长", f"{norm:.5f}"],
                    ["归一化弦转角", f"{nangle:.3f}°"],
                    ["短弧转角", f"{degrees(t*theta):.3f}°"],
                ],
                caption="橙点在球内弦上，蓝点是其归一化，绿点沿球面短弧等角度移动。相机转动不改变这些读数。",
            )
        )
    lens["scenarios"].append(
        dict(
            params=[view],
            background=wire
            + [
                dict(points=arc_points, color="teal"),
                dict(points=[camera(*a), camera(*b)], color="gold"),
            ],
            frames=fs,
        )
    )
