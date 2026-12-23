# %% 开始前估算每组人数
# 导读：计划检测完成率从 60% 升到 62%。双侧显著性水平 5%，目标功效 80%，两组等大。
from math import ceil, sqrt, erfc
from statistics import NormalDist

# region plan
z = NormalDist().inv_cdf
a, b = 0.60, 0.62
mid = (a+b)/2
noise = z(0.975)*sqrt(2*mid*(1-mid)) + z(0.8)*sqrt(a*(1-a)+b*(1-b))
needed = ceil((noise/(b-a))**2)
print(f"主指标每组约需 {needed} 人")
# endregion plan

# %% 先检查计数，再看结果
# 导读：按用户独立等概率分配。第二行是另造的异常日志，不参加后面的效果估计。
# region srm
def srm(n0, n1):
    stat = (n1-n0)**2 / (n1+n0)
    return stat, erfc(sqrt(stat/2))


for n0, n1 in [(10000, 10000), (10000, 9400)]:
    stat, p = srm(n0, n1)
    print(f"{n0} / {n1}，卡方 {stat:.2f}，p = {p:.6f}")
# endregion srm

# %% 在预先约定的终点比较每名用户的结果
# 导读：两组各一万人。主指标为首个任务在一天内完成的用户占比。
# region diff
def interval(x0, n0, x1, n1):
    p0, p1 = x0/n0, x1/n1
    se = sqrt(p0*(1-p0)/n0 + p1*(1-p1)/n1)
    d = p1-p0
    return d, d-z(0.975)*se, d+z(0.975)*se


n = 10000
delta, low, high = interval(6000, n, 6200, n)
print(f"完成率差 {delta*100:+.2f}，95% 区间 [{low*100:.2f}, {high*100:.2f}] 个百分点")
print(f"相对提升 {delta/(6000/n):.2%}")
# endregion diff

# %% 用同样的分母检查超时
# 导读：护栏要求超时率差的双侧 95% 区间上端低于 0.5 个百分点。
# region guard
margin = 0.005
change, left, right = interval(200, n, 240, n)
print(f"超时率差 {change*100:+.2f}，95% 区间 [{left*100:.2f}, {right*100:.2f}] 个百分点")
print("满足两项上线条件" if low > 0 and right < margin else "暂缓全量上线")
# endregion guard

# %% 事前推演不同规模下的护栏精度
# 导读：固定假设比例，重算计划区间。每一行都是独立方案，不允许看着结果逐次追加样本。
# region precision
rows, frames = [], []
for size in (5000, 10000, 20000, 40000, 80000, 160000, 200000):
    _, l, u = interval(size*20//1000, size, size*24//1000, size)
    rows.append((size, l*100, u*100))
    print(f"每组 {size} 人，超时差上端 {u*100:.3f} 个百分点")
    frames.append(dict(cells=[["每组人数", str(size)], ["容许上限", f"{margin*100:.2f}"],
                              ["区间下端", f"{l*100:.3f}"], ["区间上端", f"{u*100:.3f}"]],
                       caption=f"每组 {size} 人的假设方案，区间上端{'低于' if u < margin else '未低于'}容许上限。单位为百分点。"))
# endregion precision
assert srm(n, n)[1] == 1 and left < change < right
