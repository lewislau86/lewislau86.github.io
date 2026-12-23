# %% 只改变单篇与跨篇的比例
# 导读：固定新版在两组的错误数。源样本和目标流量分别有两成与六成跨篇题。
from math import isclose

# region shift
sizes, wrong = (80, 20), (8, 8)
p = [n/sum(sizes) for n in sizes]
q = [0.4, 0.6]
risk = [e/n for e, n in zip(wrong, sizes)]
def mix(weights, values):
    return sum(w*x for w, x in zip(weights, values))


tv = sum(abs(a-b) for a, b in zip(p, q))/2
print(f"总变差 {tv:.1%}，源风险 {mix(p,risk):.1%}，目标风险 {mix(q,risk):.1%}")
# endregion shift

# %% 用源题目估计目标错误率
# 导读：同一组的每道题共用一个权重。观察极端权重对有效样本量的影响。
# region ess
def reweight(w):
    weights = [(1-w)/p[0], w/p[1]]
    estimate = mix(weights, wrong) / sum(sizes)
    ess = mix(weights, sizes)**2 / mix([v*v for v in weights], sizes)
    return estimate, ess


rows = [(k/10, *reweight(k/10)) for k in range(11)]
for w, err, ess in (rows[2], rows[6], rows[-1]):
    print(f"跨篇 {w:.0%}，加权风险 {err:.1%}，有效样本量 {ess:.1f}")
# endregion ess

# %% 加入组内退化
# 导读：新模板只改变跨篇题的条件错误率。将总差拆成构成和组内两项。
# region drift
new = [0.1, 0.5]
composition = mix(q, risk) - mix(p, risk)
within = mix(q, new) - mix(q, risk)
print(f"实际目标风险 {mix(q,new):.1%}，构成贡献 {composition:.1%}，组内贡献 {within:.1%}")
# endregion drift

# %% 对同一道题做等义改写
# 导读：四格依次是都对、只原题对、只改写对、都错。每道题均有一对结果。
# region perturb
both, broken, fixed, neither = 74, 10, 7, 9
n = both + broken + fixed + neither
print(f"原题 {(both+broken)/n:.0%}，改写 {(both+fixed)/n:.0%}，两次都对 {both/n:.0%}")
print(f"正误翻转 {(broken+fixed)/n:.0%}，原来答对后失守 {broken/(both+broken):.2%}")
# endregion perturb

# %% 最差一组与最差一成请求
# 导读：在源样本每次单篇错误计一分，跨篇错误计五分。计算损失最大的十条的均值。
# region tail
losses = [0]*(sum(sizes)-sum(wrong)) + [1]*wrong[0] + [5]*wrong[1]
tail = sorted(losses, reverse=True)[:10]
print(f"最差组错误率 {max(risk):.0%}，平均损失 {sum(losses)/len(losses):.2f}，尾部均值 {sum(tail)/len(tail):.2f}")
# endregion tail
frames = []
for w, err, ess in rows:
    shifted = mix([1-w, w], new)
    assert isclose(err, mix([1-w, w], risk)) and ess <= sum(sizes)+1e-8
    frames.append(dict(cells=[["跨篇占比", f"{w:.0%}"], ["有效样本量", f"{ess:.1f}"],
                              ["仅换比例", f"{err:.1%}"], ["再换模板", f"{shifted:.1%}"]],
                       caption=f"跨篇占 {w:.0%} 时，旧的组内错误率会少算 {100*(shifted-err):.1f} 个百分点。"))
