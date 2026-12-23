# %% 三个字段给出八条可能的路径
# 导读：三位数字依次表示检索、引用、出错。这里只问事件能否判断，不指定概率。
from itertools import product

paths = ["".join(row) for row in product("01", repeat=3)]
omega = frozenset(paths)
error = frozenset(x for x in paths if x[2] == "1")
print("完整路径", paths)
print("答错事件", sorted(error))

# %% 让观察值相同的路径留在同一块
# 导读：把前缀长度从 1 改成 2，观察哪几条路径仍然无法区分。
# region atoms
def partition(observe):
    groups = {}
    for x in paths:
        groups.setdefault(observe(x), set()).add(x)
    return [frozenset(g) for g in groups.values()]


def by_prefix(k):
    return partition(lambda x: x[:k])


print("前两位相同的分块", [sorted(b) for b in by_prefix(2)])
# endregion atoms

# %% 穷举所有整块的并
# 导读：先只拿空集，每读一块，就把“取它”的选择加入已有结果。
# region events
def events(blocks):
    choices = {frozenset()}
    for block in blocks:
        choices |= {a | block for a in choices}
    return choices


def visible(event, blocks):
    return all(not (event & b) or b <= event for b in blocks)


known = events(by_prefix(2))
print("能否判断答错", error in known)
print("能否判断检索且未引用", frozenset(x for x in paths if x[:2] == "10") in known)
# endregion events

# %% 从空日志逐步开放字段
# 导读：每根柱子对应一块，高度为包含的完整路径数。事件个数包括空集和全集。
frames, stages = [], []
for k in range(4):
    blocks = by_prefix(k)
    family = events(blocks)
    assert len(family) == 2**len(blocks)
    assert all(omega-a in family and visible(a, blocks) for a in family)
    assert all(a | b in family for a in family for b in family)
    verdict = "能" if error in family else "不能"
    stages.append((k, blocks, len(family)))
    print(f"前 {k} 位  分块 {len(blocks)}  事件 {len(family)}  {verdict}判断答错")
    frames.append(dict(cells=[["可见位数", str(k)], ["信息块", str(len(blocks))],
                              ["可判定事件", str(len(family))], ["能否判断答错", verdict]],
                       caption=f"只看前 {k} 位，每块还包含 {len(blocks[0])} 条完整路径。",
                       plot=dict(values=list(map(len, blocks)), low=0, high=len(paths),
                                 bars=True, left="第一块", right="每块的路径数")))

# %% 把两位压缩成一个计数
# 导读：只保存前两位中 1 的总数，会把 01 和 10 合并。比较还能回答哪些问题。
compressed = partition(lambda x: x[:2].count("1"))
retrieved = frozenset(x for x in paths if x[0] == "1")
print("压缩后的分块", [sorted(b) for b in compressed])
print("事件数", len(events(compressed)), "能否判断检索", visible(retrieved, compressed))
assert events(compressed) < known
