"""从第 8 章的真实采样轨迹找回转折点。"""

from random import Random
from .board import Board, parse_move
from .training import self_play
from .network import initialize

B7, F5, H6 = map(parse_move, ("B7", "F5", "H6"))


def turning_point():
    game, rows = self_play(initialize(7), Random(2026), budget=12)
    board = Board.from_record(" ".join(game.record().split()[:40]))
    assert game.moves[40:] == (B7, F5) and game.result == -1
    # 重放抽样时消耗的随机数，取第 41 手搜索使用的种子。
    rng = Random(2026)
    for i, (_, pi, _) in enumerate(rows[:41]):
        seed = rng.randrange(2**31)
        assert rng.choices(range(81), weights=pi)[0] == game.moves[i]
    return board, rows, seed
