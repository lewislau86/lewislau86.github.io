# %% 同一批题，两套系统
# 导读：每行依次是两版都对、仅旧版对、仅新版对、两版都错。先按题型核对分母。
from math import comb, sqrt
from statistics import NormalDist

# region paired
counts = {"单篇": (62, 2, 10, 6), "跨篇": (11, 5, 1, 3)}
pairs = [(group, a, b) for group, row in counts.items()
         for (a, b), n in zip([(1, 1), (1, 0), (0, 1), (0, 0)], row)
         for _ in range(n)]
rates = {}
for group in counts:
    subset = [(a, b) for g, a, b in pairs if g == group]
    rates[group] = tuple(sum(col) / len(subset) for col in zip(*subset))
    print(f"{group} {len(subset)} 题：旧 {rates[group][0]:.1%}，新 {rates[group][1]:.1%}")
# endregion paired

# %% 把跨篇题的权重从零移到一
# 导读：改变目标题型占比，保留两组各自的正确率。
# region weight
def score(w, j):
    return (1 - w) * rates["单篇"][j] + w * rates["跨篇"][j]


rows = [(k / 10, score(k / 10, 0), score(k / 10, 1)) for k in range(11)]
for w, a, b in (rows[2], rows[5]):
    print(f"跨篇占 {w:.0%}：旧 {a:.1%}，新 {b:.1%}，差 {100*(b-a):+.1f} 个百分点")
# endregion weight

# %% 为单个比例求 Wilson 区间
# 导读：假设未来题目独立同分布，反解二项分布的得分检验。
# region interval
def wilson(hits, n):
    z = NormalDist().inv_cdf(0.975)
    p = hits / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return center - half, center + half


for name, hits, n in [("新版总体", sum(b for _, _, b in pairs), len(pairs)),
                      ("新版跨篇", sum(b for g, _, b in pairs if g == "跨篇"), sum(counts["跨篇"]))]:
    lo, hi = wilson(hits, n)
    print(f"{name} {hits}/{n}，95% 区间 [{lo:.2%}, {hi:.2%}]")
# endregion interval

# %% 只在不一致的题上比较方向
# 导读：假设每对的胜负方向独立且等可能，精确枚举较小一侧的尾概率。
# region exact
wins = sum(b > a for _, a, b in pairs)
losses = sum(b < a for _, a, b in pairs)
m = wins + losses
tail = sum(comb(m, j) for j in range(min(wins, losses) + 1)) / 2**m
print(f"新版修复 {wins}，回退 {losses}，双侧 p = {min(1, 2*tail):.4f}")
# endregion exact

# %% 给同一道代码题更多尝试
# 导读：独立的小例子。十个候选中有两个通过，从中不放回抽取 k 个。
# region passk
def pass_at_k(n, c, k):
    assert 0 <= c <= n and 1 <= k <= n
    return 1 - comb(n-c, k) / comb(n, k)


for k in (1, 3, 9):
    print(f"pass@{k} = {pass_at_k(10, 2, k):.2%}")
# endregion passk
assert pass_at_k(5, 0, 3) == 0 and pass_at_k(5, 5, 1) == 1
assert wins - losses == sum(b-a for _, a, b in pairs)
frames = []
for w, a, b in rows:
    lead = "持平" if abs(a-b) < 1e-10 else ("新版" if b > a else "旧版")
    frames.append(dict(cells=[["跨篇占比", f"{w:.0%}"], ["领先方", lead],
                              ["旧版", f"{a:.1%}"], ["新版", f"{b:.1%}"]],
                       caption=f"跨篇占 {w:.0%} 时，两版相差 {100*abs(b-a):.1f} 个百分点。"))
