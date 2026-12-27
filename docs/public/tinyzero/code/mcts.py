# %% 沿一条路径回传
# 导读：白棋在 F5 结束比赛，叶子轮到黑方。先写出三个节点各自的分数。
from tinyzero import Board, parse_move, format_move
from tinyzero.match import PUZZLE
from tinyzero.search import Node, backup, search, best, visits

# region signs
leaf = Board.from_record(PUZZLE + " D4 F5")
path = [Node(), Node(), Node()]
backup(path, leaf.turn * leaf.result)
print("根到叶", [(n.n, n.q) for n in path])
# endregion signs

# %% 让裁判与回传各算一次
# 导读：在最后一条边给白棋奖励，或从终局黑方的分数回传。两种算法应当一致。
# region bellman
s8 = Board.from_record(PUZZLE)
s9 = Board.from_record(PUZZLE + " D4")
v9 = s9.turn * leaf.result
q8 = 0 - v9
assert q8 == s8.turn * leaf.result == path[0].q
assert v9 == path[1].q
print("白走 F5", v9, "黑走 D4 后白走 F5", q8)
# endregion bellman

# %% 让前几次模拟留下脚印
# 导读：每行记录树内的走法。扩展之后，随机续弈走过的落点不会全部加入树中。
# region path
board = Board.from_record(PUZZLE)
trace = []
root = search(board, 74, trace=trace)
for i in (0, 1, 72, 73):
    moves, value, total = trace[i]
    print(i + 1, " ".join(map(format_move, moves)), "叶值", value, "根累计", total)
assert sum(child.n for child in root.children.values()) == root.n
# endregion path

# %% 给搜索更多时间
# 导读：比较 F5 收到的访问次数。对照总预算，试着解释访问次数最多的点为何未必安全。
# region counts
for budget in (73, 256, 1024):
    root = search(board, budget)
    choice = best(visits(root))
    print(budget, "F5", root.children[41].n, "选择", format_move(choice),
          "访问", root.children[choice].n)
assert board.record() == PUZZLE
# endregion counts
