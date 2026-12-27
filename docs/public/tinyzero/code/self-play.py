# %% 从空棋盘走到终局
# 导读：固定初始权重和对局随机数。把每手预算改成 1 看看目标分布怎样变化。
from random import Random
from tinyzero import Board, format_move
from tinyzero.network import initialize, encode
from tinyzero.training import self_play

# region sample
budget = 12
game, samples = self_play(initialize(), Random(2026), budget=budget)
print("终局", game.result, "样本", len(samples))
print("棋谱", game.record())
# endregion sample

# %% 给最后两手补上答案
# 导读：数一数非零项。有些走法会被反复访问，另一些一次也没有。
# region inspect
for i in (-2, -1):
    x, pi, z = samples[i]
    print("已下", int(x.sum()), "备选", sum(v > 0 for v in pi),
          "实下", format_move(game.moves[i]), "标签", z)
print("首手访问", [(format_move(m), round(p * budget)) for m, p in enumerate(samples[0][1]) if p])
# endregion inspect

# %% 同一棵树，换一种抽法
# 导读：只读最后一手的访问数，不重新下棋。比较温度改变前后，最常访问的那个点占了多少。
# region temperature
counts = [round(p * budget) for p in samples[-1][1]]
assert sum(counts) == budget
for tau in (1.0, 0.5):
    weights = [n ** (1 / tau) for n in counts]
    probs = [w / sum(weights) for w in weights]
    if tau == 1:
        assert probs == samples[-1][1]
    print("温度", tau, "最高票数", max(counts), "最高概率 %.4f" % max(probs))
# endregion temperature

# %% 按棋谱逐个检查
# 导读：把 z 的断言故意换成黑方固定视角。第几个样本最先报错？
# region replay
check = Board()
assert len(game.moves) == len(samples)
for m, (x, pi, z) in zip(game.moves, samples):
    assert encode(check).equal(x)
    assert abs(sum(pi) - 1) < 1e-6 and pi[m] > 0
    assert all(pi[k] == 0 for k in check.moves)
    assert z == check.turn * game.result
    check.play(m)
print("复核通过", len(check.moves))
# endregion replay
