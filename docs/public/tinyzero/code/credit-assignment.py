# %% 找到两个同样拿负分的动作
# 导读：取黑方首手和倒数第二手。两次落子时棋盘还剩多少空位？
# region step1
from collections import Counter
from tinyzero import format_move
from tinyzero.review import turning_point, B7, F5, H6

board, rows, seed = turning_point()
for i in (0, 40):
    x, pi, z = rows[i]
    move = board.moves[0] if i == 0 else B7
    print(i + 1, format_move(move), "空位", 81 - int(x.sum()), "标签", z)
print("黑方胜点", *map(format_move, board.winning_moves(1)))
print("白方胜点", *map(format_move, board.winning_moves(-1)))
# endregion step1

# %% 从同一个局面试遍所有走法
# 导读：每次只改第 41 手，撤回后核对整盘记录。
# region step2
def classify(position):
    original, side = position.record(), position.turn
    branches = {}
    for action in position.legal_moves():
        position.play(action)
        replies = position.winning_moves(-side)
        if position.result == side:
            verdict = "立即胜"
        elif replies:
            verdict = "对方可胜"
        else:
            verdict = "待续弈"
        branches[action] = (verdict, replies)
        assert position.undo() == action and position.record() == original
    return branches


branches = classify(board)
for action in (B7, F5, H6):
    verdict, replies = branches[action]
    print(format_move(action), verdict, *map(format_move, replies))
# endregion step2

# %% 哪几手能精确判分
# 导读：把最佳行动与 B7 的回报相减。保留未解的 F5。
# region step3
counts = Counter(label for label, _ in branches.values())
known = {"立即胜": 1, "对方可胜": -1}
values = {a: known.get(label) for a, (label, _) in branches.items()}
assert values[F5] is None and values[H6] == 1
print("分类", dict(counts))
print("B7 遗憾", values[H6] - values[B7])
chart = ("第 41 手 · 裁判能证明什么", list(counts.items()))
# endregion step3
