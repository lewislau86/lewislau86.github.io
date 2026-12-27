# %% 旋转棋盘也要旋转标签
# 导读：每个动作都能从新编号找回来。再核对变换后的合法胜点。
# region step1
from statistics import mean
from tinyzero import format_move
from tinyzero.metrics import SEEDS, span
from tinyzero.tactics import puzzles, answers, transform, remap
from tinyzero.network import initialize
from tinyzero.practice import pack, fit, accuracy, schedule

attack = puzzles(16, 415, ("进攻",))
defense = puzzles(16, 417, ("防守",))
unseen = puzzles(16, 419, ("进攻",), diagonal=True)
variants = []
for k in range(8):
    inv = {transform(i, k): i for i in range(81)}
    assert len(inv) == 81
    for b, a in attack:
        other = remap(b, lambda m: transform(m, k))
        target = transform(a, k)
        assert answers(other)[1] == [target] and inv[target] == a
        assert remap(other, inv.get).record() == b.record()
        variants.append((other, target))
print("八种方向", [format_move(a) for _, a in variants[::16]])
# endregion step1

# %% 第一次学习
# 导读：攻防两阶段的更新次数固定。回放组在第二阶段用四个旧题替换四个新题。
# region step2
from copy import deepcopy
first = schedule(16, 80)
second = schedule(16, 64, seed=100)
old = pack(attack)
fresh = pack(defense)
review = [[i+16 if j < 4 else i for j, i in enumerate(batch)] for batch in second]
augmented = pack(variants)
aug_plan = [[i + (step % 8)*16 for i in row] for step, row in enumerate(first)]
print("每次更新", len(second[0]), "题，回放", sum(i >= 16 for i in review[0]))
# endregion step2

# %% 攻转守，再回头考试
# 导读：对照增强和回放各自改变的列，旧能力用同一组进攻原题复测。
# region step3
results = {}
for name, phase1, phase2 in (("顺序", first, second), ("回放", first, review),
                              ("增强", aug_plan, second), ("两者", aug_plan, review)):
    runs = []
    for seed in SEEDS:
        net = initialize(seed)
        fit(net, augmented, phase1)
        before = accuracy(net, attack)
        fit(net, fresh + old, phase2)
        runs.append([before, accuracy(net, attack), accuracy(net, defense),
                     accuracy(net, variants[16:]), accuracy(net, unseen)])
    results[name] = list(zip(*runs))
    print(name, "旧题前后", *map(span, results[name][:2]))
    print("防守 / 变换 / 斜线", *map(span, results[name][2:]))
chart = ("学完防守 · 旧进攻题首选正确率", [(k, mean(v[1])) for k, v in results.items()])
# endregion step3
