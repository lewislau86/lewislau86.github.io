# %% 准备输入与记录表
x, y = [-1, 0, 1], [1, 2, 6]
bias = sum(y) / len(y)
xy = sum(a*(b-bias) for a,b in zip(x,y))
xx = sum(a*a for a in x)
chart = "同一批观测下的岭回归"
columns = ['惩罚系数', '斜率', '训练均方误差', '新点预测']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一批观测下的岭回归
# region model
errors = []
for penalty in (0, 1, 3, 8):
    w = xy / (xx + penalty)
    mse = sum((w*a+bias-b)**2 for a,b in zip(x,y)) / len(y)
    errors.append(mse)
    record([penalty, f"{w:.3f}", f"{mse:.3f}", f"{bias+2*w:.3f}"],
           f"截距固定在均值 {bias:g}，把斜率代回三个训练点，再外推到 x=2。")
# endregion model

# %% 用独立条件复核
assert errors == sorted(errors)
assert abs(errors[0] - 0.5) < 1e-12
assert sum(a*(a*xy/xx+bias-b) for a,b in zip(x,y)) == 0
