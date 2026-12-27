"""从同一份棋谱出发，比较随机落子与先赢后挡规则。"""

from tinyzero import Board, RandomPlayer, RulePlayer, format_move
from tinyzero.match import PUZZLE, RACE


def compare(record: str):
    initial = Board.from_record(record)
    print(initial)
    print(f"轮到黑棋，合法落点共 {len(initial.legal_moves())} 个。")
    for name, player in (("随机", RandomPlayer(42)), ("规则", RulePlayer(42))):
        board = Board.from_record(record)
        move = player.choose(board)
        board.play(move)
        print(f"{name}玩家选择 {format_move(move)}。", end="")
        if board.result is not None:
            print("黑棋已经获胜。")
            continue
        replies = board.winning_moves(board.turn)
        if replies:
            print("白棋下一手可在 " + "、".join(map(format_move, replies)) + " 获胜。")
        else:
            print("白棋下一手没有直接获胜的落点。")


if __name__ == "__main__":
    print("第一题　怎样避免下一手就输？")
    compare(PUZZLE)
    print("\n第二题　有机会直接赢时，还要防守吗？")
    compare(RACE)
