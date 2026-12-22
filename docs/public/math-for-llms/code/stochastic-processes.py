# %% 枚举六步路径
# 导读：每一步独立重采样，甲记 1，乙记 0。每条路径按自身出现的概率加权。
from fractions import Fraction as F
from itertools import product

p, horizon = F(3, 5), 6
paths = {"".join(row): p**row.count("甲")*(1-p)**row.count("乙")
         for row in product("甲乙", repeat=horizon)}
assert sum(paths.values()) == 1
print(f"路径数 {len(paths)}  总概率 {sum(paths.values())}")

# %% 看见前缀后更新终点预测
# 导读：直接对剩余路径做条件平均，再与已看到的甲个数加上未来的期望核对。
# region forecast
def forecast(prefix):
    return prefix.count("甲") + (horizon-len(prefix))*p


def conditional(prefix):
    group = [(s, a) for s, a in paths.items() if s.startswith(prefix)]
    return sum(a*s.count("甲") for s, a in group)/sum(a for s, a in group)


prefixes = {s[:i] for s in paths for i in range(horizon+1)}
for prefix in prefixes:
    assert forecast(prefix) == conditional(prefix)
    if len(prefix) < horizon:
        assert forecast(prefix) == p*forecast(prefix+"甲") + (1-p)*forecast(prefix+"乙")
# endregion forecast
print(f"核对前缀 {len(prefixes)} 个  甲乙之后 {float(forecast('甲乙')):.2f}")

# %% 逐步揭开一条指定路径
# 导读：这是一条人为挑选的路径。每揭开一个位置，记录已知计数和终点预测。
path = "甲乙甲甲乙甲"
frames, trace = [], []
for i in range(horizon+1):
    prefix = path[:i]
    k, pred = prefix.count("甲"), forecast(prefix)
    trace.append((i, k, float(pred)))
    print(f"步 {i}  已见 {k}  预测 {float(pred):.1f}")
    frames.append(dict(cells=[["时刻", str(i)], ["已见甲", str(k)],
                              ["剩余步数", str(horizon-i)], ["终点预测", f"{float(pred):.1f}"]],
                       caption=f"已知前缀为「{prefix or '空'}」，剩余位置预计再出现 {float(pred-k):.1f} 次甲。"))

# %% 第一次见到甲就停，最晚第六步
# 导读：停下时只能用已揭开的前缀作决定。枚举所有路径，对停止时的预测加权。
# region stopping
def stop(s):
    return s.index("甲")+1 if "甲" in s else horizon


stopped = sum(a*forecast(s[:stop(s)]) for s, a in paths.items())
best = sum(a*max(forecast(s[:i]) for i in range(horizon+1)) for s, a in paths.items())
print(f"起点 {float(forecast('')):.6f}  停止时 {float(stopped):.6f}  事后最高 {float(best):.6f}")
assert stopped == forecast("") < best
# endregion stopping

# %% 改为依赖前缀的生成规则
# 导读：首位甲概率仍为 0.6，后续根据上一个词元改变。用真实条件概率逐步中心化。
def chance(prefix):
    if not prefix:
        return p
    return F(4, 5) if prefix[-1] == "甲" else F(3, 10)


for prefix in ["", "甲", "乙"]:
    r = chance(prefix)
    centered = r*(1-r)+(1-r)*(-r)
    assert centered == 0
    print(f"前缀 {prefix or '空'}  固定中心漂移 {float(r-p):+.2f}  条件中心漂移 {float(centered):.2f}")
