# %% 固定一套只用来评估的记录
# 导读：候选在读评估集之前就已确定。只关心错误率的上界，使用单侧概率。
from math import log, sqrt, comb, fsum, log1p, expm1, ceil

n, errors, delta = 100, 5, 0.05
rate = errors/n

# region upper
def radius(n, k, delta):
    return sqrt(log(k/delta)/(2*n))


def upper(n, errors, k, delta):
    return min(1, errors/n + radius(n, k, delta))


print(f"预先固定  经验风险 {rate:.1%}  上限 {upper(n, errors, 1, delta):.2%}")
print(f"百选一    经验风险 {rate:.1%}  上限 {upper(n, errors, 100, delta):.2%}")
# endregion upper

# %% 只增加允许挑选的候选数
# 导读：把观察到的最低错误率固定为 5%，单独看证明中为选择付出的代价。
sizes = [1, 2, 5, 10, 20, 50, 100]
frames = []
for k in sizes:
    r = radius(n, k, delta)
    u = upper(n, errors, k, delta)
    print(f"候选 {k:3d}  每个分到 {delta/k:.4f}  上限 {u:.2%}")
    frames.append(dict(cells=[["候选数", str(k)], ["每项失败预算", f"{delta/k:.4f}"],
                              ["单侧半径", f"{r:.2%}"], ["风险上限", f"{u:.2%}"]],
                       caption=f"在 {k} 个预先列好的规则里选择，保持报告中的最低错误率不变。",
                       plot=dict(values=[rate, r, u], low=0, high=1, bars=True,
                                 left="经验风险", right="风险上限")))

# %% 如果所有候选都同样好，会有多少次看起来特别好
# 导读：以下是单独的合成概率模型。每一项错误相互独立，真实错误率都为 10%。
# region selection
def binom_left(n, p, e):
    return fsum(comb(n, j)*p**j*(1-p)**(n-j) for j in range(e+1))


def any_low(prob, k):
    return -expm1(k*log1p(-prob)) if prob < 1 else 1.0


p = 0.1
one = binom_left(n, p, errors)
for k in (1, 10, 100):
    print(f"候选 {k:3d}  至少一个错不超过 {errors} 次 {any_low(one, k):.4%}")
# endregion selection

# %% 比较独立乘法与并集界
# 导读：完全相同的候选只有一次机会。即使不知道相关结构，仍可以使用并集界。
curve = [(k, any_low(one, k), min(1, k*one)) for k in range(1, 101)]
print(f"十个完全相同 {one:.4%}  十个独立 {curve[9][1]:.4%}  并集上界 {curve[9][2]:.4%}")

# %% 预先设计评估样本量
# 导读：控制单侧偏差，不要求观察到特定的错误数。再比较零错误时的专用公式。
width = 0.05
for k in (1, 100):
    need = ceil(log(k/delta)/(2*width**2))
    assert radius(need, k, delta) <= width < radius(need-1, k, delta)
    print(f"候选 {k:3d}  半径不超过 {width:.0%}  至少 {need} 条")
print(f"固定规则零错误  二项上限 {1-delta**(1/n):.2%}  Hoeffding 上限 {upper(n, 0, 1, delta):.2%}")
