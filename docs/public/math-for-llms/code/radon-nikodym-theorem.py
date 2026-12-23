# %% 让新旧策略共用相同的条件结果分布
# 导读：每条路径依次记录检索、引用、出错。只改变检索概率，组内的四条路径比例固定。
from fractions import Fraction as F
from math import log

paths = [f"{i:03b}" for i in range(8)]
cost = {x: int(x[0])+4*int(x[2]) for x in paths}


def policy(r):
    assert 0 <= r <= 1
    direct = [(1-r)*n/6 for n in (1, 2, 1, 2)]
    search = [r*n/4 for n in (1, 1, 2, 0)]
    return dict(zip(paths, direct+search))


q, p = policy(F(1, 4)), policy(F(3, 4))
print("旧策略成本", sum(q[x]*cost[x] for x in paths))
print("目标策略成本", sum(p[x]*cost[x] for x in paths))

# %% 先检查绝对连续，再做除法
# 导读：权重的分子是目标概率。两个策略都不给质量的路径，可以任选一个有限值。
# region ratio
def density(target, base):
    missing = [x for x in target if target[x] > 0 and base.get(x, 0) == 0]
    if missing:
        raise ValueError("缺失路径 " + ", ".join(missing))
    return {x: target.get(x, 0)/mass if mass else F(0) for x, mass in base.items()}


w = density(p, q)
print("路径权重", [str(w[x]) for x in paths])
print("权重均值", sum(q[x]*w[x] for x in paths))
print("重加权成本", sum(q[x]*w[x]*cost[x] for x in paths))
# endregion ratio

# %% 在所有事件上验证换测度
# 导读：每个掩码对应八条路径中的一个子集，包含空集和全集。对数以自然对数为底。
checked = 0
for mask in range(1 << len(paths)):
    event = [x for j, x in enumerate(paths) if mask & (1 << j)]
    assert sum(p[x] for x in event) == sum(q[x]*w[x] for x in event)
    checked += 1
print("逐一核对事件", checked)
print(f"KL(P||Q) {sum(float(p[x])*log(w[x]) for x in paths if p[x]):.6f} nat")

# %% 只改目标策略，观察两组成本贡献
# 导读：左柱和右柱分别为未检索和检索路径对总体的加权贡献。两柱相加得到总成本。
frames = []
for j in range(9):
    r = F(j, 8)
    target = policy(r)
    weight = density(target, q)
    parts = [sum(q[x]*weight[x]*cost[x] for x in paths if x[0] == a) for a in "01"]
    assert sum(parts) == sum(target[x]*cost[x] for x in paths)
    print(f"目标检索率 {str(r):>3}  两组贡献 {parts[0]} 和 {parts[1]}  总成本 {sum(parts)}")
    frames.append(dict(cells=[["目标检索率", str(r)], ["未检索权重", str(weight["000"])],
                              ["检索权重", str(weight["100"])], ["总成本", str(sum(parts))]],
                       caption=f"目标检索率 {r}，两组成本贡献分别为 {parts[0]} 和 {parts[1]}。",
                       plot=dict(values=list(map(float, parts)), low=0, high=3,
                                 bars=True, left="未检索贡献", right="检索贡献")))

# %% 固定目标，减小旧策略的覆盖率
# 导读：对所有路径精确求单次加权成本的方差。最后让旧策略缺少整个检索组。
# region variance
def weighted_variance(base, target):
    weight = density(target, base)
    avg = sum(target[x]*cost[x] for x in paths)
    return sum(base[x]*(weight[x]*cost[x]-avg)**2 for x in paths)


rows = []
for m in (2, 4, 8, 16, 32, 64):
    base = policy(F(1, m))
    var = weighted_variance(base, p)
    rows.append((m, float(var)))
    print(f"旧检索率 1/{m:<2}  检索权重 {density(p, base)['100']}  方差 {float(var):.4f}")
try:
    density(p, policy(F(0)))
except ValueError as exc:
    print(exc)
# endregion variance
