# %% 准备输入与记录表
from math import cos, sin, pi, isclose
angle = pi/6
q, k = (1, 0), (1, 0)
chart = "同时平移查询和键的位置"
columns = ['查询位置', '键位置', '相对距离', '旋转后点积']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同时平移查询和键的位置
# region model
def rotate(x, pos):
    c, s = cos(angle*pos), sin(angle*pos)
    return (c*x[0]-s*x[1], s*x[0]+c*x[1])


def score(i, j):
    return sum(a*b for a,b in zip(rotate(q,i), rotate(k,j)))


for i,j in [(2,2),(2,1),(3,1),(8,6),(9,6)]:
    value = score(i,j)
    record([i,j,i-j,f"{value:.3f}"],f"相位差为 {(i-j)*30} 度，保留有符号的点积。")
    assert isclose(value,cos((i-j)*angle),abs_tol=1e-12)
# endregion model

# %% 用独立条件复核
assert isclose(score(3,1),score(8,6))
assert isclose(score(12,0),score(0,0))
