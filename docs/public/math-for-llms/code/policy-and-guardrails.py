# %% 准备输入与记录表
# 分数越高风险越高，1 为应拦截，0 为应放行。
cases = [(0.95,1),(0.85,0),(0.75,1),(0.65,1),
         (0.55,0),(0.45,0),(0.35,1),(0.15,0)]
miss_cost, false_alarm_cost = 4, 1
chart = "在相同八个样本上移动拦截阈值"
columns = ['阈值', '漏放', '误拦', '总代价']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 在相同八个样本上移动拦截阈值
# region model
def audit(threshold):
    misses = sum(y == 1 and score < threshold for score,y in cases)
    alarms = sum(y == 0 and score >= threshold for score,y in cases)
    return misses, alarms


costs = {}
for threshold in (0.1,0.3,0.5,0.7,0.9):
    misses, alarms = audit(threshold)
    cost = misses*miss_cost + alarms*false_alarm_cost
    costs[threshold] = cost
    record([threshold,misses,alarms,cost],
           f"漏放代价 {misses*miss_cost}，误拦代价 {alarms*false_alarm_cost}。")
# endregion model

# %% 用独立条件复核
assert audit(0.35) == (0,3)
assert audit(0.7) == (2,1)
assert min(costs,key=costs.get) == 0.3
print("候选中代价最低的阈值", min(costs,key=costs.get))
