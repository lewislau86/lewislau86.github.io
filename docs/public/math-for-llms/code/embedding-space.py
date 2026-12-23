# %% 准备输入与记录表
from math import hypot, isclose
q = (1, 0)
base = (3, 4)
chart = "方向相同的向量放大后会怎样"
columns = ['放大倍数', '点积', '余弦', '欧氏距离']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 方向相同的向量放大后会怎样
# region model
def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def unit(v):
    norm = hypot(*v)
    if not norm:
        raise ValueError("零向量没有方向")
    return tuple(x/norm for x in v)


for scale in (0.2, 0.5, 1, 2):
    v = tuple(scale*x for x in base)
    cos = dot(unit(q), unit(v))
    distance = hypot(*(a-b for a,b in zip(q,v)))
    record([scale, f"{dot(q,v):.2f}", f"{cos:.2f}", f"{distance:.3f}"],
           f"候选长度变为 {hypot(*v):g}，方向保持不变。")
    assert isclose(cos, 0.6)
# endregion model

# %% 用独立条件复核
assert dot(q,base) > dot(q,q) > dot(unit(q),unit(base))
assert isclose(sum((a-b)**2 for a,b in zip(unit(q),unit(base))), 2-2*cos)
