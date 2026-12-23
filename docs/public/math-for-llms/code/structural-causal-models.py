# %% 用三条赋值规则生成请求
# 导读：每种难度配上相同的路由和作答噪声。试着先算出难题中有多少次会查资料。
# region model
from itertools import product
from statistics import mean

route = (2, 8)                    # 十格里有几格触发检索
threshold = ((8, 9), (2, 5))      # 行是难度，列是检索开关
units = list(product(range(2), range(10), range(10)))


def run(unit, action=None):
    d, u, v = unit
    a = int(u < route[d]) if action is None else action
    y = int(v < threshold[d][a])
    return d, a, y


log = [run(unit) for unit in units]
print("总请求", len(log), "难题检索", sum(d*a for d, a, y in log))
# endregion model

# %% 在日志里筛选已经发生的动作
# 导读：留意两个分母里的难题各有多少。把同一个筛选函数留给下一格复用。
# region observe
frames = []
groups = []


def report(name, rows):
    hard = sum(d for d, a, y in rows)
    hits = sum(y for d, a, y in rows)
    rate = hits / len(rows)
    print(name, f"难题 {hard}/{len(rows)}  答对 {hits}  正确率 {rate:.0%}")
    groups.append((name, hard / len(rows), rate))
    frames.append(dict(cells=[["操作", name], ["题数", str(len(rows))],
                              ["难题占比", f"{hard/len(rows):.0%}"],
                              ["正确率", f"{rate:.0%}"]],
                       caption=f"{name}时，分母里有 {hard} 道难题和 {len(rows)-hard} 道易题。"))
    return rate


seen = [report(f"观察 A={a}", [r for r in log if r[1] == a]) for a in (0, 1)]
# endregion observe

# %% 替换路由，保留全部背景
# 导读：每个动作都遍历全部请求。先想想哪个变量的分布应该保持不变。
# region intervene
forced = [report(f"指定 A={a}", [run(u, a) for u in units]) for a in (0, 1)]
print(f"观察差 {(seen[1]-seen[0])*100:+.0f} 个百分点")
print(f"干预差 {(forced[1]-forced[0])*100:+.0f} 个百分点")
assert all(run(u, run(u)[1]) == run(u) for u in units)
# endregion intervene

# %% 只替换路由策略
# 导读：把新策略的两个阈值一起改成 7，预测组间差与策略本身的正确率。
# region policy
new_route = (5, 5)
replay = [run(u, int(u[1] < new_route[u[0]])) for u in units]
for name, rows in [("旧路由", log), ("新路由", replay)]:
    rates = [mean(y for d, b, y in rows if b == a) for a in (0, 1)]
    print(name, f"组间差 {(rates[1]-rates[0])*100:+.0f} 个百分点",
          f"整体 {mean(y for d, a, y in rows):.0%}")
# endregion policy

# %% 只看进入复核队列的请求
# 导读：开检索或出现风险标记均触发复核。两个开关原本独立，入队后还独立吗？
# region collider
pairs = list(product((0, 1), repeat=2))
for name, sample in [("全部", pairs), ("复核", [(a, r) for a, r in pairs if a or r])]:
    risks = [mean(r for b, r in sample if b == a) for a in (0, 1)]
    print(name, f"未查风险率 {risks[0]:.0%}  已查风险率 {risks[1]:.0%}")
# endregion collider
