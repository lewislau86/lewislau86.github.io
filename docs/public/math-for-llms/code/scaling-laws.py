# %% 准备输入与记录表
from math import sqrt, isclose
budget = 64
floor = 1.0
chart = "固定计算预算，交换参数和数据"
columns = ['参数单位', '数据单位', '参数项', '总损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定计算预算，交换参数和数据
# region model
losses = {}
for n in (2,4,8,16,32):
    tokens = budget/n
    parameter_term = 2/sqrt(n)
    loss = floor + parameter_term + 1/sqrt(tokens)
    losses[n] = loss
    record([n,int(tokens),f"{parameter_term:.3f}",f"{loss:.3f}"],
           f"预算乘积为 {budget}，数据不足贡献 {1/sqrt(tokens):.3f}。")
# endregion model

# %% 用独立条件复核
optimum = 2*sqrt(budget)
assert min(losses,key=losses.get) == optimum
assert isclose(losses[optimum]-floor, 2*sqrt(2/sqrt(budget)))
