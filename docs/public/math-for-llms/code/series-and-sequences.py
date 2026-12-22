# %% 项在变小，和就会停吗
# 导读：每次把项数翻倍，观察调和级数新增加的一组，以及几何级数的尾巴。
from math import exp, fsum, factorial, log, isclose

for n in (2, 4, 8, 16, 32):
    block = fsum(1 / k for k in range(n+1, 2*n+1))
    tail = 0.5**n / (1 - 0.5)
    print(f"n={n} 调和新增 {block:.6f} 几何尾和 {tail:.6g}")

# %% 去掉零初始化带来的权重缺口
# 导读：令每次梯度都为 2，先猜第一个滑动平均能否读出 2。
# region ema
beta, m = 0.9, 0.0
for t in range(1, 6):
    m = beta*m + (1-beta)*2
    mass = 1 - beta**t
    print(f"第 {t} 次 权重和 {mass:.5f} 原值 {m:.5f} 修正 {m/mass:.2f}")
    assert isclose(m / mass, 2)
# endregion ema

# %% 同一个幂级数的两个端点
# 导读：把 x 分别设成 1 和 −1。比较部分和与对数的关系。
def log_poly(x, n):
    return fsum((-1)**(k+1) * x**k / k for k in range(1, n+1))


for n in (10, 100, 1000):
    print(f"{n} 项 正端误差 {abs(log_poly(1, n)-log(2)):.6f} 负端和 {log_poly(-1, n):.6f}")

# %% 逐项逼近指数，再做归一化
# 导读：两个得分为 0 和 −1。先求指数，再看指数误差怎样传给甲的概率。
# region taylor
def polynomial(x, degree):
    term = total = 1.0
    for k in range(1, degree+1):
        term *= x / k
        total += term
    return total


gap = 1.0
truth = 1 / (1 + exp(-gap))
frames = []
for degree in range(9):
    r = polynomial(-gap, degree)
    bound = gap**(degree+1) / factorial(degree+1)
    approx = 1 / (1 + r)
    error = abs(approx - truth)
    assert r >= 0 and error <= bound
    print(f"{degree} 阶 概率 {approx:.7f} 误差 {error:.7f} 界 {bound:.7f}")
# endregion taylor
    frames.append(dict(cells=[["最高次数", str(degree)], ["甲的概率", f"{approx:.7f}"],
                              ["概率绝对误差", f"{error:.7f}"], ["误差上界", f"{bound:.7f}"]],
                       caption=f"保留 {degree+1} 项，乙的近似权重为 {r:.7f}，再与甲的权重 1 归一化。"))

# %% 在更远的位置使用同一个多项式
# 导读：把分差扩大到 3，先检查权重是否非负，再考虑归一化。
for x in (-1, -3):
    print("输入", x, "三阶", round(polynomial(x, 3), 6), "真实指数", round(exp(x), 6))
