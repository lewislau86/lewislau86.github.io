# %% 先用两端损失算出总降幅
# 导读：让权重从 0.5 走到 1.5。为方便画图，记录损失下降的速率，即导数的相反数。
# region rate
from math import exp, log1p, fsum, isclose, sqrt
from random import Random


def loss(w):
    return log1p(exp(1 - 2*w))


def rate(w):
    return 2 / (1 + exp(2*w - 1))


a, b = 0.5, 1.5
exact = loss(a) - loss(b)
print(f"起点 {loss(a):.6f} 终点 {loss(b):.6f} 降幅 {exact:.6f}")
# endregion rate

# %% 让左右矩形夹住真值
# 导读：先画四个矩形，再逐次加倍。为什么左右估计之差恰好减半？
# region sums
def rectangles(f, n):
    h = (b - a) / n
    heights = [f(a + i*h) for i in range(n+1)]
    return h*fsum(heights[:-1]), h*fsum(heights[1:])


frames = []
for n in (1, 2, 4, 8, 16, 32, 64):
    upper, lower = rectangles(rate, n)
    assert lower <= exact <= upper
    print(f"{n} 段 下界 {lower:.6f} 上界 {upper:.6f} 差 {upper-lower:.6f}")
# endregion sums
    frames.append(dict(cells=[["等分数", str(n)], ["上下界差", f"{upper-lower:.6f}"],
                              ["右端和", f"{lower:.6f}"], ["左端和", f"{upper:.6f}"]],
                       caption=f"真值约为 {exact:.6f}，每个矩形的宽度为 {(b-a)/n:g}。"))

# %% 相同节点，两种权重
# 导读：保持采样点不变，比较梯形法与辛普森法。后者要求偶数个小区间。
# region simpson
def simpson(f, n):
    if n <= 0 or n % 2:
        raise ValueError("需要正偶数个区间")
    h = (b - a) / n
    middle = fsum((4 if i % 2 else 2) * f(a + i*h) for i in range(1, n))
    return h * (f(a) + middle + f(b)) / 3


for n in (4, 8, 16):
    trap = sum(rectangles(rate, n)) / 2
    print(f"{n} 段 梯形 {trap:.8f} 辛普森 {simpson(rate, n):.8f}")
# endregion simpson
assert isclose(simpson(lambda x: x**3, 4), (b**4-a**4)/4)

# %% 连续分布的平均损失
# 导读：如果权重在区间上均匀分布，随机抽到的模型平均损失是多少？
average = simpson(loss, 256) / (b - a)
print(f"平均损失 {average:.6f} 中点损失 {loss((a+b)/2):.6f}")

# %% 同一批样本逐渐增加
# 导读：用固定种子复现实验。样本数扩大四倍，观察标准误的量级和单次实际误差。
# region sampling
rng = Random(42)
samples = [loss(a + (b-a)*rng.random()) for _ in range(4096)]
for n in (256, 1024, 4096):
    mean = fsum(samples[:n]) / n
    variance = fsum((x-mean)**2 for x in samples[:n]) / (n-1)
    print(f"{n} 次 均值 {mean:.6f} 估计标准误 {sqrt(variance/n):.6f}")
# endregion sampling
