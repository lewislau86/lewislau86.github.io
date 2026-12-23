# %% 准备输入与记录表
from collections import Counter
from math import ceil
routes = [0,0,0,0,0,1,1,2]
experts = 4
loads = Counter(routes)
chart = "给相同路由分配不同容量"
columns = ['容量因子', '每专家上限', '接收数', '溢出数']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 给相同路由分配不同容量
# region model
for factor in (1,1.25,2,2.5):
    cap = ceil(factor*len(routes)/experts)
    accepted = sum(min(loads[e],cap) for e in range(experts))
    overflow = sum(max(0,loads[e]-cap) for e in range(experts))
    record([factor,cap,accepted,overflow],
           f"最忙的专家收到 {max(loads.values())} 次请求，其中 {min(cap,max(loads.values()))} 次可执行。")
    assert accepted+overflow == len(routes)
# endregion model

# %% 用独立条件复核
assert loads[3] == 0 and overflow == 0
balanced = Counter([0,1,2,3]*2)
assert sum(min(n,2) for n in balanced.values()) == len(routes)
