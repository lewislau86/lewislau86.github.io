# %% 准备输入与记录表
from itertools import product
from fractions import Fraction
# A 和 B 分别代表核对日期、核对来源，两位助手的收益表互为转置。
pay = {("A","A"):1, ("A","B"):4, ("B","A"):3, ("B","B"):0}
chart = "固定对方的选择，检查单方改选收益"
columns = ['分工', '甲的收益', '乙的收益', '最大改进']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定对方的选择，检查单方改选收益
# region model
equilibria = []
for a,b in product("AB", repeat=2):
    first, second = pay[a,b], pay[b,a]
    gain_a = max(pay[x,b] for x in "AB") - first
    gain_b = max(pay[x,a] for x in "AB") - second
    gap = max(gain_a,gain_b)
    if gap == 0:
        equilibria.append(a+b)
    record([a+b,first,second,gap],
           f"只有甲能改时最多多得 {gain_a} 分，只有乙能改时最多多得 {gain_b} 分。")
# endregion model

# %% 用独立条件复核
assert equilibria == ["AB", "BA"]
q = Fraction(2,3)
u_a = q*pay["A","A"] + (1-q)*pay["A","B"]
u_b = q*pay["B","A"] + (1-q)*pay["B","B"]
assert u_a == u_b == 2
print("混合均衡中选择 A 的概率", q, "单人期望收益", u_a)
