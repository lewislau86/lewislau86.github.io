"""两种无需训练的基线。玩家只选择动作，落子由调用方负责。"""

from random import Random

from .board import Board


class RandomPlayer:
    def __init__(self, seed: int | None = None):
        self._rng = Random(seed)

    def choose(self, board: Board) -> int:
        moves = board.legal_moves()
        if not moves:
            raise ValueError("对局已经结束")
        return self._rng.choice(moves)


# region rule
class RulePlayer(RandomPlayer):
    def choose(self, board: Board) -> int:
        # 先赢，再挡。多处可选时用本玩家的随机数生成器打破平局。
        for side in (board.turn, -board.turn):
            wins = board.winning_moves(side)
            if wins:
                return self._rng.choice(wins)
        return super().choose(board)
# endregion rule
