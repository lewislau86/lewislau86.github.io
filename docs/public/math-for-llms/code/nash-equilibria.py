# %% 准备输入与记录表
from itertools import product
from fractions import Fraction

# A 和 B 分别代表核对日期、核对来源，两位助手的收益表互为转置。
pay = {("A", "A"): 1, ("A", "B"): 4, ("B", "A"): 3, ("B", "B"): 0}
chart = "固定对方的选择，检查单方改选收益"
columns = ["分工", "甲的收益", "乙的收益", "最大改进"]
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定对方的选择，检查单方改选收益
# region model
equilibria = []
for a, b in product("AB", repeat=2):
    first, second = pay[a, b], pay[b, a]
    gain_a = max(pay[x, b] for x in "AB") - first
    gain_b = max(pay[x, a] for x in "AB") - second
    gap = max(gain_a, gain_b)
    if gap == 0:
        equilibria.append(a + b)
    record(
        [a + b, first, second, gap],
        f"只有甲能改时最多多得 {gain_a} 分，只有乙能改时最多多得 {gain_b} 分。",
    )
# endregion model

# %% 用独立条件复核
assert equilibria == ["AB", "BA"]
q = Fraction(2, 3)
u_a = q * pay["A", "A"] + (1 - q) * pay["A", "B"]
u_b = q * pay["B", "A"] + (1 - q) * pay["B", "B"]
assert u_a == u_b == 2
print("混合均衡中选择 A 的概率", q, "单人期望收益", u_a)

# %% 改变双方混合策略，比较各自的最佳回应
# 导读：概率取 0 到 1，每步 0.05；收益由同一张收益表计算。
probs = [t / 20 for t in range(21)]
lens = dict(
    title="改变双方策略概率，找单方改选的收益",
    figure="nash-equilibria",
    controls=[
        dict(label="甲选 A 的概率", values=probs, initial=0.5),
        dict(label="乙选 A 的概率", values=probs, initial=0.5),
    ],
    scenarios=[],
)
for p in probs:
    for q in probs:
        aA = q * pay["A", "A"] + (1 - q) * pay["A", "B"]
        aB = q * pay["B", "A"] + (1 - q) * pay["B", "B"]
        bA = p * pay["A", "A"] + (1 - p) * pay["A", "B"]
        bB = p * pay["B", "A"] + (1 - p) * pay["B", "B"]
        lines_lens = []
        labels_lens = []
        for idx, (name, value) in enumerate(
            zip(["甲选 A", "甲选 B", "乙选 A", "乙选 B"], [aA, aB, bA, bB])
        ):
            y = 92 + 62 * idx
            lines_lens.append(
                dict(
                    points=[[160, y], [160 + 90 * value, y]],
                    color="blue" if idx < 2 else "teal",
                    width=17,
                )
            )
            labels_lens.append(dict(point=[75, y], text=name))
        gain_a = max(aA, aB) - (p * aA + (1 - p) * aB)
        gain_b = max(bA, bB) - (q * bA + (1 - q) * bB)
        lens["scenarios"].append(
            dict(
                params=[p, q],
                frames=[
                    dict(
                        lines=lines_lens,
                        labels=labels_lens,
                        metrics=[
                            ["甲的 A / B 收益", f"{aA:.2f} / {aB:.2f}"],
                            ["乙的 A / B 收益", f"{bA:.2f} / {bB:.2f}"],
                            ["甲最大单方改进", f"{gain_a:.2f}"],
                            ["乙最大单方改进", f"{gain_b:.2f}"],
                        ],
                        caption="横条使用同一收益尺度。纯策略均衡在 (1, 0) 和 (0, 1)；精确混合均衡为 (2/3, 2/3)，不在当前 0.05 网格上。",
                    )
                ],
            )
        )
