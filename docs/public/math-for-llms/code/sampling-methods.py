# %% 让同一个随机数落到三段区间里
# 导读：顺序固定为甲、乙、丙。累积边界属于右侧区间，用整数权重避免边界误差。
from math import log, exp, sqrt, fsum, isclose
from random import Random
from statistics import mean
from itertools import accumulate
from bisect import bisect_right
from math import nextafter


# region draw
def draw(weights, u):
    if not 0 <= u < 1 or not weights or min(weights) < 0 or sum(weights) <= 0:
        raise ValueError("需要非负权重、正总重和左闭右开的单位区间")
    bounds = list(accumulate(weights))
    return bisect_right(bounds, min(u*bounds[-1], nextafter(bounds[-1], 0)))


weights = [6, 3, 1]
for u in (0.15, 0.60, 0.88, 0.90):
    print(f"随机数 {u:.2f}  选中 {'甲乙丙'[draw(weights, u)]}")
# endregion draw

# %% 用同一批随机数寻找丙
# 导读：每轮抽一百次，重复六十四轮。比较直接、偏向丙后加权、等宽分层三种估计。
# region trials
def trial(seed, n):
    rng = Random(seed)
    us = [rng.random() for _ in range(n)]
    direct = mean(draw(weights, u) == 2 for u in us)
    tilted = mean(0.2*(draw([2, 1, 3], u) == 2) for u in us)
    stratified = mean(draw(weights, (i+u)/n) == 2 for i, u in enumerate(us))
    return direct, tilted, stratified
# endregion trials


trials = [trial(seed, 100) for seed in range(64)]
for name, values in zip(["直接", "加权", "分层"], zip(*trials)):
    rmse = sqrt(mean((v-0.1)**2 for v in values))
    print(f"{name}  均值 {mean(values):.4f}  范围 [{min(values):.3f}, {max(values):.3f}]  均方根误差 {rmse:.4f}")

# %% 让提议分布越来越偏爱丙
# 导读：固定甲乙之比为二比一，列举三种可能结果，直接算出方差和权重二阶矩。
# region importance
def metrics(r):
    if not 0 < r < 1:
        raise ValueError("三个候选都要有机会被提议")
    q = [2*(1-r)/3, (1-r)/3, r]
    w = [p/v for p, v in zip([0.6, 0.3, 0.1], q)]
    second = fsum(v*t*t for v, t in zip(q, w))
    variance = r*w[2]**2-0.1**2
    return w[2], sqrt(variance/100), 1/second
# endregion importance


rows, frames = [], []
for i in range(1, 20):
    r = i/20
    weight, se, frac = metrics(r)
    rows.append((r, se, frac))
    frames.append(dict(cells=[["提议丙的概率", f"{r:.2f}"], ["丙的权重", f"{weight:.4f}"],
                              ["一百次的标准误", f"{se:.5f}"], ["权重 ESS 极限占比", f"{frac:.3f}"]],
                       caption=f"让丙占提议的 {i*5}%，估计的目标仍是原分布中丙的概率。"))
    if i in (2, 10, 18):
        print(f"提议 {r:.2f}  权重 {weight:.4f}  标准误 {se:.5f}  ESS 占比极限 {frac:.4f}")

# %% 检查一条马尔可夫链的流量
# 导读：每步均匀提议三个候选之一。被拒绝时留在原处，把这部分概率记到对角线。
# region chain
def metropolis(p):
    matrix = []
    for i, x in enumerate(p):
        row = [min(1, y/x)/len(p) if i != j else 0 for j, y in enumerate(p)]
        row[i] = 1-fsum(row)
        matrix.append(row)
    return matrix
# endregion chain


p = [0.6, 0.3, 0.1]
matrix = metropolis(p)
for i, row in enumerate(matrix):
    print("甲乙丙"[i], "出发", *(f"{x:.4f}" for x in row))
    for j in range(3):
        assert isclose(p[i]*row[j], p[j]*matrix[j][i])
print(f"甲到丙的平稳流量 {p[0]*matrix[0][2]:.5f}")

# %% 同一组噪声下的硬选择和软选择
# 导读：保持随机数不变，只降低连续松弛的温度。观察最大分量的位置。
u = [0.25, 0.55, 0.9]
scores = [log(v)-log(-log(t)) for v, t in zip(p, u)]
winner = scores.index(max(scores))
print("硬选择", "甲乙丙"[winner])
for tau in (1, 0.25, 0.05):
    values = [exp((x-max(scores))/tau) for x in scores]
    soft = [v/fsum(values) for v in values]
    assert soft.index(max(soft)) == winner
    print(f"温度 {tau}  软选择", *(f"{v:.4f}" for v in soft))
