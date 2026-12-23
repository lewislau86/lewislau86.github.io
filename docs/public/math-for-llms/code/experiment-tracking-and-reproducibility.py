# %% 固定合成训练批次和验证题
# 导读：x 是证据匹配分，y 表示回答是否有充分依据。仅拟合一个线性分数的截距。
from random import Random
from statistics import mean, stdev
from math import sqrt

# region protocol
batches = (((0.2, 0), (0.6, 1)), ((0.3, 0), (0.9, 1)),
           ((0.1, 0), (0.8, 1)), ((0.4, 0), (0.7, 1)))
valid = ((0.15, 0), (0.35, 0), (0.45, 0), (0.55, 1), (0.65, 1), (0.85, 1))
seeds = (3, 7, 11, 17, 23, 29)
fixed = dict(data="d2", index="i2", prompt="p1", split="v1", judge="j1", code="fit1")
print(f"{len(batches)} 个固定批次，{len(valid)} 道验证题，{len(seeds)} 个初值")
# endregion protocol

# %% 每个初值跑两次，只有学习率改变
# 导读：优化二分之一均方误差，记录每次更新后的验证均方误差。输出分数不作概率解释。
# region run
def run(seed, lr):
    bias = Random(seed).random() - 0.5
    curve = []
    for batch in batches:
        grad = mean(x+bias-y for x, y in batch)
        bias -= lr*grad
        curve.append(mean((x+bias-y)**2 for x, y in valid))
    return dict(config={**fixed, "seed": seed, "lr": lr}, curve=curve, bias=bias)


runs = [(run(s, 0.1), run(s, 0.5)) for s in seeds]
for r in runs[0]:
    print(f"学习率 {r['config']['lr']}，验证曲线", " ".join(f"{v:.4f}" for v in r["curve"]))
# endregion run

# %% 配置审计和重放
# 导读：区分运行完全相同与可作配对比较，两者允许变化的字段不同。
# region replay
def changed(a, b):
    return sorted(k for k in a.keys() | b.keys() if k not in a or k not in b or a[k] != b[k])


first, second = runs[0]
assert all(changed(a["config"], b["config"]) == ["lr"] for a, b in runs)
print("重放一致", first == run(seeds[0], 0.1))
print("正常对比", changed(first["config"], second["config"]))
print("混入新裁判", changed(first["config"], {**second["config"], "judge": "j2"}))
# endregion replay

# %% 使用同一初值的差值
# 导读：差值取慢步长的损失减快步长的损失，正值表示后者误差较低。
# region paired
rows = [(s, a["curve"][-1], b["curve"][-1]) for s, (a, b) in zip(seeds, runs)]
diffs = [a-b for _, a, b in rows]
for key, xs in [("0.1", [a for _, a, _ in rows]), ("0.5", [b for _, _, b in rows]), ("差值", diffs)]:
    print(f"{key} 均值 {mean(xs):.5f}，范围 [{min(xs):.5f}, {max(xs):.5f}]")
print(f"配对标准误 {stdev(diffs)/sqrt(len(diffs)):.5f}")
# endregion paired

# %% 登记候选与发布条件
# 导读：先设定合成演练的验收规则。平均改善还要配合逐次退化上限与独立验收记录。
# region promotion
def promote(delta, holdout_ready):
    return mean(delta) > 0 and min(delta) >= -0.002 and holdout_ready


print(f"候选胜出 {sum(d > 0 for d in diffs)}/{len(diffs)}")
print("独立验收未完成，允许发布", promote(diffs, False))
# endregion promotion
frames = []
for j, (seed, a, b) in enumerate(rows, 1):
    frames.append(dict(cells=[["初值种子", str(seed)], ["累计平均差", f"{mean(diffs[:j]):+.5f}"],
                              ["步长 0.1", f"{a:.5f}"], ["步长 0.5", f"{b:.5f}"]],
                       caption=f"第 {j} 对的损失差为 {a-b:+.5f}，只比较相同初值。"))
