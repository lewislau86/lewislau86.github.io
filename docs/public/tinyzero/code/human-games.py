# %% 先回放第 001 盘
# 导读：把最后一手拿掉，自己找出胜点。teacher 每一项都从真人走到的盘面重新算起。
import json
import re
from copy import deepcopy
from pathlib import Path
from random import Random
from statistics import mean
import torch
from torch.nn.functional import cross_entropy
from tinyzero import Board, format_move, parse_move
from tinyzero.arena import arena, canonical, check_split
from tinyzero.human_data import FIRST_SGF, GAMES
from tinyzero.network import encode, initialize, losses
from tinyzero.training import self_play, batch_plan

# region sgf
def central_record(line):
    nodes = line.removesuffix(")").split(";")[2:]
    board = Board()
    for i, node in enumerate(nodes):
        color, col, row = re.fullmatch(r"([BW])\[([a-o])([a-o])\]", node).groups()
        assert color == "BW"[i % 2]
        x, y = ord(col) - ord("d"), ord(row) - ord("d")
        if not (0 <= x < 9 and 0 <= y < 9):
            return None
        board.play(9 * y + x)
    return board.record()


assert central_record(FIRST_SGF) == GAMES[0][1]
# endregion sgf

# region record
month, record, teacher = GAMES[0]
example = Board.from_record(record)
last = example.undo()
print(month, "前四手", *record.split()[:4])
print("第 2 手", "真人", record.split()[1], "引擎", teacher.split()[1])
print("落子前", len(example.moves), "子，胜点", *map(format_move, example.winning_moves(example.turn)))
example.play(last)
print("实战", format_move(last), "黑方结果", example.result)
# endregion record

# %% 先分整盘，再拆成训练样本
# 导读：试着核对第 2 手的两层张量。白棋看到的 E5 应当落在对方那一层。
# region samples
def samples(games):
    for month, record, teacher in games:
        board = Board()
        suggestions = [parse_move(c) for c in teacher.split()]
        for i, coord in enumerate(record.split()):
            human = parse_move(coord)
            engine = suggestions[i] if suggestions else None
            assert engine is None or engine in board.legal_moves()
            yield encode(board), human, engine, canonical(board)
            board.play(human)
        assert board.result in (-1, 1)


train_games = [g for g in GAMES if g[0] < "2026-11"]
test_games = [g for g in GAMES if g[0] == "2026-11"]
train_rows, test_rows = list(samples(train_games)), list(samples(test_games))
check_split([([g[1] for g in train_games],)])
x_train = torch.stack([r[0] for r in train_rows])
human_y = torch.tensor([r[1] for r in train_rows])
engine_y = torch.tensor([r[2] for r in train_rows])
assert x_train[1, 1, 4, 4] == 1 and x_train[1].sum() == 1
print("训练", len(train_games), "盘", len(train_rows), "手")
print("留出", len(test_games), "盘", len(test_rows), "手")
print("两位老师选点相同", int((human_y == engine_y).sum()), "手")
# endregion samples

# %% 用同一批局面，换三种监督目标
# 导读：alpha 是引擎的权重。查看模仿阶段结束后策略头和价值头各自的参数变化。
# region clone
generator = torch.Generator().manual_seed(314)
batches = torch.randint(len(train_rows), (200, 64), generator=generator)


def clone(model, alpha):
    opt = torch.optim.Adam(model.parameters(), lr=0.003)
    for idx in batches:
        x = x_train[idx]
        logits, _ = model(x)
        occupied = x.sum(dim=1).flatten(1).bool()
        scores = logits.masked_fill(occupied, -torch.inf)
        human_loss = cross_entropy(scores, human_y[idx])
        engine_loss = cross_entropy(scores, engine_y[idx])
        loss = (1 - alpha) * human_loss + alpha * engine_loss
        opt.zero_grad()
        loss.backward()
        opt.step()
# endregion clone

# %% 换成自己的棋谱继续学习
# 导读：在同一个模型上更新。每盘每手都留下搜索分布和胜负，记录实际经历过的局面。
# region continue
plan = batch_plan(1, 16)[0]


def continue_training(model):
    rng, pool, records = Random(2026), [], []
    for _ in range(3):
        board, batch = self_play(model, rng, budget=12)
        records.append(board.record())
        pool.extend(batch)
    check_split([(records,)])
    opt = torch.optim.Adam(model.parameters(), lr=0.003)
    for fractions in plan:
        batch = [pool[int(f * len(pool))] for f in fractions.tolist()]
        x, pi, z = zip(*batch)
        p, v = losses(model, torch.stack(x), torch.tensor(pi), torch.tensor(z).float())
        opt.zero_grad()
        (p + v).backward()
        opt.step()
    return records
# endregion continue

# %% 跟踪四条训练路线
# 导读：先保存模仿后的副本。观察同一套初始参数经过两段训练后，哪一层发生变化。
# region experiment
routes = {"随机": None, "真人": 0.0, "引擎": 1.0, "混合": 0.5}
seeds = (7, 17, 27)
snapshots, trajectories = {}, {}
for seed in seeds:
    initial = initialize(seed)
    for name, alpha in routes.items():
        model = deepcopy(initial)
        if alpha is not None:
            clone(model, alpha)
        before = deepcopy(model)
        trajectories[seed, name] = continue_training(model)
        snapshots[seed, name] = (before, model)
# endregion experiment

# region changed
original = initialize(7)
before, after = snapshots[7, "真人"]
for name in ("shared", "policy", "value"):
    w0, w1, w2 = [getattr(m, name).weight for m in (original, before, after)]
    print(name, "模仿后权重变化", not torch.equal(w0, w1), "自弈后权重变化", not torch.equal(w1, w2))
# endregion changed

# %% 数一数自己走到了哪些新局面
# 导读：对称等价的棋盘也算见过。所有分支共用剩下的那批真人测试题。
# region shift
demos = {r[3] for r in train_rows}
seen = demos.copy()
for key, records in trajectories.items():
    keys = [r[3] for r in samples([("", record, "") for record in records])]
    if key == (7, "真人"):
        print("自弈", len(keys), "手，示范中未见", sum(k not in demos for k in keys), "手")
    seen.update(keys)
held = [r for r in test_rows if r[3] not in seen]
x_test = torch.stack([r[0] for r in held])
y_test = torch.tensor([r[1] for r in held])
print("共同测试", len(held), "手")
# endregion shift

# %% 分开测预测和下棋
# 导读：对同一种子下冻结的初始模型，按第 11 章的四个开局交换颜色。再挑战冻结的真人模仿版。
# region measure
@torch.no_grad()
def measure(model, seed):
    logits, _ = model(x_test)
    occupied = x_test.sum(dim=1).flatten(1).bool()
    guesses = logits.masked_fill(occupied, -torch.inf).argmax(dim=1)
    hit = int((guesses == y_test).sum()) / len(y_test)
    rates = []
    for rival in (initialize(seed), snapshots[seed, "真人"][0]):
        w, d, l = arena(model, rival, "old")
        rates.append((w + d / 2) / (w + d + l))
    return hit, *rates


def summary(values):
    return f"{mean(values):.2%} [{min(values):.2%}, {max(values):.2%}]"


for name in routes:
    for stage, title in enumerate(("自弈前", "自弈后")):
        scores = [measure(snapshots[s, name][stage], s) for s in seeds]
        hits, rates, stronger = zip(*scores)
        print(name, title, "猜中", summary(hits), "对初始", summary(rates))
        print(name, title, "对真人模仿版", summary(stronger))
# endregion measure

# %% 把真人示范后又自弈的棋手带到网页
# 导读：改成 snapshots[7, "引擎"][0]，会导出哪个阶段？再次运行会覆盖同名模型文件。
# region save
selected = snapshots[7, "真人"][1]
weights = {k: v.tolist() for k, v in selected.state_dict().items()}
target = Path("tinyzero-human.json")
target.write_text(json.dumps({"format": "tinyzero-1", "weights": weights}, allow_nan=False), encoding="utf8")
print("已保存", target.name)
# endregion save
