# %% 用三把尺量同一组误差
# 导读：三个位置只允许报同一个数。先猜总偏差最小的常数会不会也让最大偏差最小。
# region errors
from math import sqrt, isclose
from statistics import mean, median

values = [1, 0, 1]


def errors(c):
    r = [abs(v - c) for v in values]
    return sum(r), sqrt(sum(t*t for t in r)), max(r)


choices = [median(values), mean(values), (min(values) + max(values))/2]
for c in choices:
    one, two, worst = errors(c)
    print(f"c={c:.4f}  总和 {one:.4f}  二范数 {two:.4f}  最大 {worst:.4f}")
# endregion errors

# %% 让维度增长
# 导读：把总量 1 平分到更多坐标。比较不同维度下范数比值的变化。
for n in (1, 4, 16, 64):
    v = [1/n] * n
    ratio = sum(v) / sqrt(sum(t*t for t in v))
    assert isclose(ratio, sqrt(n))
    print(f"维度 {n:2d}  一范数 / 二范数 = {ratio:.2f}")

# %% 缩窄三角形，保持峰顶
# 导读：用积分公式求连续函数的范数。这里没有用有限网格估算最大值。
# region spike
def tent(n, t):
    return max(1 - n*abs(t), 0)


spikes = []
for n in (1, 4, 16, 64):
    area, l2, peak = 1/n, sqrt(2/(3*n)), tent(n, 0)
    spikes.append((n, area, l2, peak))
    print(f"n={n:2d}  L1={area:.5f}  L2={l2:.5f}  峰值={peak}")
# endregion spike

# %% 给线性读数施加最坏扰动
# 导读：限制每个坐标的改变量，再把预算改为所有坐标的绝对改变量之和。
g = [2, -1, 3]
eps = 0.1
box = [eps if a >= 0 else -eps for a in g]
axis = max(range(len(g)), key=lambda i: abs(g[i]))
sparse = [box[i] if i == axis else 0 for i in range(len(g))]
for name, step, dual in [("逐项限制", box, sum(map(abs, g))),
                         ("总量限制", sparse, max(map(abs, g)))]:
    gain = sum(a*b for a, b in zip(g, step))
    assert isclose(gain, eps*dual)
    print(f"{name}  最大增量 {gain:.3f}")

# %% 逐次逼近平均值
# 导读：试着把 q 改成 0.8。观察相同步数下的误差和相邻两步给出的后验界。
q = 0.5
assert 0 < q < 1
target, c = mean(values), 0.0
frames = []
for k in range(1, 7):
    previous = c
    c = q*c + (1-q)*target
    bound = q*abs(c-previous)/(1-q)
    gap = abs(target-c)
    assert gap <= bound + 1e-12
    print(f"第 {k} 步  预测 {c:.5f}  距离 {gap:.5f}  上界 {bound:.5f}")
    frames.append(dict(cells=[["迭代次数", str(k)], ["当前常数", f"{c:.5f}"],
                              ["实际距离", f"{gap:.5f}"], ["后验上界", f"{bound:.5f}"]],
                       caption=f"从 {previous:.5f} 出发，把到均值的距离缩为原来的 {q:.0%}。"))
