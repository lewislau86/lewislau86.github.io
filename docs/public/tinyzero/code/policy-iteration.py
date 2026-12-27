# %% 固定一份旧棋谱
# 导读：保留策略输入、实际动作、终局和搜索种子。各代按本代棋谱长度生成索引。
# region step1
import math
from copy import deepcopy
from random import Random
from statistics import mean
from tinyzero import Board, format_move
from tinyzero.review import turning_point, H6
from tinyzero.training import self_play
from tinyzero.network import initialize
from tinyzero.search import search, visits
from tinyzero.practice import fit, schedule

old, rows, seed = turning_point()
versions = [initialize()]
archive = []
print("旧棋谱", len(rows), "手，原标签", rows[40][2])
# endregion step1

# %% 两轮近似策略迭代
# 导读：每代从空盘起步，用同一条随机数流，观察实际走到的局面。
# region step2
for generation in range(3):
    teacher = versions[-1]
    game, data = self_play(teacher, Random(2026))
    entropy = mean(-sum(q*math.log(q) for q in pi if q) for _, pi, _ in data)
    coverage = len({i for _, pi, _ in data for i, q in enumerate(pi) if q})
    archive.append(dict(version=generation, record=game.record(), samples=data))
    print(generation, "长度", len(data), "覆盖点", coverage, "平均熵 %.3f" % entropy)
    if generation < 2:
        student = deepcopy(teacher)
        fit(student, data, schedule(len(data), steps=16))
        versions.append(student)
# endregion step2

# %% 只重搜旧盘面
# 导读：旧棋谱的原始标签不动。比较新旧搜索分布的总变差距离。
# region step3
original = rows[40][1]
targets = []
for g, net in enumerate(versions):
    new = visits(search(old, 12, net.predict, seed=seed))
    distance = sum(abs(a-b) for a, b in zip(original, new))/2
    targets.append(dict(version=g, pi=new, original_result=rows[40][2], tv=distance))
    print(g, "H6 票数", round(12*new[H6]), "距离 %.3f" % distance)
assert targets[0]["pi"] == original
chart = ("固定 40 手前缀 · 相对原搜索的总变差距离", [(str(t["version"]), t["tv"]) for t in targets])
# endregion step3
