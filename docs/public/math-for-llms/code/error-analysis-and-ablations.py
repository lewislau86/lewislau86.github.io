# %% 用题号保留错误的交集
# 导读：固定一百道合成题，前八十道单篇。R 表示重排，C 表示引用核验，集合内为答错题号。
# region sets
items = set(range(1, 101))
base = set(range(65, 81)) | set(range(97, 101))
fixed = set(range(65, 75)) | {97}
broken = {63, 64} | set(range(92, 97))
full = (base - fixed) | broken
print(f"修复 {len(base-full)}，回退 {len(full-base)}，持续错误 {len(full & base)}")
# endregion sets

# %% 把发生频率和影响分开
# 导读：为每个失败指定一个主要类别。类别与题型可以交叉，但同一维度内不重复计数。
# region slices
tags = {"检索遗漏": {63, 75, 76, 92, 93, 94, 98},
        "证据不符": {64, 77, 95, 96, 99, 100},
        "格式错误": {78, 79, 80}}
assert set.union(*tags.values()) == full and sum(map(len, tags.values())) == len(full)
for name, group, cost in [("单篇", set(range(1, 81)), 1), ("跨篇", set(range(81, 101)), 5)]:
    k = len(group & full)
    print(f"{name} {k}/{len(group)}，错误率 {k/len(group):.0%}，总损失 {cost*k}")
print("回退题中的检索遗漏", sorted(broken & tags["检索遗漏"]))
# endregion slices

# %% 四种配置共用题目、打分器和预算
# 导读：先把表格补全，第一位表示重排，第二位表示核验。每种配置只给出确定的合成结果。
# region factorial
errors = {(0, 0): base,
          (1, 0): (base - {65, 66}) | {63, 92, 93, 94},
          (0, 1): (base - {67, 68, 69}) | {64, 95},
          (1, 1): full}
points = {}
for key, bad in errors.items():
    assert bad <= items
    points[key] = 100 * (1 - len(bad)/len(items))
    print(f"R={key[0]} C={key[1]} 正确率 {points[key]:.0f}%")
# endregion factorial

# %% 同一个开关的两个条件效应
# 导读：先横向相减，再比较两个差。主效应采用另一开关等权的约定。
# region interaction
r0, r1 = [points[1,c]-points[0,c] for c in (0, 1)]
c0, c1 = [points[r,1]-points[r,0] for r in (0, 1)]
print(f"重排效应 {r0:+.1f} / {r1:+.1f}，等权平均 {(r0+r1)/2:+.1f}")
print(f"核验效应 {c0:+.1f} / {c1:+.1f}，交互 {r1-r0:+.1f}（百分点）")
assert abs((r1-r0)-(c1-c0)) < 1e-9
# endregion interaction

# %% 旧病例全过，仍会出现新错误
# 导读：补丁修复三个检索遗漏，却让原来答对的两道题失败。保留未受影响的对照题。
# region regression
suite = {92, 93, 94}
controls = {81, 82, 83, 84}
patched = (full - suite) | {81, 82}
print(f"专项残留 {sorted(suite & patched)}，对照回退 {sorted((patched-full) & controls)}")
print(f"补丁后总错误 {len(patched)}，新增错误 {len(patched-full)}")
# endregion regression
frames = []
for (r, c), bad in errors.items():
    frames.append(dict(cells=[["重排 R", "开" if r else "关"], ["核验 C", "开" if c else "关"],
                              ["正确率", f"{points[r,c]:.0f}%"], ["较基线回退", str(len(bad-base))]],
                       caption=f"配置 {r}{c} 修复基线的 {len(base-bad)} 题，留下 {len(bad & base)} 道老错题。"))
