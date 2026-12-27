# %% 从棋谱恢复盘面
# 导读：先猜第九手由谁下。试着改动最后一个坐标，检查前八手是否仍合法。
from tinyzero import Board, BLACK, WHITE, parse_move, format_move
from tinyzero.match import PUZZLE

# region restore
board = Board.from_record(PUZZLE)
print("轮到", "黑" if board.turn == BLACK else "白")
print("空位", len(board.legal_moves()))
board.play(parse_move("D4"))
print("换手后", "黑" if board.turn == BLACK else "白")
# endregion restore

# %% 让白棋赢，再撤回
# 导读：同一份棋谱先走到终局，再撤回两手。终局的空位还能下吗？
# region rewind
board.play(parse_move("F5"))
print("结果", board.result, "可走", len(board.legal_moves()))
print("连线", " ".join(map(format_move, board.winning_line)))
for _ in range(2):
    print("撤回", format_move(board.undo()))
assert board.record() == PUZZLE and board.result is None
try:
    board.play(parse_move("E5"))
except ValueError as error:
    print(error)
assert board.record() == PUZZLE
# endregion rewind

# %% 从左右两边数
# 导读：最后一手填在中间。把 D9 换成 G9，看看缺口还在时有没有连五。
# region cases
records = {
    "横": "A1 A2 B1 B2 C1 C2 D1 D2 E1",
    "竖": "A1 I5 C1 I6 E1 I7 G1 I8 B1 I9",
    "主斜线": "A1 A2 B2 B3 C3 C4 D4 D5 E5",
    "副斜线": "I1 A2 H2 B3 G3 C4 F4 D5 E5",
    "长连": "A9 A1 B9 B1 C9 C1 E9 E1 F9 F1 D9",
}
for label, record in records.items():
    case = Board.from_record(record)
    print(label, case.result, len(case.winning_line))
# endregion cases
