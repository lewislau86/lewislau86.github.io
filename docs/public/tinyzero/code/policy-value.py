# %% 固定局面和白方
# 导读：白方优先获胜，再防守。黑方直接按网络概率抽样。
# region step1
from random import Random
from statistics import mean
from tinyzero import Board, RulePlayer, format_move
from tinyzero.network import initialize
from tinyzero.training import train
from tinyzero.review import turning_point, B7, F5, H6
from tinyzero.metrics import SEEDS, span

board, rows, _ = turning_point()


def finish(model, first, trial):
    pos = Board.from_record(board.record())
    white, rng = RulePlayer(trial), Random(1000 + trial)
    if first is not None:
        pos.play(first)
    while pos.result is None:
        if pos.turn == 1:
            a = rng.choices(range(81), weights=model.predict(pos)[0])[0]
        else:
            a = white.choose(pos)
        pos.play(a)
    return pos.result


print("实战标签", rows[40][2], "强制 H6", finish(initialize(), H6, 0))
# endregion step1

# %% 单独看见过这盘棋的网络
# 导读：同一个盘面，读取更新前后的价值与胜点概率。
# region step2
pairs = [(initialize(s), train(s)[0]) for s in SEEDS]
for name, model in zip(("初始", "训练后"), pairs[0]):
    p, v = model.predict(board)
    print(name, "估值 %.4f 胜点概率 %.3f%%" % (v, 100*p[H6]))
# endregion step2

# %% 让双方真的下完
# 导读：每个起点续弈 32 次，先在每个初始化种子内求均值。
# region step3
scores = {}
for stage, name in enumerate(("初始", "训练后")):
    models = [pair[stage] for pair in pairs]
    print(name, "估值", span(m.predict(board)[1] for m in models))
    for a in (None, H6, F5, B7):
        means = [mean(finish(m, a, t) for t in range(32)) for m in models]
        label = "自由" if a is None else format_move(a)
        print(name, label, span(means))
        scores[name + label] = mean(means)
chart = ("自由续弈与强制第一手 · 黑方平均回报", list(scores.items()))
# endregion step3
