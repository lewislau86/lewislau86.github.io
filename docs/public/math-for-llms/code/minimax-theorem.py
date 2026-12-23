# %% 准备输入与记录表
from fractions import Fraction as F
matrix = ((4,0),(1,3))
chart = "逐个概率比较两列的保底收益"
columns = ['首行概率', '第一列', '第二列', '保底值']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 逐个概率比较两列的保底收益
# region model
def against_columns(p):
    return tuple(p*a + (1-p)*b for a,b in zip(*matrix))


bounds = {}
for p in (F(0),F(1,6),F(1,3),F(1,2),F(2,3),F(1)):
    left, right = against_columns(p)
    bounds[p] = min(left,right)
    record([p,left,right,bounds[p]],
           f"列方取较低的一列，行方至少得到 {bounds[p]} 分。")
# endregion model

# %% 用独立条件复核
q = F(1,2)
upper = max(q*a+(1-q)*b for a,b in matrix)
assert max(bounds.values()) == upper == 2
assert against_columns(F(1,3)) == (2,2)
print("列方给出的上界", upper, "上下界差", upper-max(bounds.values()))
