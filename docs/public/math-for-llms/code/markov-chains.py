# %% 两种初始状态，共用一张转移表
# 导读：行表示现在，列表示下一步。初始分布写成行向量，右乘转移矩阵。
from fractions import Fraction as F

# region step
P = [[F(4, 5), F(1, 5)], [F(3, 10), F(7, 10)]]


def step(row):
    return tuple(sum(x*y for x, y in zip(row, col)) for col in zip(*P))


a, b = (1, 0), (0, 1)
assert all(sum(row) == 1 and min(row) >= 0 for row in P)
print(f"甲出发两步后为甲 {step(step(a))[0]}  乙出发两步后为甲 {step(step(b))[0]}")
# endregion step

# %% 平稳分布与双向流量
# 导读：用两条换向概率解平衡方程。核对一次转移以后整个分布是否保持不动。
alpha, beta = P[0][1], P[1][0]
pi = (beta/(alpha+beta), alpha/(alpha+beta))
assert step(pi) == pi and pi[0]*alpha == pi[1]*beta
print(f"平稳分布 ({pi[0]}, {pi[1]})  每个方向的流量 {pi[0]*alpha}")

# %% 从两个端点向平稳分布靠近
# 导读：总变差距离取两分布逐项差的绝对值之和的一半。检查误差每步的比例。
# region mixing
def tv(x, y):
    return sum(abs(u-v) for u, v in zip(x, y))/2


decay = 1-alpha-beta
frames, rows = [], []
for t in range(8):
    worst = max(tv(a, pi), tv(b, pi))
    assert worst == max(pi)*abs(decay)**t
    rows.append((t, float(a[0]), float(b[0]), float(worst)))
    print(f"步 {t}  甲起点 {float(a[0]):.6f}  乙起点 {float(b[0]):.6f}  最远 {float(worst):.6f}")
    frames.append(dict(cells=[["步数", str(t)], ["甲起点", f"{float(a[0]):.5f}"],
                              ["乙起点", f"{float(b[0]):.5f}"], ["最远距离", f"{float(worst):.5f}"]],
                       caption=f"第 {t} 步，两种起点给出的甲概率相差 {float(abs(a[0]-b[0])):.6f}。"))
    a, b = step(a), step(b)
# endregion mixing

# %% 看看有平稳分布却无法收敛的链
# 导读：强制甲乙交替，分别从甲和均匀分布出发。两组的距离会怎样变化？
row = (1, 0)
uniform = (F(1, 2), F(1, 2))
for t in range(4):
    print(f"步 {t}  甲概率 {row[0]}  到均匀分布的距离 {tv(row, uniform)}")
    row = row[::-1]
assert uniform == uniform[::-1]

# %% 把乙设为终止状态
# 导读：从甲出发，首次到乙就终止。比较前几步仍未结束的概率与平均等待步数。
survival = [P[0][0]**t for t in range(5)]
print("仍未结束", *(f"{float(x):.4f}" for x in survival))
print(f"到乙平均等待 {1/alpha} 步")
assert sum(survival) == (1-P[0][0]**len(survival))/alpha
