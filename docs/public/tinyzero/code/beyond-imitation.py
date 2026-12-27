# %% 固定起点和试卷
# 导读：重建第 27 章真人组。每一轮新建 Adam，重置样本池，随机数由轮号确定。
# region step1
from copy import deepcopy
from statistics import mean
from random import Random
import torch
from tinyzero import Board, parse_move
from tinyzero.arena import canonical, OPENINGS
from tinyzero.training import self_play, batch_plan
from tinyzero.tactics import puzzles
from tinyzero.metrics import SEEDS, span
from tinyzero.practice import fit, accuracy
from tinyzero.human_data import GAMES
from tinyzero.imitation import human_split, imitate
from tinyzero.contest import DEV, FINAL, check_openings, paired, lower_bound, rate

train_rows, holdout = human_split()
quiz = puzzles(16, 280, diagonal=True)
fractions = batch_plan(1, 16)[0].tolist()
seen = set()


def advance(parent, step):
    student, pool, records = deepcopy(parent), [], []
    rng = Random(2025 + step)
    for _ in range(3):
        game, data = self_play(student, rng, budget=12)
        records.append(game.record())
        pool.extend(data)
        pos = Board()
        for a in game.moves:
            seen.add(canonical(pos))
            pos.play(a)
    check_openings(records)
    batches = [[int(f*len(pool)) for f in row] for row in fractions]
    history = fit(student, pool, batches)
    return student, mean(p+v for p, v in history), records


print("选版开局", len(DEV), "封存开局", len(FINAL))
# endregion step1

# %% 冠军与候选者分开保存
# 导读：每条路线从同一份第 1 轮候选版开始。一次挑战不通过，才会产生不同训练起点。
# region step2
rounds = 4
runs, log = {}, {}
for seed in SEEDS:
    base = imitate(seed, train_rows)
    first = advance(base, 1)
    for route in ("续练", "回退"):
        champion = base
        runs[seed, route] = [(base, None)]
        for t in range(1, rounds+1):
            if t == 1:
                candidate, loss, records = first
            else:
                parent = candidate if route == "续练" else champion
                candidate, loss, records = advance(parent, t)
            pairs = paired(candidate, champion, DEV)
            passed = lower_bound(pairs) > 0.5
            if passed:
                champion = candidate
            log[seed, route, t] = (records, pairs, passed)
            runs[seed, route].append((candidate, loss))
        runs[seed, route, "champion"] = champion
print("第 1 轮对旧四开局", span(rate(paired(runs[s, "续练"][1][0], runs[s, "续练"][0][0], OPENINGS)) for s in SEEDS))
# endregion step2

# %% 读四条曲线
# 导读：每个时刻都打固定基准。把各路自弈见过的局面从真人试卷统一剔除。
# region step3
test = [(x, a) for x, a, key in holdout if key not in seen]
xs, ys = torch.stack([x for x, _ in test]), torch.tensor([a for _, a in test])


@torch.no_grad()
def evaluate(net, base):
    scores = net(xs)[0].masked_fill(xs.sum(1).flatten(1).bool(), -torch.inf)
    hit = (scores.argmax(1) == ys).float().mean().item()
    return hit, accuracy(net, quiz), rate(paired(net, base, DEV))


curves = {}
for route in ("续练", "回退"):
    curves[route] = []
    paths = {s: [] for s in SEEDS}
    for t in range(rounds+1):
        stats, costs = [], []
        for s in SEEDS:
            path = runs[s, route]
            net, cost = path[t]
            stats.append(evaluate(net, path[0][0]))
            paths[s].append(stats[-1][-1])
            costs.append(cost)
        hit, tactic, score = zip(*stats)
        curves[route].append([mean(hit), mean(costs) if t else None, mean(tactic), mean(score)])
        print(route, t, "命中", span(hit), "损失", span(costs) if t else "未训练")
        print("战术", span(tactic), "对基准", span(score))
    for s, rates in paths.items():
        recovered = next((i for i, r in enumerate(rates) if r >= 0.5 and min(rates[:i+1]) < 0.5), None)
        print(route, s, "首次恢复", recovered)
chart = ("续练与回退 · 同一套开局上的四项指标", curves)
# endregion step3

# %% 重读固定的价值标签
# 导读：按 11 月黑白行动方的实际赛果检查误差。只用来描述这批棋谱。
# region step4
records_by_side = {}
for month, record, _ in GAMES:
    if month == "2026-11":
        b = Board()
        result = Board.from_record(record).result
        for c in record.split():
            key = canonical(b)
            records_by_side.setdefault(key, []).append(b.turn * result)
            b.play(parse_move(c))
fixed = [(x, q) for x, _, key in holdout if key not in seen
         for q in [mean(records_by_side[key])]]
xx, zz = torch.stack([x for x, _ in fixed]), torch.tensor([v for _, v in fixed]).float()
for t in (0, rounds):
    preds = []
    for s in SEEDS:
        net = runs[s, "续练"][t][0]
        with torch.no_grad():
            logits, v = net(xx)
            legal = logits.masked_fill(xx.sum(1).flatten(1).bool(), -torch.inf)
            top = (legal.topk(5).indices == ys[:, None]).any(1).float().mean()
            ce = torch.nn.functional.cross_entropy(legal, ys)
            preds.append((top.item(), ce.item(), (v-zz).square().mean().item()))
        if s == 7:
            for mask in (v < 0, v >= 0):
                if mask.any():
                    print(t, "分箱", int(mask.sum()), "估计与实测 %.3f %.3f" % (v[mask].mean(), zz[mask].mean()))
    print(t, "前五 / 交叉熵 / 价值误差", *map(span, zip(*preds)))
# endregion step4

# %% 最后才打开新开局
# 导读：报告全部晋级轮号，冠军固定后才使用封存题。没有晋级也要保留。
# region step5
for route in curves:
    scores = []
    for s in SEEDS:
        passed = [t for t in range(1, rounds+1) if log[s, route, t][2]]
        base = runs[s, route][0][0]
        champion = runs[s, route, "champion"]
        scores.append(rate(paired(champion, base, FINAL)))
        print(route, s, "晋级", passed)
    print(route, "最终冠军对基准", span(scores))
# endregion step5
