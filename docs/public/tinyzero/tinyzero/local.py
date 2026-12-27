"""浏览器和 Python 共用的单局训练器，只依赖标准库。"""

from copy import deepcopy
from random import Random
import math
from .board import Board, format_move
from .portable import portable_predict
from .search import search, visits, best

# region state
def learner(weights):
    return {"weights": deepcopy(weights), "momentum": {}, "pool": []}


def new_session(weights):
    return {"version": 1, "round": 0, "main": learner(weights), "rival": learner(weights),
            "champion": learner(weights), "title": 0, "used": [], "last": None}
# endregion state


# region gradients
def gradients(weights, sample):
    record, pi, z = sample
    board = Board.from_record(record)
    p, value = portable_predict(weights, board)
    active = [m + 81 * (i % 2 != len(board.moves) % 2) for i, m in enumerate(board.moves)]
    h = [max(0., b + sum(row[j] for j in active))
         for row, b in zip(weights["shared.weight"], weights["shared.bias"])]
    dp = [a - b for a, b in zip(p, pi)]
    dv = 0. if z is None else 2*(value-z)*(1-value**2)
    dh = [(sum(d*row[j] for d, row in zip(dp, weights["policy.weight"]))
           + dv*weights["value.weight"][0][j]) if u > 0 else 0. for j, u in enumerate(h)]
    shared = [[0.]*162 for _ in h]
    for j in active:
        for i, d in enumerate(dh):
            shared[i][j] = d
    return {"policy.bias": dp, "policy.weight": [[d*u for u in h] for d in dp],
            "value.bias": [dv], "value.weight": [[dv*u for u in h]],
            "shared.bias": dh, "shared.weight": shared}
# endregion gradients


# region update
def update(agent, samples, lr=0.04):
    weights, momentum = agent["weights"], agent["momentum"]
    batch = [gradients(weights, row) for row in samples]
    for key, values in weights.items():
        rows = values if key.endswith(".weight") else [values]
        velocity = momentum.setdefault(key, [[0.]*len(row) for row in rows])
        for i, row in enumerate(rows):
            gs = [g[key][i] if key.endswith(".weight") else g[key] for g in batch]
            for j, col in enumerate(zip(*gs)):
                v = 0.8*velocity[i][j] + sum(col)/len(col)
                velocity[i][j] = v
                row[j] -= lr*v
# endregion update


def train_pool(agent, samples, rng):
    agent["pool"] = (agent["pool"] + samples)[-96:]
    for _ in range(3):
        update(agent, rng.choices(agent["pool"], k=4))


# region collect
def train_game(state, mode="self", record=""):
    rng = Random(3100 + state["round"])
    main, rival = state["main"], state["rival"]
    data = [[], []]
    if mode == "human":
        game = Board.from_record(record)
        if game.result is None or game.record() in state["used"]:
            raise ValueError("请使用一盘尚未学习的完整棋谱")
        b = Board()
        for m in game.moves:
            if b.turn == 1:
                data[0].append((b.record(), [float(i == m) for i in range(81)], None))
            b.play(m)
        state["used"].append(b.record())
        info = {"source": "human", "action": format_move(game.moves[-1])}
    else:
        if mode not in ("self", "dual"):
            raise ValueError("未知训练方式")
        game = Board()
        while game.result is None:
            who = (len(game.moves) + state["round"]) % 2 if mode == "dual" else 0
            net = (main, rival)[who]["weights"]
            root = search(game, 4, lambda b: portable_predict(net, b), seed=rng.randrange(2**31))
            pi = visits(root)
            action = rng.choices(range(81), weights=pi)[0]
            info = {"source": mode, "action": format_move(action),
                    "prior": root.children[action].prior, "votes": root.children[action].n}
            data[who].append((game.record(), pi, game.turn))
            game.play(action)
        data = [[(s, p, side*game.result) for s, p, side in rows] for rows in data]
    for agent, samples in zip((main, rival), data):
        if samples:
            train_pool(agent, samples, rng)
    state["round"] += 1
    state["last"] = dict(info, record=game.record(), result=game.result)
# endregion collect


# region challenge
QUALIFY = ("E6 C3 F6 F4", "C6 F6 G5 D7", "F5 B2 G7 F6", "F3 D5 F6 H4")
AUDIT = ("B4 C6 D3 F6", "D5 E6 B6 G4", "G5 E4 D6 A9", "F4 G3 E7 C6")


def challenge(candidate, champion, openings=QUALIFY):
    games = []
    for start in openings:
        for side in (1, -1):
            b = Board.from_record(start)
            while b.result is None:
                agent = candidate if b.turn == side else champion
                b.play(best(portable_predict(agent["weights"], b)[0]))
            games.append(dict(record=b.record(), side=side, result=side*b.result))
    points = sum((1+g["result"])/2 for g in games)
    return {"points": points, "games": games, "passed": points > len(games)/2}


def select_version(state):
    result = challenge(state["main"], state["champion"])
    if result["passed"]:
        state["champion"] = deepcopy(state["main"])
        state["title"] = state["round"]
    state["evaluation"] = dict(result, round=state["round"])
    return result


def restore_champion(state):
    state["main"] = deepcopy(state["champion"])
# endregion challenge
