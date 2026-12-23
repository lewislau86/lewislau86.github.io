# %% 同一个分数，两种标签
# 导读：把原始分数推到正负一千。先看哪一组判断是错的，再检查损失和梯度。
from math import exp, log, log1p, fsum, isclose
from statistics import mean, median

# region binary
def binary(z, y):
    t = exp(-abs(z))
    p = 1/(1+t) if z >= 0 else t/(1+t)
    return max(z, 0)-y*z+log1p(t), p-y
# endregion binary


for z, y in [(1000, 1), (-1000, 1), (0, 0)]:
    loss, grad = binary(z, y)
    print(f"分数 {z}  标签 {y}  损失 {loss:.4f}  梯度 {grad:.4f}")

# %% 改变两条记录的权重
# 导读：两行分别有一个和三个有效位置。所有位置共用同一个分数，空位用 None 表示。
# region reduce
groups = [[1, None, None], [0, 0, 0]]


def reductions(z):
    valid = [[binary(z, y) for y in row if y is not None] for row in groups]
    valid = [row for row in valid if row]
    if not valid:
        raise ValueError("没有有效标签")
    pooled = [item for row in valid for item in row]
    by_token = [mean(item[j] for item in pooled) for j in (0, 1)]
    by_row = [mean(mean(item[j] for item in row) for row in valid) for j in (0, 1)]
    return by_token, by_row
# endregion reduce


rows, frames = [], []
for i in range(1, 20):
    p = i/20
    z = log(p/(1-p))
    (a, g), (b, h) = reductions(z)
    rows.append((p, g, h))
    frames.append(dict(cells=[["预测概率", f"{p:.2f}"], ["共享分数", f"{z:.3f}"],
                              ["按位置的梯度", f"{g:.3f}"], ["按行的梯度", f"{h:.3f}"]],
                       caption=f"预测概率为 {p:.2f} 时，按位置平均损失为 {a:.4f}，按行平均为 {b:.4f}。"))
    if i in (5, 8, 10):
        print(f"概率 {p:.2f}  位置损失 {a:.4f}  梯度 {g:.3f}  行损失 {b:.4f}  梯度 {h:.3f}")

# %% 用有限差分复核相反的方向
# 导读：只改变共享分数，不改变标签或分母。差分间距和更新步长是两个量。
z0 = log(2/3)
step = 1e-5
for j, name in enumerate(["位置", "行"]):
    before, g = reductions(z0)[j]
    slope = (reductions(z0+step)[j][0]-reductions(z0-step)[j][0])/(2*step)
    assert isclose(g, slope, abs_tol=1e-9)
    moved = z0-reductions(z0)[0][1]
    print(f"按{name}  差分 {slope:.4f}  同一步前后 {before:.4f} → {reductions(moved)[j][0]:.4f}")

# %% 一个远离其余观测的目标
# 导读：比较均值、中位数与 Huber 梯度的零点。阈值固定为一。
targets = [0, 1, 2, 2, 25]


def huber_grad(x):
    return mean(max(-1, min(1, x-y)) for y in targets)


lo, hi = min(targets), max(targets)
for _ in range(60):
    mid = (lo+hi)/2
    if huber_grad(mid) < 0:
        lo = mid
    else:
        hi = mid
print(f"平方 {mean(targets):.3f}  绝对值 {median(targets):.3f}  Huber {mid:.3f}")

# %% 从三个候选中找出乙
# 导读：甲、乙、丙的相对权重为 6、3、1。只保留甲与乙时，再算一次偏好损失。
# region contrast
def contrast(scores, target, tau):
    if tau <= 0:
        raise ValueError("温度必须为正")
    peak = max(scores)
    offsets = [(v-peak)/tau for v in scores]
    weights = [exp(v) for v in offsets]
    total = fsum(weights)
    loss = log(total)-offsets[target]
    grad = [(w/total-(i == target))/tau for i, w in enumerate(weights)]
    return loss, grad
# endregion contrast


scores = list(map(log, [6, 3, 1]))
for tau in (1, 0.5):
    loss, grad = contrast(scores, 1, tau)
    assert abs(fsum(grad)) < 1e-12
    print(f"温度 {tau}  三选一损失 {loss:.5f}  乙的梯度 {grad[1]:.5f}")
pair = binary(scores[1]-scores[0], 1)[0]
assert isclose(pair, contrast(scores[:2], 1, 1)[0])
print(f"乙胜甲的偏好损失 {pair:.5f}")
