# %% 两个方向的平方损失
# 导读：将训练损失与惩罚项分开，方便检查两个模型是否用同一口径评分。
from math import copysign, isclose

targets = (2, 1)
weights = (1, 9)


def loss(z):
    return sum(h*(x-t)**2/2 for h, x, t in zip(weights, z, targets))


print(f"无惩罚  最优训练损失 {loss(targets):.4f}")

# %% 解出 L2 正则化路径
# 导读：正则项取系数乘平方范数的一半。对照两个曲率方向的收缩比例。
# region ridge
def ridge(lam):
    return tuple(h*t/(h+lam) for h, t in zip(weights, targets))


for lam in [0, 0.5, 1, 2, 4]:
    z = ridge(lam)
    total = loss(z)+lam*sum(x*x for x in z)/2
    print(f"系数 {lam:g}  L2 解 ({z[0]:.4f}, {z[1]:.4f})  训练 {loss(z):.4f}  总目标 {total:.4f}")
    assert all(isclose((h+lam)*x, h*t) for h, x, t in zip(weights, z, targets))
# endregion ridge

# %% 算出 L1 软阈值解
# 导读：试着把第一个目标改为负数。观察符号和归零阈值分别怎样变化。
# region soft
def soft(x, threshold):
    return copysign(max(abs(x)-threshold, 0), x)


def lasso(lam):
    return tuple(soft(t, lam/h) for t, h in zip(targets, weights))
# endregion soft


frames, rows = [], []
for lam in [0, 0.5, 1, 1.5, 2, 3, 6, 9]:
    a, b = ridge(lam), lasso(lam)
    rows.append((lam, a, b))
    print(f"系数 {lam:g}  L1 解 ({b[0]:.4f}, {b[1]:.4f})")
    frames.append(dict(cells=[["惩罚系数", f"{lam:g}"], ["L2 横坐标", f"{a[0]:.4f}"],
                              ["L1 横坐标", f"{b[0]:.4f}"], ["L1 纵坐标", f"{b[1]:.4f}"]],
                       caption=f"系数为 {lam:g}，L1 解里有 {b.count(0)} 个零坐标。"))

# %% 权重衰减与梯度惩罚
# 导读：冻结预条件系数，隔离衰减项是否被一起缩放的影响。
x, g, eta, lam = 2, 0.5, 0.1, 0.2
for scale in [1, 0.25]:
    coupled = x-eta*scale*(g+lam*x)
    separate = (1-eta*lam)*x-eta*scale*g
    print(f"缩放 {scale:g}  耦合 {coupled:.4f}  解耦 {separate:.4f}")
    assert isclose(coupled, separate) == (scale == 1)

# %% 迭代还没收敛时的收缩
# 导读：从零出发做三次梯度下降。每个方向的有效惩罚强度是否相同？
for h, t in zip(weights, targets):
    ratio = 1-(1-0.1*h)**3
    equivalent = h*(1-ratio)/ratio
    assert isclose(t*ratio, h*t/(h+equivalent))
    print(f"曲率 {h}  保留比例 {ratio:.4f}  等效 L2 系数 {equivalent:.6f}")
