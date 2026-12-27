# %% 准备输入与记录表
from math import cos, sin, pi, isclose

angle = pi / 6
q, k = (1, 0), (1, 0)
chart = "同时平移查询和键的位置"
columns = ["查询位置", "键位置", "相对距离", "旋转后点积"]
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同时平移查询和键的位置
# region model
def rotate(x, pos):
    c, s = cos(angle * pos), sin(angle * pos)
    return (c * x[0] - s * x[1], s * x[0] + c * x[1])


def score(i, j):
    return sum(a * b for a, b in zip(rotate(q, i), rotate(k, j)))


for i, j in [(2, 2), (2, 1), (3, 1), (8, 6), (9, 6)]:
    value = score(i, j)
    record([i, j, i - j, f"{value:.3f}"], f"相位差为 {(i-j)*30} 度，保留有符号的点积。")
    assert isclose(value, cos((i - j) * angle), abs_tol=1e-12)
# endregion model

# %% 用独立条件复核
assert isclose(score(3, 1), score(8, 6))
assert isclose(score(12, 0), score(0, 0))

# %% 独立改变查询和键的位置
# 导读：固定内容向量，预先计算所有位置对；移动共同偏移时比较点积。
positions = list(range(13))
lens = dict(
    title="移动查询和键，观察相对位置与点积",
    figure="positional-encoding",
    controls=[
        dict(label="查询位置", values=positions, initial=3),
        dict(label="键位置", values=positions, initial=1),
    ],
    scenarios=[],
)
ring = [
    [300 + 110 * cos(t * pi / 60), 185 - 110 * sin(t * pi / 60)] for t in range(121)
]
lens["background"] = [dict(points=ring, color="grid")]
for i in positions:
    for j in positions:
        u, v = rotate(q, i), rotate(k, j)
        lens["scenarios"].append(
            dict(
                params=[i, j],
                frames=[
                    dict(
                        lines=[
                            dict(
                                points=[
                                    [300, 185],
                                    [300 + 105 * u[0], 185 - 105 * u[1]],
                                ],
                                color="blue",
                                arrow=True,
                            ),
                            dict(
                                points=[
                                    [300, 185],
                                    [300 + 105 * v[0], 185 - 105 * v[1]],
                                ],
                                color="teal",
                                arrow=True,
                            ),
                        ],
                        metrics=[
                            ["有符号位置差", str(i - j)],
                            ["查询：蓝 / 键：绿", "固定内容 (1, 0)"],
                            ["点积", f"{score(i,j):.4f}"],
                        ],
                        caption="两者同时增加相同的位置偏移，夹角和点积保持不变；只移动一方则改变相位差。",
                    )
                ],
            )
        )
