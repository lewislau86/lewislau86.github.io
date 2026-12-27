# %% 先不搜索
# 导读：固定初始权重，抄下 F5 的概率。它会分到多少次搜索？
from tinyzero import Board, format_move
from tinyzero.match import PUZZLE, RACE
from tinyzero.network import initialize
from tinyzero.search import search, visits, best

model = initialize()
board = Board.from_record(PUZZLE)
prior, value = model.predict(board)
print("网络首选", format_move(best(prior)), "价值 %.4f" % value)

# %% 对照分配前后
# 导读：把探索系数从 1.4 改成 4，观察访问次数是否更接近先验。
# region guided
c = 1.4
root = search(board, 128, model.predict, c=c)
pi = visits(root)
for m in sorted({41, best(prior), best(pi)}):
    child = root.children[m]
    print("%s 先验 %.4f 访问 %d 根视角均分 %.4f" %
          (format_move(m), prior[m], child.n, -child.q))
print("搜索首选", format_move(best(pi)))
# endregion guided

# %% 还原下一次选择
# 导读：先按根视角给所有分支打分，再与搜索函数的下一次实际选择核对。
from math import sqrt
from tinyzero.search import select

# region next_move
def parts(child):
    bonus = c * child.prior * sqrt(root.n + 1) / (1 + child.n)
    return -child.q, bonus

move = max(root.children, key=lambda m: sum(parts(root.children[m])))
assert move == select(root, True, c)
for m in dict.fromkeys([41, move]):
    q, u = parts(root.children[m])
    print(format_move(m), "均值 %.4f 探索 %.4f 总分 %.4f" % (q, u, q + u))
print("下一次试", format_move(move))
# endregion next_move

# %% 终局必须按规则返回
# 导读：用一个只在根上指向 E1 的测试函数，保证唯一一次搜索走到终局。
# region terminal
calls = []
def probe(state):
    calls.append(state.record())
    return [float(m == 4) for m in range(81)], -0.8

tree = search(Board.from_record(RACE), 1, probe)
print("调用次数", len(calls), "根均分", tree.q)
assert len(calls) == 1 and tree.q == 1
# endregion terminal
