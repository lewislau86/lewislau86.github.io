# %% 行数没变，哪项规则变了
# 导读：每条记录给出图书类别与允许续借的天数。用稳定的键顺序对合成快照编码。
import hashlib
import json

# region snapshot
old = {"普通": 14, "短借": 7, "特藏": 0}
new = {**old, "短借": 3}


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


diff = [k for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]
for table in (old, new):
    print(f"{len(table)} 行，摘要前缀 {digest(table)[:12]}")
print("有变化的类别", diff)
assert digest(dict(reversed(list(old.items())))) == digest(old)
# endregion snapshot

# %% 记录每件产物的直接输入
# 导读：按上游先出现的顺序构造一个小图。打分报告依赖服务版本和测试题。
# region graph
parents = {"规则": [], "编码器": [], "模板": [], "题集": [],
           "段落": ["规则"], "索引": ["段落", "编码器"],
           "服务": ["索引", "模板"], "报告": ["题集", "服务"]}
children = {k: [] for k in parents}
seen = set()
for node, deps in parents.items():
    assert set(deps) <= seen
    for dep in deps:
        children[dep].append(node)
    seen.add(node)
print(f"{len(parents)} 个节点，{sum(map(len, parents.values()))} 条边")
# endregion graph

# %% 正向查影响，反向找来源
# 导读：逐层扩展，去掉已访问的节点，起点不计入结果。
# region reach
def layers(edges, start):
    visited, front = {start}, {start}
    levels = []
    while front:
        front = {v for u in front for v in edges[u]} - visited
        if front:
            levels.append(sorted(front))
        visited |= front
    return levels


forward = layers(children, "规则")
back = layers(parents, "服务")
for label, levels in [("规则的下游", forward), ("服务的上游", back)]:
    print(label, " → ".join("、".join(group) for group in levels))
# endregion reach

# %% 在清单里绑定版本
# 导读：这里只生成配方标识。每一层都纳入自己的处理版本和直接输入的标识。
# region manifest
def build(table, template):
    ids = {"规则": digest(table), "编码器": digest("e1"),
           "模板": digest(template), "题集": digest("q1")}
    for node, deps in parents.items():
        if deps:
            ids[node] = digest([node, "v1", [ids[k] for k in deps]])
    return ids


a, b, c = build(old, "p1"), build(new, "p1"), build(new, "p2")
for first, last in [(a, b), (b, c)]:
    print("标识改变", "、".join(k for k in parents if first[k] != last[k]))
# endregion manifest

# %% 回退前核对依赖和生效规则
# 导读：旧版依赖即使齐全，引用的规则也可能已经失效。
# region gate
def check(table, release, active):
    return (set(table) == set(active)
            and all(type(v) is int and v >= 0 for v in table.values())
            and release["规则"] == digest(table) == digest(active)
            and release == build(table, "p1"))


for name, table, release in [("旧包", old, a), ("混装", new, {**b, "索引": a["索引"]}),
                             ("重建", new, b)]:
    print(name, "通过" if check(table, release, new) else "拦下")
# endregion gate
assert check(new, b, new) and not check(old, a, new)
frames = []
rows = []
total = 0
for depth, layer in enumerate([["规则"]] + forward):
    total += len(layer)
    rows.append((depth, total, len(layer)))
    frames.append(dict(cells=[["距离", str(depth)], ["本层", "、".join(layer)],
                              ["累计节点", str(total)], ["图中其余", str(len(parents)-total)]],
                       caption=f"从规则表走 {depth} 步，本层看到{'、'.join(layer)}。累计数包含起点。"))
