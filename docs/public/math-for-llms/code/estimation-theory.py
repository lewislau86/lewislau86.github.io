# %% 二十次里出现十六次甲
# 导读：只观察计数。把概率设成不同候选值，比较同一份数据的负对数似然，省略公共常数。
from math import comb, log, log1p, sqrt, isclose
from statistics import NormalDist


# region mle
n, k = 20, 16
estimate = k/n


def nll(p):
    return -k*log(p)-(n-k)*log1p(-p)


for p in [0.5, 0.6, 0.7, 0.8, 0.9]:
    print(f"候选 {p:.1f}  总损失 {nll(p):.6f}")
# endregion mle

# %% 枚举所有可能的计数
# 导读：假装知道生成概率，重复整个实验。比较样本比例与加一平滑的偏差、方差和均方误差。
# region risk
def mass(j, p):
    return comb(n,j)*p**j*(1-p)**(n-j)


def risk(p, add):
    table = [((j+add)/(n+2*add), mass(j,p)) for j in range(n+1)]
    center = sum(t*prob for t, prob in table)
    var = sum((t-center)**2*prob for t, prob in table)
    mse = sum((t-p)**2*prob for t, prob in table)
    assert isclose(mse, (center-p)**2+var)
    return center-p, var, mse
# endregion risk


frames, risks = [], []
for p in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
    raw = risk(p, 0)[2]
    bias, var, smooth = risk(p, 1)
    risks.append((p, raw, smooth))
    print(f"真值 {p:g}  原始 {raw:.6f}  平滑 {smooth:.6f}  平滑偏差 {bias:.6f}")
    frames.append(dict(cells=[["假设真值", f"{p:g}"], ["原始 MSE", f"{raw:.5f}"],
                              ["平滑 MSE", f"{smooth:.5f}"], ["平滑偏差", f"{bias:.5f}"]],
                       caption=f"若真值为 {p:g}，平滑后的均方误差变化 {smooth-raw:+.6f}。"))

# %% 用得分函数复核信息量
# 导读：对每个计数算对数似然的斜率。比较斜率平方的期望与闭式信息量。
p = 0.6
info = sum(mass(j,p)*((j-n*p)/(p*(1-p)))**2 for j in range(n+1))
print(f"信息量 {info:.6f}  倒数 {1/info:.6f}  比例方差 {risk(p,0)[1]:.6f}")
assert isclose(1/info, risk(p,0)[1])

# %% 两种区间如何处理全胜
# 导读：分别把观测计数和全胜计数代进去。注意区间宽度与边界。
z = NormalDist().inv_cdf(0.975)


# region intervals
def interval(j, wilson):
    r = j/n
    if not wilson:
        half = z*sqrt(r*(1-r)/n)
        return r-half, r+half
    center = (j+z*z/2)/(n+z*z)
    half = z*sqrt(n*r*(1-r)+z*z/4)/(n+z*z)
    return center-half, center+half
# endregion intervals


for j in [k, n]:
    for method in [False, True]:
        lo, hi = interval(j, method)
        print(f"{j}/{n}  {'Wilson' if method else 'Wald'}  [{lo:.5f}, {hi:.5f}]")

# %% 把真值固定，数区间覆盖了多少概率
# 导读：将所有能覆盖真值的计数概率相加，检验标称 95% 的区间实际覆盖多少。
def coverage(p, wilson):
    def covers(j):
        a, b = interval(j, wilson)
        return a-1e-14 <= p <= b+1e-14
    return sum(mass(j,p) for j in range(n+1) if covers(j))


for p in [0.6, 0.8, 0.95]:
    print(f"真值 {p:g}  Wald {coverage(p,False):.2%}  Wilson {coverage(p,True):.2%}")
