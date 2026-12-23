# %% 把走过同一成本的路径合并
# 导读：每次检索花 1 分，答错再花 4 分。八个整数代表这组假想请求的次数。
from math import sqrt, fsum, isclose
from collections import Counter

paths = [f"{i:03b}" for i in range(8)]
counts = [2, 4, 2, 4, 1, 1, 2, 0]
losses = [int(x[0]) + 4*int(x[2]) for x in paths]
print("路径成本", losses, "总次数", sum(counts))

# %% 对同一个简单函数用两种方式积分
# 导读：按不同成本聚合，再与逐条求和核对。改变频数时，分母也要同步变化。
# region simple
def simple_integral(values, frequencies):
    mass = Counter()
    for value, count in zip(values, frequencies, strict=True):
        mass[value] += count
    total = sum(frequencies)
    return sorted(mass.items()), sum(v*c for v, c in mass.items()) / total


groups, average = simple_integral(losses, counts)
print("成本与次数", groups)
print("平均成本", average)
assert average == sum(l*c for l, c in zip(losses, counts)) / sum(counts)
# endregion simple

# %% 把平方函数的高度切成等份
# 导读：高度分界 j/m 的原像边界是它的平方根。每个矩形的宽度都由相邻边界相减得到。
# region staircase
def staircase(m):
    return [(sqrt(j/m), sqrt((j+1)/m), j/m) for j in range(m)]


def area(m):
    return fsum((right-left)*height for left, right, height in staircase(m))


for a, b, h in staircase(4):
    print(f"[{a:.4f}, {b:.4f})  高 {h:.2f}  面积 {(b-a)*h:.6f}")
# endregion staircase

# %% 在嵌套网格上从下方逼近
# 导读：图中的折线以真实的横坐标绘制。播放器只在固定的 64 个横轴中点抽查阶梯高度。
rows, frames = [], []
exact = 1/3
xs = [(i+0.5)/64 for i in range(64)]
for k in range(7):
    m = 2**k
    lower = area(m)
    assert 0 <= exact-lower <= 1/m
    assert not rows or lower >= rows[-1][1]
    rows.append((m, lower))
    print(f"{m:2d} 层  积分 {lower:.6f}  误差 {exact-lower:.6f}")
    frames.append(dict(cells=[["等高分层", str(m)], ["阶梯积分", f"{lower:.6f}"],
                              ["实际误差", f"{exact-lower:.6f}"], ["误差上界", f"{1/m:g}"]],
                       caption=f"高度步长 1/{m}，柱高表示在横轴中点向下取整后的函数值。",
                       plot=dict(values=[int(x*x*m)/m for x in xs], low=0, high=1,
                                 bars=True, left="接近 0", right="接近 1")))

# %% 窄尖峰的面积会消失吗
# 导读：在开区间 (0, 1/n) 上取高度 n，其余地方取零。比较固定点的值和整个面积。
def spike(x, n):
    return n if 0 < x < 1/n else 0


for n in (2, 4, 8, 16, 32):
    integral = n*(1/n)
    assert isclose(integral, 1)
    print(f"n={n:2d}  在 0.2 处 {spike(0.2, n)}  积分 {integral:g}")
