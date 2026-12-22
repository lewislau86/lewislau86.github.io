# %% 从生成规则构建联合表
# 导读：甲后面再来甲的概率是 0.8，乙后面来甲的概率是 0.3。先看每行的和。
from math import isclose, log
from itertools import product

# region joint
names = "甲乙"
first = [0.6, 0.4]
transition = [[0.8, 0.2], [0.3, 0.7]]
joint = [[p*x for x in row] for p, row in zip(first, transition)]
second = [sum(col) for col in zip(*joint)]
for i, row in enumerate(joint):
    print(f"首位{names[i]}  {row[0]:.2f}  {row[1]:.2f}  行和 {sum(row):.2f}")
print("列和", *(f"{x:.2f}" for x in second))
# endregion joint
assert isclose(sum(second), 1)

# %% 反向条件化
# 导读：在末位已知的条件下反推首位。列归一化与原来的行归一化有何不同？
for j, mass in enumerate(second):
    print(f"已知末位{names[j]}  首位甲 {joint[0][j]/mass:.2f}")

# %% 保持边缘不动，重排四格
# 导读：固定两个位置的甲概率均为 0.6。只改变左上角，另外三格由行列和决定。
# region coupling
def table(t):
    p = first[0]
    return [[t, p-t], [p-t, 1-2*p+t]]


frames = []
for t in [0.2, 0.3, 0.36, 0.48, 0.6]:
    cells = table(t)
    assert min(map(min, cells)) >= -1e-12
    assert all(isclose(sum(row), p) for row, p in zip(cells, first))
    cov = t-first[0]**2
    print(f"甲甲 {t:.2f}  协方差 {cov:.2f}  相关系数 {cov/0.24:.3f}")
    frames.append(dict(cells=[[names[i]+names[j], f"{cells[i][j]:.2f}"]
                              for i, j in product(range(2), repeat=2)],
                       caption=f"两边的甲概率仍为 0.6。甲甲占 {t:.2f}，协方差为 {cov:.2f}。"))
# endregion coupling

# %% 延长到三个位置
# 导读：假设每一步都只依赖前一个词元。检查八条路径的概率总和，再对照对数和。
def sequence(i, j, k):
    return first[i]*transition[i][j]*transition[j][k]


assert isclose(sum(sequence(*s) for s in product(range(2), repeat=3)), 1)
value = sequence(0, 1, 0)
assert isclose(log(value), sum(map(log, [first[0], transition[0][1], transition[1][0]])))
print(f"甲乙甲 {value:.6f}  负对数 { -log(value):.6f}")

# %% 两两独立是否足够
# 导读：用两个公平比特生成第三个异或位。核对三张两变量表，再看三者同时为零。
triples = [(x, y, x ^ y) for x, y in product(range(2), repeat=2)]
for i, j in [(0, 1), (1, 2), (0, 2)]:
    assert len({(t[i], t[j]) for t in triples}) == 4
print(f"三者全零 {triples.count((0,0,0))/4:.3f}  边缘连乘 {0.5**3:.3f}")
