# %% 六个二维样本
# 导读：给每个样本同时加上 (10, 0)，再做中心化。观察哪些量改变。
from math import sqrt, cos, sin, radians

samples = [(4, 2), (2, 0), (4, 1), (2, 1), (3, 2), (3, 0)]
n = len(samples)
mean = tuple(sum(col)/n for col in zip(*samples))
X = [(x-mean[0], y-mean[1]) for x, y in samples]
print("均值", mean, "中心化", X)

# %% 用样本协方差找主轴
# 导读：本例两列方差相等，协方差为正，可以直接写出两根单位主轴。
# region covariance
def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))

cols = list(zip(*X))
C = [[dot(u, v)/(n-1) for v in cols] for u in cols]
assert C[0][0] == C[1][1] and C[0][1] > 0
axes = [(1/sqrt(2), sign/sqrt(2)) for sign in (1, -1)]
variances = [C[0][0]+sign*C[0][1] for sign in (1, -1)]
print("协方差", C)
print("解释方差比", [round(v/sum(variances), 3) for v in variances])
# endregion covariance

# %% 旋转一条过均值的直线
# 导读：猜测哪个角度能让投影方差最大，观察它和重建误差的关系。
# region scan
frames = []
for angle in range(0, 91, 15):
    r = radians(angle)
    w = (cos(r), sin(r))
    scores = [dot(x, w) for x in X]
    var = dot(scores, scores)/(n-1)
    cost = sum((x[i]-s*w[i])**2 for x, s in zip(X, scores) for i in range(2))
    print(angle, "方差", round(var, 4), "残差平方和", round(cost, 4))
    frames.append(dict(cells=[["方向角", f"{angle}°"], ["投影方差", f"{var:.4f}"],
                              ["解释比例", f"{var/sum(variances):.1%}"], ["残差平方和", f"{cost:.4f}"]],
                       caption=f"投影到 {angle}° 的直线，注意方差的分母是 {n-1}。"))
# endregion scan

# %% 压成一列，再加回均值
# 导读：检查哪两个点能被完整还原，哪个点会还原为两个半整数。
def restore(row):
    t = dot(row, axes[0])
    return tuple(round(m+t*v, 5) for m, v in zip(mean, axes[0]))

recon = [restore(row) for row in X]
for raw, approx in zip(samples, recon):
    print(raw, "重建", approx)

# %% 两个方向分别白化
# 导读：把得分除以各自的标准差，验证新的样本协方差。
white = [[dot(row, v)/sqrt(lam) for row in X] for v, lam in zip(axes, variances)]
print("白化协方差", [[round(dot(a, b)/(n-1), 5) for b in white] for a in white])
