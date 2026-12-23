# %% 准备输入与记录表
from math import radians, cos, pi, isclose
delta = radians(60)
chart = "同样的经度变化，在不同纬度走多远"
columns = ['纬度', '纬圈半径', '经度度量系数', '纬圈弧长']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同样的经度变化，在不同纬度走多远
# region model
lengths = {}
for latitude in (0, 30, 45, 60, 75, 89):
    radius = cos(radians(latitude))
    g = radius**2
    arc = g**0.5 * delta
    lengths[latitude] = arc
    record([latitude, f"{radius:.5f}", f"{g:.5f}", f"{arc:.5f}"],
           f"沿纬圈走 60 度，占这一圈的六分之一。纬圈周长为 {2*pi*radius:.5f}。")
# endregion model

# %% 用独立条件复核
assert isclose(lengths[0], pi/3)
assert isclose(lengths[60], pi/6)
print("北纬 60 度与赤道的长度比", round(lengths[60]/lengths[0], 4))
