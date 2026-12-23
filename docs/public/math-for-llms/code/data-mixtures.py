# %% 库存比例与温度平滑
# 导读：手册、问答和公告的库存单位是词元。温度越高，三个来源的比例越接近。
from math import log, exp, isclose

stock = [900, 400, 100]
budget = 600


def normalize(v):
    return [t/sum(v) for t in v]


for temp in (1, 2):
    w = normalize([n**(1/temp) for n in stock])
    print(f"温度 {temp}", [round(t, 4) for t in w])

# %% 用三个词类做确定性代理实验
# 导读：三列依次为时间、票务、地点。训练与验证计数是两组独立指定的合成输入。
# region proxy
train = [[8, 1, 1], [1, 7, 2], [1, 1, 8]]
valid = [[15, 3, 2], [3, 13, 4], [2, 4, 14]]
target = [.4, .4, .2]


def proxy(w):
    probs = [(1 + budget*sum(a*p for a, p in zip(w, column))/10)/(budget+3)
             for column in zip(*train)]
    assert isclose(sum(probs), 1)
    return [-sum(c*log(p) for c, p in zip(row, probs))/sum(row) for row in valid]


def risk(w, goal):
    return sum(a*b for a, b in zip(goal, proxy(w)))
# endregion proxy


for name, weights in [("库存", normalize(stock)), ("均匀", [1/3]*3), ("手选", [.5, .3, .2])]:
    print(name, f"验证损失 {risk(weights,target):.5f}")

# %% 在带约束的单纯形上搜索
# 导读：每个域占比至少一成。公告域最多允许两次等效遍历。
# region grid
grid = [(i/10, j/10, (10-i-j)/10) for i in range(1, 9) for j in range(1, 10-i)
        if (10-i-j)*budget <= 20*stock[2]]
best = min(grid, key=lambda w: risk(w, target))
print("可行配比", len(grid), "最优", best, f"验证损失 {risk(best,target):.5f}")
print("各域损失", [round(a, 5) for a in proxy(best)])
# endregion grid

# %% 保持同一个候选集，只改目标人群
# 导读：逐渐增加公告权重，其余两个域均分剩余权重。观察约束何时生效。
frames, path = [], []
for i in range(1, 7):
    t = i/10
    goal = [(1-t)/2, (1-t)/2, t]
    winner = min(grid, key=lambda w: risk(w, goal))
    path.append((t, winner))
    print(f"公告目标 {t:.0%}  最优 {winner}  公告遍历 {winner[2]*budget/stock[2]:.1f}")
    frames.append(dict(cells=[["公告目标", f"{t:.0%}"], ["手册", f"{winner[0]:.0%}"],
                              ["问答", f"{winner[1]:.0%}"], ["公告", f"{winner[2]:.0%}"]],
                       caption=f"公告目标权重为 {t:.0%} 时，所选训练配比给公告分配 {round(winner[2]*budget)} 个词元。"))

# %% 对比按原损失和按超额损失选择困难域
# 导读：只做一次指数重加权示意，参考分数是给定的合成输入。
losses = proxy(best)
reference = [1.00, .75, 1.25]
excess = [a-b for a, b in zip(losses, reference)]
for name, v in [("原损失", losses), ("超额", excess)]:
    next_w = normalize([exp(a) for a in v])
    print(name, "更新后", [round(a, 4) for a in next_w])
