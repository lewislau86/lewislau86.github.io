# %% 测量一个周期的投影
# 导读：用中点取样避开开关瞬间。比较奇数和偶数频率的读数。
from math import pi, sin, fsum

count = 4096
grid = [(j+0.5)/count - 0.5 for j in range(count)]
light = [float(t > 0) for t in grid]


def project(k):
    return 2*fsum(x*sin(2*pi*k*t) for x, t in zip(light, grid))/count


print("均值", sum(light)/count)
print("正弦系数", [round(abs(project(k)), 5) for k in range(1, 6)])

# %% 只叠加前 m 个非零谐波
# 导读：把观察点从 0 改到 0.25。这里的 m 计数正弦项，不含常数。
# region sum
def partial(t, m, averaged=False):
    total = 0.5
    for k in range(1, 2*m, 2):
        weight = 1-k/(2*m) if averaged else 1
        total += weight * 2*sin(2*pi*k*t)/(pi*k)
    return total


print("开灯瞬间", [partial(0, m) for m in (1, 4, 16)])
# endregion sum

# %% 找到开灯后的第一个峰
# 导读：每次把项数翻倍，先猜峰到开关的距离和峰高各怎么变。
# region peak
def first_peak(m):
    t = 1/(4*m)
    mse = 0.25 - sum(2/(pi*k)**2 for k in range(1, 2*m, 2))
    return t, partial(t, m), mse


sizes = [1, 2, 4, 8, 16, 32]
for m in sizes:
    t, peak, mse = first_peak(m)
    print(f"{m:2d} 项  峰位 {t:.7f}  峰高 {peak:.5f}  均方误差 {mse:.6f}")
# endregion peak

# %% 独立积分并检查平均后的过冲
# 导读：把网格加密一倍，观察数值积分与系数法的差异。
m = 16
measured = fsum((x-partial(t, m))**2 for t, x in zip(grid, light))/count
smooth = [partial(t, m, True) for t in grid]
print(f"中点积分 {measured:.6f}  平均后范围 {min(smooth):.5f} 至 {max(smooth):.5f}")
assert abs(measured-first_peak(m)[2]) < 1e-5

# %% 在同一个横轴上逐步加入高频
# 导读：固定纵轴，比较跳点两侧的波纹。曲线取样只用于显示。
axis = [j/512 for j in range(-128, 129)]
frames = []
for m in sizes:
    t, peak, mse = first_peak(m)
    frames.append(dict(cells=[["非零正弦项", str(m)], ["首峰时间", f"{t:.7f} s"],
                              ["峰高", f"{peak:.5f}"], ["均方误差", f"{mse:.6f}"]],
                       caption=f"加入到第 {2*m-1} 次谐波，开灯时的近似值仍是 0.5。",
                       plot=dict(values=[round(partial(u, m), 4) for u in axis],
                                 low=-0.15, high=1.15, left="−0.25 s", right="0.25 s")))
print("最高谐波", 2*sizes[-1]-1)
