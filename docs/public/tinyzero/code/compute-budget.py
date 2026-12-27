# %% 把造题和训练计入成本
# 导读：学生可调宽度。只生成一次教师数据，比较单独部署时每组承担的成本。
# region step1
from time import perf_counter
from statistics import mean, median
import torch
from torch import nn
from tinyzero import Board
from tinyzero.arena import OPENINGS
from tinyzero.metrics import SEEDS, span
from tinyzero.network import TinyNet, encode, initialize
from tinyzero.practice import fit, schedule, accuracy, choose_move
from tinyzero.search import search, visits
from tinyzero.tactics import puzzles

def wider(seed, width):
    torch.manual_seed(seed)
    m = TinyNet()
    m.shared = nn.Linear(162, width)
    m.policy = nn.Linear(width, 81)
    m.value = nn.Linear(width, 1)
    return m


reference = initialize()
items = puzzles(16, 220, ("进攻",))
test = puzzles(12, 221, ("进攻",), diagonal=True)
batches = schedule(len(items), 48)
start = perf_counter()
data = [(encode(b), visits(search(b, 64, reference.predict)), 1) for b, _ in items]
generation = perf_counter() - start
print("共享教师题", len(data), "总模拟", len(data)*64)
# endregion step1

# %% 把每手和整局分开计时
# 导读：计入对手耗时，单手延迟只记录学生。对手固定为种子 7 的初始网络。
# region step2
def evaluate(net, budget):
    delays, durations, points = [], [], []
    for opening in OPENINGS[:2]:
        for side in (1, -1):
            board = Board.from_record(opening)
            start = perf_counter()
            while board.result is None:
                if board.turn == side:
                    tick = perf_counter()
                    move = choose_move(net, board, budget)
                    delays.append((perf_counter() - tick)*1000)
                else:
                    move = choose_move(reference, board)
                board.play(move)
            durations.append(perf_counter() - start)
            points.append((1 + side*board.result)/2)
    tail = sorted(delays)[math.ceil(0.95*len(delays))-1]
    return mean(points), median(delays), tail, mean(durations)


import math
print("每组每个种子", 2*len(OPENINGS[:2]), "局")
# endregion step2

# %% 比较四种部署方式
# 导读：把 show_time 改为 True，在本机看每档开销、100 局总秒数和同一时间能下几局。
# region step3
report, timings, show_time = [], {}, False
for width in (16, 64):
    nets, train_cost = [], []
    for seed in SEEDS:
        net = wider(seed, width)
        # 用另一个模型预热优化器，正式训练从原权重出发。
        fit(wider(seed, width), data, batches[:1])
        start = perf_counter()
        fit(net, data, batches)
        train_cost.append(perf_counter() - start)
        nets.append(net)
    for k in (2, 12):
        rows = [evaluate(m, k) for m in nets]
        score, mid, tail, game = map(list, zip(*rows))
        hit = [accuracy(m, test, k) for m in nets]
        key = f"{width} / {k}"
        print(key, "斜线", span(hit), "得分", span(score))
        report.append((key, mean(score)))
        init = generation + mean(train_cost)
        timings[key] = [generation, mean(train_cost), mean(mid), mean(tail), mean(game),
                        init+100*mean(game), max(0, int((10-init)/mean(game)))]
        if show_time:
            print(key, timings[key])
chart = ("宽度 / 搜索预算 · 对固定网络的平均得分率", report)
# endregion step3
