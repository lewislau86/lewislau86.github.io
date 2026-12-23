# %% 拆开四档置信度
# 导读：给新版一百道合成测试题补上分数。每档二十五题，标签表示整条回答是否合格。
from math import log, exp, ceil

# region bins
scores = [0.60, 0.84, 0.93, 0.99]
def expand(hits):
    return [(p, int(i < h)) for p, h in zip(scores, hits) for i in range(25)]


test = expand([12, 23, 24, 25])
bins = []
for p in scores:
    labels = [y for q, y in test if q == p]
    freq = sum(labels) / len(labels)
    bins.append((p, freq, len(labels)))
    print(f"报告 {p:.0%}，实际 {freq:.0%}，题数 {len(labels)}")
# endregion bins

# %% 比较先求绝对值和后求绝对值
# 导读：检查过度自信与信心不足能否抵消。
# region ece
gap = abs(sum(p-y for p, y in test)) / len(test)
ece = sum(n*abs(p-f) for p, f, n in bins) / len(test)
mce = max(abs(p-f) for p, f, n in bins)
print(f"合成一箱 {gap:.1%}，分四箱 ECE {ece:.1%}，MCE {mce:.1%}")
# endregion ece

# %% 在另外一百道校准题上选温度
# 导读：只调整对回答合格概率的预测。选好温度才报告测试集得分。
# region temperature
cal = expand([14, 19, 22, 24])
def scale(p, t):
    return 1 / (1 + exp(-log(p/(1-p))/t))


def losses(data, t):
    pred = [(scale(p, t), y) for p, y in data]
    brier = sum((q-y)**2 for q, y in pred) / len(pred)
    nll = -sum(log(q if y else 1-q) for q, y in pred) / len(pred)
    return brier, nll


temps = (0.5, 1.0, 1.5, 2.0, 3.0)
best = min(temps, key=lambda t: losses(cal, t)[1])
for t in (1.0, best):
    bs, nll = losses(test, t)
    print(f"T={t:.1f} 校准 NLL {losses(cal,t)[1]:.4f}，测试 Brier {bs:.4f}，NLL {nll:.4f}")
# endregion temperature

# %% 让低于原始阈值的题转人工
# 导读：风险的分母只含自动回答。若没有自动回答，风险无定义。
# region selective
frames = []
for tau in scores:
    kept = [y for p, y in test if p >= tau]
    n = len(kept)
    errors = n - sum(kept)
    risk = errors / n
    print(f"阈值 {tau:.2f}，覆盖 {n/len(test):.0%}，自动答错 {errors}，风险 {risk:.2%}")
    frames.append(dict(cells=[["原始阈值", f"{tau:.2f}"], ["转人工", str(len(test)-n)],
                              ["自动回答", str(n)], ["选择风险", f"{risk:.2%}"]],
                       caption=f"在自动处理的 {n} 题里，仍有 {errors} 题出错。"))
# endregion selective

# %% 在另一项任务中给出候选集合
# 导读：九道独立校准题上的真类概率决定分位点，测试题只用来构造集合。
# region conformal
true_probs = [0.72, 0.31, 0.90, 0.45, 0.62, 0.51, 0.80, 0.28, 0.69]
alpha = 0.2
rank = ceil((len(true_probs)+1)*(1-alpha))
cut = sorted([1-p for p in true_probs] + [float("inf")])[rank-1]
query = {"甲": 0.48, "乙": 0.35, "丙": 0.17}
chosen = [name for name, p in query.items() if 1-p <= cut]
print(f"第 {rank} 小，阈值 {cut:.2f}，候选 {'、'.join(chosen)}")
# endregion conformal
assert gap <= ece + 1e-12 and ece <= mce + 1e-12
assert abs(sum(query.values())-1) < 1e-12
