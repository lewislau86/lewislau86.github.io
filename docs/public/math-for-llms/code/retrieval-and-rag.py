# %% 准备输入与记录表
ranked = [("A",60), ("B",50), ("C",40), ("D",30)]
gold = {"B","C"}
budget = 100
chart = "检索深度与可放入的证据"
columns = ['候选数', '召回率', '已用词元', '证据覆盖率']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 检索深度与可放入的证据
# region model
def pack(candidates):
    chosen, used = set(), 0
    for name,length in candidates:
        if used+length <= budget:
            chosen.add(name)
            used += length
    return chosen, used


for k in range(1,len(ranked)+1):
    pool = ranked[:k]
    recall = len(gold & {name for name,_ in pool})/len(gold)
    chosen, used = pack(pool)
    coverage = len(gold & chosen)/len(gold)
    record([k,f"{recall:.0%}",used,f"{coverage:.0%}"],
           "按排名尝试装入，超长就跳过。最终选择 " + "、".join(sorted(chosen)) + "。")
# endregion model

# %% 用独立条件复核
assert chosen == {"A","C"}
alternative = pack(ranked[1:]+ranked[:1])
assert alternative == (gold,90)
print("重排后", sorted(alternative[0]), alternative[1])
