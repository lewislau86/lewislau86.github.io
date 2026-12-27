# %% 只搜一棵树
# 导读：取出每次模拟第一步，按前缀累计。首次访问和独占第一会同时出现吗？
# region step1
from collections import Counter
from statistics import mean
from time import perf_counter
from tinyzero import format_move
from tinyzero.network import initialize
from tinyzero.search import best, search, visits
from tinyzero.review import turning_point, H6
from tinyzero.tactics import puzzles
from tinyzero.metrics import SEEDS, span

board, _, seed = turning_point()
trace = []
net = initialize()
tree = search(board, 1024, net.predict, seed=seed, trace=trace)
counts, curve = Counter(), []
for n, (path, _, _) in enumerate(trace, 1):
    counts[path[0]] += 1
    if n in (12, 32, 34, 35, 64, 128, 256, 1024):
        winner = min(k for k in counts if counts[k] == max(counts.values()))
        print(n, "H6", counts[H6], "首选", format_move(winner), "抽中 %.3f" % (counts[H6]/n))
        curve.append((str(n), counts[H6]/n))
assert counts[H6] == tree.children[H6].n
chart = ("同一棵树 · 按票数抽到 H6 的概率", curve)
# endregion step1

# %% 只改探索常数
# 导读：即使搜索了 64 次，也可能一次都没访问 H6。
# region step2
for c in (0.1, 1.4, 4.0):
    root = search(board, 64, net.predict, seed=seed, c=c)
    print("探索", c, "H6 票数", root.children[H6].n)
# endregion step2

# %% 留出新题，分开统计看见和选对
# 导读：每个种子用相同的 12 道合成进攻题。将 show_time 改为 True 查看本机延迟。
# region step3
items = puzzles(12, 710, ("进攻",), diagonal=True)
timings, show_time = {}, False
for budget in (12, 64, 128):
    stats, elapsed = [], []
    for s in SEEDS:
        m = initialize(s)
        found, selected, mass = [], [], []
        for b, target in items:
            start = perf_counter()
            policy = visits(search(b, budget, m.predict))
            elapsed.append((perf_counter() - start)*1000)
            found.append(policy[target] > 0)
            selected.append(best(policy) == target)
            mass.append(policy[target])
        stats.append([mean(found), mean(selected), mean(mass)])
    timings[budget] = mean(elapsed)
    print(budget, "发现 / 首选 / 概率", *map(span, zip(*stats)))
    if show_time:
        print("平均毫秒", timings[budget])
# endregion step3
