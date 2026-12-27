# %% 从两张基向量的读数表恢复变换
# 导读：只调用两次仪器，把输出并排放成矩阵。尝试用它预测任意输入。
def measure(x):
    a, b = x
    return a, b, a + b


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def mv(M, x):
    return tuple(dot(row, x) for row in M)


A = tuple(zip(measure((1, 0)), measure((0, 1))))
x = (3, 1)
print("矩阵", A, "读数", mv(A, x))

# %% 先换坐标，再取读数
# 导读：P 的两列分别是和方向和差方向。两条路径应该在终点相遇。
# region basis
P = ((1, 1), (1, -1))
coords = tuple(t / 2 for t in mv(P, x))
AP = tuple(zip(*(mv(A, v) for v in zip(*P))))
print("新坐标", coords)
print("新矩阵", AP, "读数", mv(AP, coords))
assert mv(AP, coords) == mv(A, x)
# endregion basis

# %% 改变第二个系数
# 导读：保持和方向的系数为 2，差方向每走一步，哪项输出不动？
frames = []
for t in range(-2, 3):
    c = (2, t)
    raw, y = mv(P, c), mv(AP, c)
    assert y == measure(raw)
    print(c, "原坐标", raw, "输出", y)
    frames.append(
        dict(
            cells=[
                ["新坐标", str(c)],
                ["原坐标", str(raw)],
                ["前两项", str(y[:2])],
                ["第三项", str(y[2])],
            ],
            caption=f"第二个系数为 {t}，第一项加多少，第二项就减多少。",
        )
    )

# %% 把一次加权读出移回输入侧
# 导读：不必先写出三个读数，也能算出它们的加权和。
# region dual
w = (2, -1, 3)
pulled = mv(tuple(zip(*A)), w)
print("输入侧权重", pulled)
print("先测后加权", dot(w, measure(x)), "先移权重", dot(pulled, x))
# endregion dual

# %% 加偏置后检查叠加
# 导读：把偏置改为零，再检查两边相差多少。
bias = (0, 0, 1)


def affine(x):
    return tuple(t + b for t, b in zip(measure(x), bias))


print("原点", affine((0, 0)))
print("两倍输入", affine((6, 2)), "两倍输出", tuple(2 * t for t in affine(x)))

# %% 调整矩阵的四个元素，观察整个网格
# 导读：每个系数可取 −2、−1、0、1、2。每种组合都在这里计算，网页只选择已计算的结果。
from itertools import product

values = [-2, -1, 0, 1, 2]
lens = dict(
    title="拖动矩阵元素，看两列怎样带动网格",
    figure="linear-transformations-intuition",
    controls=[
        dict(label=k, values=values, initial=v)
        for k, v in zip(
            ["第一行第一列", "第一行第二列", "第二行第一列", "第二行第二列"],
            [1, 1, 1, -1],
        )
    ],
    scenarios=[],
)
for a, b, c, d in product(values, repeat=4):
    matrix = ((a, b), (c, d))
    lines = []

    def screen(u, v):
        x, y = mv(matrix, (u, v))
        return [300 + 40 * x, 190 - 40 * y]

    for t in [-1, -0.5, 0, 0.5, 1]:
        lines += [
            dict(points=[screen(t, -1), screen(t, 1)], color="grid"),
            dict(points=[screen(-1, t), screen(1, t)], color="grid"),
        ]
    lines += [
        dict(points=[screen(0, 0), screen(1, 0)], color="blue", arrow=True),
        dict(points=[screen(0, 0), screen(0, 1)], color="teal", arrow=True),
    ]
    det = a * d - b * c
    frame = dict(
        lines=lines,
        metrics=[
            ["第一列", str((a, c))],
            ["第二列", str((b, d))],
            ["行列式", str(det)],
        ],
        caption="行列式为零时网格压成线或点；两列仍是两个基向量的像。",
    )
    lens["scenarios"].append(dict(params=[a, b, c, d], frames=[frame]))
assert len(lens["scenarios"]) == len(values) ** 4
