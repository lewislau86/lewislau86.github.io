# %% 两种结果的得分
# 导读：在模型自身的分布下抽样。为什么两种得分平均后是零，平方平均却很大？
from math import log, log1p, exp, isclose

# region score
p = 0.6
scores = [1/p, -1/(1-p)]
average = p*scores[0]+(1-p)*scores[1]
info = p*scores[0]**2+(1-p)*scores[1]**2
assert isclose(average, 0, abs_tol=1e-12)
assert isclose(info, 1/(p*(1-p)))
print(f"得分 {scores[0]:+.6f}，{scores[1]:+.6f}，信息 {info:.6f}")
# endregion score

# %% 在同一点比较三种量
# 导读：数据中甲的频率为 0.8，模型仍给甲 0.6。换到对数几率坐标再比较。
# region compare
freq = 16/20
jac = p*(1-p)
empirical = freq*(1-p)**2+(1-freq)*p**2
observed = jac
expected = info*jac**2
print(f"对数几率：期望 {expected:.6f}，观测 {observed:.6f}，经验 {empirical:.6f}")
print(f"概率坐标：观测 {freq/p**2+(1-freq)/(1-p)**2:.6f}")
# endregion compare

# %% 缩小概率改变量
# 导读：固定起点，逐次缩短步长。比较精确 KL 和只保留二次项的近似。
# region local
def divergence(p, d):
    return -p*log1p(d/p)-(1-p)*log1p(-d/(1-p))

frames, records = [], []
for d in [0.2, 0.1, 0.05, 0.02, 0.01]:
    exact = divergence(p, d)
    approx = info*d*d/2
    relative = abs(approx/exact-1)
    records.append((d, exact, approx, relative))
    print(f"步长 {d:.2f}：KL {exact:.7f}，二次项 {approx:.7f}，相对误差 {relative:.2%}")
    frames.append(dict(cells=[["概率步长", f"{d:.2f}"], ["实际 KL", f"{exact:.7f}"],
                              ["二次项", f"{approx:.7f}"], ["相对误差", f"{relative:.2%}"]],
                       caption=f"从 {p:.2f} 走到 {p+d:.2f}。两倍 KL 除以步长平方为 {2*exact/d**2:.5f}，与起点信息 {info:.5f} 比较。"))
# endregion local
for start in (0.60, 0.98):
    print(f"起点 {start:.2f}，增加一个百分点：KL {divergence(start, 0.01):.7f} nat")

# %% 多次独立观测
# 导读：在模型正确的前提下，比较样本比例方差与无偏估计量的方差下界。
n = 20
bound = 1/(n*info)
assert isclose(bound, p*(1-p)/n)
print(f"{n} 次独立观测：总信息 {n*info:.6f}，方差下界 {bound:.6f}")

# %% 两套坐标走同一个自然梯度方向
# 导读：优化经验交叉熵。两种坐标的切向量对应，有限步长的实际终点会有差别。
# region natural
eta = 0.5
g_p = (p-freq)/jac
g_z = p-freq
dp = -g_p/info
dz = -g_z/expected
assert isclose(dp, jac*dz, abs_tol=1e-12)
z = log(p/(1-p))
direct = p+eta*dp
mapped = 1/(1+exp(-z-eta*dz))
print(f"概率方向 {dp:.6f}，对数几率方向 {dz:.6f}")
print(f"直接更新 {direct:.6f}，映回概率 {mapped:.6f}")
# endregion natural
