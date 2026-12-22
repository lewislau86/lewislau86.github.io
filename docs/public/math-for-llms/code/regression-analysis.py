# %% 用输入长度预测首词元延迟
# 导读：沿用第一节的合成数据。长度每单位代表 100 个词元，延迟单位为毫秒。
from math import sqrt, isclose
from statistics import mean


# region fit
x = list(range(1,11))
y = [41, 43, 42, 45, 44, 46, 48, 47, 49, 120]
n = len(x)


def fit(xs, ys, penalty=0):
    mx, my = mean(xs), mean(ys)
    sxx = sum((u-mx)**2 for u in xs)
    sxy = sum((u-mx)*(v-my) for u,v in zip(xs,ys,strict=True))
    slope = sxy/(sxx+penalty)
    return my-slope*mx, slope


a, b = fit(x,y)
a9, b9 = fit(x[:-1],y[:-1])
print(f"前九条  截距 {a9:.5f}  斜率 {b9:.5f}")
print(f"全部    截距 {a:.5f}  斜率 {b:.5f}")
# endregion fit

# %% 检验残差的两条正交关系
# 导读：拟合包含截距。把残差与常数列、输入列分别做内积，看看是否接近零。
res = [v-a-b*u for u,v in zip(x,y)]
sse = sum(e*e for e in res)
sst = sum((v-mean(y))**2 for v in y)
sxx = sum((u-mean(x))**2 for u in x)
s = sqrt(sse/(n-2))
assert abs(sum(res)) < 1e-10 and abs(sum(u*e for u,e in zip(x,res))) < 1e-10
print(f"残差平方和 {sse:.4f}  R² {1-sse/sst:.5f}  残差标准差 {s:.5f}")

# %% 删除一条记录会改变多少
# 导读：对照两个端点的杠杆值和残差。用实际重拟合核对留一残差恒等式。
# region leverage
def leverage(u):
    return 1/n+(u-mean(x))**2/sxx


diagnostics = []
for i,u in enumerate(x):
    h = leverage(u)
    aa, bb = fit(x[:i]+x[i+1:], y[:i]+y[i+1:])
    deleted = y[i]-aa-bb*u
    assert isclose(deleted,res[i]/(1-h),abs_tol=1e-10)
    cook = (res[i]/s)**2*h/(2*(1-h)**2)
    diagnostics.append((h,deleted,cook))
# endregion leverage
for i in [0,4,9]:
    h, deleted, cook = diagnostics[i]
    print(f"第 {i+1:2} 条  杠杆 {h:.4f}  残差 {res[i]:.4f}  留一 {deleted:.4f}  Cook {cook:.4f}")

# %% 区间为什么有两种宽度
# 导读：仅演示独立同方差正态误差模型下的区间算法。通过 t 分布的积分求自由度 8 的临界值。
def t8_cdf(t):
    # 令 u = t / sqrt(8+t²)，变换后密度正比于 (1-u²)³。
    def primitive(u):
        return u-u**3+3*u**5/5-u**7/7
    return 0.5 + 0.5*primitive(t/sqrt(8+t*t))/primitive(1)


lo, hi = 0, 10
assert n-2 == 8
for _ in range(55):
    mid = (lo+hi)/2
    if t8_cdf(mid) < 0.975:
        lo = mid
    else:
        hi = mid
critical = (lo+hi)/2
u = mean(x)
ci = critical*s*sqrt(leverage(u))
pi = critical*s*sqrt(1+leverage(u))
print(f"临界值 {critical:.6f}  长度 {u:g}  预测 {a+b*u:.3f}")
print(f"均值半宽 {ci:.4f}  新观测半宽 {pi:.4f}")

# %% 只对斜率加二次代价
# 导读：截距不惩罚。拖动播放器时只改变正则强度，观察中心点预测和训练误差。
frames, ridge = [], []
for lam in [0, 10, 40, 82.5, 200, 800]:
    aa, bb = fit(x,y,lam)
    mse = mean((v-aa-bb*u)**2 for u,v in zip(x,y))
    assert isclose(aa+bb*mean(x),mean(y))
    ridge.append((lam,aa,bb,mse))
    print(f"惩罚 {lam:g}  斜率 {bb:.5f}  训练均方误差 {mse:.4f}")
    frames.append(dict(cells=[["惩罚系数", f"{lam:g}"], ["斜率", f"{bb:.4f}"],
                              ["中心预测", f"{aa+bb*mean(x):.1f}"], ["训练 MSE", f"{mse:.2f}"]],
                       caption=f"惩罚系数为 {lam:g} 时，斜率保留了原来的 {bb/b:.2%}，直线仍经过样本中心。"))
