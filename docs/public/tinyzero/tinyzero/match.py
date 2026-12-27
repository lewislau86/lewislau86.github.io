"""终端和网页共用的练习、对手和回合逻辑。"""

from .board import BLACK, Board, format_move
from .players import RandomPlayer, RulePlayer

PUZZLE = "C3 B5 E3 C5 G7 D5 A5 E5"
RACE = "A1 A2 B1 B2 C1 C2 D1 D2"
PLAYERS = {"random": RandomPlayer, "rule": RulePlayer}


def reply(board: Board, player: RandomPlayer) -> int | None:
    if board.result is not None:
        return None
    move = player.choose(board)
    board.play(move)
    return move


def browser_turn(record: str, opponent: str, params=None) -> dict:
    """网页提交含黑方最后一手的棋谱。按同一规则检查终局并代白方落子。"""
    board = Board.from_record(record)
    if board.turn == BLACK:
        raise ValueError("棋谱应以黑方落子结束")
    if params is not None and board.result is None:
        from .portable import portable_predict
        policy, _ = portable_predict(params, board)
        move = max(board.legal_moves(), key=policy.__getitem__)
        board.play(move)
    else:
        move = None if board.result is not None else reply(board, PLAYERS[opponent]())
    return {
        "reply": format_move(move) if move is not None else None,
        "result": board.result,
        "line": [format_move(m) for m in board.winning_line],
    }
