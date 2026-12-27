"""终端棋盘。试试 python -m tinyzero --puzzle。"""

import argparse
from pathlib import Path

from . import BLACK, WHITE, Board, format_move, parse_move
from .match import PLAYERS, PUZZLE, RACE, reply

RESULTS = {BLACK: "黑胜", WHITE: "白胜", 0: "和棋"}


def replay(board: Board) -> None:
    copy = Board()
    print(copy)
    for i, move in enumerate(board.moves, 1):
        side = "黑" if copy.turn == BLACK else "白"
        copy.play(move)
        print(f"第 {i} 手　{side} {format_move(move)}")
        print(copy)


def play(board: Board, opponent: str, seed: int | None) -> None:
    human = board.turn
    player = PLAYERS[opponent](seed)
    print("TinyZero · 9×9 五子棋   X 黑棋   O 白棋   . 空位")
    print("输入坐标后按回车，例如 D4。横、竖或斜线连成五子获胜。")
    print(f"你执{'黑 X' if human == BLACK else '白 O'}，对手为 {opponent}。输入坐标落子。")
    print("undo 悔棋 | replay 回放 | save 路径 | random 或 rule 切换对手 | quit 退出")
    print(board)
    while True:
        if board.result is not None:
            print(RESULTS[board.result])
        try:
            command = input("对局结束 > " if board.result is not None else "请落子 > ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        try:
            if command == "quit":
                return
            if command.startswith("save "):
                path = Path(command[5:].strip())
                with path.open("x", encoding="utf-8") as file:
                    file.write(board.record() + "\n")
                print(f"棋谱已保存到 {path}")
            elif command == "replay":
                replay(board)
            elif command == "undo":
                board.undo()
                if board.moves and board.turn != human:
                    board.undo()
                if board.turn != human:
                    human = board.turn
                    print("已回到空棋盘，你执黑 X。")
                print(board)
            elif command in PLAYERS:
                player = PLAYERS[command](seed)
                print(f"已切换对手为 {command}")
            else:
                board.play(parse_move(command))
                move = reply(board, player)
                if move is not None:
                    print(f"对手落在 {format_move(move)}")
                print(board)
        except (ValueError, OSError) as error:
            print(error)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    start = parser.add_mutually_exclusive_group()
    start.add_argument("--puzzle", action="store_true", help="从书中的第八手开始")
    start.add_argument("--race", action="store_true", help="双方都有机会连五的第二题")
    start.add_argument("--load", type=Path, help="载入棋谱，接手下一方")
    parser.add_argument("--opponent", choices=PLAYERS, default="rule")
    parser.add_argument("--seed", type=int, help="固定玩家的随机种子")
    parser.add_argument("--replay", action="store_true", help="逐手打印后退出")
    args = parser.parse_args()
    try:
        record = PUZZLE if args.puzzle else RACE if args.race else ""
        if args.load:
            record = args.load.read_text(encoding="utf-8")
        board = Board.from_record(record)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.replay:
        replay(board)
        print(RESULTS.get(board.result, "对局未结束"))
    else:
        play(board, args.opponent, args.seed)


if __name__ == "__main__":
    main()
