# %% 准备输入与记录表
from math import log2, isclose
# 每项依次为目标词元的条件概率和标签掩码，掩码中的零表示提示或填充。
examples = [
    ([0.25, 0.5, 0.5, 0.5], [0, 0, 1, 0]),
    ([0.25, 0.25, 0.25, 0.25], [0, 1, 1, 1]),
    ([0.125, 0.5, 0.5, 0.5], [0, 1, 1, 0]),
]
chart = "同一批问答的两种损失权重"
columns = ['样本数', '有效词元', '词元均值', '样本均值']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一批问答的两种损失权重
# region model
def supervised_bits(probs, mask):
    assert len(probs) == len(mask)
    return [-log2(p) for p, keep in zip(probs, mask) if keep]


costs, means = [], []
for i, (probs, mask) in enumerate(examples, 1):
    bits = supervised_bits(probs, mask)
    if not bits:
        raise ValueError("回答被截断，没有监督目标")
    costs.extend(bits)
    means.append(sum(bits)/len(bits))
    record([i,len(costs),f"{sum(costs)/len(costs):.3f}",f"{sum(means)/len(means):.3f}"],
           f"新增回答含 {len(bits)} 个有效目标，共花 {sum(bits):g} bit。")
# endregion model

# %% 用独立条件复核
assert costs == [1,2,2,2,1,1]
assert isclose(sum(means)/len(means), 4/3)
assert supervised_bits([0.01,0.5], [0,1]) == [1]
print("总比特", sum(costs))
