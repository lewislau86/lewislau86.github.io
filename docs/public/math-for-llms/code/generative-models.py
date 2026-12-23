# %% 准备输入与记录表
from itertools import product
from math import log2, isclose
first = {"A": 0.6, "B": 0.4}
second = {"A": {"A": 0.75, "B": 0.25}, "B": {"A": 0.25, "B": 0.75}}
chart = "枚举两步生成的所有结局"
columns = ['序列', '首步概率', '条件概率', '联合概率']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 枚举两步生成的所有结局
# region model
joint = {}
for a,b in product(first, repeat=2):
    p, q = first[a], second[a][b]
    joint[a+b] = p*q
    record([a+b, f"{p:.2f}", f"{q:.2f}", f"{p*q:.2f}"],
           f"先沿 {a} 分支分配概率，再把其中的 {q:.0%} 分给 {b}。")
# endregion model

# %% 用独立条件复核
def entropy(probs):
    return -sum(p*log2(p) for p in probs if p)
assert isclose(sum(joint.values()), 1)
bits = entropy(joint.values())
assert isclose(bits, entropy(first.values()) + sum(
    first[a]*entropy(second[a].values()) for a in first))
print(f"联合熵 {bits:.4f} bit")
