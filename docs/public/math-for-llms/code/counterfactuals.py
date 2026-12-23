# %% 同一个背景下计算两个潜在结果
# 导读：先用共享阈值模型。难度、路由噪声和作答噪声一起确定一个单位。
# region potential
from fractions import Fraction as F
from itertools import product
from collections import Counter

units = list(product((0, 1), range(10), range(10)))


def potential(unit, a):
    d, u, v = unit
    return int(v < ((8, 9), (2, 5))[d][a])


def factual(unit):
    d, u, v = unit
    a = int(u < (2, 8)[d])
    return a, potential(unit, a)


def effect(group):
    return F(sum(potential(t, 1)-potential(t, 0) for t in group), len(group))


print("总体 ATE", effect(units))
print("已查 ATT", effect([t for t in units if factual(t)[0]]))
for d in (0, 1):
    print(f"D={d} CATE", effect([t for t in units if t[0] == d]))
# endregion potential

# %% 已知难题没查且答错，反推可能背景
# 导读：从事实世界筛选，再对同一批背景强制开启检索。不要重新抽作答噪声。
# region abduction
evidence = [t for t in units if t[0] == 1 and factual(t) == (0, 0)]
helped = [t for t in evidence if potential(t, 1)]
print("相容背景", len(evidence), "可挽回", len(helped))
print("作答噪声", sorted({t[2] for t in evidence}))
print("挽回概率", F(len(helped), len(evidence)))
# endregion abduction

# %% 固定两边的答对数，改变配对
# 导读：难题的十个等可能位置中，关时两处答对，开时五处答对。允许两组重叠数改变。
# region pairing
size, off, on = 10, 2, 5


def coupling(k):
    left = set(range(off))
    right = set(range(k)) | set(range(off, off+on-k))
    return [(int(i in left), int(i in right)) for i in range(size)]


lo, hi = max(0, off+on-size), min(off, on)
tables = []
for k in range(hi, lo-1, -1):
    pairs = coupling(k)
    counts = Counter(pairs)
    row = [counts[key] for key in [(0, 0), (0, 1), (1, 0), (1, 1)]]
    tables.append((k, row))
    assert sum(x for x, y in pairs) == off and sum(y for x, y in pairs) == on
    print(f"重叠 {k}  类型数", *row, "净增", row[1]-row[2])
# endregion pairing

# %% 两个不同的归因问题
# 导读：关时答错的有几人会被挽回？开时答对的有几人依赖检索？分母不同。
# region rates
frames = []
for k, (neither, gain, loss, both) in tables:
    rescue = F(gain, size-off)
    necessary = F(gain, on)
    print(f"重叠 {k}  挽回 {rescue}  必要 {necessary}")
    frames.append(dict(cells=[["都对", str(both)], ["挽回数", str(gain)],
                              ["受损数", str(loss)], ["挽回概率", str(rescue)]],
                       caption=f"两边都对的有 {k} 份，挽回 {gain} 份、损失 {loss} 份，净增 {gain-loss} 份。"))
# endregion rates

# %% 不指定配对，直接求界
# 导读：把第三格的 on 从 5 改成 6，从第三格重跑，观察挽回概率上下界。
# region bounds
lower, upper = F(on-hi, size-off), F(on-lo, size-off)
print("挽回概率范围", lower, "至", upper)
print("若假设无人受损", F(on-off, size-off) if on >= off else "与边际冲突")
assert [max(0, on-off), min(on, size-off)] == [on-hi, on-lo]
# endregion bounds
