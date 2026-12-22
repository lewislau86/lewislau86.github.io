# %% 给四条路径分配概率
# 导读：每条路径长两步。把第一步相同的结果合在一起，预测第一步出现甲的概率。
from fractions import Fraction as F
from math import isclose, sqrt

# region space
weights = {"甲甲": 12, "甲乙": 3, "乙甲": 3, "乙乙": 7}
total = sum(weights.values())
pmf = {path: F(n, total) for path, n in weights.items()}


def prob(event):
    return sum((mass for path, mass in pmf.items() if event(path)), F(0))


a = prob(lambda s: s[0] == "甲")
b = prob(lambda s: s[1] == "甲")
both = pmf["甲甲"]
print(f"首位甲 {a}  末位甲 {b}  两位甲 {both}")
# endregion space
assert sum(pmf.values()) == 1 and all(p >= 0 for p in pmf.values())

# %% 从结果倒推首位
# 导读：只保留末位为甲的路径，重新计算首位甲的比例。比较直接计数和贝叶斯公式。
likelihood = both/a
other = pmf["乙甲"]/(1-a)
evidence = a*likelihood + (1-a)*other
posterior = a*likelihood/evidence
assert evidence == b and posterior == both/b
print(f"至少一个甲 {a+b-both}  先验 {a}  后验 {posterior}")

# %% 路径映射为甲的个数
# 导读：甲乙和乙甲的顺序不同，计数相同。把它们的概率加到同一个位置。
# region count
mass = [prob(lambda s: s.count("甲") == k) for k in range(3)]


def cdf(x):
    return sum((p for k, p in enumerate(mass) if k <= x), F(0))


for k, p in enumerate(mass):
    print(f"甲出现 {k} 次  概率 {p}  累计 {cdf(k)}")
# endregion count

# %% 移动累计概率的阈值
# 导读：阈值从负数移到 2，比较整数点和中间值。恰好等于阈值的路径也纳入。
frames = []
for x in [-0.5, 0, 0.5, 1, 1.5, 2]:
    paths = [s for s in pmf if s.count("甲") <= x]
    assert cdf(x) == sum(pmf[s] for s in paths)
    frames.append(dict(cells=[["阈值", f"{x:g}"], ["路径数", str(len(paths))],
                              ["累计概率", str(cdf(x))], ["剩余概率", str(1-cdf(x))]],
                       caption=f"阈值为 {x:g}，纳入的路径有{'、'.join(paths) or '零条'}。"))
print(f"F(0.5)={cdf(0.5)}  F(1)={cdf(1)}  F(1.5)={cdf(1.5)}")

# %% 用均匀数做逆变换
# 导读：取区间中点，逐个查累计概率表。再把均匀数变换成累计分布为 x² 的连续变量。
def quantile(u):
    return next(k for k in range(len(mass)) if cdf(k) >= u)


samples = [quantile(F(2*i+1, 2*total)) for i in range(total)]
print("等距点数", [samples.count(k) for k in range(3)])
assert [F(samples.count(k), total) for k in range(3)] == mass
u = 0.81
print(f"均匀数 {u}  连续分位数 {sqrt(u):.2f}")
assert isclose(sqrt(u)**2, u)
