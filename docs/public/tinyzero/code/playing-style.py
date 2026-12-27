# %% 先规定怎样观察棋风
# 导读：开局偏好用空盘中央九格的概率质量。攻防统计只看确实存在选择的题。
# region step1
from copy import deepcopy
from statistics import mean
from tinyzero import Board, RulePlayer
from tinyzero.network import initialize
from tinyzero.metrics import SEEDS, span
from tinyzero.tactics import puzzles
from tinyzero.practice import fit, schedule, accuracy
from tinyzero.contest import spar, paired, rate, FINAL

attack = puzzles(24, 301, ("进攻",))
block = puzzles(24, 302, ("防守",))
race = puzzles(24, 303, ("冲突",))
center = [r*9+c for r in (3, 4, 5) for c in (3, 4, 5)]


def habits(net):
    p = net.predict(Board())[0]
    return [sum(p[a] for a in center), 1-accuracy(net, attack),
            1-accuracy(net, block), accuracy(net, race)]


print("中心点数", len(center), "每类机会", len(attack))
# endregion step1

# %% 换陪练，保留训练预算
# 导读：自弈组也只保留学习方的回合。历史陪练始终是初始版本。
# region step2
def coach(seed, kind):
    net = initialize(seed)
    past = deepcopy(net)
    for t in range(2):
        pool = []
        for j, side in enumerate((1, -1)):
            opponent = {"自己": None, "历史": past, "规则": RulePlayer(300+j)}
            who = ("自己", "规则", "历史", "规则")[2*t+j] if kind == "混合" else kind
            _, rows = spar(net, opponent[who], side, 310+t*2+j)
            pool.extend(row for color, row in rows if color == side)
        fit(net, pool, schedule(len(pool), 12))
    return net


print("每组训练 4 局，更新 24 次")
# endregion step2

# %% 见一个没陪练过的对手
# 导读：种子 97 的冻结网络与四个开局都不参与训练。
# region step3
stranger = initialize(97)
report = []
for name in ("自己", "规则", "历史", "混合"):
    nets = [coach(seed, name) for seed in SEEDS]
    stats = list(zip(*(habits(net) for net in nets)))
    scores = [rate(paired(net, stranger, FINAL)) for net in nets]
    print(name, "中心 / 漏胜 / 漏防 / 抢胜", *map(span, stats))
    print("陌生对手", span(scores))
    report.append((name, mean(scores)))
chart = ("四种陪练 · 对陌生网络的换色得分率", report)
# endregion step3
