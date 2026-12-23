# %% 准备输入与记录表
from math import isclose
r, f = 0.5, 0.9
state = memory = 1.0
chart = "不再写入时的两条记忆路径"
columns = ['间隔步数', '递归系数', '遗忘门', '直接路径']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 不再写入时的两条记忆路径
# region model
for t in range(7):
    record([t, f"{state:.5f}", f"{f:.2f}", f"{memory:.5f}"],
           f"经过 {t} 次连乘，左侧是线性递推的保留量，右侧是细胞状态的直接保留量。")
    assert isclose(state, r**t) and isclose(memory, f**t)
    state *= r
    memory *= f
# endregion model

# %% 用独立条件复核
from math import log
assert isclose(memory, f**7)
print(f"遗忘门路径半衰期 {log(0.5)/log(f):.3f} 步")
