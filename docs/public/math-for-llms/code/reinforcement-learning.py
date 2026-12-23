# %% 准备输入与记录表
gamma = 0.9
v = [0.0, 0.0, 0.0]
chart = "把终点奖励逐步传回起点"
columns = ['迭代', '起点', '中间站', '终点前']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 把终点奖励逐步传回起点
# region model
for k in range(4):
    record([k] + [f"{x:.2f}" for x in v],
           f"完成 {k} 轮同步更新。起点可以立即取 2，也可以走向中间站。")
    v = [max(2, gamma*v[1]), gamma*v[2], 3.0]
# endregion model

# %% 用独立条件复核
assert v == [max(2, gamma**2*3), gamma*3, 3.0]
assert 0.8**2*3 < 2
print(f"折扣分界 {(2/3)**0.5:.4f}")
