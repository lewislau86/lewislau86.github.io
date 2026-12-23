# %% 准备输入与记录表
from math import exp, sqrt, isclose
q = (1, 1)
keys = [(0,0), (1,1), (2,2)]
values = [2, 4, 10]
scores = [sum(a*b for a,b in zip(q,k))/sqrt(len(q)) for k in keys]
chart = "逐个放开可见的键"
columns = ['可见位置', '当前分数', '归一化分母', '加权输出']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 逐个放开可见的键
# region model
def read(end, v):
    visible = scores[:end]
    weights = [exp(s-max(visible)) for s in visible]
    z = sum(weights)
    return z, sum(a*b for a,b in zip(weights,v))/z


for end in range(1,4):
    z, output = read(end, values)
    record([end, f"{scores[end-1]:.3f}", f"{z:.3f}", f"{output:.3f}"],
           f"固定同一个查询，前 {end} 个分数减去最大值后取指数，再归一化。")
# endregion model

# %% 用独立条件复核
assert read(2, values) == read(2, [2,4,-1000])
assert isclose(read(3, [1,1,1])[1], 1)
assert read(3, values)[1] != read(3, [2,4,-1000])[1]
