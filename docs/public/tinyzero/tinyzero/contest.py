"""换色对局、对手采样与更新。训练和评测使用独立的开局。"""

from random import Random
from statistics import mean
from .board import Board
from .arena import duel, canonical
from .network import encode
from .search import best, search, visits
from .practice import fit, schedule

DEV = ("E5 E4 D6 G4", "C3 C4 E4 C5", "G3 C4 F6 H4", "B6 C8 D5 D7",
       "H2 G3 D2 C5", "E2 C6 D4 B2", "C2 B7 C3 G7", "D3 H6 C4 A6")
FINAL = ("B2 F5 D6 G4", "E6 C6 E4 D4", "F3 H3 E4 C6", "F7 D3 D4 B3")


def paired(model, opponent, openings):
    results = []
    for record in openings:
        scores = [duel(model, lambda b: best(opponent.predict(b)[0]), record, side)[0]
                  for side in (1, -1)]
        results.append([(1+s)/2 for s in scores])
    return results


def lower_bound(pairs):
    rng = Random(77)
    points = [mean(pair) for pair in pairs]
    draws = [mean(rng.choices(points, k=len(points))) for _ in range(1000)]
    return sorted(draws)[24]


def rate(pairs):
    return mean(map(mean, pairs))


def check_openings(records):
    keys = {canonical(Board.from_record(s)) for s in DEV + FINAL}
    assert len(keys) == len(DEV + FINAL)
    for record in records:
        head = " ".join(record.split()[:4])
        assert canonical(Board.from_record(head)) not in keys


def spar(model, rival, side, seed, budget=6):
    """rival 为另一个网络或规则玩家。None 表示共享权重。"""
    b, rng, pending = Board(), Random(seed), []
    while b.result is None:
        actor = model if b.turn == side or rival is None else rival
        if hasattr(actor, "predict"):
            pi = visits(search(b, budget, actor.predict, seed=rng.randrange(2**31)))
            pending.append((b.turn, encode(b), pi))
            a = rng.choices(range(81), weights=pi)[0]
        else:
            a = actor.choose(b)
        b.play(a)
    check_openings([b.record()])
    return b, [(color, (x, pi, color*b.result)) for color, x, pi in pending]
