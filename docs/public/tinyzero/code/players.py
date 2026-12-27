# %% 替随机玩家记一笔
# 导读：同一颗种子和同一局面使选择可以复现。把 42 换成别的数试试。
from tinyzero import Board, RandomPlayer, RulePlayer, format_move
from tinyzero.match import PUZZLE, RACE

# region random
board = Board.from_record(PUZZLE)
move = RandomPlayer(42).choose(board)
print("随机选择", format_move(move))
print("挡住的概率", f"{1 / len(board.legal_moves()):.2%}")
assert board.record() == PUZZLE
# endregion random

# %% 谁能下一手获胜
# 导读：先分别检查两方的胜点。第二题的两个答案为什么不能互换？
# region compare
for record in (PUZZLE, RACE):
    board = Board.from_record(record)
    for label, side in (("我方", board.turn), ("对手", -board.turn)):
        print(label, list(map(format_move, board.winning_moves(side))))
    move = RulePlayer(42).choose(board)
    assert board.record() == record
    board.play(move)
    print("规则选择", format_move(move), "终局结果", board.result)
# endregion compare

# %% 故意调换优先级
# 导读：把先挡后赢改成先赢后挡。留意盘上还有多少空位，判断比赛是否结束。
# region wrong
board = Board.from_record(RACE)
for side in (-board.turn, board.turn):
    wins = board.winning_moves(side)
    if wins:
        board.play(wins[0])
        break
print("改动后", format_move(board.moves[-1]), "终局结果", board.result)
# endregion wrong
