# %% 固定同一局面和初始化
# 导读：先猜新模型会选什么。两个版本都从种子 7 出发，旧版保留初始参数。
from statistics import median
from time import perf_counter
from tinyzero import Board, RulePlayer, format_move, parse_move
from tinyzero.match import PUZZLE, RACE
from tinyzero.network import initialize
from tinyzero.training import train
from tinyzero.search import search, visits, best
from tinyzero.arena import duel

opening, answer = PUZZLE, "F5"
board = Board.from_record(opening)
old = initialize(7)
new, history = train(7)
print("合法动作", len(board.legal_moves()))

# %% 拆开先验和访问次数
# 导读：预算为零时返回原始分布。改变预算后，检查目标点有没有在根节点分到一次机会。
# region diagnose
def decide(model, budget):
    if budget == 0:
        return model.predict(board)[0]
    return visits(search(board, budget, model.predict))

timings = []
for name, model in (("旧", old), ("新", new)):
    for budget in (0, 12, 128):
        policy = decide(model, budget)
        costs = []
        for _ in range(5):
            start = perf_counter()
            decide(model, budget)
            costs.append((perf_counter() - start) * 1000)
        timings.append((name, budget, median(costs)))
        print(name, budget, format_move(best(policy)), answer, "占比 %.5f" % policy[parse_move(answer)])
# endregion diagnose

# %% 首选有多少个并列者
# 导读：只给 12 次预算。对照第一次试走、最终落子和并列第一的点数。
# region ties
for name, model in (("旧", old), ("新", new)):
    trace = []
    tree = search(board, 12, model.predict, trace=trace)
    pi = visits(tree)
    winners = [m for m, p in enumerate(pi) if p == max(pi)]
    assert best(pi) == min(winners)
    print(name, "首试", format_move(trace[0][0][0]), "并列", len(winners),
          "落子", format_move(best(pi)))
# endregion ties

# %% 复盘，不让搜索代替网络
# 导读：让新模型执黑，只看裸网络。再换成规则玩家执黑，看看哪一手出现分歧。
# region defeat
score, record = duel(new, RulePlayer(42).choose, opening, 1)
print("最后两手", record.split()[-2:], "黑方得分", score)
print("规则玩家会选", format_move(RulePlayer(42).choose(board)))
# endregion defeat

# %% 读本机计时
# 导读：计时单位为毫秒，取五次的中位数。修改 repeat_report 后重跑这一格即可显示本机数据。
repeat_report = False
if repeat_report:
    for name, budget, elapsed in timings:
        print(name, budget, "%.3f ms" % elapsed)
else:
    print("已计时", len(timings), "组，打开 repeat_report 查看本机毫秒数")
