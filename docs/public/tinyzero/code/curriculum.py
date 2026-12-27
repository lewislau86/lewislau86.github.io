# %% 生成三组一步题
# 导读：训练、开发、考试各自去重。考试的威胁线改成斜线。
# region step1
from random import Random
from statistics import mean
from tinyzero import Board, parse_move, RulePlayer
from tinyzero.tactics import puzzles, answers
from tinyzero.arena import canonical
from tinyzero.network import initialize
from tinyzero.metrics import SEEDS, span
from tinyzero.practice import pack, fit, accuracy, choose_move

kinds = ("进攻", "防守", "冲突")
bank = puzzles(24, 42)
groups = [bank[i:i+16] for i in (0, 24, 48)]
dev = [bank[i+16:i+24] for i in (0, 24, 48)]
exam = puzzles(12, 222, diagonal=True)
assert len({canonical(b) for b, _ in bank+exam}) == len(bank+exam)
print("训练 / 开发 / 考试", sum(map(len, groups)), sum(map(len, dev)), len(exam))
# endregion step1

# %% 先验证一道多步题
# 导读：黑棋把活三续成两头都能赢的四。遍历每一个白方应手，保存获胜回复。
# region step2
fork = Board.from_record("C5 A1 D5 F2 E5 H8")
fork.play(parse_move("F5"))
proof = {}
for reply in fork.legal_moves():
    fork.play(reply)
    wins = fork.winning_moves(1)
    assert wins
    fork.play(wins[0])
    assert fork.result == 1
    proof[reply] = wins[0]
    fork.undo()
    fork.undo()
print("白方应手", len(proof), "黑方威胁点", len(set(proof.values())))
# endregion step2

# %% 只让开发集决定下一课
# 导读：每轮抽同样多的题。随机与顺序组用完全相同的小批，只交换次序。
# region step3
rng = Random(910)
ordered = [i for i in range(3) for _ in range(4)]
shuffled = rng.sample(ordered, len(ordered))
tasks = [pack(g) for g in groups]
all_train = sum(groups, [])


def study(seed, order):
    net = initialize(seed)
    used, curve = [0, 0, 0], []
    for j in range(len(ordered)):
        if order is None:
            k = min(range(3), key=lambda i: accuracy(net, dev[i]))
        else:
            k = order[j]
        fit(net, tasks[k], [list(range(16))]*4)
        used[k] += 64
        if (j+1) % 4 == 0:
            curve.append([accuracy(net, g) for g in groups])
    return net, used, curve


print("总抽题次数", len(ordered)*64)
# endregion step3

# %% 最后才打开考试袋
# 导读：用同一批新题，再从空盘与两种对手各换色下一对。完整棋局与答题分开。
# region step4
from tinyzero.arena import duel
from tinyzero import RandomPlayer

report = []
for name, order in (("随机", shuffled), ("顺序", ordered), ("弱项", None)):
    runs = [study(s, order) for s in SEEDS]
    hits = [accuracy(net, exam) for net, _, _ in runs]
    scores = []
    for net, _, _ in runs:
        results = [duel(net, player(90).choose, "", side)[0]
                   for player in (RulePlayer, RandomPlayer) for side in (1, -1)]
        scores.append((1 + mean(results))/2)
    print(name, "斜线", span(hits), "混合对手", span(scores))
    print("种子 7 用题", runs[0][1], "进攻曲线", [r[0] for r in runs[0][2]])
    report.append((name, mean(scores)))
chart = ("相同抽题次数 · 对混合对手的得分率", report)
# endregion step4
