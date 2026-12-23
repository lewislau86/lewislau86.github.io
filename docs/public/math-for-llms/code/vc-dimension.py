# %% 固定三个有序的传感器读数
# 导读：先写下三个位置全部可能的二元标签。输入顺序始终从暗到亮。
from itertools import product
from math import comb

points = [2, 4, 7]


def words(m):
    return {''.join(bits) for bits in product("01", repeat=m)}


print("全部标记", sorted(words(len(points))))

# %% 枚举阈值和单区间能切出的标签
# 导读：同一读数必须得到同一标签。把三个读数换成 2、2、7 再观察。
# region trace
def patterns(xs):
    grid = sorted(set(xs))
    positions = [grid.index(x) for x in xs]
    k = len(grid)
    threshold = {''.join(str(int(j >= t)) for j in positions) for t in range(k+1)}
    interval = {''.join(str(int(a <= j < b)) for j in positions)
                for a in range(k+1) for b in range(a, k+1)}
    return threshold, interval


th, iv = patterns(points)
print("阈值", sorted(th))
print("单区间缺失", sorted(words(len(points))-iv))
# endregion trace

# %% 两个点能否全部实现
# 导读：打散只要求存在一组点。对实线上的互异点，顺序决定了所有可能性。
for xs in ([2], [2, 7], [2, 4, 7], [2, 2, 7]):
    a, b = patterns(xs)
    print(xs, "阈值", len(a), "单区间", len(b), "全部", 2**len(xs))

# %% 逐个加入新点，检查增长函数
# 导读：图中三根柱依次是阈值、单区间、所有标记。各自除以全部标记数。
# region growth
def sauer(m, d):
    return sum(comb(m, j) for j in range(min(m, d)+1))


rows, frames = [], []
for m in range(1, 9):
    a, b = patterns(list(range(m)))
    counts = [len(a), len(b), 2**m]
    assert counts[:2] == [sauer(m, 1), sauer(m, 2)]
    rows.append((m, *counts))
    print(f"{m} 点  阈值 {len(a)}  单区间 {len(b)}  全部 {2**m}")
    frames.append(dict(cells=[["互异点数", str(m)], ["阈值", str(len(a))],
                              ["单区间", str(len(b))], ["所有标记", str(2**m)]],
                       caption=f"{m} 个点，单区间覆盖全部标记中的 {len(b)/2**m:.2%}。",
                       plot=dict(values=[v/2**m for v in counts], low=0, high=1,
                                 bars=True, left="阈值", right="全部标记")))
# endregion growth

# %% 数一数能否给同一个前缀接两种末位
# 导读：把最后一点拿掉。能向两边延伸的前缀会额外贡献一种标记。
def split_prefixes(strings):
    left = {w[:-1] for w in strings if w[-1] == "0"}
    right = {w[:-1] for w in strings if w[-1] == "1"}
    return left | right, left & right


prefix, both = split_prefixes(patterns([1, 2, 3, 4])[1])
print("四点单区间", len(prefix), "+", len(both), "=", len(prefix)+len(both))
print("可接两种末位的前缀", sorted(both))
