# %% 分离训练、验证和测试
# 导读：三组固定的合成读数。训练只用第一组，直到候选锁定才打开测试组。
from math import isclose, log10
from random import Random
from statistics import mean

train = (1, 3, 2, 2)
valid = (0.8, 1.2, 1.6)
test = (0.9, 1.4, 1.6)
grid = [0, 0.1, 0.25, 0.5, 1, 2, 4, 8]


# region fit
def fit(lam):
    return mean(train)/(1+lam)


def score(x, data):
    return mean((x-a)**2/2 for a in data)
# endregion fit


print(f"训练均值 {mean(train):.2f}  验证均值 {mean(valid):.2f}")

# %% 相同训练预算下的网格搜索
# 导读：每个候选精确求解一次。记录当前配置和截止目前验证分数最低的配置。
# region grid
def search(candidates):
    trials = []
    for lam in candidates:
        x = fit(lam)
        trials.append((lam, x, score(x, train), score(x, valid)))
    return trials


rows = search(grid)
frames = []
for k, (lam, x, tr, va) in enumerate(rows, 1):
    leader = min(rows[:k], key=lambda r: r[3])
    print(f"系数 {lam:g}  参数 {x:.4f}  训练 {tr:.5f}  验证 {va:.5f}")
    frames.append(dict(cells=[["已试次数", str(k)], ["当前系数", f"{lam:g}"],
                              ["验证损失", f"{va:.5f}"], ["暂优系数", f"{leader[0]:g}"]],
                       caption=f"第 {k} 次试验后，目前最低验证损失为 {leader[3]:.5f}。"))
# endregion grid

# %% 对数均匀抽样
# 导读：仅演示一种可重放的候选生成方式。此处单一搜索种子不用于算法排名。
rng = Random(19)
samples = [10**rng.uniform(-3, 1) for _ in grid]
assert all(-3 <= log10(a) <= 1 for a in samples)
print("对数抽样", *(f"{a:.4f}" for a in samples))

# %% 缩短训练后，候选名次会不会变化
# 导读：每个配置都从零开始用相同步长优化带惩罚的目标，比较三步和收敛时的选择。
def partial_fit(lam, steps):
    x = 0
    for _ in range(steps):
        x -= 0.15*((1+lam)*x-mean(train))
    return x


for steps in [3, 8, 100]:
    best = min(grid, key=lambda lam: score(partial_fit(lam, steps), valid))
    print(f"训练步数 {steps}  验证最优系数 {best:g}")
    if steps == 100:
        assert isclose(partial_fit(best, steps), fit(best), abs_tol=1e-7)

# %% 锁定配置后一次测试
# 导读：只对完整网格中按验证损失选出的配置计算测试损失，不再据此改网格。
chosen = min(rows, key=lambda row: row[3])
print(f"锁定系数 {chosen[0]:g}  验证 {chosen[3]:.6f}  测试 {score(chosen[1],test):.6f}")
