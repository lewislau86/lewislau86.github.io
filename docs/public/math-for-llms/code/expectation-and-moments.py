# %% 两个位置合计出现多少次甲
# 导读：对每条路径直接计算计数和计数的平方，再用概率加权。
from math import exp, isclose, log, sqrt

# region moments
paths = {"甲甲": 0.48, "甲乙": 0.12, "乙甲": 0.12, "乙乙": 0.28}


def E(f):
    return sum(prob*f(s) for s, prob in paths.items())


def count(s):
    return s.count("甲")


mu = E(count)
second = E(lambda s: count(s)**2)
var = E(lambda s: (count(s)-mu)**2)
print(f"均值 {mu:.2f}  二阶原点矩 {second:.2f}  方差 {var:.2f}")
assert isclose(second-mu**2, var)
# endregion moments

# %% 让两个位置变得独立会怎样
# 导读：试着先忽略相关性，再补上两倍协方差。
p = E(lambda s: s[0] == "甲")
cov = paths["甲甲"]-p**2
independent = 2*p*(1-p)
print(f"独立时方差 {independent:.2f}  两倍协方差 {2*cov:.2f}  实际 {var:.2f}")
assert isclose(var, independent + 2*cov)

# %% 逐组计算总方差
# 导读：先揭开首位。已知首位后还会有多少波动？两组的中心又差多少？
# region total
groups = []
for token in "甲乙":
    mass = E(lambda s: s[0] == token)
    m = E(lambda s: (s[0] == token)*count(s))/mass
    v = E(lambda s: (s[0] == token)*(count(s)-m)**2)/mass
    groups.append((token, mass, m, v))
    print(f"首位{token}  权重 {mass:.2f}  组均值 {m:.2f}  组方差 {v:.2f}")
within = sum(a*v for _, a, m, v in groups)
between = sum(a*(m-mu)**2 for _, a, m, v in groups)
print(f"组内 {within:.2f}  组间 {between:.2f}  总和 {within+between:.2f}")
assert isclose(within+between, var)
# endregion total

# %% 将预测从总体均值移向条件均值
# 导读：混合系数从 0 改到 1。误差中哪一部分即使知道首位也无法消除？
frames, risks = [], []
for t in [0, 0.25, 0.5, 0.75, 1]:
    guess = {k: mu+t*(m-mu) for k, a, m, v in groups}
    risk = E(lambda s: (count(s)-guess[s[0]])**2)
    assert isclose(risk, within+(1-t)**2*between)
    risks.append((t, risk))
    frames.append(dict(cells=[["混合系数", f"{t:g}"], ["首位甲预测", f"{guess['甲']:.3f}"],
                              ["首位乙预测", f"{guess['乙']:.3f}"], ["均方误差", f"{risk:.5f}"]],
                       caption=f"向两组的条件均值移动 {t:.0%}，超过组内方差的误差还剩 {risk-within:.5f}。"))
print("均方误差", *(f"{r:.5f}" for _, r in risks))

# %% 用高阶矩和非线性函数读分布
# 导读：用总体矩计算偏度和峰度。再比较对每条路径先取指数与最后才取指数。
skew = E(lambda s: ((count(s)-mu)/sqrt(var))**3)
kurt = E(lambda s: ((count(s)-mu)/sqrt(var))**4)
mgf = E(lambda s: exp(count(s)))
print(f"偏度 {skew:.6f}  峰度 {kurt:.6f}")
print(f"先取指数再平均 {mgf:.6f}  先平均再取指数 {exp(mu):.6f}")
assert log(mgf) >= mu
