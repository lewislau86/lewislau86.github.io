# %% 固定参考期和分箱
# 导读：每窗一百次咨询，按需核对的一、二、三份材料计数。参考期与监控期分开。
from math import log, isclose
from itertools import accumulate

# region windows
def normalize(counts):
    return [n/sum(counts) for n in counts]


ref = normalize([70, 20, 10])
windows = [(68, 21, 11), (65, 24, 11), (45, 30, 25), (69, 20, 11),
           (50, 30, 20), (40, 30, 30), (38, 30, 32), (68, 22, 10)]
print("参考", ref, "第六窗", normalize(windows[5]))
# endregion windows

# %% 从同一张表计算三种漂移量
# 导读：各箱均为正，使用自然对数。最后一项利用有序取值之间的距离。
# region metrics
def kl(p, q):
    return sum(a*log(a/b) for a, b in zip(p, q))


def drift(p, q):
    assert len(p) == len(q) and min(p+q) > 0
    mid = [(a+b)/2 for a, b in zip(p, q)]
    psi = kl(p, q) + kl(q, p)
    js = (kl(p, mid)+kl(q, mid))/2
    cdf = list(accumulate(a-b for a, b in zip(p, q)))
    return psi, js, sum(map(abs, cdf[:-1]))


for j in (1, 3, 6):
    psi, js, w = drift(ref, normalize(windows[j-1]))
    print(f"窗 {j}，PSI {psi:.4f}，JS {js:.4f}，W1 {w:.2f} 份")
# endregion metrics

# %% 把一次越界与连续越界分开
# 导读：演练约定 JS 超过 0.015 连续两窗触发一次调查，恢复后重置。
# region alert
limit = 0.015
rows, alerts = [], []
streak = 0
for j, window in enumerate(windows, 1):
    _, js, _ = drift(ref, normalize(window))
    streak = streak+1 if js > limit else 0
    if streak == 2:
        alerts.append(j)
    rows.append((j, js, streak))
    print(f"窗 {j}，JS {js:.4f}，连续 {streak} 窗")
print("新告警", alerts)
# endregion alert

# %% 等标签成熟，分离构成与质量
# 导读：第六窗的三类错误数分别为二、三、十二。按旧的组内错误率估算仅换构成的结果。
# region labels
old = [0.05, 0.10, 0.20]
actual = [2, 3, 12]
counts = windows[5]
base = sum(a*b for a, b in zip(ref, old))
expected = sum(a*b for a, b in zip(normalize(counts), old))
observed = sum(actual)/sum(counts)
print(f"参考风险 {base:.1%}，仅换构成 {expected:.1%}，实际 {observed:.1%}")
print(f"三份材料组 {actual[-1]}/{counts[-1]}，超出旧率预期 {actual[-1]-old[-1]*counts[-1]:.0f} 条")
# endregion labels

# %% 先重放索引修复，再判断是否需要训练
# 导读：模拟同一百题在旧索引和修复索引下的错题集合。这里是诊断数据，禁止充当独立验收。
# region decision
before = set(range(1, 18))
after = (before - set(range(12, 18))) | {19}
gates = {"快照合格": True, "独立验收": False, "回退演练": True}
print(f"同题修复 {len(before-after)}，回退 {len(after-before)}，剩余错误 {len(after)}")
print("允许替换线上版本", all(gates.values()))
assert len(before) == sum(actual) and isclose(drift(ref, ref)[1], 0)
# endregion decision
frames = []
for j, js, streak in rows:
    state = "新告警" if streak == 2 else "持续" if streak > 2 else "观察" if streak else "正常"
    frames.append(dict(cells=[["窗口", str(j)], ["JS 散度", f"{js:.4f}"],
                              ["连续越界", str(streak)], ["状态", state]],
                       caption=f"窗 {j} 有 {windows[j-1][-1]} 条咨询涉及三份材料。状态只由未舍入的 JS 决定。"))
