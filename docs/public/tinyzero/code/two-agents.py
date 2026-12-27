# %% 共用一套权重，还是各存一份
# 导读：复用真人模仿起点，复制出两个独立网络和一位共享棋手。
# region step1
from copy import deepcopy
from statistics import mean
import torch
from tinyzero.metrics import SEEDS, span
from tinyzero.contest import spar, paired, rate, DEV
from tinyzero.practice import fit, schedule
from tinyzero.imitation import human_split, imitate

train_rows, _ = human_split()
base = imitate(7, train_rows)
a, b = deepcopy(base), deepcopy(base)
assert a.policy.weight.data_ptr() != b.policy.weight.data_ptr()
print("权重数值相等", torch.equal(a.policy.weight, b.policy.weight), "共用对象", a is b)
# endregion step1

# %% 换色两局，先只更新甲
# 导读：两局采集期间双方冻结。先保存乙的每一个参数，再检查甲的优化器有没有动到它。
# region step2
def round_trip(a, b, seed):
    pool_a, pool_b = [], []
    for j, side in enumerate((1, -1)):
        game, rows = spar(a, b, side, seed+j)
        for color, row in rows:
            (pool_a if color == side else pool_b).append(row)
    untouched = deepcopy(b.state_dict())
    fit(a, pool_a, schedule(len(pool_a), 8))
    assert all(torch.equal(v, untouched[k]) for k, v in b.state_dict().items())
    fit(b, pool_b, schedule(len(pool_b), 8))
    return len(pool_a), len(pool_b)


print("两边各自的样本数", round_trip(a, b, 290))
# endregion step2

# %% 对手在变，参照物固定
# 导读：每轮每路两局，总共 16 次小批更新。独立组每位学生只分到 8 次。
# region step3
report = []
for t in (1, 2):
    ratios = []
    for seed in SEEDS:
        if t == 1:
            if seed == SEEDS[0]:
                versions = {}
            old = imitate(seed, train_rows)
            versions[seed] = (old, deepcopy(old), deepcopy(old), deepcopy(old))
        old, shared, a, b = versions[seed]
        pool = []
        for j in range(2):
            _, rows = spar(shared, None, 1, 290*t+j)
            pool.extend(row for _, row in rows)
        fit(shared, pool, schedule(len(pool), 16))
        round_trip(a, b, 290*t)
        ratios.append([rate(paired(student, rival, DEV)) for student, rival in
                       ((shared, old), (a, old), (b, old), (a, b))])
    for label, scores in zip(("共享对旧", "甲对旧", "乙对旧", "甲对乙"), zip(*ratios)):
        print(t, label, span(scores))
        report.append((f"{t} {label}", mean(scores)))
chart = ("同一起点 · 两轮交换先后手的得分率", report)
# endregion step3
