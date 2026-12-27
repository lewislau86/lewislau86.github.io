"""按棋形生成可回放的一步题，答案由裁判重新计算。"""

from random import Random
from .board import Board
from .arena import canonical


def transform(m, k):
    r, c = divmod(m, 9)
    if k >= 4:
        c = 8 - c
    for _ in range(k % 4):
        r, c = c, 8 - r
    return 9*r + c


def remap(board, fn):
    new = Board()
    for move in board.moves:
        new.play(fn(move))
    return new


def answers(board):
    wins = board.winning_moves(board.turn)
    danger = board.winning_moves(-board.turn)
    if wins:
        return ("冲突" if danger else "进攻"), wins
    if len(danger) == 1:
        return "防守", danger
    return "未知", []


def puzzles(n, seed, kinds=("进攻", "防守", "冲突"), diagonal=False):
    """每类 n 道。横竖题和斜线题按目标线方向拆开。"""
    rng, result, seen = Random(seed), [], set()
    for kind in kinds:
        count = 0
        for _ in range(5000):
            def line():
                step = 10 if diagonal else 1
                start = rng.randrange(5 if diagonal else 9)*9 + rng.randrange(5)
                gap = rng.randrange(5)
                k = rng.randrange(8)
                return [transform(start + i*step, k) for i in range(5) if i != gap]
            black = line() if kind != "防守" else rng.sample(range(81), 4)
            white = line() if kind != "进攻" else rng.sample(range(81), 4)
            if len(set(black + white)) != 8:
                continue
            board = Board()
            for a, b in zip(black, white):
                board.play(a)
                board.play(b)
            label, targets = answers(board)
            if label != kind or len(targets) != 1 or canonical(board) in seen:
                continue
            result.append((board, targets[0]))
            seen.add(canonical(board))
            count += 1
            if count == n:
                break
        assert count == n
    return result
