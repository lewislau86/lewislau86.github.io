# %% 冻结三代和规则玩家
# 导读：同一训练种子的第一轮和第二轮各自从相同起点重放。每对都交换颜色。
# region step1
from itertools import combinations, permutations
from statistics import mean
from tinyzero import RulePlayer
from tinyzero.arena import duel, check_split
from tinyzero.network import initialize
from tinyzero.training import train
from tinyzero.metrics import SEEDS, span
from tinyzero.contest import DEV, check_openings
from tinyzero.search import best

names = ("初始", "一轮", "两轮", "规则")


def matches(seed):
    first, _ = train(seed, rounds=1)
    second, history = train(seed)
    check_openings([r for records, *_ in history for r in records])
    players = [initialize(seed), first, second]
    log = []
    for i, j in combinations(range(4), 2):
        for k, opening in enumerate(DEV):
            for side in (1, -1):
                rival = RulePlayer(100+k).choose if j == 3 else lambda b: best(players[j].predict(b)[0])
                z, record = duel(players[i], rival, opening, side)
                log.append((i, j, side, z, record))
    return log


tables = [matches(seed) for seed in SEEDS]
print("每个种子对局数", len(tables[0]))
# endregion step1

# %% 看矩阵，再寻找三角形
# 导读：只要三条边都严格超过一半，就保留一条循环。计分从行玩家看。
# region step2
def matrix(log):
    scores = [[0.5]*4 for _ in names]
    for i, j in combinations(range(4), 2):
        outcomes = [z for a, b, _, z, _ in log if (i, j) == (a, b)]
        scores[i][j] = (1+mean(outcomes))/2
        scores[j][i] = 1-scores[i][j]
        if log is tables[0]:
            print(names[i], names[j], "胜和负", *[outcomes.count(z) for z in (1, 0, -1)])
    return scores


matrices = list(map(matrix, tables))
for i, j in combinations(range(4), 2):
    print(names[i], "对", names[j], span(m[i][j] for m in matrices))
for seed, m in zip(SEEDS, matrices):
    cycles = [(i, j, k) for i, j, k in permutations(range(4), 3)
              if i == min(i, j, k) and min(m[i][j], m[j][k], m[k][i]) > 0.5]
    print(seed, "循环", cycles)
# endregion step2

# %% 同样的棋谱倒着结算
# 导读：所有棋手从 1500 分起步，K 固定为 16，检查总分守恒。
# region step3
def elo(log):
    rating = [1500.]*4
    for i, j, _, z, _ in log:
        expected = 1/(1+10**((rating[j]-rating[i])/400))
        delta = 16*((z+1)/2-expected)
        rating[i] += delta
        rating[j] -= delta
    assert abs(sum(rating)-6000) < 1e-7
    return rating


for i, name in enumerate(names):
    print(name, "正序", span(elo(log)[i] for log in tables), "逆序", span(elo(log[::-1])[i] for log in tables))
chart = ("三组初始化 · 按行读取平均得分率",
         [[mean(m[i][j] for m in matrices) for j in range(4)] for i in range(4)])
# endregion step3
